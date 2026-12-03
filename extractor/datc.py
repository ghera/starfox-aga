#!/usr/bin/env python3
"""tools/dat/datc.py: the engine's data files (starfox.dat, sfx.dat) from the generated C files.

  datc.py --seg NAME --out OUT.dat --syms OUT.s [--header H.h ...] [--drop SYM ...]
          [--keep SYM ... --keep-c OUT.c] [--roots LIST] [--rom ROM] [--map OUT.map] FILE.c ...

--roots: a file with the names the engine's objects reference (src/Makefile, nm -u); every other
symbol of the C files is left out, and every static only those pointed to, as the linker's
--gc-sections did when the data was linked.

The data the engine needs from the ROM is generated as C files (tools/sfdata, docs/DATA.md). For the
distribution (2026-11-27, the user) it is no longer linked into the executable: it is loaded at
start from a data file (src/dat.c). This tool reads those C files (the subset of C the generators
write: arrays, scalars and structs of integers, pointers to other symbols, strings; designated
initialisers) and lays them out exactly as m68k-amiga-elf-gcc would (big endian; char aligned to
1, every other scalar and pointer to 2; a struct aligned to its widest member and its size rounded
up to that; checked against gcc's own objects by tools/dat/datcheck.sh).

Outputs:
  OUT.dat  the data file (format below), loaded by src/dat.c into one block;
  OUT.s    for the engine's build: the block in .bss (NAME, its size) and every non-static symbol
           of the C files defined as NAME + its offset, so the engine's code addresses the data
           exactly as when it was linked (no pointer to follow, no source change). Also the
           layout hash and the size, which the loader checks against the file's header;
  OUT.c    with --keep: the definitions of those symbols copied as they are (the data that stays
           in the executable, e.g. the Copper gradients: the user's decision, 2026-11-27).

The file (all big endian):
  0   'SFDT'
  4   u16 format version (1)       6  u16 0
  8   u32 layout hash (CRC-32 of the symbol table: names, offsets, sizes)
  12  u32 image size (bytes)       16 u32 number of relocations
  20  u32 CRC-32 of the ROM it was made from (0 = not given)
  24  u32 CRC-32 of the image      28 u32 0
  32  the image; then the relocations, u32 offsets in the image of the 32-bit words that hold
      an offset in the image: the loader adds the block's address to each.
"""
import argparse
import os
import re
import struct
import sys
import zlib

FORMAT = 1

# ---------------------------------------------------------------- tokens

TOKEN = re.compile(r'''
    (?P<ws>\s+) |
    (?P<num>0[xX][0-9a-fA-F]+[uUlL]* | \d+[uUlL]*) |
    (?P<id>[A-Za-z_]\w*) |
    (?P<str>"(?:\\.|[^"\\])*") |
    (?P<chr>'(?:\\.|[^'\\])') |
    (?P<p>[{}\[\]();,=*&.+\-]) |
    (?P<o>[^\s\w])                  # anything else (headers: operators in prototypes, macros)
''', re.X)


def strip(text):
    text = re.sub(r'/\*.*?\*/', ' ', text, flags=re.S)
    text = re.sub(r'//[^\n]*', ' ', text)
    return '\n'.join('' if l.lstrip().startswith('#') else l for l in text.split('\n'))


def tokens(text):
    out, i = [], 0
    while i < len(text):
        m = TOKEN.match(text, i)
        if not m:
            sys.exit('datc: cannot read %r' % text[i:i + 40])
        i = m.end()
        if m.lastgroup != 'ws':
            out.append((m.lastgroup, m.group()))
    return out


class Toks:
    def __init__(self, t):
        self.t, self.i = t, 0

    def peek(self, k=0):
        return self.t[self.i + k][1] if self.i + k < len(self.t) else None

    def next(self):
        self.i += 1
        return self.t[self.i - 1][1]

    def kind(self):
        return self.t[self.i][0]

    def expect(self, v):
        if self.next() != v:
            sys.exit('datc: expected %r near %r' % (v, ' '.join(x[1] for x in self.t[self.i - 5:self.i + 5])))

    def done(self):
        return self.i >= len(self.t)

# ---------------------------------------------------------------- types

