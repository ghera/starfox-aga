#!/usr/bin/env python3
"""tools/sfdata/pathc.py ROM PC [PC...] — path compiler (first part: decoder).

A path is a byte stream at PATHS + pc (16-bit pc in the object record, set by
mapsetpath). Specification: the path interpreter of ../starfox-enhanced (src/simulation/path_vm.cpp,
read-only); retail addresses and numbering found again in the ROM bytes (USA v1.2):
- PATHS = $04:A413 (the retail getparam read $04:A414,X for the first operand); handler table $04:807C, 167 entries (opcodes 0..166);
- the retail has no p_msg2 (50 in the reference numbering): raw opcode < 50 -> same
  number, >= 50 -> reference number = raw + 1.
Lengths (including the opcode) from the advance() of the reference; 'j' = jumps (16-bit target
relative to PATHS). No ROM data in the repo: the output goes to out/."""
import sys

ROM = open(sys.argv[1], 'rb').read() if __name__ == '__main__' else None
PATHS = (0x04, 0xA413)          # LDA $04:A414,X reads the first operand (pc + 1): retail $04:A363+


def off(bank, addr):
    return (bank & 0x7F) * 0x8000 + (addr & 0x7FFF)


def lorom_add(bank, addr, delta):
    """PATHS + delta like the LoROM ROM: past $FFFF it moves on to the next bank"""
    lin = (bank & 0x7F) * 0x8000 + (addr - 0x8000) + delta
    return lin


def semantic(raw):
    return raw if raw < 50 else raw + 1


