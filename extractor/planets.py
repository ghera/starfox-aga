#!/usr/bin/env python3
"""tools/sfdata/planets.py ROM OUT.c [OUT.png] — the route map's picture, for the port's screen.

The map of the original (docs/ROUTE-MAP-BRIEFING.md, "Graphics"): BG mode 3, a 256 x 224 screen of
which the routine shows lines 15..214 (the rest blanked by INIDISP's HDMA); the static picture is
**BG2, 4bpp, palette 6** = CGRAM 96..111. The two Super FX compressed blocks, decoded with the
game's own decompressor (sf_decrunch.py):

  mapccr  CHR, block ending at file $AD8C0, 6144 bytes: 192 tiles, written to VRAM $A400 = the
          BG2's tile 32 on (the map's tile numbers +32, PLANETS.ASM decbg2vramnotrans);
  mappcr  the 32 x 32 tile map, block ending at file $B3334, 2048 bytes: 16-bit entries, tile
          number +32, flip bits, palette 6.

The palette is planselpal ($03:D46C, 256 x BGR555, loaded whole by setupplanetpal_l), copied as it
is: the port uses the same 8-bitplane screen the original's 256 colours need (the user's decision).

**The 16 slots** (`drawplanetsprites`, PLANETS.ASM:2060-2180): the Super FX bitmap of **BG1, 8bpp**,
32 x 32 each, placed at `planetpos` ($03:D3C4: u16 tile-map word, u8 x, u8 y in screen lines).
`planetsprs` ($03:D391: id, rotation slot) says which: **bit 7 = sphere** (5 of them, drawn by the
original's `mdrawtsphere`: this file extracts their pages and spin, the renderer is `src/sphere.c`),
the rest are **static icons**,
32 x 32 texels copied by `mdrawsprite32`. An icon's texels are a page of **one byte per texel**,
32 bytes a row, 256 a row of the page, reached by `textureaddrtab` ($03:8918: u16 address + u8
**LoROM** bank): **bit 5 of the id picks the high nibble** of the byte, the low one otherwise
(`cmode` 12 / 8 in MDSPRITE.MC:44-62), and the pixel is **96 + nibble**: `mspr_pal` is 6, the same
palette row 6 BG2 uses, so an icon adds no colour. Measured on the oracle's frame: the 8 icons it
draws are **1024 of 1024 texels**. Slot 14 is **not drawn** (`nebula_on` is 0, PLANETS.ASM:2104-2110)
and the three slots that share (192,40) are covered by the last of them, a sphere. The icons sit
**one line above `planetpos`** on the screen (measured: the same block in VRAM costs 1024 of 1024 at
y, in the frame at y - 1).

The 5 spheres are not in this file's picture: `src/sphere.c` draws them (the original's renderer,
exact), from the pages, the grid and `g_map_uvtab` written here. Still missing: the score digits,
the route lines, the ship and the dots (OBJ sprites and a BG2 tile map written at run time).

  --check DIR     the assertions against the oracle's dumps of that screen in DIR (tools/oracle/
                  route_map_newgame.script writes `map.*`, frame 4066): the CHR block byte for byte
                  against VRAM $A400, the palette against CGRAM, the tile map against BG2's map at
                  $7C00 (the dump holds its 16-bit words as they are, BG2's map at byte $F800 = the
                  register's $7C00 words), and every icon's 32 x 32 texels against the Super FX's
                  own bitmap in VRAM (BG1, 8bpp: the map at $7800 words, the CHR at $0000/$3000).
                  2026-12-08: 0 of 6144 bytes, 0 of 256 words, 951 of 1024 tile map entries — the
                  other 73 are rows 24-25, where the game writes the score and the route's word at
                  run time (drawroutename).

On the screen, against that dump's frame (256 x 224, `map.fb.bgrx`, the map's lines 15..214): the
picture this file composes differs only where the things it cannot give are drawn — measured
2026-12-08, **7,702 of 51,200 pixels**: the 5 spheres 3,286, the MAP box's inner screen 958 (the
mini-radar the game writes at run time), the score and level digits 547, and the route lines, the
ship and the dots 2,911. Nothing else.

The picture: colour index 0 where BG2 is transparent (the backdrop, as on the SNES), else
96 + colour. 320 x 256, the map's 256 x 200 centred (x 32..287, rows 28..227) so that the NTSC
screen takes the same 200 rows out of the middle and PAL shows it with blank rows around. In
g_map_planes: 8 planes, plane p one block of 256 rows of 40 bytes (bit p of the index).
Data derived from the ROM: the output is not committed.
"""
import os
import struct
import sys
import zlib

from sf_decrunch import decrunch

MAPCCR_END = 0xAD8C0          # the CHR block's end: file offsets, tools/sfdata/../oracle dumps agree
MAPPCR_END = 0xB3334          # the tile map's end
DOGCCR_END = 0x8FB89          # the briefing's portraits: CHR 3200 bytes (Pepper), tile map below
DOGPCR_END = 0xB8718          # the briefing's tile map, 32 x 32 entries
PLANSELPAL = 0x1D46C          # $03:D46C, 256 x BGR555
PLANETPOS = 0x1D3C4           # $03:D3C4, 17 x (u16 tile map word, u8 x, u8 y)
STARTPLANETPOS = 0x1D408      # right after it: 17 x (u8 x, u8 y), where the ship stands on a node
ENDPLANETPOS = 0x1D42A        # and 17 x (u8 x, u8 y), where its trip ends (moveshipalongpath)
PLANETSPRS = 0x1D391          # $03:D391, 17 x 2: id (bit 7 sphere, bit 5 high nibble), rotation slot
TEXADDRTAB = 0x18918          # $03:8918, 256 x (u16 address, u8 LoROM bank)
ICON_PAL = 96                 # mspr_pal 6 = palette row 6 = CGRAM 96..111: the colours BG2 uses
OBJ_PAL = 240                 # the sprites' attributes ($0E dots, $3E ship, $1E comet) pick OBJ palette 7 =
                              # CGRAM 128 + 7 * 16 (the oracle's frame: the dots green, entry 241; until
                              # 2026-12-09 they were drawn with row 6, dark red)