BASE = {
    'char': ('i', 1), 'signed char': ('i', 1), 'unsigned char': ('u', 1),
    'short': ('i', 2), 'signed short': ('i', 2), 'unsigned short': ('u', 2),
    'int': ('i', 4), 'signed int': ('i', 4), 'unsigned int': ('u', 4), 'unsigned': ('u', 4),
    'long': ('i', 4), 'signed long': ('i', 4), 'unsigned long': ('u', 4),
    'UBYTE': ('u', 1), 'BYTE': ('i', 1), 'UWORD': ('u', 2), 'WORD': ('i', 2),
    'ULONG': ('u', 4), 'LONG': ('i', 4), 'BOOL': ('i', 2),
}


class T:
    """kind: 'int' (signed, size), 'ptr', 'arr' (elem, n), 'struct' (fields)"""
    def __init__(self, kind, **kw):
        self.kind = kind
        self.__dict__.update(kw)

    @property
    def size(self):
        if self.kind == 'int':
            return self.bytes
        if self.kind == 'ptr':
            return 4
        if self.kind == 'arr':
            return self.elem.size * self.n
        return self.ssize

    @property
    def align(self):
        if self.kind == 'int':
            return min(self.bytes, 2)
        if self.kind == 'ptr':
            return 2
        if self.kind == 'arr':
            return self.elem.align
        return self.salign