# reference number -> (name, length including the opcode, target offset or None)
OPS = {
    9: ('faceplayer', 1, None), 10: ('waitfaceplayer', 1, None),
    0: ('relplayer_on', 1, None), 1: ('relplayer_off', 1, None), 2: ('wait', 2, None),
    3: ('genvecs_on', 1, None), 4: ('genvecs_off', 1, None), 5: ('setvel', 2, None),
    6: ('loop', 4, 2), 7: ('addb', 3, None), 8: ('addw', 4, None), 11: ('achaseb', 3, None),
    12: ('achasew', 4, None), 13: ('waitachaseb', 3, None), 14: ('waitachasew', 4, None),
    15: ('end', 1, None), 16: ('setb', 3, None), 17: ('setw', 4, None), 18: ('findshape', 3, None),
    19: ('findnextshape', 3, None), 20: ('faceshape', 1, None), 21: ('remove', 1, None), 22: ('gotopos', 8, None), 25: ('immune', 1, None),
    24: ('kill', 1, None), 26: ('spaceship_on', 1, None), 27: ('spaceship_off', 1, None), 28: ('heli_on', 1, None),
    29: ('heli_off', 1, None), 30: ('distless', 5, 3), 31: ('shapedistless', 5, 3),
    32: ('goto', 3, 1), 33: ('igoto', 3, 1), 34: ('accel', 3, None), 37: ('initanim', 2, None),
    38: ('addanim', 3, None), 40: ('friend', 2, None), 41: ('link', 1, None),
    42: ('shapedead', 3, 1), 43: ('iflevel', 4, 2), 44: ('ifleft', 3, 1), 45: ('ifright', 3, 1),
    46: ('ifabove', 3, 1), 47: ('ifbelow', 3, 1), 48: ('notfriend', 4, 2), 49: ('msg', 2, None),
    50: ('msg2', 2, None), 51: ('damage', 1, None), 52: ('almostdead', 3, 1), 53: ('smoke_on', 1, None),
    54: ('smoke_off', 1, None), 55: ('randomgoto', 3, 1), 60: ('invincible_on', 1, None),
    61: ('invincible_off', 1, None), 62: ('playerdead', 3, 1), 66: ('zremove_on', 1, None),
    67: ('zremove_off', 1, None), 69: ('fire0', 1, None), 70: ('fire1', 1, None),
    71: ('fire2', 1, None), 72: ('fire3', 1, None), 73: ('fire4', 1, None), 74: ('fire5', 1, None),
    75: ('weapon', 2, None), 78: ('linkchild', 1, None), 81: ('ifflag', 3, 1),
    83: ('flagmother', 2, None), 86: ('do', 3, None), 87: ('next', 1, None), 88: ('inext', 1, None),
    91: ('invisible_on', 1, None), 92: ('invisible_off', 1, None), 93: ('always', 4, None),
    94: ('alwaysoff', 3, None), 95: ('force', 3, None), 111: ('collisions_on', 1, None),
    112: ('collisions_off', 1, None), 114: ('ifnot', 1, None), 115: ('particle', 1, None),
    116: ('shadow_on', 1, None), 117: ('shadow_off', 1, None), 118: ('sound1', 2, None),
    119: ('sound2', 2, None), 120: ('qspawn', 7, None), 122: ('ifbehind', 3, 1),
    137: ('msgmeter', 2, None), 148: ('removechild', 2, None), 153: ('set0b', 2, None),
    154: ('set0w', 2, None), 155: ('incb', 2, None), 156: ('incw', 2, None), 157: ('decb', 2, None),
    158: ('decw', 2, None), 159: ('addrotx', 2, None), 160: ('addroty', 2, None),
    96: ('sprite', 3, None),   # p_sprite colour, size (PATHS.ASM .sprite: s_sprite_obj, no wait; 2026-11-19)
    161: ('addrotz', 2, None), 162: ('addworldx', 2, None), 163: ('addworldy', 2, None),
    164: ('addworldz', 2, None), 165: ('addws', 3, None), 166: ('wait1', 1, None),
    167: ('score', 3, None),
    84: ('gosub', 3, 1), 85: ('return', 1, None), 89: ('break', 3, 1), 90: ('breakc', 1, None),
    97: ('setstrat', 4, None), 98: ('setvb', 3, None), 99: ('setvw', 3, None),
    100: ('setvb2', 3, None), 101: ('setvw2', 3, None), 102: ('addvb', 3, None),
    103: ('addvw', 3, None), 104: ('addvb2', 3, None), 105: ('addvw2', 3, None),
    106: ('negb', 3, None), 107: ('negw', 3, None), 108: ('setrandomb', 4, None),
    109: ('setrandomw', 5, None), 110: ('ifhitflag', 4, 2), 123: ('importb', 4, None),
    124: ('importw', 4, None), 125: ('exportb', 4, None), 126: ('exportw', 4, None),
    # the family and the tables (2026-11-18, src/game/path.c; retail = pre-release + 14, SF/PATH/
    # PATHS.ASM): childdead n, addr; flagchild n; unlinkchild n; indexb / indexw table24, idx, dst
    76: ('childdead', 4, 2), 79: ('flagchild', 2, None), 121: ('unlinkchild', 2, None),
    129: ('indexb', 8, None), 130: ('indexw', 8, None),
    127: ('div2b', 3, None), 128: ('div2w', 3, None), 131: ('pushb', 2, None),
    132: ('pushw', 2, None), 133: ('pullb', 2, None), 134: ('pullw', 2, None),
    138: ('doq', 2, None), 139: ('doalvarb', 2, None), 140: ('doalvarw', 2, None),
    141: ('gosubalvar', 2, None), 149: ('ifzerob', 4, 2), 150: ('ifzerow', 4, 2),
    151: ('ifnotzerob', 4, 2), 152: ('ifnotzerow', 4, 2), 63: ('spawn', 13, None),
    64: ('spawnlink', 13, None), 65: ('spawnchild', 14, None),
    56: ('ifsameb', 5, 3), 57: ('ifsamew', 6, 4), 58: ('ifbetweenb', 6, 4), 59: ('ifbetweenw', 8, 6),
    # not in the reference; name and operands from the path table of the assembly (read-only)
    135: ('withinrange', 5, 3),
    35: ('hitground', 5, 3), 36: ('hitwall', 5, 3), 113: ('start65816', 1, None),
}
STOP = ('end', 'remove', 'goto', 'igoto', 'return')
STOP = ('end', 'remove', 'goto', 'igoto', 'kill', 'break')


