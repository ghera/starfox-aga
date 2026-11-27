#!/usr/bin/env python3
"""tools/sfdata/sf_decrunch.py — the game's decompressor (SF/MARIO/MDECRU.MC mdecrunch, run on
the Super FX: the backgrounds' tiles and maps, `inccru` in SF/BANK/INCBINS.ASM).

The compressed data is read backwards from its end (the label after the incbin): the last 4
bytes are the decompressed length (big-endian, the low 16 bits used), the 4 before them the last,
partial 32-bit word of bits. Bits are taken from the least significant end of each big-endian
word; when only the marker bit is left the previous word is loaded with a new marker on top. A
field of n bits is read most significant bit first. The output is written from its end:
  loop: raw code, 3 bits: 0 none; 1-6 that many bytes; 7 then 1 bit: 0 -> 4 bits + 7, 1 -> 10
        bits (0 -> 18 bits); the raw bytes, 8 bits each;
        when the output is complete, stop;
        back-reference: run code 2 bits: 0 run 2; 1 run 3; 2 run 4; 3 then 2 bits: 3 -> 8 bits,
        2 -> 2 bits + 7, else that + 5; distance: run 2 -> 8 bits; run 3 -> 1 bit (1: 8 bits,
        0: 14 bits); longer -> 1 bit (0: 16 bits; 1: 1 bit, 1: 8 bits, 0: 12 bits); the bytes
        copied from distance ahead in the output.
(The same format as the compressor in ultrastarfox's TOOLS/cru_src.)

  sf_decrunch.py FILE.ccr OUT          the whole file
  sf_decrunch.py ROM END OUT           compressed data ending at ROM offset END (hex, file offset)"""
import sys


def decrunch(data, end=None):
    """data: bytes holding the compressed block that ends at `end` (default: len(data))"""
    if end is None:
        end = len(data)
    length = data[end - 2] << 8 | data[end - 1]
    pos = end - 4
    d0 = int.from_bytes(data[pos - 4:pos], 'big')
    pos -= 4
    out = bytearray(length)
    dest = length

    def bit():
        nonlocal d0, pos
        c = d0 & 1
        d0 >>= 1
        if d0 == 0:
            pos -= 4
            w = int.from_bytes(data[pos:pos + 4], 'big')
            c = w & 1
            d0 = (w >> 1) | 0x80000000
        return c

    def bits(n):
        v = 0
        for _ in range(n):
            v = v << 1 | bit()
        return v

    while True:
        r = bits(3)
        if r == 7:
            if bit():
                r = bits(10)
                if r == 0:
                    r = bits(18)
            else:
                r = bits(4) + 7
        for _ in range(r):
            dest -= 1
            out[dest] = bits(8)
        if dest == 0:
            break
        c = bits(2)
        if c == 0:
            run, nb = 2, 8
        elif c == 1:
            run = 3
            nb = 8 if bit() else 14
        else:
            if c == 2:
                run = 4
            else:
                c2 = bits(2)
                run = bits(8) if c2 == 3 else (bits(2) + 7 if c2 == 2 else c2 + 5)
            nb = 16 if not bit() else (8 if bit() else 12)
        off = bits(nb)
        for _ in range(run):
            dest -= 1
            out[dest] = out[dest + off]
        if dest <= 0:
            break
    return bytes(out), pos


if __name__ == '__main__':
    if len(sys.argv) == 3:
        out, _ = decrunch(open(sys.argv[1], 'rb').read())
        open(sys.argv[2], 'wb').write(out)
    else:
        rom = open(sys.argv[1], 'rb').read()
        if len(rom) % 1024 == 512:
            rom = rom[512:]
        out, start = decrunch(rom, int(sys.argv[2], 16))
        open(sys.argv[3], 'wb').write(out)
        print('%d bytes from ROM %06X..%06X' % (len(out), start, int(sys.argv[2], 16)))
