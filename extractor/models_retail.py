#!/usr/bin/env python3
"""tools/sfdata/models_retail.py ROM.sfc OUT.c

Generates the 3D model data of the engine (the models part of src/scene_data.c) reading ONLY the
retail ROM (LoROM, with or without a 512-byte copier header). No dependency on ../starfox-enhanced,
on the UltraStarFox ROM or on the emulator at run time.

It is a faithful port of what tools/sfdata/dump_objects.cpp did with starfox-enhanced's libraries:
  - ShapeDecoder (../starfox-enhanced/src/assets/shape_decoder.cpp): header, points / frames,
    faces, visibilities, BSP, sprites, colour table, colour animations, textures;
  - face_material() / texture_for_colour() (src/render/face_material.cpp) with the neutral pose
    of dump_objects (identity matrix -> light vector (73, 73, 73), source_shading.hpp) and the
    game's depth tables;
  - the writer of dump_objects.cpp, in the same order and format;
  - since 2026-11-19 each lit face's normal and material (ModelFace.nrm / lit) and the diffuse
    shade tables (g_shade), so the engine shades them by the object's rotation.

The scene timeline (g_scene, g_scene_cam, g_scene_campos, g_scene_gameframe and their counts,
g_scene_tick_stride) is NOT reproduced: it was a recording of the emulator and the engine no
longer uses it. Minimal valid stubs are emitted in its place (declarations in src/scene.h).

Usage:
  python3 tools/sfdata/models_retail.py tools/roms/starfox.sfc out/tmp/models/scene_data.c
"""
import math
import sys

# --- retail ROM addresses (all bank $03 except NULLSHAPE) -----------------------------------
# Found once (2026-11-18) by matching UltraStarFox data (out/starfox-ultra.sfc + its symbol file)
# against the retail ROM; the same values are in ../StarFoxSNESRecomp/src/
# starfox_enhanced_native.cpp (native_symbol_map(), retail symbols) where they appear there.
TEXTUREADDRTAB = 0x038918   # same address as Ultra; recomp's retail map agrees
TEXTUREXYTAB = 0x038A3E     # same address as Ultra; recomp's retail map agrees
ID_0_C = 0x038213           # 32 bytes at the Ultra address match the retail ROM at the same address
ID_1_C = 0x0382ED           # idem
RED_C = 0x0380FC            # idem
WHITE_C = 0x03800C          # idem
# Diffuse shade pointer tables: in Ultra at $03:8B0A/22/3A/52; in retail $20 bytes later
# (recomp's retail map: SHADESTAB2_0..3 = $038B2A/42/5A/72).
SHADESTAB2 = (0x038B2A, 0x038B42, 0x038B5A, 0x038B72)
# NULLSHAPE: Ultra $00:9500; its 16 header bytes occur in retail only at $00:ACA1 (recomp agrees).
NULLSHAPE = 0x00ACA1
# Depth tables the game copies to M_DEPTHSTAB / M_DEPTHTABLE ($70:004E / $70:0050) on Corneria:
# pointers measured on the original game by tools/oracle/depth_tables.py ($8B8A colours,
# $8FB6 thresholds, bank 3). The 128 colour bytes and the 4 threshold bytes occur only there.
DEPTH_COLOURS = 0x038B8A    # 4 bands x 32 bytes
DEPTH_THRESHOLDS = 0x038FB6  # 4 signed bytes, threshold = -byte * 256
# Object palette of Corneria (16 BGR555 words): the 16 words of the palette the enhanced
# simulation used for MAP1_1B occur only at $03:8ACA (Ultra PALADDR is $03:8AAA, retail is +$20).
PALETTE = 0x038ACA