def r8(pc): return ROM[lorom_add(*PATHS, pc & 0xFFFF)]
def r16(pc): return r8(pc) | r8(pc + 1) << 8


def disasm(pc, limit=200):
    """linear disassembly up to end/remove/goto"""
    lines = []
    for _ in range(limit):
        raw = r8(pc)
        op = semantic(raw)
        if op not in OPS:
            lines.append('%5d  ?? raw %d (reference %d)' % (pc, raw, op))
            break
        name, n, tgt = OPS[op]
        args = ' '.join('%02x' % r8(pc + i) for i in range(1, n))
        extra = ' -> %d' % r16(pc + tgt) if tgt is not None else ''
        lines.append('%5d  %-14s %s%s' % (pc, name, args, extra))
        if name in STOP:
            break
        pc += n
    return lines


SINTAB = 0x0AD5     # $00:8AD5, 256 signed bytes + 64 of tail: cos(a) = SINTAB[a + 64]
# retail record (verified on the records of the trace): position +$0C/+$0E/+$10, rotations
# +$12/+$13/+$14, speed +$15 (signed byte), count/count1 +$0A/+$0B, wait and
# loop counters +$24/+$23, friend +$25, word speed components +$2F/+$31/+$33
X, Y, Z, RX, RY, RZ, VEL, COUNT, COUNT1 = 0x0C, 0x0E, 0x10, 0x12, 0x13, 0x14, 0x15, 0x0A, 0x0B
WAITC, LOOPC, FRIEND, VX, VY, VZ = 0x24, 0x23, 0x25, 0x2F, 0x31, 0x33


def s8(v): v &= 0xFF; return v - 0x100 if v & 0x80 else v
def s16(v): v &= 0xFFFF; return v - 0x10000 if v & 0x8000 else v
def sin8(a): return s8(ROM[SINTAB + (a & 0xFF)])
def cos8(a): return s8(ROM[SINTAB + (a & 0xFF) + 64])


def mul8(a, b):
    """the game 8x8 product: (2|a| * |b|) >> 8 truncated to 8 bits, sign separate"""
    r = ((((abs(a) << 1) & 0xFF) * abs(b)) >> 8) & 0xFF
    return s8(-r if (a < 0) != (b < 0) else r)


