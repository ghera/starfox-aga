#!/usr/bin/env python3
"""tools/sfdata/comms_render.py ROM [HUD_DATA.c]

The team message box drawn from the ROM (milestone 3 step 7), as the game draws it into the
Super FX bitmap (the pre-release source: ASM/CONTINUE.ASM friends_messages_l, MARIO/MTXTPRT.MC
mfprintstr / msprintstr, MARIO/MDSPRITE.MC mcopyface; CONFIG/GRAPHICS.INC positions; the retail
data found in the user's ROM, the same bytes as the pre-release files):
- the portraits ($17:B7A4, 18 frames of 640 bytes: 4 columns of 5 4bpp tiles, column after
  column, 32 x 40) at bitmap (48, 152): frames 0-4 the window opening, then two per friend (5 +
  2 * friend + mouth), 17 noise;
- the text of message n (the table at $01:FBD9: friend, sound, colour, the characters to a 0)
  in the font ($01:D90A: 140 widths then 24 bytes a glyph, 12 rows of 16 bits, the leftmost pixel
  the top bit; the translation table at $01:E6B6 from character $20): first the shadow in colour
  9 at (83, 170), then the text in its colour at (82, 169), 16 rows higher for three-line
  boxes; left-aligned, wrapped at the last space once the line is longer than 174 - x (the
  check before each character), 13 rows a line; translation 0 is a space of 5 pixels.
With HUD_DATA.c (tools/sfdata/hud_from_dump.py) it checks every captured box against every
frame and message: the ones drawn exactly, pixel for pixel."""
import sys, re

FACES, FONT, TRN, MSGS = 0x17B7A4, 0x01D90A, 0x01E6B6, 0x01FBD9
NGLYPH = 140


def off(a):
    return (a >> 16) * 0x8000 + (a & 0x7FFF)


class Comms:
    def __init__(self, rom):
        self.rom = rom

    def face(self, f):
        """32 x 40 indices of portrait frame f"""
        d = self.rom[off(FACES) + 640 * f:off(FACES) + 640 * (f + 1)]
        img = [[0] * 32 for _ in range(40)]
        for t in range(20):
            tx, ty = t // 5, t % 5
            for r in range(8):
                p0, p1, p2, p3 = d[t * 32 + 2 * r], d[t * 32 + 2 * r + 1], d[t * 32 + 16 + 2 * r], d[t * 32 + 17 + 2 * r]
                for c in range(8):
                    b = 7 - c
                    img[ty * 8 + r][tx * 8 + c] = ((p0 >> b) & 1) | (((p1 >> b) & 1) << 1) | (((p2 >> b) & 1) << 2) \
                        | (((p3 >> b) & 1) << 3)
        return img

    def message(self, n):
        """friend, sound, colour, the characters of message n (1 ..)"""
        t = off(MSGS) + 2 * (n - 1)
        p = off(0x010000 | self.rom[t] | self.rom[t + 1] << 8)
        friend, sound, colour = self.rom[p], self.rom[p + 1], self.rom[p + 2]
        s = []
        q = p + 3
        while self.rom[q]:
            s.append(self.rom[q])
            q += 1
        return friend, sound, colour, bytes(s)

    def trn(self, c):
        return self.rom[off(TRN) + c - 32]

    def width(self, t):
        return self.rom[off(FONT) + t]

    def text(self, chars, x0, y0, colour, clip, pix):
        """mprintstrin: the lines of chars into pix {(x, y): colour}"""
        i, y = 0, y0
        while i < len(chars):
            # mgetlinelen: the line from i, wrapped at the last space
            n, ln, last = 0, 0, None
            j = i
            while j < len(chars):
                if clip < ln:
                    if last is not None:
                        j, n = last
                    break
                c = chars[j]
                if c == 32:
                    last = (j + 1, n)
                t = self.trn(c)
                ln += self.width(t)
                n += 1
                j += 1
            x = x0
            for c in chars[i:i + n]:
                t = self.trn(c)
                if t == 0:
                    x += 5
                    continue
                w = self.width(t)
                g = off(FONT) + NGLYPH + 24 * t
                for r in range(12):
                    bits = self.rom[g + 2 * r] | self.rom[g + 2 * r + 1] << 8
                    for k in range(w):
                        if bits & (0x8000 >> k):
                            pix[(x + k, y + r)] = colour
                x += w
            i = j
            y += 13

    def box(self, frame, n, lines3=False):
        """the box's pixels in bitmap coordinates: the face, then shadow and text"""
        pix = {}
        f = self.face(frame)
        for y in range(40):
            for x in range(32):
                if f[y][x]:                     # colour 0 transparent
                    pix[(48 + x, 152 + y)] = f[y][x]
        if n:
            _, _, colour, chars = self.message(n)
            dy = -16 if lines3 else 0
            self.text(chars, 83, 170 + dy, 9, 174 + 1 - 83, pix)
            self.text(chars, 82, 169 + dy, colour, 174 - 82, pix)
        return pix


def captured(hud_c):
    s = open(hud_c).read()
    body = re.search(r'g_comms_rec\[\d+\]\[6\] = \{(.*?)\n\};', s, re.S).group(1)
    recs = [tuple(int(x, 16) for x in r) for r in re.findall(
        r'\{0x([0-9A-F]+),0x([0-9A-F]+),0x([0-9A-F]+),0x([0-9A-F]+),0x([0-9A-F]+),0x([0-9A-F]+)\}', body)]
    first = [int(x) for x in re.search(r'g_comms_first\[\d+\] = \{(.*?)\};', s, re.S).group(1).split(',')]
    out = []
    for i in range(len(first) - 1):
        pix = {}
        for r in recs[first[i]:first[i + 1]]:
            line, w, m = r[0] >> 8, r[0] & 255, r[1]
            for b in range(16):
                if m >> (15 - b) & 1:
                    pix[(w * 16 + b - 48, line - 9)] = sum(((r[2 + p] >> (15 - b)) & 1) << p for p in range(4))
        out.append(pix)
    return out


def main(rom_path, hud_c=None):
    rom = open(rom_path, 'rb').read()
    if len(rom) % 1024 == 512:
        rom = rom[512:]
    c = Comms(rom)
    for n in (1, 5, 25, 45):
        print(n, c.message(n))
    if not hud_c:
        return
    caps = captured(hud_c)
    ok = 0
    for k, cap in enumerate(caps):
        found = None
        for f in range(18):
            face = c.box(f, 0)
            if any(cap.get(p) != v for p, v in face.items()):
                continue
            if all(p in face for p in cap):     # the box alone (opening, closing)
                found = (f, 0)
                break
            for n in range(1, 120):
                try:
                    b = c.box(f, n)
                except IndexError:
                    break
                if b == cap:
                    found = (f, n)
                    break
            if found:
                break
        ok += found is not None
        print('captured %d: %s' % (k, 'frame %d message %d' % found if found else 'NOT FOUND'))
    print('%d of %d captured boxes drawn exactly' % (ok, len(caps)))


if __name__ == '__main__':
    main(*sys.argv[1:])