NEBULA_SLOT = 14              # not drawn while nebula_on is 0 (PLANETS.ASM:2104-2110)
PLANETROTZ = 0x1C5B3          # $03:C5B3, 6 x s16: the spin about z per rotation slot
PLANETNAMES = 0x1D3B3         # $03:D3B3, 17 x u8: a planet's title, a message id (showplanetname)
# the map's nodes (PLANETS.ASM:3738-3780, stagepaths): a 9-byte PATHSTART, +3 the planet
# (currentplanet), +7 the briefing's message (peppermsg). `whichroute` 1 -- what the oracle
# holds at a new game -- takes the NAT/route-0/1 list (.path6 ..), so the node a new game
# starts on is $06:D71D and the one course 1 reaches $06:D72F (Asteroid Belt 1); the
# .path1.. list at $03:D6A3 is route 0/1's (Corneria 2), the same planet and message, so
# the screens are identical -- the levels they point at are not
ROUTE1_START = 0x1D71D        # $06:D71D, .path6: map 0, message 88
ROUTE1_NEXT = 0x1D72F         # $06:D72F, .path7: map 2 (Asteroid Belt 1), message 89
# every node of the three routes the map can walk (stagepaths, PLANETS.ASM:3726-3800): the
# PATHSTART records in the ROM, in the order the labels have them. `whichroute` picks the route:
# 0 -> these first five (.path1, route byte 1), 1 -> .path6's five (route byte 0), 2 -> .path11's
# six (route byte 2). +3 is the planet, +7 the briefing's message, +1,+2 the dot's place (x*8,
# y*8 on the map, measured: .path6 6,21 -> 48,168 and .path7 11,17 -> 88,136, the oracle's own
# dots)
# the paths the `routes` table points a choice at (PLANETS.ASM:230-238: routes[0..3] = .path12,
# .path7, .path2, .path19), as offsets from stagepaths
ROUTE_CHOICE = {0: 0x1D799 - 0x1D69D, 2: 0x1D72F - 0x1D69D, 4: 0x1D6B5 - 0x1D69D,
                6: 0x1D807 - 0x1D69D}
STAGEPATHS = 0x1D69D
BLACKHOLE = 0x1D837           # $06:D837: the black hole's node (planet 10, message 113)
# Per-dot corrections, in pixels: {node index: {dot index: (dx, dy)}}. The node index is the one
# g_map_nodes lists (0..15); the dots are the node's own commands, in the walk's order. The user
# names a dot by its leg and its place ("leg 1-2, the dot at (32,112): +1 x -1 y") and the entry
# goes here.
DOT_NUDGE = {
}
# Per-dot tile corrections: {node index: {dot index: tile}}, tile 0 diagonal, 1 horizontal,
# 2 vertical, 3 the arrow (g_map_route's). For a dot that sits on the line but shows the wrong
# dash.
DOT_TILE = {
}
ROUTE_NODES = (
    (0x1D6A3, 0x1D6B5, 0x1D6CF, 0x1D6F1, 0x1D70F),
    (0x1D71D, 0x1D72F, 0x1D751, 0x1D763, 0x1D775),
    (0x1D783, 0x1D799, 0x1D7AF, 0x1D7D1, 0x1D7E7, 0x1D7F9),
)
M_UVTAB = 0xBBF6              # GSU $01:BBF6: the sphere renderer's 2048 words of 8.8 tangents
# drawroutename (PLANETS.ASM:1574) writes three BG2 tiles from the CHR: the score's digits
# (tile $88..$91), the difficulty's name (chars: $74 "normal", $6e "easy", $7a "hard", six tiles
# each) and a credit icon ($BE)
DIGIT_TILE = 0x88
NAME_TILE = (0x74, 0x6e, 0x7a)
CREDIT_TILE = 0xbe
ICON_DY = -1                  # the icons sit one line above planetpos on the screen (measured)

W5, H5 = 256, 200             # the map's content, SNES pixels (lines 15..214 of the screen)
PW, PH = 320, 256             # the picture: the content centred, PAL's rows


def pal555(p):
    """one BGR555 entry -> 0x00RRGGBB (the rounding the extractor uses everywhere: x * 255 / 31)"""
    c = lambda v: v * 255 // 31
    return (c(p & 31) << 16) | (c((p >> 5) & 31) << 8) | c((p >> 10) & 31)


def slots(rom):
    """the 16 slots of the map: (index, x, y in screen lines, id, texture page file offset)"""
    for i in range(16):
        sid = rom[PLANETSPRS + 2 * i]
        t = TEXADDRTAB + 3 * (sid & 0x7F)
        base = ((rom[t + 2] & 0x7F) << 15) | ((rom[t] | rom[t + 1] << 8) & 0x7FFF)
        yield i, rom[PLANETPOS + 4 * i + 2], rom[PLANETPOS + 4 * i + 3], sid, base


def grid(rom):
    """the sprite grid's centre of every slot: drawplanetsprites starts at (-16,16) and .addxy
    adds 32 a slot, wrapping to (16, y + 32) at 128 (PLANETS.ASM:2094-2110, 2171-2188). The
    sphere renderer's dither is seeded from it (m_xc, m_y1), so the engine needs it too"""
    x, y = -16, 16
    out = []
    for i in range(16):
        x += 32
        if x >= 128:
            x = 16
            y += 32
        out.append((x, y))
    return out


def visible(rom):
    """the slots nothing later is drawn over: the loop draws them in order and the last wins
    (12 and 13 share (192,40) with 15, a sphere, so their blocks never show)"""
    s = list(slots(rom))
    return [a for a in s
            if not any(abs(a[1] - b[1]) < 32 and abs(a[2] - b[2]) < 32 for b in s if b[0] > a[0])]


def icon_texel(byte, high):
    """one stored texel -> its colour in palette row 6 (0 = not plotted: the map's own picture,
    BG2, shows through, which is why an icon's box keeps the colour BG2 gave it)"""
    return (byte >> 4) & 15 if high else byte & 15