class PathObj:
    """an object moved by a path: 54-byte record + stack and flags of the interpreter"""

    def __init__(self, x, y, z, pc):
        # path variables: offset < $36 = record; beyond (e.g. $B2, $B4) = extended area
        # of the object (not verified where it is in WRAM): here just extra space
        self.r = bytearray(0x102)
        self.ww(X, x); self.ww(Y, y); self.ww(Z, z)
        self.pc = pc
        self.stack, self.ifnot = [], False
        self.relplayer = self.genvecs = self.heli = self.spaceship = False
        self.removed = False
        self.events = []

    def rb(self, o): return self.r[o]
    def wb(self, o, v): self.r[o] = v & 0xFF
    def rw(self, o): return self.r[o] | self.r[o + 1] << 8
    def ww(self, o, v): self.r[o] = v & 0xFF; self.r[o + 1] = (v >> 8) & 0xFF
    def pos(self): return s16(self.rw(X)), s16(self.rw(Y)), s16(self.rw(Z))

    def genvectors(self):
        v = s8(self.rb(VEL))
        if self.heli:
            a = (1 - self.rb(RY)) & 0xFF
            self.ww(VX, mul8(v, sin8(a))); self.ww(VZ, mul8(v, cos8(a)))
            return
        pitch = (-self.rb(RX)) & 0xFF
        # sign of x: sin(-ry), like the renderer rotations (rot(-a)). Verified on the ACA1
        # of course 1 (path 17272, ry from setroty: x -28 per tick); the D33C have ry 0 and did
        # not tell them apart
        x, z = mul8(v, sin8(-self.rb(RY))), mul8(v, cos8(self.rb(RY)))
        self.ww(VX, mul8(x, cos8(pitch))); self.ww(VZ, mul8(z, cos8(pitch)))
        # sign of y: verified on the trace (D33C with rx $28, speed 40: y +32 per tick); the
        # reading of the reference, sin(-rx), gives -32
        self.ww(VY, mul8(v, sin8(self.rb(RX))))

    def move(self, view_dz):
        c1 = self.rb(COUNT1)
        if c1:
            tgt, cur = self.rb(COUNT), self.rb(VEL)
            d = s8(tgt - cur)
            nxt = cur
            if d > 0:
                nxt = (cur + c1) & 0xFF
                if s8(tgt - nxt) <= 0: nxt = tgt; self.wb(COUNT1, 0)
            elif d < 0:
                nxt = (cur - c1) & 0xFF
                if s8(tgt - nxt) >= 0: nxt = tgt; self.wb(COUNT1, 0)
            else:
                self.wb(COUNT1, 0)
            self.wb(VEL, nxt)
            if not self.genvecs: self.genvectors()
        if self.spaceship:
            self.wb(RY, self.rb(RY) + int(s8(self.rb(RZ)) / 4))
        if self.heli:
            self.wb(VEL, self.rb(RX))
            if not self.genvecs: self.genvectors()
        if self.relplayer:
            self.ww(Z, self.rw(Z) + view_dz)
        if self.genvecs: self.genvectors()
        for p, v in ((X, VX), (Y, VY), (Z, VZ)):
            self.ww(p, self.rw(p) + s16(self.rw(v)))

    def chase(self, cur, tgt, word):
        d = s16(tgt - cur) if word else s8(tgt - cur)
        if d == 0: return cur
        step = max(1, int(d / 8)) if d > 0 else min(-1, int(d / 8))
        return (cur + step) & (0xFFFF if word else 0xFF)

    def tick(self, t, player_z, view_dz):
        """one path tick: instructions until one yields, then the movement"""
        for _ in range(10000):
            pc = self.pc
            op = semantic(r8(pc))
            name = OPS.get(op, ('?%d' % op,))[0]
            a1, w1 = r8(pc + 1), r16(pc + 1)

            def adv(n): self.pc = (pc + n) & 0xFFFF

            def cond(c):
                if self.ifnot: c = not c; self.ifnot = False
                return c
            if op == 0: self.relplayer = True; adv(1)
            elif op == 1: self.relplayer = False; adv(1)
            elif op == 2:
                if self.rb(WAITC) == a1: self.wb(WAITC, 0); adv(2)
                else: self.wb(WAITC, self.rb(WAITC) + 1); self.move(view_dz); return
            elif op == 3: self.genvecs = True; adv(1)
            elif op == 4: self.genvecs = False; adv(1)
            elif op == 5:
                self.wb(VEL, a1)
                if not self.genvecs: self.genvectors()
                adv(2)
            elif op == 6:
                if self.rb(LOOPC) == a1: self.wb(LOOPC, 0); adv(4)
                else: self.wb(LOOPC, self.rb(LOOPC) + 1); self.pc = r16(pc + 2); self.move(view_dz); return
            elif op == 7: self.wb(a1, self.rb(a1) + r8(pc + 2)); adv(3)
            elif op == 8: self.ww(a1, self.rw(a1) + r16(pc + 2)); adv(4)
            elif op == 13:
                # retail waitachase: if the variable is already at the target continue, otherwise
                # one step and yield (trace, D33C: rx reaches 0 at tick 739 with the pc still on the
                # waitachase, which passes at tick 740)
                o = r8(pc + 2)
                if self.rb(o) == a1: adv(3)
                else: self.wb(o, self.chase(self.rb(o), a1, False)); self.move(view_dz); return
            elif op == 11:
                o = r8(pc + 2); self.wb(o, self.chase(self.rb(o), a1, False)); adv(3)
            elif op in (12, 14):
                o = r8(pc + 3); n = self.chase(self.rw(o), w1, True); self.ww(o, n)
                if op == 14 and n != w1: self.move(view_dz); return
                adv(4)
            elif op == 15: self.events.append((t, 'end')); self.move(view_dz); return
            elif op == 21:
                # remove: the object ends (it is taken out of the pool); no movement
                self.events.append((t, 'remove')); self.removed = True; return
            elif op == 16: self.wb(r8(pc + 2), a1); adv(3)
            elif op == 17: self.ww(r8(pc + 3), w1); adv(4)
            elif op == 30:
                if cond(abs(s16(self.rw(Z) - player_z)) < w1): self.pc = r16(pc + 3)
                else: adv(5)
            elif op == 32:
                # retail goto: jumps and yields the tick; igoto (33) jumps and continues. Trace, D33C:
                # loop distless / addworldz -10 / goto with the pc on the distless at every tick and a single
                # -10 per tick in the recorded steps (the reference yields on neither of the two)
                self.pc = w1; self.move(view_dz); return
            elif op == 33: self.pc = w1
            elif op == 34: self.wb(COUNT, a1); self.wb(COUNT1, r8(pc + 2)); adv(3)
            elif op == 40: self.wb(FRIEND, a1); adv(2)
            elif op == 48:
                # notfriend: in the retail it depends on the other objects (the reading of the reference,
                # "jump if my friend != X", would remove the D33C that the game keeps): runtime
                # decision, here without a jump and recorded
                self.events.append((t, 'notfriend? %02x' % a1)); self.ifnot = False; adv(4)
            elif op in (49, 50, 51, 137, 118, 119, 75, 125, 126, 93, 94, 95, 111, 112, 66, 67, 25,
                        53, 54, 60, 61, 116, 117, 91, 92, 120, 69, 70, 71, 72, 73, 74):
                # events without effect on the movement (messages, sounds, collisions, weapons,
                # triggers, export, child spawns, fire): recorded and skipped
                self.events.append((t, name)); adv(OPS[op][1])
            elif op == 55:
                # randomgoto: jumps with the game random generator (game state): runtime,
                # here without a jump and recorded
                self.events.append((t, 'randomgoto?')); adv(3)
            elif op == 31:
                # shapedistless d, target: z distance from the object found by findshape
                # (state of another object): runtime, here without a jump and recorded
                self.events.append((t, 'shapedistless?')); adv(5)
            elif op == 84: self.stack.append(pc); self.pc = w1
            elif op == 85: self.pc = (self.stack.pop() + 3) & 0xFFFF
            elif op == 86: self.stack += [(pc + 3) & 0xFFFF, w1]; adv(3)
            elif op == 138: self.stack += [(pc + 2) & 0xFFFF, a1]; adv(2)
            elif op in (87, 88):
                cnt = self.stack.pop() - 1; body = self.stack.pop()
                if cnt == 0: adv(1); continue
                self.stack += [body, cnt]; self.pc = body
                if op == 87: self.move(view_dz); return
            elif op in (98, 99, 100, 101, 102, 103, 104, 105):
                dst, src = a1, r8(pc + 2)
                sv = self.rw(src) if op in (99, 100, 103, 104) else self.rb(src)
                dw = op in (100, 101, 104, 105)
                if dw and op in (101, 105):
                    # byte into word: signed (trace, D33C: x 0 + $FE = -2, not 254)
                    sv = s8(sv)
                if op <= 101: (self.ww if dw else self.wb)(dst, sv)
                else: (self.ww if dw else self.wb)(dst, (self.rw(dst) if dw else self.rb(dst)) + sv)
                adv(3)
            elif op == 114: self.ifnot = True; adv(1)
            elif op in (123, 124):
                # import: object variable <- global RAM (operands: variable, 16-bit address
                # in bank $7E). Game state: here 0, recorded. The variables of the BD40
                # (path 88/98) read $7E:F0EB, outside the trace ($0000-$1FFF)
                self.events.append((t, 'import $%04X' % r16(pc + 2)))
                (self.wb if op == 123 else self.ww)(a1, 0); adv(4)
            elif op in (56, 57):
                # ifsame: jumps if the variable equals the value (byte: var, v, target; word:
                # var, v16, target)
                v = self.rb(a1) if op == 56 else self.rw(a1)
                k = r8(pc + 2) if op == 56 else r16(pc + 2)
                if cond(v == k): self.pc = r16(pc + (3 if op == 56 else 4))
                else: adv(5 if op == 56 else 6)
            elif op == 122:
                # ifbehind: jumps if the player is at the same z or beyond (16-bit difference:
                # the z values wrap around)
                if s16(player_z - self.rw(Z)) >= 0: self.pc = w1
                else: adv(3)
            elif op in (44, 45, 46, 47):
                # ifleft/ifright/ifabove/ifbelow: they need the player x and y (not in the
                # simulator): runtime decision, here without a jump and recorded
                self.events.append((t, '%s?' % name)); adv(3)
            elif op == 113:
                # inline 65816 code in the path: it ends with LDA #after ; RTL (A9 lo hi 6B) where
                # 'after' is the offset of the following byte (P_END65816 macro of the assembly, verified
                # on path 15079). Game code: the exit that continues is taken and recorded
                q, exits = pc + 1, []
                while q < pc + 2048:
                    if r8(q) == 0xA9 and r8(q + 3) == 0x6B:
                        exits.append(r16(q + 1))
                        if r16(q + 1) == (q + 4) & 0xFFFF:
                            break
                    q += 1
                else:
                    raise NotImplementedError('inline code without end at pc %d' % pc)
                self.events.append((t, 'start65816? %d exits' % len(set(exits))))
                self.pc = (q + 4) & 0xFFFF
            elif op == 35:
                # hitground h, target: jumps if the object touches the ground (y downwards,
                # ground at 0): y + h >= 0. Verified on the C53C of course 1 (h 30: at y -32 it does
                # not jump, addworldy +20, at y -12 it jumps)
                if s16(self.rw(Y) + w1) >= 0: self.pc = r16(pc + 3)
                else: adv(5)
            elif op == 36:
                # hitwall: collision with a wall (level geometry): runtime, without a jump
                self.events.append((t, '%s?' % name)); adv(5)
            elif op == 42:
                # shapedead target: jumps if the object found by findshape is gone
                # (state of another object): runtime, here without a jump and recorded
                self.events.append((t, '%s?' % name)); adv(3)
            elif op in (9, 10):
                # faceplayer/waitfaceplayer: turns the object towards the player (needs the player
                # x): runtime, here without effect and recorded
                self.events.append((t, '%s?' % name)); adv(1)
            elif op in (18, 19):
                # findshape/findnextshape: looks for another object (game state): here none
                self.events.append((t, '%s?' % name)); adv(3)
            elif op in (63, 64, 65):
                # spawn/spawnlink/spawnchild: creates another object with its path (event; the child
                # is not simulated here)
                self.events.append((t, name)); adv(OPS[op][1])
            elif op == 135:
                # withinrange d, target: jumps if the object is within 200 in z of the player and
                # within d in x/y. Depends on the player position (x/y not in the simulator):
                # runtime decision, here without a jump and recorded
                self.events.append((t, 'withinrange? %d' % w1)); self.ifnot = False; adv(5)
            elif op in (58, 59):
                # ifbetween: jumps if low < variable <= high (unsigned)
                v = self.rb(a1) if op == 58 else self.rw(a1)
                lo, hi = (r8(pc + 2), r8(pc + 3)) if op == 58 else (r16(pc + 2), r16(pc + 4))
                if cond(lo < v <= hi): self.pc = r16(pc + (4 if op == 58 else 6))
                else: adv(6 if op == 58 else 8)
            elif op == 153: self.wb(a1, 0); adv(2)
            elif op == 154: self.ww(a1, 0); adv(2)
            elif op in (155, 157): self.wb(a1, self.rb(a1) + (1 if op == 155 else -1)); adv(2)
            elif op in (156, 158): self.ww(a1, self.rw(a1) + (1 if op == 156 else -1)); adv(2)
            elif op in (159, 160, 161): self.wb(RX + op - 159, self.rb(RX + op - 159) + a1); adv(2)
            elif op in (162, 163, 164): self.ww(X + 2 * (op - 162), self.rw(X + 2 * (op - 162)) + s8(a1)); adv(2)
            elif op == 166: adv(1); self.move(view_dz); return
            elif op == 26: self.spaceship = True; adv(1)
            elif op == 27: self.spaceship = False; adv(1)
            elif op == 28: self.heli = True; adv(1)
            elif op == 29: self.heli = False; adv(1)
            else:
                raise NotImplementedError('opcode %s (%d) at pc %d' % (name, op, pc))
        raise RuntimeError('path without end at pc %d' % self.pc)