# --- model order ------------------------------------------------------------------------------
# The engine indexes models by number, so the order must be the old generator's: first the
# models the recorded scene (out/emuscene/emu_scene.tsv) met, in order of first appearance
# (retail shape, colour table, shadow), then for each live shape (first column of
# out/emuscene/shape_map_live.tsv, file order) its 4 colour variants and its shadow.
# These are addresses, not ROM data.
TIMELINE = [
    (0xD320, 0, 0), (0xD320, 0, 1), (0xC964, 0, 0), (0xD33C, 0, 0), (0xD33C, 0, 1),
    (0xDD84, 0, 0), (0xDDA0, 0, 0), (0xB219, 0, 0), (0xC22C, 0, 0), (0xC22C, 0, 1),
    (0xB34D, 0, 0), (0xB075, 0, 0), (0xB2A5, 0, 0), (0xB2C1, 0, 0), (0xB289, 0, 0),
    (0xD320, 0x800C, 0), (0xC868, 0, 0), (0xBE04, 0, 0), (0xBE04, 0, 1), (0xB11D, 0, 0),
    (0xE388, 0x82ED, 0), (0xE388, 0, 1), (0xC408, 0, 0), (0xC3EC, 0, 0), (0xC92C, 0, 0),
    (0xBAD8, 0, 0), (0xC53C, 0, 0), (0xAEED, 0, 0), (0xDC6C, 0, 0), (0xBD78, 0, 0),
    (0xBD78, 0, 1), (0xC2F0, 0, 0), (0xC2F0, 0, 1),
]
LIVE_SHAPES_TEXT = """
ACA1 ACBD ACD9 ACF5 AD11 ADD5 AEED AF41 B075 B101 B11D B139 B155 B219 B289 B2A5 B2C1 B34D B369 B587
B70C B84A B882 B8BF BABC BAD8 BB48 BB64 BB80 BB9C BD78 BE04 BE20 C22C C248 C264 C280 C29C C2B8 C2D4
C2F0 C3EC C408 C424 C478 C494 C53C C868 C92C C948 C964 D304 D320 D33C D374 D3AC D3E4 D41C D438 D454
D470 D844 DC6C DD4C DD84 DDA0 E2C4 E388 E4D8 E6D0
C4CC B1FD
C360 C37C C398 C3B4
E5F0 E644 C8A0 E628 E60C B091 B0AD BCD0
"""

# The last row of LIVE_SHAPES_TEXT (2026-12-01): the intro and the title (SF/MAPS/INTRO.ASM, TITLE.ASM):
# the old-type Arwings E5F0, the carrier E644 with its parts C8A0 and E628, debris E60C, the explosion's
# sprites B091 and B0AD, the title's Arwing BCD0. The others it spawns were already here.
# --- the original shape fix of dump_objects.cpp (2026-11-16): the launch base's tunnel mouth
# (retail DDA0) is one unit off in x and z from the base it closes (DD84): moved by (+1, 0, +1).
FIX_SHAPE = 0xDDA0
SIMPLE_SHADOW = 0.8   # the simple shadow's ellipse against the footprint's box

# --- intended texel fixes (user's request, 2026-11-22): the crest on the launch base's walls
# (texture $4006, 32x32, left-right symmetric) has one stray colour-9 texel at (5, 12) where its
# mirror (26, 12) is colour 10: a dark dot on every crest, also in the original. (u, v, rom, new).
FIX_TEXELS = {0x4006: [(5, 12, 9, 10)]}


class Rom:
    def __init__(self, path):
        b = open(path, 'rb').read()
        if len(b) % 0x8000 == 512:
            b = b[512:]
        if len(b) % 0x8000:
            raise SystemExit('%s: size is not a multiple of 32 KiB' % path)
        self.b = b

    def r8(self, a):
        a &= 0xFFFFFFFF
        if (a & 0xFFFF) < 0x8000:
            return 0
        o = ((a >> 16) & 0x7F) * 0x8000 + (a & 0x7FFF)
        if o >= len(self.b):
            raise DecodeError('address beyond the image')
        return self.b[o]

    def r16(self, a):
        return self.r8(a) | (self.r8(a + 1) << 8)

    def ri16(self, a):
        v = self.r16(a)
        return v - 0x10000 if v & 0x8000 else v


class DecodeError(Exception):
    pass


def s8(v):
    return v - 256 if v & 0x80 else v


K_END, K_P8, K_P16, K_ENDP, K_FACES, K_FRAMES, K_JUMP, K_BSP, K_VIS = 0, 4, 8, 12, 20, 28, 32, 40, 48
K_PX16, K_PX8, K_BSPINIT, K_BSPEND, K_BSPEXIT, K_QUIT, K_SPRITE, K_SPRITEVIS = 52, 56, 60, 64, 68, 72, 80, 84
POINT_OPS = (K_P8, K_P16, K_PX8, K_PX16, K_FRAMES)
FACE_OPS = (K_VIS, K_FACES, K_BSPINIT, K_SPRITE, K_SPRITEVIS, K_END)


def retail_word(w):
    """Texture colour words: the retail ROM marks the high-nibble textures with bit 7 of the
    texture number (BOOST_A1 frame 0: retail $40CB, UltraStarFox $604B), UltraStarFox with bit 13
    (SF/ASM/DEFSPR.ASM defspr*_hi, SF/MARIO/MOBJ.MC 'test hi nibble mode (bit 13)'). Converted to
    the Ultra encoding the decoder below was written for."""
    if (w & 0xC000) == 0x4000 and (w & 0x80):
        return (w & ~0x80) | 0x2000
    return w


class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def rel(a, r):
    return (a + 1 + r) & 0xFFFFFFFF