def walk_path(rom, route):
    """drawplanetlines_l's walk (PLANETS.ASM:2551-2650), node by node: the PATHSTART sets the
    position (byte 1 * 8, byte 2 * 8 -- convertaddr's a*8 in x and its high byte in y), and every
    command after it lays one dot at the position as it is, then moves it by the command's
    (dx, dy); the char's low byte is the tile (2 diagonal, 3 horizontal, 4 vertical) and bit 14 of
    it the flip (the arrow). Returns [(node offset, [(x, y, tile), ...]), ...]"""
    off = STAGEPATHS + (rom[STAGEPATHS + 2 * route] | rom[STAGEPATHS + 2 * route + 1] << 8)
    out = []
    for _ in range(32):                      # a guard: a route has 5 or 6 nodes
        op = rom[off]
        if op == 0:
            break
        if op == 3:
            node_off = off
            x, y = rom[off + 1] * 8, rom[off + 2] * 8
            off += 9
            dots = []
            while True:
                char = rom[off] | rom[off + 1] << 8
                if char == 0xFFFF:
                    off += 2
                    break
                dx, dy = rom[off + 2], rom[off + 3]
                if dx > 127: dx -= 256
                if dy > 127: dy -= 256
                tile = (char & 0xFF) - 2
                if tile < 0 or tile > 2:
                    raise AssertionError('dot tile %02X at %06X' % (char, off))
                if char & 0x4000:
                    tile = 3                     # the arrow: tile 4 h-flipped
                dots.append((x, y, tile, x + dx, y + dy))
                x += dx; y += dy
                off += 4
            out.append((node_off, dots))
            continue
        if op == 1:
            tgt = rom[off + 1] | rom[off + 2] << 8
            off = STAGEPATHS + tgt
            continue
        if op == 2:
            tgt = rom[off + 1] | rom[off + 2] << 8
            if tgt not in ROUTE_CHOICE:
                raise AssertionError('choice %d' % tgt)
            off = STAGEPATHS + ROUTE_CHOICE[tgt]
            continue
        raise AssertionError('opcode %02X at %06X' % (op, off))
    return out


def planet_icon(rom, p):
    """a planet's own 32 x 32 icon, one byte a texel (96 + the 4-bit colour, 0 = not plotted):
    the texture page mdrawsprite32 draws, bit 5 of the id picking the high nibble; empty for a
    sphere (sphere.c renders those)"""
    sid = rom[PLANETSPRS + 2 * p]
    out = [0] * 1024
    if sid & 0x80:
        return out
    t = TEXADDRTAB + 3 * (sid & 0x7F)
    base = ((rom[t + 2] & 0x7F) << 15) | ((rom[t] | rom[t + 1] << 8) & 0x7FFF)
    high = bool(sid & 0x20)
    for dy in range(32):
        for dx in range(32):
            v = icon_texel(rom[base + dy * 256 + dx], high)
            if v:
                out[dy * 32 + dx] = ICON_PAL + v
    return out


def draw_icons(rom, idx, mask=None):
    """the static icons onto the map's content: idx[row 0..199][column], row = screen line - 15;
    mask (the same shape), if given: 1 where an icon is plotted"""
    n = 0
    for i, x, y, sid, base in visible(rom):
        if sid & 0x80 or i == NEBULA_SLOT:      # a sphere: not this file; slot 14: not drawn
            continue
        high = bool(sid & 0x20)
        for dy in range(32):
            row = y + ICON_DY - 15 + dy
            if not 0 <= row < H5:
                continue
            for dx in range(32):
                v = icon_texel(rom[base + dy * 256 + dx], high)
                if v:
                    idx[row][x + dx] = ICON_PAL + v
                    if mask is not None:
                        mask[row][x + dx] = 1
        n += 1
    return n