def check(trace_tsv, objs_tsv, spawns):
    """spawns: [(tick, ptr of the record in the trace, x, y, z, pc)]: each object is moved from
    the spawn tick and its position is compared with the recorded one at every tick"""
    rows = [l.rstrip('\n').split('\t') for l in open(trace_tsv)][1:]
    lastz = {int(r[1]): int(r[4]) for r in rows}
    plz = {int(r[1]): int(r[5]) for r in rows}      # player z at the time of the dump
    vdzs = {int(r[1]): int(r[6]) for r in rows}     # z step of the view ($14F4)
    pos = {}
    for l in list(open(objs_tsv))[1:]:
        c = l.rstrip('\n').split('\t')
        if c[2] != 'camera':
            pos[(int(c[1]), c[11])] = (int(c[4]), int(c[5]), int(c[6]), int(c[3], 16))
    camz = {}
    for l in list(open(objs_tsv))[1:]:
        c = l.rstrip('\n').split('\t')
        if c[2] == 'camera':
            camz[int(c[1])] = int(c[6])
    for t0, ptr, x, y, z, pc in spawns:
        o = PathObj(x, y, z, pc)
        status = []
        t = t0
        while (t, ptr) in pos:
            # advance for the objects relative to the player: the step of the player z
            # (player record +$10) in the tick. Verified on the D33C (ticks 712-716: object
            # step - vz = 61, 60, 60, 60, 60 = player step; with LASTPLAYZ at tick
            # 713 it is off by 1, with the camera by 61 at the first tick)
            # Corrected later: it is the variable $14F4 (view step), equal to the player
            # step almost always but not always (tick 836: player 62, objects 61)
            vdz = vdzs[t]
            o.tick(t, plz[t], vdz)    # distless: current player z (with LASTPLAYZ the D33C trigger 2 ticks later)
            rec = pos[(t, ptr)]
            status.append((t, o.pos() == rec[:3], o.pos(), rec[:3]))
            t += 1
        # Isolated differences: snapshots of the trace taken halfway through the update
        # of the object (in WRAM +8 = $1C instead of $08; the position is that of the previous tick,
        # or the path has already run but the movement has not) and the next tick is equal again. A real
        # divergence is one from which the simulator does not become equal again in the next 3 ticks.
        same = sum(1 for s in status if s[1])
        lasting = None
        for i, s in enumerate(status):
            if not s[1] and not any(x[1] for x in status[i + 1:i + 4]):
                lasting = s
                break
        upto = lasting[0] if lasting else t
        isolated = sum(1 for s in status if not s[1] and s[0] < upto)
        print('object %s from tick %d (path %d): %d ticks, %d equal, %d isolated differences before the '
              'divergence; %s' % (ptr, t0, pc, len(status), same, isolated,
                                  'no divergence' if lasting is None else
                                  'divergence from tick %d: simulated %s, game %s' % (lasting[0], lasting[2], lasting[3])))


