#!/usr/bin/env python3
"""tools/sfdata/stars.py ROM OUT.c — course 1-2's star field (the asteroid belt's background).

The original (SF/ASM/BGS.ASM bg_1_2_1: bg2chr stars / bg2scr stars) puts two decompressed blobs
into VRAM: the tiles at word $5C00 (176 tiles, 32 bytes each) and the 64x64 tilemap at word
$7000, the map's tile numbers being the tiles' index + 192 (the tile base). Both blobs are in the
ROM (LoROM file offsets):

  tiles  the blob ending at $AA408 (5,632 bytes): byte-identical to the oracle's VRAM at $5C00
         (compared with the clear run's f3000 dump, 5,632 of 5,632 bytes)
  map    the blob ending at $B3944 (8,192 bytes = 64x64 entries): with +192 on every tile number it
         equals the oracle's VRAM map at $7000, 4,096 of 4,096 words (2026-12-13; the address the
         docs had, $B6D34, decompresses to a tile sheet, not to this map)

The palette (CGRAM row 0 of the same dump: a grey ramp, white and a gold pair) is not a raw table
in the ROM - the palette macro copies bgstarspac and the game rewrites it - so the pixels keep the
SNES palette index here and the engine chooses the strip's three PF2 colours.

The field is 512x512 pixels (64x64 tiles). The data contains its lit pixels: x, y (u16, little
endian) and the palette index, 5 bytes each. The engine selects and repeats a 128x192 window.

usage: stars.py ROM OUT.c
"""
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sf_decrunch import decrunch

TILES_END = 0xAA408          # the compressed tile blob's end (LoROM file offset)
MAP_END = 0xB3944            # the compressed map blob's end
W = H = 512


def main(rom_path, out_path):
    rom = open(rom_path, 'rb').read()
    tiles = bytes(decrunch(rom, TILES_END)[0])
    tmap = bytes(decrunch(rom, MAP_END)[0])
    assert len(tiles) == 5632, len(tiles)
    assert len(tmap) == 8192, len(tmap)

    def word(i):
        return tmap[2 * i] | tmap[2 * i + 1] << 8

    pix = []
    for ty in range(64):
        for tx in range(64):
            scr = (1 if tx >= 32 else 0) + (2 if ty >= 32 else 0)
            e = word(scr * 1024 + (ty & 31) * 32 + (tx & 31))   # a 32x32 screen = 1024 words
            t = e & 0x3FF                  # the map's tile numbers index the tile blob from 0
            if (t + 1) * 32 > len(tiles):
                continue
            base = t * 32
            for y in range(8):
                px = 7 - y if e & 0x8000 else y
                lo = tiles[base + px * 2] | tiles[base + px * 2 + 1] << 8
                hi = tiles[base + 16 + px * 2] | tiles[base + 16 + px * 2 + 1] << 8
                for x in range(8):
                    b = 7 - (7 - x if e & 0x4000 else x)
                    c = ((lo >> b) & 1) | (((lo >> (8 + b)) & 1) << 1) | (((hi >> b) & 1) << 2) \
                        | (((hi >> (8 + b)) & 1) << 3)
                    if c and c != 4:       # 4 is the black the field's blank tiles are made of
                        pix.append((tx * 8 + x, ty * 8 + y, c))

    with open(out_path, 'w') as f:
        f.write('/* stars12_data.c - course 1-2\'s star field from the ROM (tools/sfdata/stars.py).\n'
                '   NOT in git: ROM-derived data. %d lit pixels of the 512 x 512 field, x, y (u16)\n'
                '   and the SNES palette index. */\n' % len(pix))
        f.write('const unsigned long g_star12_n = %d;\n' % len(pix))
        f.write('const unsigned char g_star12_pix[] = {\n')
        for i in range(0, len(pix), 8):
            f.write('\t' + ' '.join('%d,%d,%d,' % (x & 0xFF, x >> 8, y & 0xFF) + '%d,%d,' % (y >> 8, c)
                                     for x, y, c in pix[i:i + 8]) + '\n')
        f.write('};\n')
    print('%s: %d lit pixels of %d x %d' % (out_path, len(pix), W, H))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