def bg1(d, tag='map'):
    """the Super FX's bitmap as the PPU reads it (BG1, 8bpp, mode 3): 256 x 256 pixel indices
    (tag = the dump's own name in `d`, e.g. 'row09' for tools/oracle/route_map_rows.script)"""
    import json
    R = json.load(open(os.path.join(d, tag + '.regs.json')))['ppu']
    sc, nb = int(R['bg'][0]['scbase'], 16), int(R['bg'][0]['namebase'], 16)
    v = open(os.path.join(d, tag + '.vram.bin'), 'rb').read()
    w = lambda a: v[(a & 0x7FFF) * 2] | v[(a & 0x7FFF) * 2 + 1] << 8
    out = [[0] * 256 for _ in range(256)]
    for y in range(256):
        for x in range(256):
            a = (((w(sc + (y // 8) * 32 + x // 8) & 0x3FF) * 64 + nb * 2) & 0xFFFF)
            px, py = x & 7, y & 7
            out[y][x] = sum(((v[(a + (p // 2) * 16 + py * 2 + (p & 1)) & 0xFFFF] >> (7 - px)) & 1) << p
                            for p in range(8))
    return out


def check_icons(rom, d):
    """every visible icon against the Super FX's own bitmap: the game's output, not the screen's"""
    layer = bg1(d)
    for i, x, y, sid, base in visible(rom):
        if sid & 0x80:
            print('slot %2d (%3d,%3d) id %02X sphere: not this file' % (i, x, y, sid))
            continue
        high = bool(sid & 0x20)
        bad = 0
        for dy in range(32):
            for dx in range(32):
                v = icon_texel(rom[base + dy * 256 + dx], high)
                if layer[y + dy][x + dx] != (ICON_PAL + v if v else 0):   # 0: not plotted
                    bad += 1
        assert bad == 0 or i == NEBULA_SLOT, 'slot %d: %d of 1024 texels differ from BG1' % (i, bad)
        print('slot %2d (%3d,%3d) id %02X %-4s: %d of 1024 texels differ from BG1%s'
              % (i, x, y, sid, 'high' if high else 'low', bad,
                 ' (not drawn: nebula_on)' if i == NEBULA_SLOT else ''))


def check(rom, chr_, tilemap, pals, d):
    """the oracle's dumps of the map (tools/oracle/route_map_newgame.script) against the decode"""
    vram = open(os.path.join(d, 'map.vram.bin'), 'rb').read()
    cgram = open(os.path.join(d, 'map.cgram.bin'), 'rb').read()
    assert len(vram) == 65536 and len(cgram) == 512
    assert vram[0xA400:0xA400 + 6144] == chr_, 'the CHR block is not the VRAM at $A400'
    assert cgram == rom[PLANSELPAL:PLANSELPAL + 512], 'the palette is not CGRAM'
    bad = 0
    for i, e in enumerate(tilemap):          # BG2's map at $F800 (= the register's $7C00 words)
        if i // 32 in (24, 25):              # the score and the route's word: written at run time
            continue
        w = vram[0xF800 + 2 * i] | vram[0xF800 + 2 * i + 1] << 8
        bad += w != ((e & 0xFC00) | ((e + 32) & 0x3FF))   # +32: the CHR block starts at tile 32
    assert bad == 0, '%d of 1024 tile map entries differ' % bad
    print('check against %s: 6144 bytes of CHR, 512 of palette, 1024 entries of tile map equal'
          % d)


def gameover_bg(rom):
    """BGS.ASM bg_gameover_1: AND.CCR, AND.PCR and palette 2e."""
    tiles, _ = decrunch(rom, 0x2FECD)
    screen, _ = decrunch(rom, 0x7F96)
    colours, _ = decrunch(rom, 0xBF0D0)
    assert len(tiles) == 3072 and len(screen) == 2048
    pal = [0] * 256
    for i in range(48, 80):
        pal[i] = pal555(struct.unpack_from('<H', colours, 0x440 + 2*i)[0])
    for i in range(16):
        pal[i] = pal555(struct.unpack_from('<H', rom, 0x18ACA + 2*i)[0])
    # MAIN.ASM bg2vofsreq = 32. Screen line 111 is our row 124.
    rows = [bytearray(PW) for _ in range(PH)]
    for y in range(29, 219):  # the game's visible rows 16..205
        sy = y - 13 + 32 + 1  # SNES row, scroll, first visible scanline
        for x in range(256):
            e, = struct.unpack_from('<H', screen, 2*((sy//8)*32 + x//8))
            u = (x & 7) ^ (7 if e & 0x4000 else 0)
            v = (sy & 7) ^ (7 if e & 0x8000 else 0)
            a = (e & 1023)*32 + v*2
            c = sum(((tiles[a+k] >> (7-u)) & 1) << p for p,k in enumerate((0,1,16,17)))
            index = ((e >> 6) & 112) + c
            if c and pal[index]:
                rows[y][32+x] = index
    return rows, pal


def gameover_words(rom, tick, rows):
    """Project the two TXsquare_P2 faces from USHAPES.ASM. The path has
    no player input, so the extractor can prepare each change of planes."""
    from math import sin, cos, pi
    # KPATHDAT.ASM path_gameover. The retail WRAM positions at the end
    # are +/-270,120,1187 relative to the ship, view 183 behind, y=5.
    k = min(tick, 32)
    ax, ay = (64 + 6*k)*pi/128, (64 + 4*tick)*pi/128
    z = 1370 + (32-k)*69
    for side, shape in ((-1, 0xB235), (1, 0xB251)):
        col, = struct.unpack_from('<H', rom, (shape & 32767) + 18)
        desc, = struct.unpack_from('<H', rom, 0x10000 + col)
        assert desc in (0x44D4, 0x44D5)
        addr, bank = struct.unpack_from('<HB', rom, TEXADDRTAB + 3*(desc & 127))
        tex = (bank & 127)*32768 + (addr & 32767)
        pts = []
        for u,v in ((0,0),(64,0),(64,16),(0,16)):
            x, y = 8*(u-32), 8*(v-8)
            zz = -y*sin(ax)
            depth = z + x*sin(ay) + zz*cos(ay)
            px = 160 + 256*(side*270 + x*cos(ay) - zz*sin(ay))/depth
            py = 124 + 256*(115 + y*cos(ax))/depth
            pts.append((px,py,u,v))
        # Affine spans between the projected edges as in the flight renderer.
        for y in range(int(min(p[1] for p in pts)), int(max(p[1] for p in pts))+1):
            edges = []
            for a,b in zip(pts, pts[1:] + pts[:1]):
                if min(a[1],b[1]) <= y+0.5 < max(a[1],b[1]):
                    t = (y+0.5-a[1])/(b[1]-a[1])
                    edges.append(tuple(a[j]+t*(b[j]-a[j]) for j in (0,2,3)))
            if len(edges) != 2:
                continue
            (l,u,v),(r,s,t) = sorted(edges)
            for x in range(round(l), round(r)):
                q = (x+0.5-l)/(r-l)
                tx = min(63, max(0, int(u+q*(s-u))))
                ty = min(15, max(0, int(v+q*(t-v))))
                c = rom[tex+256*ty+tx] >> 4
                if c:
                    rows[y][x] = c


def gameover_data(rom):
    bg, pal = gameover_bg(rom)
    def planar(row):
        return [bytes(sum(((c >> p) & 1) << (7-i) for i,c in enumerate(row[x:x+8]))
                      for x in range(0,PW,8)) for p in range(8)]
    old = [planar(row) for row in bg]
    planes = b''.join(line[p] for p in range(8) for line in old)
    prev = bg
    changes = bytearray()
    for tick in range(1,49):
        rows = [line[:] for line in bg]
        gameover_words(rom, tick, rows)
        for y,row in enumerate(rows):
            if row == prev[y]:
                continue
            new = planar(row)
            cols = [i for i in range(PW//8) if row[i*8:i*8+8] != prev[y][i*8:i*8+8]]
            lo, hi = cols[0], cols[-1]+1
            mask = sum(1 << p for p in range(8) if old[y][p] != new[p])
            assert 28 <= y < 228
            changes.extend((y,lo,hi-lo,mask))
            for p in range(8):
                if mask & (1 << p):
                    changes.extend(new[p][lo:hi])
            old[y] = new
        changes.append(255)
        prev = rows
    return planes, pal, changes


def write_gameover(f, rom):
    planes, pal, changes = gameover_data(rom)
    for name, data in (('planes', planes), ('changes', changes)):
        f.write('const unsigned char g_over_%s[%d] = {\n' % (name,len(data)))
        for i in range(0,len(data),32):
            f.write('  ' + ', '.join(map(str,data[i:i+32])) + ',\n')
        f.write('};\n')
    f.write('const unsigned long g_over_pal[256] = { %s };\n' % ', '.join(map(str,pal)))


def main(rom_path, c_path, png_path=None, check_dir=None):
    rom = open(rom_path, 'rb').read()
    if len(rom) % 1024 == 512:          # a copier header
        rom = rom[512:]
    chr_, _ = decrunch(rom, MAPCCR_END)
    tilemap, _ = decrunch(rom, MAPPCR_END)
    assert len(chr_) == 6144, len(chr_)
    assert len(tilemap) == 2048, len(tilemap)

    # BG2: 4bpp tiles, the map's entries little-endian in the decompressed data (the SFX writes
    # them from the end, and the +32 lands in VRAM as the entry's tile number)
    ents = [tilemap[i] | tilemap[i + 1] << 8 for i in range(0, 2048, 2)]
    if check_dir:
        check(rom, chr_, ents, None, check_dir)
        check_icons(rom, check_dir)
    idx = [[0] * W5 for _ in range(H5)]   # 0 = transparent (the backdrop)
    for ty in range(32):
        for tx in range(32):
            e = ents[ty * 32 + tx]
            tile = e & 0x3FF
            assert (e >> 10) & 7 == 6, 'the map uses palette 6 only: entry %04X' % e
            if tile > 191:                # 500: the blank tile of the bottom rows (blanked anyway)
                continue
            hf, vf, base = (e >> 14) & 1, (e >> 15) & 1, tile * 32
            for y in range(8):
                yy = 7 - y if vf else y
                b = chr_[base + yy * 2], chr_[base + yy * 2 + 1], chr_[base + 16 + yy * 2], chr_[base + 16 + yy * 2 + 1]
                # 16, not 15: the map's artwork sits one line higher than the SNES window would
                # put it, because the icons and the planets are drawn one line above planetpos
                # (measured on the frame) and a box's top edge must not be cut by them (2026-12-08,
                # the user, on the Amiga's screen)
                sy = ty * 8 + y - 16
                if not 0 <= sy < H5:
                    continue
                for x in range(8):
                    xx = 7 - x if hf else x
                    c = ((b[0] >> (7 - xx)) & 1) | (((b[1] >> (7 - xx)) & 1) << 1) \
                        | (((b[2] >> (7 - xx)) & 1) << 2) | (((b[3] >> (7 - xx)) & 1) << 3)
                    if c:
                        idx[sy][tx * 8 + x] = 96 + c
    iconmask = [[0] * W5 for _ in range(H5)]
    icons = draw_icons(rom, idx, iconmask)

    # the briefing's portraits (PLANETS.ASM:807-812, copyfox :1478-1514): BG2 again, palette row 6.
    # dogccr is 100 tiles written at VRAM $D040 = BG2 tile 386 (dogpcr's 384 + the decbgrvram's 2);
    # copyfox puts 20 of the *map*'s tiles (mapccr's first 640 bytes) over its tiles 64..83; dogpcr
    # is the 32 x 32 tile map. Measured 2026-12-10 (out/briefstart, out/route_video): over 1,210
    # frames the two boxes and nothing else differ from this render (the typed text aside), and
    # **nothing inside them changes while the text types** -- `.muttering` only prints, no mouth.
    dogccr, _ = decrunch(rom, DOGCCR_END)
    dogpcr, _ = decrunch(rom, DOGPCR_END)
    assert len(dogccr) == 3200 and len(dogpcr) == 2048, (len(dogccr), len(dogpcr))
    bchr = bytearray(dogccr)
    bchr[2048:2688] = chr_[:640]
    bents = [dogpcr[i] | dogpcr[i + 1] << 8 for i in range(0, 2048, 2)]
    assert all((e >> 10) & 7 == 6 for e in bents), 'the briefing uses palette 6 only'

    def bpx(x, y):
        """the briefing's BG2 pixel at the SNES (x, screen line y): the 4-bit colour"""
        e = bents[(y >> 3) * 32 + (x >> 3)]
        base = ((e & 0x3FF) - 384) * 32      # tile 0 = VRAM $D040
        if base < 0 or base + 32 > len(bchr):
            return 0
        px, py = x & 7, y & 7
        if e & 0x4000:
            px = 7 - px
        if e & 0x8000:
            py = 7 - py
        b = bchr[base + py * 2:base + py * 2 + 2] + bchr[base + 16 + py * 2:base + 16 + py * 2 + 2]
        return ((b[0] >> (7 - px)) & 1) | (((b[1] >> (7 - px)) & 1) << 1) \
            | (((b[2] >> (7 - px)) & 1) << 2) | (((b[3] >> (7 - px)) & 1) << 3)

    bboxes = []
    for x0, x1 in ((0, 128), (128, W5)):     # Pepper left, Fox right: their frames are their bboxes
        pts = [(x, y) for y in range(H5) for x in range(x0, x1) if bpx(x, y)]
        bx0, bx1 = min(p[0] for p in pts), max(p[0] for p in pts)
        by0, by1 = min(p[1] for p in pts), max(p[1] for p in pts)
        bboxes.append((bx0, by0, bx1 - bx0 + 1, by1 - by0 + 1))
    assert [b[2:4] for b in bboxes] == [(48, 80), (30, 36)], bboxes
    bpix = []
    for bx0, by0, bw, bh in bboxes:
        for r in range(bh):
            for c in range(bw):
                v = bpx(bx0 + c, by0 + r)
                bpix.append(ICON_PAL + v if v else 0)

    # the picture: 8 planes of PW/8 bytes, PH rows, plane after plane
    row = PW // 8
    planes = bytearray(8 * row * PH)
    for y in range(PH):
        py = y - (PH - H5) // 2
        if not 0 <= py < H5:
            continue
        for x in range(W5):
            v = idx[py][x]
            if v:
                px = x + (PW - W5) // 2
                for p in range(8):
                    if (v >> p) & 1:
                        planes[p * row * PH + y * row + px // 8] |= 0x80 >> (px & 7)

    pal = [pal555(rom[PLANSELPAL + 2 * i] | rom[PLANSELPAL + 2 * i + 1] << 8) for i in range(256)]

    # the spheres: their centre (planetpos), rotation (planet_rotz[slot]) and texture page
    pages = []
    gridpos = grid(rom)
    for i, x, y, sid, base in visible(rom):
        if not sid & 0x80:
            continue
        # the slot byte is already the table's byte offset (0, 2, 4, 6, 8): doubling it read
        # 1C00 2800 EC00 0860 7A20 where the oracle's GSU RAM holds 1C00 F600 2800 3200 EC00
        # (out/rows, $24 per planet) -- every planet but the first turned on its side
        slot = rom[PLANETSPRS + 2 * i + 1]
        rotz = rom[PLANETROTZ + slot] | rom[PLANETROTZ + slot + 1] << 8
        pages.append((x, y, rotz, base, gridpos[i]))
    assert len(pages) == 5, pages

    sphereslot = []
    _sl = 0
    for p in range(17):
        if rom[PLANETSPRS + 2 * p] & 0x80:
            sphereslot.append(_sl); _sl += 1
        else:
            sphereslot.append(255)
    assert _sl == 5, sphereslot

    with open(c_path, 'w', newline='\n') as f:
        f.write('/* GENERATED by tools/sfdata/planets.py from the ROM: not in the repo */\n')
        f.write('/* the route map\'s picture, 320 x 256: 8 planes, each %d rows of %d bytes;\n'
                '   index 0 = the backdrop, 96..111 = palette row 6 of BG2 and of the icons '
                '(docs/ROUTE-MAP-BRIEFING.md) */\n'
                % (PH, row))
        write_gameover(f, rom)
        f.write('const unsigned char g_map_planes[%d] = {\n' % len(planes))
        for i in range(0, len(planes), 20):
            f.write('\t' + ', '.join('0x%02X' % b for b in planes[i:i + 20]) + ',\n')
        f.write('};\n')
        f.write('const unsigned long g_map_pal[256] = {\n')
        for i in range(0, 256, 8):
            f.write('\t' + ', '.join('0x%06XUL' % v for v in pal[i:i + 8]) + ',\n')
        f.write('};\n')
        f.write('const unsigned short g_map_rows = %d;   /* rows of the picture (PAL); NTSC takes '
                'the middle %d */\n' % (PH, 200))
        # the 5 spheres: what the engine needs to draw them (src/sphere.c): planetpos and the grid
        # (m_xc: the dither's seed), the spin, the page's 32 rows x 64 texels (base + lat*256+lon)
        for name, vals in (('g_map_sphere_x', [x for x, y, rotz, pg, g in pages]),
                           ('g_map_sphere_y', [y for x, y, rotz, pg, g in pages]),
                           ('g_map_sphere_rotz', [rotz for x, y, rotz, pg, g in pages]),
                           ('g_map_sphere_xc', [g[0] for x, y, rotz, pg, g in pages]),
                           ('g_map_sphere_yc', [g[1] for x, y, rotz, pg, g in pages])):
            f.write('const unsigned short %s[5] = { %s };\n'
                    % (name, ', '.join('%d' % v for v in vals)))
        f.write('const unsigned char g_map_planetex[10240] = {\n')
        blob = bytearray()
        for x, y, rotz, page, g in pages:
            for lat in range(32):
                for lon in range(64):
                    blob.append((rom[page + lat * 256 + lon] >> 4) & 15)
        for i in range(0, len(blob), 32):
            f.write('\t' + ', '.join('%d' % b for b in blob[i:i + 32]) + ',\n')
        f.write('};\n')
        # the comet the IRQ draws over the map (IRQ.ASM:620-676, docs/ROUTE-MAP-BRIEFING.md): two
        # frames of 16 x 16, four 8 x 8 OBJ tiles a frame -- 17/18/19/20 and 21/22/23/24 -- at
        # $226B, 32 bytes a tile, planes 0/1 first and 2/3 in the second half of each (not
        # row-interleaved); the composite of the first frame is exactly the pixels on the oracle's
        # frame 6340 (out/comet). Palette row 6, so 96 + colour, 0 = not plotted
        def ctile(n):
            a = 0x226B + (n - 17) * 32
            b = rom[a:a + 32]
            assert len(b) == 32, 'the ROM is short: OBJ tile %d' % n
            return [[(((b[2 * y] >> (7 - x)) & 1) | (((b[2 * y + 1] >> (7 - x)) & 1) << 1)
                     | (((b[16 + 2 * y] >> (7 - x)) & 1) << 2) | (((b[16 + 2 * y + 1] >> (7 - x)) & 1) << 3))
                     for x in range(8)] for y in range(8)]
        f.write('const unsigned char g_map_comet[512] = {   /* 2 frames of 16 x 16, a row a 16 */\n')
        for tl, tr, bl, br in ((17, 18, 19, 20), (21, 22, 23, 24)):
            for crow in [ctile(tl)[r] + ctile(tr)[r] for r in range(8)] + \
                        [ctile(bl)[r] + ctile(br)[r] for r in range(8)]:
                f.write('\t' + ', '.join('%d' % (OBJ_PAL + c if c else 0) for c in crow) + ',\n')
        f.write('};\n')
        # the icons' pixels, a bit each (row = screen line - 15, 32 bytes a row, bit 7 the leftmost):
        # the icons are on BG1 with the planets, in front of the dots (OBJ priority 0 in mode 3), so
        # the engine draws the dots under them (2026-12-09: the arrow's last row lay over an icon)
        f.write('const unsigned char g_map_iconmask[%d] = {\n' % (H5 * W5 // 8))
        for y in range(H5):
            f.write('\t' + ', '.join('%d' % sum(iconmask[y][b * 8 + k] << (7 - k) for k in range(8))
                                      for b in range(W5 // 8)) + ',\n')
        f.write('};\n')
        f.write('const unsigned char g_map_route[256] = {   /* dots: 2, 3, 4, 4 flipped */\n')
        for n, flip in ((2, 0), (3, 0), (4, 0), (4, 1)):
            t = ctile(n)
            for crow in (t if not flip else [[r[7 - x] for x in range(8)] for r in t]):
                f.write('\t' + ', '.join('%d' % (OBJ_PAL + c if c else 0) for c in crow) + ',\n')
        f.write('};\n')
        # IRQ.ASM:596-613, OAM 4..7. Pack each 16-pixel row into four plane words
        # so the VBL only copies the visible part of each attached sprite row.
        f.write('const unsigned short g_map_ship[192] = {\n')
        for first in (5, 13, 9):  # diagonal, horizontal, vertical (route dot order)
            tiles = [ctile(first + i) for i in range(4)]
            for y in range(16):
                left = 2 * (y // 8)
                row = tiles[left][y % 8] + tiles[left + 1][y % 8]
                words = [sum(((c >> plane) & 1) << (15 - x) for x, c in enumerate(row))
                         for plane in range(4)]
                f.write('\t' + ', '.join(str(w) for w in words) + ',\n')
        f.write('};\n')
        # the glyphs drawroutename writes (src/mapname.c): 8 rows of 8 indices each, 96 + the
        # CHR's 4-bit colour (palette row 6, as the icons), 0 = not plotted
        def glyph(t):
            g = []
            for y in range(8):
                grow = []
                for x in range(8):
                    c = ((chr_[t * 32 + y * 2] >> (7 - x)) & 1) | (((chr_[t * 32 + y * 2 + 1] >> (7 - x)) & 1) << 1) \
                        | (((chr_[t * 32 + 16 + y * 2] >> (7 - x)) & 1) << 2) \
                        | (((chr_[t * 32 + 16 + y * 2 + 1] >> (7 - x)) & 1) << 3)
                    grow.append(ICON_PAL + c if c else 0)
                g += grow
            return g
        tiles = [DIGIT_TILE + d for d in range(10)]
        for base in NAME_TILE:
            tiles += [base + i for i in range(6)]
        tiles.append(CREDIT_TILE)
        f.write('/* 29 glyphs of 8 x 8: the digits 0..9, "normal"/"easy"/"hard" (six tiles each), a '
                'credit icon */\n')
        f.write('const unsigned char g_map_glyphs[%d] = {\n' % (len(tiles) * 64))
        for t in tiles:
            g = glyph(t)
            for i in range(0, 64, 8):
                f.write('\t' + ', '.join('%d' % v for v in g[i:i + 8]) + ',\n')
        f.write('};\n')
        # the briefing's two texts (src/main.c, PLANETS.ASM showplanetname :3256, pepperspeaking
        # :3208): the planets' titles as message ids and route 1's start node, whose byte 3 is the
        # planet (currentplanet) and byte 7 the briefing's message (peppermsg)
        f.write('const unsigned char g_map_planetnames[17] = { %s };\n'
                % ', '.join('%d' % b for b in rom[PLANETNAMES:PLANETNAMES + 17]))
        f.write('const unsigned char g_map_route1_start[9] = { %s };\n'
                % ', '.join('%d' % b for b in rom[ROUTE1_START:ROUTE1_START + 9]))
        # route 1's second node: what the map after course 1 needs (the Asteroid's briefing)
        f.write('const unsigned char g_map_route1_next[9] = { %s };\n'
                % ', '.join('%d' % b for b in rom[ROUTE1_NEXT:ROUTE1_NEXT + 9]))
        assert rom[ROUTE1_START + 3] == 0 and rom[ROUTE1_START + 7] == 88, 'route 1 node 0'
        assert rom[ROUTE1_NEXT + 3] == 2 and rom[ROUTE1_NEXT + 7] == 89, 'route 1 node 1'
        # every planet's box (planetpos x, y) and its id (bit 7: a sphere, src/sphere.c)
        f.write('const unsigned char g_map_planetpos[34] = { %s };\n'
                % ', '.join('%d' % v for p in range(17)
                            for v in (rom[PLANETPOS + 4 * p + 2], rom[PLANETPOS + 4 * p + 3])))
        f.write('const unsigned char g_map_planetsprs[17] = { %s };\n'
                % ', '.join('%d' % rom[PLANETSPRS + 2 * p] for p in range(17)))
        # the map's nodes, one row a node: dot x, dot y, planet, message, route (main.c's MAP, MAPn
        # and MAPab). A dot at (0,0) is a node the map lays no dot for (the Venoms)
        f.write('/* nodes: dot x, dot y, planet, message, route */\n')
        nnodes = sum(len(r) for r in ROUTE_NODES) + 1        # + the black hole's branch node
        f.write('const unsigned char g_map_nodes[%d] = {\n' % (5 * nnodes))
        n = 0
        for ri, route in enumerate(ROUTE_NODES):
            for off in route:
                rec = rom[off:off + 9]
                assert rec[0] == 3 and rec[3] < 17 and 85 <= rec[7] <= 125, hex(off)
                f.write('\t%d, %d, %d, %d, %d,   /* route %d node %d */\n'
                        % (rec[1] * 8, rec[2] * 8, rec[3], rec[7], ri, ri, n))
                n += 1
        # the black hole: a node a PATHCHOICE reaches (routes+6), planet 10, message 113, and its
        # own path goes on to Venom 1; it lays no dot of its own, so the leg to it draws the dots
        # of the node it is reached from
        bh = rom[BLACKHOLE:BLACKHOLE + 9]
        assert bh[0] == 3 and bh[3] == 10 and bh[7] == 113, bh.hex()
        f.write('\t%d, %d, %d, %d, %d,   /* the black hole, the last node */\n'
                % (bh[1] * 8, bh[2] * 8, bh[3], bh[7], 0))
        n += 1
        f.write('};\n')
        # the dots of every node's own commands (the walk above): g_map_nodedots[2 * node] = the
        # first, [2 * node + 1] = how many
        nodedots = []
        flat = []
        way = []
        n = 0
        for ri, route in enumerate(ROUTE_NODES):
            walk = walk_path(rom, ri)[:len(route)]   # the endgame's own paths come after
            assert [w[0] for w in walk] == list(route), (ri, [hex(w[0]) for w in walk])
            for node_off, dots in walk:
                node_i = n
                nudges = DOT_NUDGE.get(node_i, {})
                fixed = []
                tiles_fix = DOT_TILE.get(node_i, {})
                for di, (x, y, tile, wx, wy) in enumerate(dots):
                    dx, dy = nudges.get(di, (0, 0))
                    fixed.append((x + dx, y + dy, tiles_fix.get(di, tile)))
                    way.append((wx, wy))   # the ship's target after this dot (unnudged: the ROM's)
                nodedots.append((len(flat), len(fixed)))
                flat += fixed
                n += 1
        # the *travelled* dots of every node: the route's nodes up to and including it, which is
        # what the original draws (its walk goes through `stage` nodes, each laying its own dots)
        travel = []
        for ri, route in enumerate(ROUTE_NODES):
            base = sum(len(ROUTE_NODES[j]) for j in range(ri))
            first = nodedots[base][0]   # the route's own dots start at its first node's, not at 0
            acc = 0                     # each route counts its own stages from its first node
            for k in range(len(route)):
                acc += nodedots[base + k][1]
                travel.append((first, acc))
        travel.append((len(flat), 0))   # the black hole lays none
        f.write('const unsigned short g_map_travel[%d] = { %s };   /* a node: the travelled dots so far */\n'
                % (2 * len(travel), ', '.join('%d, %d' % t for t in travel)))
        nodedots.append((len(flat), 0))          # the black hole
        f.write('const unsigned short g_map_nodedots[%d] = { %s };   /* a node: the first dot, how many */\n'
                % (2 * len(nodedots), ', '.join('%d' % v for nd in nodedots for v in nd)))
        f.write('const unsigned char g_map_legdots[%d] = {\n' % (3 * len(flat)))
        for i in range(0, len(flat), 6):
            f.write('\t' + ', '.join('%d, %d, %d' % d for d in flat[i:i + 6]) + ',\n')
        f.write('};\n')
        # the ship's trip (moveshipalongpath, PLANETS.ASM:1225-1310): after each dot of the node it
        # leaves, the ship goes to the walk's position after that dot's command, less (16, 8);
        # then to the reached planet's endplanetpos. It starts on startplanetpos
        f.write('const unsigned char g_map_legway[%d] = { %s };   /* per dot: x, y after its command */\n'
                % (2 * len(way), ', '.join('%d, %d' % w for w in way)))
        sp = [(rom[STARTPLANETPOS + 2 * p], rom[STARTPLANETPOS + 2 * p + 1]) for p in range(17)]
        ep = [(rom[ENDPLANETPOS + 2 * p], rom[ENDPLANETPOS + 2 * p + 1]) for p in range(17)]
        # the source's listing: startplanetpos 2 = $08,$11; endplanetpos 6 = $10,$0d, 16 = $12,$16
        assert sp[2] == (8 * 8, 0x11 * 8) and ep[6] == (0x10 * 8, 0x0d * 8) and ep[16] == (0x12 * 8, 0x16 * 8), (sp, ep)
        f.write('const unsigned char g_map_startpos[34] = { %s };   /* startplanetpos: x, y */\n'
                % ', '.join('%d, %d' % v for v in sp))
        f.write('const unsigned char g_map_endpos[34] = { %s };   /* endplanetpos: x, y */\n'
                % ', '.join('%d, %d' % v for v in ep))
        f.write('/* the sphere slot of each planet (0..4), 255 when it is not a sphere */\n')
        f.write('const unsigned char g_map_sphereslot[17] = { %s };\n'
                % ', '.join('%d' % sl for sl in sphereslot))
        # the planets' own icons (the briefing's planet when it is not a sphere), 96 + colour,
        # 0 = not plotted
        f.write('const unsigned char g_map_icons[%d] = {\n' % (17 * 1024))
        for p in range(17):
            ic = planet_icon(rom, p)
            for i in range(0, 1024, 32):
                f.write('\t' + ', '.join('%d' % v for v in ic[i:i + 32]) + ',\n')
        f.write('};\n')
        # the briefing's portraits, in the picture's coordinates (the content centred as above):
        # two boxes, x, row, w, h each, then their pixels a byte (96 + the 4-bit colour, 0 = the
        # backdrop, black by then) -- src/main.c draws them under the same fade as the entries
        # they use (the oracle's pepperfade, IRQ.ASM:368-382)
        f.write('const unsigned short g_map_brief[8] = { %s };   /* x, row, w, h: Pepper, Fox */\n'
                % ', '.join('%d' % v for bx0, by0, bw, bh in bboxes
                            for v in (bx0 + (PW - W5) // 2, by0 - 15 + (PH - H5) // 2, bw, bh)))
        f.write('const unsigned char g_map_brief_px[%d] = {\n' % len(bpix))
        for i in range(0, len(bpix), 32):
            f.write('\t' + ', '.join('%d' % v for v in bpix[i:i + 32]) + ',\n')
        f.write('};\n')
        # m_uvtab, the renderer's tangent table (src/sphere.c)
        uv = [rom[M_UVTAB + 2 * i] | rom[M_UVTAB + 2 * i + 1] << 8 for i in range(2048)]
        f.write('const unsigned short g_map_uvtab[2048] = {\n')
        for i in range(0, 2048, 16):
            f.write('\t' + ', '.join('%d' % v for v in uv[i:i + 16]) + ',\n')
        f.write('};\n')

    if png_path:
        def chunk(t, d):
            return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xFFFFFFFF)
        raw = b''
        for y in range(PH):
            line = b''
            for x in range(PW):
                v = 0
                for p in range(8):
                    if planes[p * row * PH + y * row + x // 8] >> (7 - (x & 7)) & 1:
                        v |= 1 << p
                c = pal[v]
                line += bytes((c >> 16 & 255, c >> 8 & 255, c & 255))
            raw += b'\0' + line
        open(png_path, 'wb').write(b'\x89PNG\r\n\x1a\n'
                                  + chunk(b'IHDR', struct.pack('>IIBBBBB', PW, PH, 8, 2, 0, 0, 0))
                                  + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))
    used = sorted({v for y in range(H5) for v in idx[y] if v})
    print('%s: %d bytes of 8 planes, %d icons, %d colours (%d..%d), 256 of palette; the briefing\'s '
          'portraits %s, %d bytes' % (c_path, len(planes), icons, len(used), used[0], used[-1],
                                      [b[2:4] for b in bboxes], len(bpix)))


if __name__ == '__main__':
    argv = [a for i, a in enumerate(sys.argv[1:]) if not (i and sys.argv[i] == '--check')]
    cd = sys.argv[sys.argv.index('--check') + 1] if '--check' in sys.argv else None
    if len(argv) < 2:
        sys.exit(__doc__)
    main(argv[0], argv[1], argv[2] if len(argv) > 2 else None, cd)