def check_updates(upd_tsv, spawns):
    """Update-by-update comparison (tools/oracle/obj_updates.py): update k
    of the object in the game is the frame in which its z changes (the objects relative to the
    player move at every update); the view step and the player z are
    those of that frame. spawns: [(ptr, x, y, z, pc)] with the spawn position."""
    seq = {}
    for l in list(open(upd_tsv))[1:]:
        f, t, p, vdz, pz, rec = l.rstrip('\n').split('\t')
        r = bytes.fromhex(rec)
        z = s16(r[Z] | r[Z + 1] << 8)
        lst = seq.setdefault(p, [])
        if not lst or lst[-1][3] != z:
            lst.append((int(f), int(t), (s16(r[X] | r[X + 1] << 8), s16(r[Y] | r[Y + 1] << 8)), z,
                        int(vdz), int(pz), r[0x28] | r[0x29] << 8))
    for t0, ptr, x, y, z, pc in spawns:
        # the record is reused by other objects: start from the spawn tick, and skip the
        # row with the record still at the spawn position (written before the first movement)
        ups = [u for u in seq[ptr] if u[1] >= t0 and u[3] != z]
        start = 0
        o = PathObj(x, y, z, pc)
        same, first, inter = 0, None, 0
        n, i = 0, start
        # alignment: one simulator step per game entry; if the entry is a state halfway
        # through an update (z changed by a path instruction before the movement, in the previous
        # frame: D33C 047A, tick 788, pc on addworldz) it is skipped and counted separately
        while i < len(ups):
            u = ups[i]
            o.tick(u[1], u[5], u[4])
            n += 1
            if o.pos() == u[2] + (u[3],):
                same += 1
                i += 1
            elif i + 1 < len(ups) and o.pos() == ups[i + 1][2] + (ups[i + 1][3],):
                same += 1
                inter += 1
                i += 2
            else:
                if first is None:
                    first = (n, u[1], u[0], o.pc, u[6], o.pos(), u[2] + (u[3],))
                i += 1
        print('object %s (path %d): %d updates, %d equal (%d with an intermediate state '
              'skipped); %s' % (ptr, pc, n, same, inter, 'no difference' if first is None else
            'first different: update %d (tick %d, frame %d), simulated pc %d / game %d, '
            'simulated %s, game %s' % first))


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[2] == 'check2':
    # pathc.py ROM check2 UPDATES.tsv tick:ptr:x:y:z:pc ...   (absolute z of the spawn)
    sp = []
    for a in sys.argv[4:]:
        t0, ptr, x, y, z, pc = a.split(':')
        sp.append((int(t0), ptr, int(x), int(y), int(z), int(pc)))
    check_updates(sys.argv[3], sp)
    sys.exit(0)

if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[2] == 'check':
    # pathc.py ROM check TRACE.tsv OBJECTS.tsv tick:ptr:x:y:zrel:pc ...
    rows = {int(l.split('\t')[1]): int(l.split('\t')[4]) for l in list(open(sys.argv[3]))[1:]}
    sp = []
    for a in sys.argv[5:]:
        t, ptr, x, y, zr, pc = a.split(':')
        sp.append((int(t), ptr, int(x), int(y), s16(rows[int(t)] + int(zr)), int(pc)))
    check(sys.argv[3], sys.argv[4], sp)
    sys.exit(0)

if __name__ == '__main__':
    for a in sys.argv[2:]:
        print('== path %s' % a)
        for l in disasm(int(a)):
            print('  ' + l)