class Decoder:
    """Port of starfox::assets::ShapeDecoder."""

    def __init__(self, rom):
        self.rom = rom
        self.colour_bank = ID_0_C >> 16
        self.default_colour = ID_0_C & 0xFFFF
        self.shade = []
        for pt in SHADESTAB2:
            depth = []
            for light in range(12):
                sa = (pt & 0xFF0000) | rom.r16(pt + light * 2)
                depth.append([rom.r8(sa + i) for i in range(10)])
            self.shade.append(depth)

    def header(self, a):
        r = self.rom
        h = Obj(address=a, compact=False)
        pp = r.r16(a)
        bank = r.r8(a + 2)
        fp = r.r16(a + 3)
        h.points = (bank << 16) | pp
        h.faces = (bank << 16) | fp
        h.sort_z = r.ri16(a + 5)
        h.shift = r.r8(a + 7)
        h.radius = r.r16(a + 8)
        h.size = r.ri16(a + 16)
        h.colour = r.r16(a + 18)
        h.shadow = r.r16(a + 20)
        if pp == 0 and fp == 0:
            return h
        if (h.points & 0xFFFF) < 0x8000 or (h.faces & 0xFFFF) < 0x8000:
            raise DecodeError('stream outside the cartridge window')
        if r.r8(h.points) not in POINT_OPS or r.r8(h.faces) not in FACE_OPS:
            raise DecodeError('not a shape header')
        if h.shift > 15 or h.colour < 0x8000:
            h.compact = True
            h.sort_z = h.shift = h.radius = h.size = 0
            h.colour = self.default_colour
            h.shadow = a & 0xFFFF
        return h

    def decode(self, a, override=0):
        s = Obj(name='', frames=[], vertices=[], visibilities=[], faces=[], batches=[],
                bsp_nodes=[], bsp_leaves=[], bsp_root=0, colour_words=[], materials=[],
                textures=[])
        if a == NULLSHAPE:
            s.header = Obj(address=a, compact=False, points=0, faces=0, sort_z=0, shift=0,
                           radius=0, size=0, colour=0, shadow=0)
            return s
        s.header = self.header(a)
        if s.header.points == 0 and s.header.faces == 0:
            return s
        if override:
            s.header.colour = override
        self.points(s)
        self.faces(s)
        self.colours(s)
        return s

    def decode_lod(self, parent, pointer, override=0):
        a = (parent.address & 0xFF0000) | pointer
        if a == parent.address:
            return self.decode(a, override)
        cp = override if override else parent.colour
        s = self.decode(a, cp)
        if s.header.compact:
            s.header.sort_z = parent.sort_z
            s.header.radius = parent.radius
            s.header.size = parent.size
        s.header.shift = parent.shift
        s.header.colour = cp
        return s

    def points(self, s):
        r = self.rom
        cur = s.header.points
        usable = None
        for _ in range(4096):
            op = r.r8(cur); cur += 1
            if op in (K_ENDP, K_END):
                usable = 1
                break
            if op == K_FRAMES:
                n = r.r8(cur); cur += 1
                if n == 0:
                    raise DecodeError('zero frames')
                usable = 0
                for i in range(n):
                    e = cur + i * 2
                    if r.r8(rel(e, r.ri16(e))) not in POINT_OPS + (K_JUMP, K_ENDP, K_END):
                        break
                    usable += 1
                if usable == 0:
                    raise DecodeError('no valid frame targets')
                break
            if op == K_JUMP:
                cur = rel(cur, r.ri16(cur))
                continue
            if op not in (K_P8, K_P16, K_PX8, K_PX16):
                raise DecodeError('point opcode %d' % op)
            n = r.r8(cur); cur += 1
            cur += n * (6 if op in (K_P16, K_PX16) else 3)
        else:
            raise DecodeError('point stream did not terminate')

        def frame(sel):
            cur = s.header.points
            verts = []
            for _ in range(16384):
                op = r.r8(cur); cur += 1
                if op in (K_ENDP, K_END):
                    return verts
                if op == K_FRAMES:
                    n = r.r8(cur); cur += 1
                    if n == 0:
                        raise DecodeError('zero frames')
                    e = cur + (sel % n) * 2
                    cur = rel(e, r.ri16(e))
                    continue
                if op == K_JUMP:
                    cur = rel(cur, r.ri16(cur))
                    continue
                if op not in (K_P8, K_P16, K_PX8, K_PX16):
                    raise DecodeError('point opcode %d' % op)
                n = r.r8(cur); cur += 1
                word = op in (K_P16, K_PX16)
                mirror = op in (K_PX8, K_PX16)
                for _i in range(n):
                    if word:
                        p = (r.ri16(cur), r.ri16(cur + 2), r.ri16(cur + 4)); cur += 6
                    else:
                        p = (s8(r.r8(cur)), s8(r.r8(cur + 1)), s8(r.r8(cur + 2))); cur += 3
                    verts.append(p)
                    if mirror:
                        verts.append((-p[0], p[1], p[2]))
            raise DecodeError('point stream did not terminate')

        s.frames = [frame(f) for f in range(usable)]
        s.vertices = s.frames[0]

    def faces(self, s):
        r = self.rom

        def face(c, n):
            f = Obj(sprite=False)
            f.vis = s8(r.r8(c)); f.colour = r.r8(c + 1)
            f.normal = (s8(r.r8(c + 2)), s8(r.r8(c + 3)), s8(r.r8(c + 4)))
            f.verts = [r.r8(c + 5 + i) for i in range(n)]
            return f, c + 5 + n

        done = set()

        def face_list(a):
            if a in done:
                return
            done.add(a)
            c = a
            if r.r8(c) != K_FACES:
                raise DecodeError('BSP face pointer is not a Faces command')
            c += 1
            batch = Obj(address=a, faces=[])
            for _ in range(4096):
                op = r.r8(c); c += 1
                if op in (0xFF, 0xFE):
                    s.faces.extend(batch.faces)
                    s.batches.append(batch)
                    return
                if op < 2 or op > 12:
                    raise DecodeError('invalid face record in BSP face list')
                f, c = face(c, op)
                batch.faces.append(f)
            raise DecodeError('BSP face list did not terminate')

        def bsp(root):
            s.bsp_root = root
            seen = set()

            def visit(a):
                if a in seen:
                    return
                seen.add(a)
                op = r.r8(a)
                if op == K_BSP:
                    vis = r.r8(a + 1)
                    fa = rel(a + 2, r.ri16(a + 2))
                    ao = r.r8(a + 4)
                    fall = a + 5
                    alt = 0 if ao == 0 else a + 4 + ao
                    s.bsp_nodes.append(Obj(address=a, vis=vis, batch=fa, fall=fall, alt=alt))
                    face_list(fa)
                    visit(fall)
                    if alt:
                        visit(alt)
                    return
                if op == K_BSPEXIT:
                    fa = rel(a + 1, r.ri16(a + 1))
                    s.bsp_leaves.append(Obj(address=a, batch=fa))
                    face_list(fa)
                    return
                if op in (K_BSPEND, K_END, K_QUIT):
                    s.bsp_leaves.append(Obj(address=a, batch=0))
                    return
                raise DecodeError('invalid BSP control opcode %d' % op)
            visit(root)

        c = s.header.faces
        in_faces = False
        for _ in range(65536):
            op = r.r8(c); c += 1
            if in_faces and 2 <= op <= 12:
                f, c = face(c, op)
                s.faces.append(f)
                continue
            if op in (K_END, K_QUIT, 0xFF):
                return
            if op == 0xFE:
                in_faces = False
                continue
            if op == K_VIS:
                n = r.r8(c); c += 1
                for _i in range(n):
                    s.visibilities.append((r.r8(c), r.r8(c + 1), r.r8(c + 2))); c += 3
                continue
            if op == K_FACES:
                in_faces = True
                continue
            if op == K_BSPINIT:
                bsp(c)
                return
            if op == K_BSPEND:
                continue
            if op in (K_BSP, K_BSPEXIT):
                raise DecodeError('BSP face streams are not decoded')
            if op == K_SPRITE:
                f = Obj(sprite=True, vis=-1, normal=(0, 0, 0))
                f.verts = [r.r8(c)]; f.colour = r.r8(c + 1); c += 3
                s.faces.append(f)
                continue
            if op == K_SPRITEVIS:
                f = Obj(sprite=True, vis=s8(r.r8(c)), normal=(0, 0, 0))
                f.verts = [r.r8(c + 1)]; f.colour = r.r8(c + 2); c += 4
                s.faces.append(f)
                continue
            raise DecodeError('face opcode %d' % op)
        raise DecodeError('face stream did not terminate')

    def colours(self, s):
        r = self.rom
        if not s.faces:
            return
        count = 1 + max(f.colour for f in s.faces)
        base = (self.colour_bank << 16) | s.header.colour
        for i in range(count):
            w = retail_word(r.r16(base + i * 2))
            s.colour_words.append(w)
            frames = []
            if (w & 0xC000) == 0x8000:
                an = (self.colour_bank << 16) | 0x8000 | (w & 0x3FFF)
                n = r.r8(an)
                if n == 0 or n > 128:
                    raise DecodeError('invalid colour animation frame count')
                frames = [retail_word(r.r16(an + 1 + k * 2)) for k in range(n)]
            s.materials.append(frames)
            for d in [w] + frames:
                if not any(t.descriptor == d for t in s.textures):
                    t = self.texture(d)
                    if t:
                        s.textures.append(t)

    def texture(self, d):
        r = self.rom
        if (d & 0xC000) != 0x4000:
            return None
        ti = d & 0xFF
        ci = (d >> 8) & 0x1F
        if ci >= 9 or ti >= (TEXTUREXYTAB - TEXTUREADDRTAB) // 3:
            return None
        e = TEXTUREADDRTAB + ti * 3
        addr = r.r16(e) | (r.r8(e + 2) << 16)
        ca = (TEXTUREXYTAB & 0xFF0000) | r.r16(TEXTUREXYTAB + ci * 2)
        t = Obj(descriptor=d, u_mask=r.r8(ca), v_mask=r.r8(ca + 1))
        if t.u_mask > 127 or t.v_mask > 127:
            raise DecodeError('invalid texture-coordinate mask')
        t.coords = [(r.r8(ca + 2 + k * 2), r.r8(ca + 3 + k * 2)) for k in range(4)]
        hi = (d & 0x2000) != 0
        base = ((addr >> 16) & 0x7F) * 0x8000 + (addr & 0x7FFF)
        t.texels = []
        for v in range(t.v_mask + 1):
            for u in range(t.u_mask + 1):
                o = base + v * 256 + u
                if o >= len(r.b):
                    raise DecodeError('texture pixels exceed the ROM image')
                p = r.b[o]
                t.texels.append(p >> 4 if hi else p & 15)
        for u, v, rom, new in FIX_TEXELS.get(d, []):
            k = v * (t.u_mask + 1) + u
            if t.texels[k] != rom:
                raise DecodeError('texel fix of %04X at (%d, %d): ROM value %d, expected %d'
                                  % (d, u, v, t.texels[k], rom))
            t.texels[k] = new
        return t


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    rom = Rom(sys.argv[1])
    dec = Decoder(rom)
    live = [int(x, 16) for x in LIVE_SHAPES_TEXT.split()]

    # light vector of the neutral pose: identity matrix (32767) times 18917 in Q15, high byte
    light = ((18917 * 32767) >> 15 >> 8,) * 3
    thr = [-s8(rom.r8(DEPTH_THRESHOLDS + i)) * 256 for i in range(3)]
    # the per-object depth offsets 1..4 (al_depthoffset, MOBJ.MC: depthtables + (offset - 1) * 4;
    # SF/ASM/COLTABS.ASM def_depthz_same 1..4, the rows before course 1's stage1 one)
    thr_off = [[-s8(rom.r8(DEPTH_THRESHOLDS - 7 * 4 + r * 4 + i)) * 256 for i in range(3)] for r in range(4)]
    depth = [[rom.r8(DEPTH_COLOURS + b * 32 + i) for i in range(32)] for b in range(4)]

    # --- model keys in index order (shape, colour table, shadow) ---
    keys = []
    index = {}

    def add(k):
        if k in index:
            return index[k]
        try:
            hdr = dec.decode(k[0], k[1]).header
            if k[2]:
                if hdr.shadow == 0:
                    return -1
                dec.decode_lod(hdr, hdr.shadow, 0)
        except DecodeError:
            return -1
        index[k] = len(keys)
        keys.append(k)
        return index[k]

    for k in TIMELINE:
        add(k)
    retail = []
    for rs in live:
        models = [add((rs, c, 0)) for c in (0, WHITE_C & 0xFFFF, RED_C & 0xFFFF, ID_1_C & 0xFFFF)]
        retail.append((rs, models, add((rs, 0, 1))))
    retail.sort()

    shapes = []
    for shape, ctab, shadow in keys:
        s = dec.decode(shape, ctab)
        if shadow:
            s = dec.decode_lod(s.header, s.header.shadow, 0)
            s.name += '_shadow'
        shapes.append(s)

    def drawn(f):
        return len(f.verts) == 1 if f.sprite else len(f.verts) >= 2

    def find_tex(s, d):
        for t in s.textures:
            if t.descriptor == d:
                return t
        return None

    def material(s, f, fr, band):
        """face_material(): ((even, odd, dither), texture)"""
        if f.colour >= len(s.colour_words):
            c = f.colour & 15
            return (c, c, False), None
        w = s.colour_words[f.colour]
        if f.colour < len(s.materials) and s.materials[f.colour]:
            m = s.materials[f.colour]
            w = m[fr % len(m)]
        if (w & 0xC000) == 0x4000:
            return (15, 15, False), find_tex(s, w)
        if (w & 0xC000) == 0xC000:
            return (w & 15, w & 15, False), None
        mat = w >> 8
        byte = w & 0xFF
        if mat < 62 and mat < 12:
            dot = sum(n * l for n, l in zip(f.normal, light))
            inten = min(max(dot >> 10, 6), 15)
            byte = dec.shade[band][mat][inten - 6]
        elif mat == 62:
            byte = depth[band][byte & 0x1F]
        e, o = byte & 15, byte >> 4
        return (e, o, e != o), None

    def tex_for_colour(s, colour, fr):
        if colour >= len(s.colour_words):
            return None
        d = s.colour_words[colour]
        if colour < len(s.materials) and s.materials[colour]:
            m = s.materials[colour]
            d = m[fr % len(m)]
        return find_tex(s, d)

    tex_list = []

    def tex_index(t):
        for k, x in enumerate(tex_list):
            if x.descriptor == t.descriptor:
                return k
        tex_list.append(t)
        return len(tex_list) - 1

    anims, anim_cols = [], []
    n = len(shapes)
    nf = [sum(1 for f in s.faces if drawn(f)) for s in shapes]
    nframes, nbsp, root, spr_anim = [0] * n, [0] * n, [-1] * n, [0] * n
    for m, s in enumerate(shapes):
        if keys[m][2]:
            continue
        nfr = len(s.materials[0]) if s.materials and s.materials[0] else 1
        idx = []
        for fr in range(nfr):
            t = tex_for_colour(s, 0, fr)
            if not t:
                idx = []
                break
            idx.append(tex_index(t))
        if not idx:
            continue
        spr_anim[m] = len(anims) + 1
        anims.append((len(idx), len(anim_cols)))
        for k in idx:
            anim_cols.append([k] * 8)

    out = []
    w = out.append
    w('/* generated by tools/sfdata/models_retail.py from the retail ROM — data derived from the ROM, not in the repo */\n')
    w('#include "scene.h"\n#include "models.h"\n\n')

    def square(m, s):
        h = s.header.size if s.header.size else 40
        w('static const ModelVert tv_%d[] = {' % m)
        w(' { %d, %d, 0 }, { %d, %d, 0 },' % (-h, -h, h, -h))
        w(' { %d, %d, 0 }, { %d, %d, 0 } };' % (h, h, -h, h))
        w('static const ModelFace tf_%d[] = { { 4, { 9, 9, 9, 9 }, { 9, 9, 9, 9 }, { 0, 1, 2, 3, }, -1, 0 } };\n' % m)

    for m, s in enumerate(shapes):
        if nf[m] == 0:
            square(m, s)
            continue
        flist, ranges, bidx = [], [], {}
        use_bsp = s.bsp_root != 0 and s.batches
        if use_bsp:
            for b in s.batches:
                first = len(flist)
                flist += [f for f in b.faces if drawn(f)]
                bidx[b.address] = len(ranges)
                ranges.append((first, len(flist) - first))
        else:
            flist = [f for f in s.faces if drawn(f)]
        bsp = []
        if use_bsp:
            nidx = {}
            for nd in s.bsp_nodes:
                nidx[nd.address] = len(bsp)
                bsp.append([0, nd.vis, -1, -1, -1])
            for lf in s.bsp_leaves:
                nidx[lf.address] = len(bsp)
                bsp.append([1, 0, -1, -1, -1])
            for k, nd in enumerate(s.bsp_nodes):
                bsp[k][2] = bidx.get(nd.batch, -1)
                bsp[k][3] = nidx.get(nd.fall, -1)
                bsp[k][4] = nidx.get(nd.alt, -1)
            for k, lf in enumerate(s.bsp_leaves):
                bsp[len(s.bsp_nodes) + k][2] = bidx.get(lf.batch, -1)
            root[m] = nidx.get(s.bsp_root, -1)
            if root[m] < 0:
                bsp = []
        nbsp[m] = len(bsp)
        nf[m] = len(flist)
        if nf[m] == 0:
            square(m, s)
            nbsp[m] = 0
            continue
        fix = 1 if keys[m][0] == FIX_SHAPE else 0   # also its shadow, like dump_objects
        w('static const ModelVert tv_%d[] = {' % m)
        for v in s.vertices:
            w(' { %d, %d, %d },' % (v[0] + fix, v[1], v[2] + fix))
        w(' };')
        if len(s.frames) > 1 and all(len(fr) == len(s.vertices) for fr in s.frames):
            w('static const ModelVert tvf_%d[] = {' % m)
            for fr in s.frames:
                for v in fr:
                    w(' { %d, %d, %d },' % v)
            w(' };')
            nframes[m] = len(s.frames)
        w('static const ModelFace tf_%d[] = {' % m)

        def face_cols(f, fr, band):
            col, tex = material(s, f, fr, band)
            if f.sprite or tex:
                if not tex or (f.sprite and (tex.u_mask != 31 or tex.v_mask != 31)):
                    return 255, 255
                k = tex_index(tex)
                return k, k
            return col[0] & 15, (col[1] if col[2] else col[0]) & 15

        for f in flist:
            w(' { %d, { ' % len(f.verts))
            for band in range(4):
                w('%d, ' % face_cols(f, 0, band)[0])
            w('}, { ')
            for band in range(4):
                w('%d, ' % face_cols(f, 0, band)[1])
            w('}, { ')
            for v in f.verts[:8]:
                w('%d, ' % v)
            vis = f.vis if 0 <= f.vis < len(s.visibilities) else -1
            anim = -1
            if not keys[m][2] and f.colour < len(s.materials) and s.materials[f.colour]:
                cnt = len(s.materials[f.colour])
                anim = len(anims)
                anims.append((cnt, len(anim_cols)))
                for fr in range(cnt):
                    c = [0] * 8
                    for band in range(4):
                        c[band], c[4 + band] = face_cols(f, fr, band)
                    anim_cols.append(c)
            kind = 1 if (not f.sprite and len(f.verts) >= 3 and material(s, f, 0, 0)[1]) else 0
            # a lit face (models.h ModelFace.lit): a plain COLLITE material, shaded at run time by
            # the object's rotation; not the shadows, the sprites, the animated or textured ones
            lit = 0
            if not keys[m][2] and not f.sprite and anim < 0 and kind == 0 and f.colour < len(s.colour_words):
                cw = s.colour_words[f.colour]
                if (cw & 0xC000) == 0 and (cw >> 8) < 12:
                    lit = (cw >> 8) + 1
            w('}, %d, %d, %d, { %d, %d, %d }, %d },' % (vis, anim + 1, kind, f.normal[0], f.normal[1], f.normal[2], lit))
        w(' };')
        w('static const ModelVis tvis_%d[] = {' % m)
        for v in s.visibilities:
            w(' { %d, %d, %d },' % v)
        if not s.visibilities:
            w(' { 0, 0, 0 }')
        w(' };')
        if bsp:
            w('static const ModelBsp tbsp_%d[] = {' % m)
            for b in bsp:
                w(' { %d, %d, %d, %d, %d },' % tuple(b))
            w(' };static const ModelBatch tbat_%d[] = {' % m)
            for r0 in ranges:
                w(' { %d, %d },' % r0)
            w(' };')
        w('\n')

    # the simple shadows (the engine's SIMPLESHADOWS option, LIGHT): for each shadow model an
    # octagon on the ground, an ellipse in the box of the shadow's footprint (x, z), SIMPLE_SHADOW
    # of its half sides. Not the game's: an Amiga-side shortcut, one polygon instead of the shape.
    simple = {}
    for m, s in enumerate(shapes):
        if not keys[m][2] or nf[m] == 0:
            continue
        used = sorted(set(v for f in s.faces if drawn(f) and not f.sprite for v in f.verts if v < len(s.vertices)))
        if not used:
            continue
        fix = 1 if keys[m][0] == FIX_SHAPE else 0
        xs = [s.vertices[v][0] + fix for v in used]
        zs = [s.vertices[v][2] + fix for v in used]
        cx, cz = (min(xs) + max(xs)) / 2.0, (min(zs) + max(zs)) / 2.0
        hx, hz = (max(xs) - min(xs)) / 2.0, (max(zs) - min(zs)) / 2.0
        hx, hz = max(hx, hz / 4.0, 1.0) * SIMPLE_SHADOW, max(hz, hx / 4.0, 1.0) * SIMPLE_SHADOW
        k = n + len(simple)
        simple[m] = k
        w('static const ModelVert tv_%d[] = {' % k)
        for i in range(8):
            a = math.pi * i / 4.0
            w(' { %d, 0, %d },' % (int(round(cx + hx * math.cos(a))), int(round(cz + hz * math.sin(a)))))
        w(' };static const ModelFace tf_%d[] = { { 8, { 9, 9, 9, 9 }, { 9, 9, 9, 9 }, { 0, 1, 2, 3, 4, 5, 6, 7, }, -1, 0 } };\n' % k)
    w('const short g_shadow_simple[] = {')
    for m in range(n):
        w(' %d,' % simple.get(m, -1))
    for m in simple:
        w(' -1,')
    w(' };\n\n')

    w('const Model g_models[] = {')
    for m, s in enumerate(shapes):
        nv = 4 if nf[m] == 0 else len(s.vertices)
        sh = 0 if nf[m] == 0 else s.header.shift
        w('  { tv_%d, %d, tf_%d, %d, %d, ' % (m, nv, m, nf[m] if nf[m] else 1, sh))
        w('0, 0, ' if nf[m] == 0 else 'tvis_%d, %d, ' % (m, len(s.visibilities)))
        if nbsp[m] > 0:
            w('tbsp_%d, %d, %d, tbat_%d, ' % (m, nbsp[m], root[m], m))
        else:
            w('0, 0, -1, 0, ')
        w('%d, %d, %d, %d, ' % (s.header.sort_z, s.header.size, s.header.shift, spr_anim[m]))
        w('tvf_%d, %d },\n' % (m, nframes[m]) if nframes[m] > 1 else '0, 0 },\n')
    for m in sorted(simple):
        s = shapes[m]
        w('  { tv_%d, 8, tf_%d, 1, %d, 0, 0, 0, 0, -1, 0, %d, %d, %d, 0, 0, 0 },\n'
          % (simple[m], simple[m], s.header.shift, s.header.sort_z, s.header.size, s.header.shift))
    w('};\nconst int g_model_count = %d;\n' % (n + len(simple)))
    w('const char *const g_model_names[] = {\n')
    for s in shapes:
        w('  "%s",\n' % s.name)
    for m in sorted(simple):
        w('  "%s_simple",\n' % shapes[m].name)
    w('};\n\n')
    w('const ModelRetail g_model_retail[] = {')
    for rs, mm, sd in retail:
        w(' { 0x%x, { %d, %d, %d, %d }, %d },' % (rs, mm[0], mm[1], mm[2], mm[3], sd))
    w(' };\nconst int g_model_retail_count = %d;\n\n' % len(retail))
    # scene timeline: stubs (no longer used by the engine)
    w('const SceneObj g_scene[] = {\n  { 0 },\n};\nconst int g_scene_count = 0;\n')
    w('const short g_scene_cam[][9] = {\n  { 32767, 0, 0, 0, 32767, 0, 0, 0, 32767, },\n};\n'
      'const int g_scene_cam_count = 0;\n')
    w('const short g_scene_campos[][3] = {\n  { 0, 0, 0 },\n};\nconst int g_scene_campos_count = 0;\n')
    w('const int g_scene_tick_stride = 1;\n')
    w('const ModelAnim g_anim[] = {')
    for a in anims:
        w(' { %d, %d },' % a)
    if not anims:
        w(' { 1, 0 }')
    w(' };\nconst unsigned char g_shade[4][12][10] = {')
    for band in range(4):
        w(' {')
        for mat in range(12):
            w(' { %s },' % ', '.join(str(v) for v in dec.shade[band][mat]))
        w(' },')
    w(' };\nconst ModelAnimCol g_anim_col[] = {')
    for c in anim_cols:
        w(' { { %d, %d, %d, %d }, { %d, %d, %d, %d } },' % tuple(c))
    if not anim_cols:
        w(' { { 0, 0, 0, 0 }, { 0, 0, 0, 0 } }')
    w(' };\nconst int g_anim_count = %d;\n' % len(anims))
    for k, t in enumerate(tex_list):
        w('static const unsigned char tx_%d[] = {' % k)
        w(''.join('%d,' % (v & 15) for v in t.texels))
        w(' };\n')
    w('const ModelTex g_tex[] = {')
    for k, t in enumerate(tex_list):
        w('\n { %d, %d, { ' % (t.u_mask, t.v_mask))
        w(''.join('%d, ' % c[0] for c in t.coords))
        w('}, { ')
        w(''.join('%d, ' % c[1] for c in t.coords))
        w('}, tx_%d },' % k)
    if not tex_list:
        w(' { 0, 0, { 0 }, { 0 }, 0 }')
    w(' };\nconst int g_tex_count = %d;\n' % len(tex_list))
    w('const unsigned char g_scene_gameframe[] = { 0, };\n')
    w('const int g_depth_thr[4] = { %d, %d, %d, 0 };\n' % tuple(thr))
    w('const int g_depth_off[4][4] = { %s };\n' % ', '.join('{ %d, %d, %d, 0 }' % tuple(r) for r in thr_off))
    w('const unsigned long g_palette24[16] = {')
    for i in range(16):
        c = rom.r16(PALETTE + i * 2)
        ex = [((c >> sh) & 31) << 3 | ((c >> sh) & 31) >> 2 for sh in (0, 5, 10)]
        w(' 0x%xUL,' % ((ex[0] << 16) | (ex[1] << 8) | ex[2]))
    w(' };\n')
    open(sys.argv[2], 'w', newline='\n', encoding='utf-8').write(''.join(out))
    print('wrote %s: %d models, %d retail shapes, %d animations, %d textures'
          % (sys.argv[2], n, len(retail), len(anims), len(tex_list)))


if __name__ == '__main__':
    main()
