#!/usr/bin/env python3
"""tools/sfdata/colldata.py — the collision data of shapes (milestone 3 step 5), from the ROM:
used by tools/sfdata/stagepack.py (the archive's collision section, src/game/sfs.h) and
tools/oracle/coll_ref.py.

  shape header (bank 0 at shape & $7FFF, SF/INC/SHMACS.INC): +8 sh_radius, the collision box
  list (a bank $7E address), +10 / +12 / +14 sh_xmax / ymax / zmax
  box (SF/INC/SHMACS.INC colbox, 18 bytes in the retail ROM): next, frame, xoff, yoff, zoff,
  rot | scale, xmax, ymax, zmax, flagset, flagclr; an animated box (frame n) is followed by its
  other n - 1 frames. The lists live in a RAM copy: WRAM $4E99-$857F = ROM file offset $11D06
  (measured on all 409 full WRAM dumps of the oracle).
  SHIP_SHAPES: the player's four shapes (whole, left wing broken, right, both), ROM file offset
  $300D5 for the normal ship (setcurrpshape, select_ship_l; found by $D320 / $D374).
Data derived from the ROM: whatever is written from it goes in out/."""

BOX_RAM_LO, BOX_RAM_HI, BOX_ROM = 0x4E99, 0x8580, 0x11D06
CB_SIZE = 18
SHIP_SHAPES = 0x300D5


def s16(b, i):
    return int.from_bytes(b[i:i + 2], 'little', signed=True)


def u16(b, i):
    return int.from_bytes(b[i:i + 2], 'little')


class CollData:
    """shapes: {shape: [xmax, ymax, zmax, first box index or -1]}; boxes: [[next, frame, rot,
    xoff, yoff, zoff, xmax, ymax, zmax, flagset]]"""

    def __init__(self, rom):
        self.rom = rom[512:] if len(rom) % 1024 == 512 else rom
        self.shapes, self.boxes, self.box_ix = {}, [], {}

    def ship(self):
        return [u16(self.rom, SHIP_SHAPES + 2 * i) for i in range(4)]

    def _rec(self, p):
        assert BOX_RAM_LO <= p and p + CB_SIZE <= BOX_RAM_HI, hex(p)
        o = BOX_ROM + p - BOX_RAM_LO
        return self.rom[o:o + CB_SIZE]

    def _chain(self, p):
        if p == 0:
            return -1
        if p in self.box_ix:
            return self.box_ix[p]
        nfr = max(self._rec(p)[2], 1)
        first = len(self.boxes)
        for k in range(nfr):
            self.box_ix[p + k * CB_SIZE] = first + k
            self.boxes.append(None)
        for k in range(nfr):
            r = self._rec(p + k * CB_SIZE)
            self.boxes[first + k] = [u16(r, 0), r[2], r[9], s16(r, 3), s16(r, 5), s16(r, 7),
                                     s16(r, 10), s16(r, 12), s16(r, 14), r[16]]
        for k in range(nfr):
            self.boxes[first + k][0] = self._chain(self.boxes[first + k][0])
        return first

    def shape(self, sh):
        if sh not in self.shapes:
            o = sh & 0x7FFF
            h = self.rom[o:o + 16]
            self.shapes[sh] = [s16(h, 10), s16(h, 12), s16(h, 14), self._chain(u16(h, 8))]
        return self.shapes[sh]