def make_struct(fields):
    off, al, out = 0, 1, []
    for name, t in fields:
        off = (off + t.align - 1) // t.align * t.align
        out.append((name, t, off))
        off += t.size
        al = max(al, t.align)
    return T('struct', fields=out, ssize=(off + al - 1) // al * al, salign=al)


TYPES = {}


def base_type(tk):
    """the type specifiers at tk: a typedef name, a base type, or struct {...} (anonymous or tagged)"""
    words = []
    while True:
        w = tk.peek()
        if w in ('const', 'static', 'volatile', 'extern'):
            tk.next()
            continue
        if w == 'struct':
            tk.next()
            if tk.peek() != '{':
                tk.next()                       # the tag
            if tk.peek() == '{':
                return parse_struct_body(tk)
            sys.exit('datc: struct without a body')
        if w in ('unsigned', 'signed', 'char', 'short', 'int', 'long') and (not words or words[-1] != 'name'):
            words.append(tk.next())
            continue
        if not words and w in TYPES:
            tk.next()
            return TYPES[w]
        if not words and w in BASE:
            tk.next()
            s, b = BASE[w]
            return T('int', signed=s == 'i', bytes=b)
        break
    if not words:
        sys.exit('datc: unknown type %r' % tk.peek())
    key = ' '.join(w for w in words if w != 'int' or len(words) == 1)
    key = {'short': 'short', 'unsigned short': 'unsigned short', 'long': 'long',
           'unsigned long': 'unsigned long'}.get(key, key)
    if key not in BASE:
        sys.exit('datc: unknown type %r' % ' '.join(words))
    s, b = BASE[key]
    return T('int', signed=s == 'i', bytes=b)


def declarator(tk, bt):
    """[*][const] name [dims], or (*name)[dims]: returns (name, type, dims as given, -1 = [])"""
    ptr = 0
    while tk.peek() in ('*', 'const'):
        if tk.next() == '*':
            ptr += 1
    if tk.peek() == '(':                        # (*name)[n]: a pointer (to an array)
        tk.next()
        tk.expect('*')
        name = tk.next()
        tk.expect(')')
        while tk.peek() == '[':
            tk.next()
            while tk.next() != ']':
                pass
        return name, T('ptr'), []
    name = tk.next()
    dims = []
    while tk.peek() == '[':
        tk.next()
        if tk.peek() == ']':
            dims.append(-1)
        else:
            dims.append(int(tk.next().rstrip('uUlL'), 0))
        tk.expect(']')
    t = T('ptr') if ptr else bt
    return name, t, dims


def array_of(t, dims):
    for n in reversed(dims):
        t = T('arr', elem=t, n=n)
    return t


def parse_struct_body(tk):
    tk.expect('{')
    fields = []
    while tk.peek() != '}':
        bt = base_type(tk)
        while True:
            name, t, dims = declarator(tk, bt)
            fields.append((name, array_of(t, dims)))
            if tk.peek() == ',':
                tk.next()
                continue
            break
        tk.expect(';')
    tk.expect('}')
    return make_struct(fields)


def read_header(path):
    """the struct typedefs of a header: typedef struct [tag] { ... } Name;"""
    tk = Toks(tokens(strip(open(path).read())))
    while not tk.done():
        if tk.peek() == 'typedef' and tk.peek(1) == 'struct':
            tk.next()
            st = base_type(tk)
            TYPES[tk.next()] = st
            tk.expect(';')
        else:
            tk.next()

# ---------------------------------------------------------------- initialisers


def parse_init(tk):
    """a value: ('list', [(designator or None, value)]), ('num', n), ('str', bytes), ('ref', name, add)"""
    w = tk.peek()
    if w == '{':
        tk.next()
        items = []
        while tk.peek() != '}':
            des = None
            if tk.peek() == '.':
                tk.next()
                des = tk.next()
                tk.expect('=')
            items.append((des, parse_init(tk)))
            if tk.peek() == ',':
                tk.next()
        tk.expect('}')
        return ('list', items)
    neg = False
    while tk.peek() in ('-', '+'):
        neg ^= tk.next() == '-'
    k = tk.kind()
    w = tk.next()
    if k == 'num':
        v = int(w.rstrip('uUlL'), 0)
        return ('num', -v if neg else v)
    if k == 'chr':
        return ('num', ord(bytes(w[1:-1], 'latin-1').decode('unicode_escape')))
    if k == 'str':
        s = w[1:-1]
        while tk.peek() and tk.peek().startswith('"'):   # adjacent literals
            s += tk.next()[1:-1]
        return ('str', bytes(s, 'latin-1').decode('unicode_escape').encode('latin-1') + b'\0')
    if w == '&':
        name = tk.next()
        add = 0
        while tk.peek() == '[':
            tk.next()
            add = ('idx', int(tk.next(), 0))
            tk.expect(']')
        return ('ref', name, add)
    if k == 'id':
        if w == 'NULL':
            return ('num', 0)
        add = 0
        if tk.peek() == '+':
            tk.next()
            add = ('idx', int(tk.next(), 0))
        return ('ref', name_of(w), add)
    sys.exit('datc: unexpected %r' % w)


def name_of(w):
    return w


def count_of(init, t):
    """the length of an array declared with [] from its initialiser"""
    if init[0] == 'str':
        return len(init[1])
    return len(init[1])

# ---------------------------------------------------------------- layout


class Sym:
    def __init__(self, name, t, init, static, unit):
        self.name, self.t, self.init, self.static, self.unit = name, t, init, static, unit
        self.off = None
        self.text = ''


class Image:
    def __init__(self):
        self.b = bytearray()
        self.relocs = []          # (offset in image, symbol key, element index or byte add)
        self.strings = []         # (offset placeholder, bytes)

    def place(self, align, size):
        while len(self.b) % align:
            self.b.append(0)
        off = len(self.b)
        self.b.extend(bytes(size))
        return off


def emit(img, off, t, v, unit, syms):
    if t.kind == 'int':
        if v is None:
            return
        if v[0] == 'str' and t.bytes == 1:
            sys.exit('datc: string for a char scalar')
        if v[0] == 'list':                       # { 5 } for a scalar
            v = v[1][0][1]
        if v[0] != 'num':
            sys.exit('datc: %r for an integer' % (v,))
        n = v[1] & ((1 << (8 * t.bytes)) - 1)
        img.b[off:off + t.bytes] = n.to_bytes(t.bytes, 'big')
    elif t.kind == 'ptr':
        if v is None or v == ('num', 0):
            return
        if v[0] == 'list':
            v = v[1][0][1]
        if v[0] == 'str':
            img.strings.append((off, v[1]))
        elif v[0] == 'ref':
            img.relocs.append((off, resolve(v[1], unit, syms), v[2]))
        else:
            sys.exit('datc: %r for a pointer' % (v,))
    elif t.kind == 'arr':
        if v is None:
            return
        if v[0] == 'str':
            if t.elem.kind != 'int' or t.elem.bytes != 1:
                sys.exit('datc: string for a non-char array')
            img.b[off:off + min(len(v[1]), t.n)] = v[1][:t.n]
            return
        items = v[1]
        if len(items) > t.n:
            sys.exit('datc: %d initialisers for %d elements' % (len(items), t.n))
        # brace elision: a flat list for a multi-dimensional array / array of structs
        if items and t.elem.kind in ('arr', 'struct') and items[0][1][0] != 'list' and not \
                (t.elem.kind == 'arr' and items[0][1][0] == 'str'):
            flat = [x[1] for x in items]
            pos = [0]
            emit_flat(img, off, t, flat, pos, unit, syms)
            return
        for i, (_, x) in enumerate(items):
            emit(img, off + i * t.elem.size, t.elem, x, unit, syms)
    else:
        if v is None:
            return
        if v[0] != 'list':
            sys.exit('datc: %r for a struct' % (v,))
        fi = 0
        names = [f[0] for f in t.fields]
        for des, x in v[1]:
            if des is not None:
                fi = names.index(des)
            name, ft, fo = t.fields[fi]
            emit(img, off + fo, ft, x, unit, syms)
            fi += 1


def emit_flat(img, off, t, flat, pos, unit, syms):
    """brace elision: fill t at off from flat values starting at pos[0]"""
    if t.kind in ('int', 'ptr'):
        if pos[0] < len(flat):
            emit(img, off, t, flat[pos[0]], unit, syms)
        pos[0] += 1
    elif t.kind == 'arr':
        for i in range(t.n):
            if pos[0] >= len(flat):
                return
            emit_flat(img, off + i * t.elem.size, t.elem, flat, pos, unit, syms)
    else:
        for _, ft, fo in t.fields:
            if pos[0] >= len(flat):
                return
            emit_flat(img, off + fo, ft, flat, pos, unit, syms)


def resolve(name, unit, syms):
    if (unit, name) in syms:
        return (unit, name)
    if (None, name) in syms:
        return (None, name)
    sys.exit('datc: %s: unknown symbol %s (not in the data files)' % (unit, name))


def parse_file(path, unit, syms, order, keep, keep_text):
    text = strip(open(path, encoding='latin-1').read())
    tk = Toks(tokens(text))
    while not tk.done():
        start = tk.i
        if tk.peek() == 'extern':
            while tk.next() != ';':
                pass
            continue
        if tk.peek() == 'typedef':
            tk.next()
            st = base_type(tk)
            TYPES[tk.next()] = st
            tk.expect(';')
            continue
        static = False
        here = []
        while tk.peek() in ('static', 'const'):
            static |= tk.next() == 'static'
        bt = base_type(tk)
        while True:
            name, t, dims = declarator(tk, bt)
            if tk.peek() == '__attribute__':
                tk.next()
                depth = 0
                while True:
                    w = tk.next()
                    depth += w == '('
                    depth -= w == ')'
                    if depth == 0:
                        break
            init = None
            if tk.peek() == '=':
                tk.next()
                init = parse_init(tk)
            if dims and dims[0] == -1:
                dims[0] = count_of(init, t)
            key = (unit if static else None, name)
            if key in syms:
                sys.exit('datc: %s defined twice' % name)
            syms[key] = Sym(name, array_of(t, dims), init, static, unit)
            order.append(key)
            here.append(key)
            if tk.peek() == ',':
                tk.next()
                continue
            break
        tk.expect(';')
        text = ' '.join(x[1] for x in tk.t[start:tk.i])
        for k in here:
            syms[k].text = text
        if name in keep:
            keep_text.append(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seg', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--syms', help='the layout for the link: a .bss block and every symbol in it')
    ap.add_argument('--offsets', help='instead of --syms, a C header: the file is loaded into a block '
                    'allocated at run time, each symbol an offset in it (intro.dat, src/dat.c)')
    ap.add_argument('--header', action='append', default=[])
    ap.add_argument('--drop', action='append', default=[])
    ap.add_argument('--keep', action='append', default=[])
    ap.add_argument('--keep-c')
    ap.add_argument('--rom')
    ap.add_argument('--roots', help='the symbols the engine references: the others are left out')
    ap.add_argument('--map', help='write the symbol table (name offset size) here')
    ap.add_argument('files', nargs='+')
    a = ap.parse_args()

    for h in a.header:
        read_header(h)
    syms, order, keep_text = {}, [], []
    for i, f in enumerate(a.files):
        parse_file(f, i, syms, order, set(a.keep), keep_text)
    gone = set(a.drop) | set(a.keep)
    if a.roots:     # what the engine references (src/Makefile: nm -u of its objects), as --gc-sections
        want = set(open(a.roots).read().split())
        unused = [syms[k].name for k in order if not syms[k].static and syms[k].name not in want]
        if unused:
            print('datc: not referenced by the engine, left out: ' + ' '.join(unused))
        gone |= set(unused)
    order = [k for k in order if syms[k].name not in gone or syms[k].static]
    # the statics only what is left points to (directly or not)
    def refs(v, unit):
        if v is None:
            return
        if v[0] == 'list':
            for _, x in v[1]:
                yield from refs(x, unit)
        elif v[0] == 'ref':
            yield resolve(v[1], unit, syms)
    live, todo = set(), [k for k in order if not syms[k].static]
    while todo:
        k = todo.pop()
        if k in live:
            continue
        live.add(k)
        todo.extend(refs(syms[k].init, syms[k].unit))
    order = [k for k in order if k in live]

    img = Image()
    for k in order:
        s = syms[k]
        s.off = img.place(max(s.t.align, 4 if s.t.size >= 4 else 1), s.t.size)
    for k in order:
        s = syms[k]
        emit(img, s.off, s.t, s.init, s.unit, syms)
    for off, data in img.strings:
        so = img.place(1, len(data))
        img.b[so:so + len(data)] = data
        img.relocs.append((off, so, None))
    while len(img.b) % 4:
        img.b.append(0)

    relocs = []
    for off, target, add in img.relocs:
        if isinstance(target, int):
            to = target
        else:
            ts = syms[target]
            if ts.off is None:
                sys.exit('datc: %s points to %s, which is not in the file' % (off, ts.name))
            to = ts.off
            if add:
                el = ts.t.elem.size if ts.t.kind == 'arr' else ts.t.size
                to += add[1] * el
        img.b[off:off + 4] = to.to_bytes(4, 'big')
        relocs.append(off)
    relocs.sort()

    table = ''.join('%s %d %d\n' % (syms[k].name, syms[k].off, syms[k].t.size)
                    for k in order if not syms[k].static)
    full = ''.join('%s%s %d %d\n' % ('%d:' % syms[k].unit if syms[k].static else '', syms[k].name,
                                      syms[k].off, syms[k].t.size) for k in order)
    lhash = zlib.crc32(table.encode()) & 0xFFFFFFFF
    romcrc = zlib.crc32(open(a.rom, 'rb').read()) & 0xFFFFFFFF if a.rom else 0
    hdr = struct.pack('>4sHHIIIIII', b'SFDT', FORMAT, 0, lhash, len(img.b), len(relocs), romcrc,
                      zlib.crc32(bytes(img.b)) & 0xFFFFFFFF, 0)
    with open(a.out, 'wb') as f:
        f.write(hdr + bytes(img.b) + b''.join(struct.pack('>I', r) for r in relocs))

    seg = a.seg
    if a.offsets:   # a block allocated at run time: the code adds the offsets to its address
        with open(a.offsets, 'w', newline='\n') as f:
            f.write('/* generated by tools/dat/datc.py: the layout of %s (%d bytes, %d relocations); the\n'
                    '   symbols as offsets in the block it is loaded into */\n'
                    % (a.out.replace('\\', '/').split('/')[-1], len(img.b), len(relocs)))
            f.write('#define %s_HASH 0x%08XUL\n#define %s_SIZE %dUL\n' % (seg.upper(), lhash, seg.upper(), len(img.b)))
            for k in order:
                s = syms[k]
                if not s.static:
                    f.write('#define %s_OFF_%s %dUL\n' % (seg.upper(), s.name, s.off))
    with open(a.syms or os.devnull, 'w', newline='\n') as f:
        f.write('| generated by tools/dat/datc.py: the layout of %s (%d bytes, %d relocations)\n'
                % (a.out.replace('\\', '/').split('/')[-1], len(img.b), len(relocs)))
        f.write('\t.section .bss\n\t.balign 4\n\t.globl %s\n%s:\n\t.skip %d\n' % (seg, seg, len(img.b)))
        for k in order:
            s = syms[k]
            if not s.static:
                f.write('\t.globl %s\n\t.set %s, %s+%d\n' % (s.name, s.name, seg, s.off))
        # what the loader checks the file's header against (src/dat.c): words, not absolute
        # symbols (elf2hunk would relocate a reference to an absolute symbol)
        f.write('\t.section .rodata\n\t.balign 2\n\t.globl %s_hash\n\t.globl %s_size\n' % (seg, seg))
        f.write('%s_hash:\n\t.long 0x%08X\n%s_size:\n\t.long %d\n' % (seg, lhash, seg, len(img.b)))
    if a.map:       # every symbol (statics as UNIT:name, UNIT = the file's position): datcheck.py
        open(a.map, 'w', newline='\n').write(full)
    if a.keep_c:
        with open(a.keep_c, 'w', newline='\n') as f:
            f.write('/* generated by tools/dat/datc.py: the data that stays in the executable */\n')
            for h in a.header:
                f.write('#include "%s"\n' % h.replace('\\', '/').split('/')[-1])
            for t in keep_text:
                f.write(t + '\n')
    print('%s: %d bytes, %d symbols, %d relocations, layout %08X'
          % (a.out, len(img.b), sum(1 for k in order if not syms[k].static), len(relocs), lhash))


if __name__ == '__main__':
    main()
