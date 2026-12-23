#!/usr/bin/env python3
"""tools/sfdata/mapc.py ROM [LEVEL] — map compiler (first part: decoder).

Reads the bytecode of a map from the user's retail ROM (USA v1.2, CRC32 8FC4E6D0) and
prints it as a list of records. No ROM data in the repo: the output goes to out/.

  python3 tools/sfdata/mapc.py tools/roms/starfox.sfc            # LEVEL1_1, linear disassembly
  python3 tools/sfdata/mapc.py tools/roms/starfox.sfc 0D:D18E    # from an address

Format (specification: the map interpreter of ../starfox-enhanced, src/simulation/map_vm.cpp,
same opcode numbers and same records as the retail; retail addresses found again in the ROM
bytes, NOT those of the recomp symbols, which come from a modified 2 MB build):
- MAPJMP handler table $03:EDBF, 71 words for the even opcodes 0..140;
- LEVEL1_1 = $0D:CF8E (map list $05:8000, course1 $05:8030);
- SHAPES $00:A64B (2 bytes per entry), ISTRATS $00:A83D (4 bytes: 24-bit strategy + shape).
The delays are z distances travelled by the player, not ticks: every tick MAPCNT -= dz of the
player, the records run when MAPCNT goes below zero (the remainder is lost); a record with
a non-zero wait stops the group and its wait applies to the next record."""
import sys

ROM = open(sys.argv[1], 'rb').read()
LEVEL1_1 = (0x0D, 0xCF8E)
SHAPES, ISTRATS = (0x00, 0xA64B), (0x00, 0xA83D)


def off(bank, addr):
    """LoROM: SNES address -> file offset"""
    return (bank & 0x7F) * 0x8000 + (addr & 0x7FFF)


def b(p): return ROM[p]
def w(p): return ROM[p] | ROM[p + 1] << 8
def sw(p): v = w(p); return v - 0x10000 if v & 0x8000 else v
def l(p): return ROM[p] | ROM[p + 1] << 8 | ROM[p + 2] << 16
def sb(p): v = ROM[p]; return v - 0x100 if v & 0x80 else v


def shape_ptr(i): return w(off(*SHAPES) + 2 * i)
def istrat(i):
    p = off(*ISTRATS) + 4 * i
    return l(p), ROM[p + 3]


# opcode -> (name, length including the opcode; None = computed)
OPS = {
    0: ('mapobj', 11), 2: ('end', 1), 4: ('loop', 5), 6: ('deb', 1), 8: ('nop', 1),
    10: ('mapmother', 16), 12: ('mapremove', 5), 14: ('setstage', 1), 16: ('setbg', 3),
    18: ('mapwait', 3), 20: ('setbgm', 2), 22: ('nodots', 1), 24: ('grounddots', 1),
    26: ('spacedust', 1), 28: ('setothmus', 2), 30: ('voffs_on', 1), 32: ('voffs_off', 1),
    34: ('hoffs_on', 1), 36: ('hoffs_off', 1), 38: ('mapobjzrot', 12), 40: ('mapjsr', 4),
    42: ('maprts', 1), 44: ('mapif', 6), 46: ('mapgoto', 4), 48: ('setrotx', 2),
    50: ('setroty', 2), 52: ('setrotz', 2), 54: ('setalvarb', 4), 56: ('setalvarw', 5),
    58: ('setalvarl', 6), 60: ('setalxb', 4), 62: ('setalxw', 5), 64: ('setalxl', 6),
    66: ('fadeup', 1), 68: ('fadedown', 1), 70: ('cpyalvarb', 6), 72: ('cpyalvarw', 6),
    74: ('setvarobj', 4), 76: ('waitfade', 1), 78: ('qfadeup', 1), 80: ('qfadedown', 1),
    82: ('screenoff', 1), 84: ('screenon', 1), 86: ('zrotoff', 1), 88: ('zroton', 1),
    90: ('special', 1), 92: ('setvarb', 5), 94: ('setvarw', 6), 96: ('setvarl', 7),
    98: ('setbgslow', 4), 100: ('waitsetbg', 1), 102: ('setbginfo', 1), 104: ('addalvarb', 6),
    106: ('addalvarw', 6), 108: ('fadesea', 1), 110: ('fadeground', 1), 112: ('mapqobj', 7),
    116: ('mapdobj', 10), 118: ('mapqobj2', 6), 120: ('start65816', None), 122: ('mapcode_jsl', 4),
    124: ('jumpless', 7), 126: ('jumpmore', 7), 128: ('jumpeq', 7), 130: ('message', 2),
    132: ('cspecial', 1), 134: ('mapnormobj', 14), 136: ('setbgm2', 2), 138: ('mapwait2', 2),
    140: ('mapsetpath', 3),
}


def inline_end(p, bank):
    """end of the inline 65816 code (opcode 120): LDX #after ; RTL (A2 lo hi 6B) with
    'after' = the following byte, like MapVm::skip_inline_65816. Returns (offset after, exits)."""
    exits = []
    q = p
    while q < p + 4096:
        if ROM[q] == 0xA2 and ROM[q + 3] == 0x6B:
            t = w(q + 1)
            exits.append(t)
            if off(bank, t) == q + 4:
                return q + 4, exits
        q += 1
    raise ValueError('inline code without end at %06X' % p)


def fields(op, p):
    """readable parameters of a record"""
    if op in (0, 38):
        # no control byte: wait, x, y, z as words, then shape and strategy index
        # (verified on the LEVEL1_1 bytes: x -600/600, z 2000 with offset 1, absurd values with 2)
        d = dict(wait=w(p + 1), x=sw(p + 3), y=sw(p + 5), z=sw(p + 7), shape=shape_ptr(b(p + 9)),
                 strat=istrat(b(p + 10))[0])
        if op == 38: d['rotz'] = b(p + 11)
        return d
    if op == 112:
        return dict(wait=b(p + 1) << 4, x=sb(p + 2) << 2, y=sb(p + 3) << 2, z=b(p + 4) << 4,
                    shape=shape_ptr(b(p + 5)), strat=istrat(b(p + 6))[0])
    if op == 118:
        s, sh = istrat(b(p + 5))
        return dict(wait=b(p + 1) << 4, x=sb(p + 2) << 2, y=sb(p + 3) << 2, z=b(p + 4) << 4,
                    shape=shape_ptr(sh), strat=s)
    if op == 116:
        s, sh = istrat(b(p + 9))
        return dict(wait=w(p + 1), x=sw(p + 3), y=sw(p + 5), z=sw(p + 7), shape=shape_ptr(sh), strat=s)
    if op == 134:
        return dict(wait=w(p + 1), x=sw(p + 3), y=sw(p + 5), z=sw(p + 7), shape=w(p + 9), strat=l(p + 11))
    if op == 10:
        return dict(wait=w(p + 1), x=sw(p + 3), y=sw(p + 5), z=sw(p + 7), shape=w(p + 9),
                    strat=l(p + 11), mother=w(p + 14))
    if op == 18: return dict(dist=w(p + 1))
    if op == 138: return dict(dist=b(p + 1) << 4)
    if op == 4: return dict(target=w(p + 1), count=w(p + 3))
    if op in (40, 46): return dict(target='%02X:%04X' % (b(p + 3), w(p + 1) | 0x8000))
    if op == 122: return dict(target='%02X:%04X' % (b(p + 3), (w(p + 1) + 1) & 0xFFFF))
    if op == 44: return dict(code='%06X' % l(p + 1), target=w(p + 4))
    if op == 140: return dict(path=w(p + 1))
    n = OPS[op][1] or 1
    return dict(raw=ROM[p + 1:p + n].hex(' ')) if n > 1 else {}


def disasm(bank, addr, limit=2000):
    p = off(bank, addr)
    for _ in range(limit):
        op = ROM[p]
        if op not in OPS:
            print('%02X:%04X  ?? opcode %d' % (bank, 0x8000 | (p & 0x7FFF), op))
            return
        name, n = OPS[op]
        a = 0x8000 | (p & 0x7FFF)
        if op == 120:
            q, exits = inline_end(p + 1, bank)
            print('%02X:%04X  %-12s %d bytes, exits %s' % (bank, a, name, q - p - 1,
                                                         ' '.join('%04X' % (e | 0x8000) for e in exits)))
            p = q
            continue
        print('%02X:%04X  %-12s %s' % (bank, a, name,
                                       ' '.join('%s=%s' % (k, ('%04X' % v if k in ('shape',) else
                                                               '%06X' % v if k == 'strat' else v))
                                                for k, v in fields(op, p).items())))
        if op in (2, 42):
            return
        p += n


SPAWN_OPS = (0, 10, 38, 112, 116, 118, 134)
# they modify the last object created (LASTMAPOBJ): rotations, variables, path, special
MOD_OPS = (48, 50, 52, 54, 56, 58, 60, 62, 64, 70, 72, 74, 90, 104, 106, 132, 140)


def wrap16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


class MapSim:
    """Map interpreter in tick steps, on the player z given from outside.

    Rule (WORLD.ASM / map_vm.cpp advance_distance): every tick MAPCNT -= dz of the
    player (16-bit difference); if MAPCNT < 0 records are executed until one sets
    a non-zero wait, which becomes the new MAPCNT (the negative remainder is lost).
    Decisions that in the game depend on the state and here do not (noted in self.guesses):
    inline 65816 code -> the exit that continues with the next byte; mapif and jumps on RAM ->
    false condition; waits for fades and for the background DMA -> no wait."""

    def __init__(self, bank, addr, mapcnt=0, lastz=None):
        self.bank, self.p = bank, off(bank, addr)
        self.entry = self.p
        self.cnt, self.lastz = mapcnt, lastz
        self.stack, self.loops, self.ended = [], {}, False
        self.guesses = []
        self.force = {}               # inline code -> chosen exit (from the comparison with the trace)
        self.compiling = False

    def ptr(self):
        return self.p & 0x7FFF        # like MAPPTR in the game's WRAM: bit 15 at zero

    def target(self, p):              # 3-byte pointer: 15 bits + bank
        return off(ROM[p + 2], w(p) | 0x8000), ROM[p + 2]

    def tick(self, pz, t):
        """one tick with the player z pz; returns the spawns as dicts"""
        if self.lastz is None:
            self.lastz = pz
        self.cnt -= wrap16(pz - self.lastz)
        self.lastz = pz
        out = []
        guard = 0
        while self.cnt < 0 and not self.ended and guard < 500:
            guard += 1
            wait = self.step(pz, t, out)
            if wait is not None:
                self.cnt = wait
        return out

    def step(self, pz, t, out):
        """one record; returns the wait it sets (None = none, continue)"""
        p, op = self.p, ROM[self.p]
        if op not in OPS:
            raise ValueError('opcode %d at %06X' % (op, p))
        name, n = OPS[op]
        if op in SPAWN_OPS:
            f = fields(op, p)
            out.append(dict(tick=t, at=p, op=name, x=f['x'], y=f['y'], z=wrap16(pz + f['z']),
                            zrel=f['z'], shape=f['shape'], strat=f['strat']))
            # mapobjzrot has an inline roll byte, before later overrides.
            if 'rotz' in f:
                out[-1]['mods'] = [('setrotz', '%02x' % f['rotz'])]
            self.p += n
            return f['wait'] or None
        if op in MOD_OPS and out and out[-1].get('at') is not None:
            # records that modify the last object created: they are attached to its spawn
            out[-1].setdefault('mods', []).append((OPS[op][0], ROM[p + 1:p + n].hex()))
        if op == 2:
            self.ended = True
            return None
        if op == 4:                   # loop: key = address of the instruction
            # count N: N - 2 jumps back (the body runs N - 1 times). Verified on two
            # recordings: LEVEL1_1 $0D:D0D7 (N = 2) continues on the first arrival; the demo $0D:F0B7
            # (N = 3) jumps on the first arrival. The reference (map_vm.cpp) always jumps on the first
            # arrival, and the previous rule (N - 1 jumps) got the N = 2 case wrong
            # CL_WARP .eswait is measured separately. MAPMACS encodes 100
            # as 99 and WORLD.ASM maploopdo jumps on first arrival before
            # decrementing on subsequent visits (clb2 0 at 8008, 2 at 8108).
            # All three Armada tunnels use the same encoding. The neutral trace
            # visits $AC4B twice, $ACCA three times and $B03D seven times.
            # Meteor $B7A7 repeats $B79C once at 5758, then exits at 5790.
            # Meteor CL_GND $CF67 stays on the recap from 8252 to
            # 8351 inclusive. Other routes need their own measurement.
            counted = (self.entry == off(13, 0xD4AC) and p == off(13, 0xCF67)) or p in (
                off(13, 0xB7A7), off(5, 0xD9E6),
                off(13, 0xAC4B), off(13, 0xAC76), off(13, 0xACA7), off(13, 0xACCA),
                off(13, 0xACF5), off(13, 0xAF6E), off(13, 0xB03D), off(13, 0xB068),
                off(13, 0xB2C2), off(13, 0xB318), off(13, 0xB343), off(13, 0xB3E5))
            first = w(p + 3) + (1 if counted else -1)
            left = self.loops.get(p, first) - 1
            if left > 0:
                self.loops[p] = left
                self.p = off(self.bank, w(p + 1) | 0x8000)
            else:
                self.loops.pop(p, None)
                self.p += n
            return None
        if op == 40:
            self.stack.append((self.p + n, self.bank))
            self.p, self.bank = self.target(p + 1)
            return None
        if op == 42:
            if not self.stack:
                self.ended = True
                return None
            self.p, self.bank = self.stack.pop()
            return None
        if op == 46:
            self.p, self.bank = self.target(p + 1)
            return None
        if op == 18:                  # explicit waits stop the group even with 0
            self.p += n               # (trace: mapwait2 0 costs one tick, $EDF0 -> $EDF2 -> $EDF4)
            return w(p + 1)
        if op == 138:
            self.p += n
            return ROM[p + 1] << 4
        if op == 120:
            q, exits = inline_end(p + 1, self.bank)
            if len(set(exits)) > 1:
                self.guesses.append((t, p, 'inline', tuple(sorted(set(exits)))))
            self.p = off(self.bank, self.force[p] | 0x8000) if p in self.force else q
            return None
        if op == 44:
            self.guesses.append((t, p, 'mapif'))
            if self.compiling:
                # wait for a condition (e.g. boss dead): an event, then go to the target
                out.append(dict(at=None, op='waituntil', code='%06X' % l(p + 1)))
                self.p = off(self.bank, w(p + 4) | 0x8000)
                return 0
            self.p += n
            return 1
        if op in (124, 126, 128):
            self.guesses.append((t, p, 'jumpram'))
        if op in (76, 100):
            self.guesses.append((t, p, 'waitfade/bg'))
        self.p += n
        return None


def compile_map(bank, addr, force, limit=5000):
    """Map -> groups of events: [(wait before the group, [spawn...])]. The semantics
    of the wait are those of the game: group k+1 starts at the first tick in which the distance
    travelled by the player after group k exceeds its wait (MAPCNT < 0). Loops, jsr and
    goto are unrolled; the runtime choices follow `force` ({address of the inline code:
    exit}) or the exit that continues, and are listed."""
    sim = MapSim(bank, addr)
    sim.force = dict(force)
    sim.compiling = True
    groups, gap = [], 0
    seen = {}
    while not sim.ended and len(groups) < limit:
        # same state (address, loop counters, stack) as a group already done: the stream
        # goes round in circles (e.g. unconditional mapgoto): it is closed with a jump to that group
        key = (sim.p, tuple(sorted(sim.loops.items())), tuple(sim.stack))
        if key in seen:
            groups.append((gap, [dict(at=None, op='goto', target=seen[key])]))
            break
        seen[key] = len(groups)
        out, wait, guard = [], None, 0
        while wait is None and not sim.ended:
            guard += 1
            if guard > 2000:
                raise ValueError('group without end at %06X (loop without wait?)' % sim.p)
            wait = sim.step(0, len(groups), out)
        for s in out:
            s.pop('tick', None); s.pop('z', None)
        groups.append((gap, out))
        gap = wait if wait is not None else 0
    return groups, sim.guesses


def replay(groups, rows):
    """compiled table on the recorded player z: spawns with tick and world z"""
    t0, _, cnt, lz, _ = rows[0]
    k, spawns = -1, []
    # at the first tick of the trace the pointer is at the start of the stream: group 0 has
    # not started yet and the recorded counter is the wait before it
    def nxt(i):
        """index of the group that follows i and wait before it (jumps are followed; the wait
        is the one written on the jump)"""
        if i + 1 >= len(groups):
            return None, 0x7FFF
        gap, ev = groups[i + 1]
        if ev and ev[0]['op'] == 'goto':
            return ev[0]['target'], gap
        return i + 1, gap

    nk = 0
    for t, _, _, lzn, _ in rows[1:]:
        cnt -= wrap16(lzn - lz)
        lz = lzn
        while cnt < 0 and nk is not None:
            k = nk
            for s in groups[k][1]:
                if 'zrel' in s:
                    spawns.append(dict(s, tick=t, z=wrap16(lzn + s['zrel'])))
            nk, cnt = nxt(k)
    return spawns


def scene_check(groups, trace_tsv, objs_tsv):
    """How much of the recorded scene the table alone explains, with the objects standing still where
    they are born: for each object recorded at each tick, a spawn of the table with the same shape and
    the same exact position. The others are moved by strategies or paths (milestone 3)."""
    rows = [l.rstrip('\n').split('\t') for l in open(trace_tsv)][1:]
    rows = [(int(r[1]), r[2], int(r[3]), int(r[4]), int(r[5])) for r in rows]
    start = next(i for i, r in enumerate(rows) if r[1].startswith('0D:'))
    spawns = replay(groups, rows[start:])
    objs = {}
    for l in list(open(objs_tsv))[1:]:
        c = l.rstrip('\n').split('\t')
        if c[2] == 'camera' or c[2] == 'ACA1':
            continue
        objs.setdefault(int(c[1]), []).append((int(c[2], 16), int(c[4]), int(c[5]), int(c[6]), int(c[7]), int(c[8]), int(c[9])))
    alive = {}
    tot = exact = 0
    unexplained = {}
    for t in sorted(objs):
        for s in spawns:
            if s['tick'] == t:
                alive[(s['shape'], s['x'], s['y'], s['z'])] = s
        for o in objs[t]:
            tot += 1
            if (o[0], o[1], o[2], o[3]) in alive:
                exact += 1
            else:
                unexplained[o[0]] = unexplained.get(o[0], 0) + 1
    print('table: %d groups, %d spawns; on the recorded run %d spawns' % (
        len(groups), sum(len(g[1]) for g in groups), len(spawns)))
    print('recorded objects (tick x object, null shape excluded): %d; explained by a spawn '
          'standing still at the exact position: %d (%.1f%%)' % (tot, exact, 100.0 * exact / tot))
    print('unexplained per shape (moved by strategies/paths, or not from the map):')
    for sh, n in sorted(unexplained.items(), key=lambda x: -x[1])[:12]:
        print('  %04X %6d' % (sh, n))
    return spawns


def inline_reads(p, end=None):
    """addresses read by the inline code that starts at p (absolute or long LDA): to
    describe the choices; it is not a disassembler"""
    q = end if end is not None else inline_end(p + 1, p >> 15)[0]
    out = []
    for i in range(p + 1, q):
        if ROM[i] == 0xAF:
            out.append('$%02X:%04X' % (ROM[i + 3], w(i + 1)))
        elif ROM[i] == 0xAD:
            out.append('$%04X' % w(i + 1))
    return out


def compare(trace_tsv, objs_tsv, from_tick=None):
    """mapc.py sim: simulation on the player z of the trace against the recorded state
    of the interpreter (pointer and counter at each tick) and against the objects."""
    rows = [l.rstrip('\n').split('\t') for l in open(trace_tsv)][1:]
    rows = [(int(r[1]), r[2], int(r[3]), int(r[4]), int(r[5])) for r in rows]
    # start: the first tick with a pointer in bank $0D, or the given tick (a run can
    # begin with the title demo, stream $0D:EDDC, before the game)
    start = next(i for i, r in enumerate(rows) if r[1].startswith('0D:') and
                 (from_tick is None or r[0] >= from_tick))
    t0, ptr0, cnt0, lz0, _ = rows[start]
    sim = MapSim(0x0D, int(ptr0[3:], 16) | 0x8000, cnt0, lz0)
    ok = bad = 0
    first_bad = []
    spawns = []
    import copy
    decisions = []
    restarts = []
    prev_lz = lz0
    for t, ptr, cnt, lz, pz in rows[start + 1:]:
        if abs(wrap16(lz - prev_lz)) > 2000:
            # the player has been put back (death and restart from the checkpoint: the player
            # z jumps, the map restarts from the resume point): a game event, not a
            # map event. Restart from the recorded state, keeping the subroutine stack
            restarts.append((t, ptr, cnt))
            sim.bank = int(ptr[:2], 16)
            sim.p = off(sim.bank, int(ptr[3:], 16) | 0x8000)
            sim.cnt, sim.lastz, sim.loops = cnt, lz, {}
            prev_lz = lz
            ok += 1
            continue
        prev_lz = lz
        before = copy.deepcopy(sim)
        got = sim.tick(lz, t)        # LASTPLAYZ after the tick = the z used by the game
        mine = '%02X:%04X' % (sim.bank, sim.ptr())
        if (mine, sim.cnt) != (ptr, cnt):
            # inline code with more than one exit in this tick: try every exit
            for g in [g for g in sim.guesses[len(before.guesses):] if g[2] == 'inline']:
                for e in g[3]:
                    trial = copy.deepcopy(before)
                    trial.force[g[1]] = e
                    tg = trial.tick(lz, t)
                    if ('%02X:%04X' % (trial.bank, trial.ptr()), trial.cnt) == (ptr, cnt):
                        decisions.append((t, g[1], e))
                        trial.force.pop(g[1])
                        sim, got = trial, tg
                        break
                else:
                    continue
                break
            mine = '%02X:%04X' % (sim.bank, sim.ptr())
        spawns += got
        if (mine, sim.cnt) == (ptr, cnt) or sim.ended:
            ok += 1
        else:
            bad += 1
            if len(first_bad) < 8:
                first_bad.append('tick %d: game %s %d, simulated %s %d' % (t, ptr, cnt, mine, sim.cnt))
    print('interpreter state: %d ticks equal, %d different (from tick %d, %s)' % (ok, bad, t0, ptr0))
    for t, p, c in restarts:
        print('  restart from the checkpoint at tick %d (player z moved back): %s %d' % (t, p, c))
    for s in first_bad:
        print('  ' + s)
    # objects: for each predicted spawn, an object of the trace with the same shape and x, y
    objs = {}
    for l in list(open(objs_tsv))[1:]:
        c = l.rstrip('\n').split('\t')
        if c[2] == 'camera':
            continue
        objs.setdefault(int(c[1]), []).append((int(c[2], 16), int(c[4]), int(c[5]), int(c[6]), c[11]))
    found = 0
    misses = []
    for s in spawns:
        hit = None
        for dt in (0, 1, -1, 2):
            for o in objs.get(s['tick'] + dt, []):
                if o[0] == s['shape'] and o[1] == s['x'] and o[2] == s['y'] and abs(wrap16(o[3] - s['z'])) <= 200:
                    hit = (dt, wrap16(o[3] - s['z']))
                    break
            if hit:
                break
        s['hit'] = hit
        if hit:
            found += 1
        else:
            misses.append(s)
    print('predicted spawns %d, found in the trace %d (same shape, x, y; z within 200; tick +-2)'
          % (len(spawns), found))
    dts = {}
    for s in spawns:
        if s['hit']:
            dts[s['hit'][0]] = dts.get(s['hit'][0], 0) + 1
    print('  tick offset between predicted and found: %s' % dts)
    dz = [s['hit'][1] for s in spawns if s['hit']]
    if dz:
        print('  z offset: min %d max %d' % (min(dz), max(dz)))
    # second level: same tick, shape and x, different position (the strategy or the path
    # of the object already changes it in the spawn tick)
    moved, lost = [], []
    for s in misses:
        o = next((o for o in objs.get(s['tick'], []) if o[0] == s['shape'] and o[1] == s['x']), None)
        (moved if o else lost).append((s, o))
    print('  same tick, shape and x but position changed in the spawn tick: %d' % len(moved))
    for s, o in moved:
        print('    tick %d %s shape %04X x %d: y %d -> %d, z %d -> %d' % (
            s['tick'], s['op'], s['shape'], s['x'], s['y'], o[2], s['z'], o[3]))
    # third level: same tick and shape, position within 150 per axis (also moved in x by the
    # strategy in the spawn tick, e.g. objects relative to the player x)
    near, lost2 = [], []
    for s, _ in lost:
        o = next((o for o in objs.get(s['tick'], []) if o[0] == s['shape'] and abs(o[1] - s['x']) <= 150
                  and abs(o[2] - s['y']) <= 150 and abs(wrap16(o[3] - s['z'])) <= 150), None)
        (near if o else lost2).append((s, o))
    print('  same tick and shape, position within 150 (also moved in x): %d' % len(near))
    lost = lost2
    print('  not found: %d' % len(lost))
    for s, _ in lost[:10]:
        print('    tick %d %s shape %04X x %d y %d z %d (zrel %d)' % (
            s['tick'], s['op'], s['shape'], s['x'], s['y'], s['z'], s['zrel']))
    print('decisions taken from the comparison with the trace: %d' % len(decisions))
    for t, p, e in decisions:
        print('  tick %d: inline code at %02X:%04X (reads %s) -> exit %04X' % (
            t, 0x0D, 0x8000 | (p & 0x7FFF), ' '.join(inline_reads(p)) or '?', e | 0x8000))
    print('unverifiable decisions: %d (%s)' % (len(sim.guesses), sorted(set(g[2] for g in sim.guesses))))
    return spawns


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == 'sim':
        compare(sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else None)
    elif len(sys.argv) > 2 and sys.argv[2] == 'compile':
        # mapc.py ROM compile BANK:ADDRESS [OUT.tsv] [TRACE.tsv OBJECTS.tsv]
        # runtime choice of the recorded run: $0D:F045 -> $F05D ($7E:F0E9 < 15)
        bk, ad = sys.argv[3].split(':')
        groups, guesses = compile_map(int(bk, 16), int(ad, 16), {off(0x0D, 0xF045): 0x705D})
        if len(sys.argv) > 4:
            with open(sys.argv[4], 'w') as fh:
                fh.write('group\twait\top\tshape\tstrategy\tx\ty\tzrel\tmods\n')
                for i, (gap, ev) in enumerate(groups):
                    if not ev:
                        fh.write('%d\t%d\t-\n' % (i, gap))
                    for s in ev:
                        if s['op'] == 'goto':
                            fh.write('%d\t%d\tgoto\t%d\n' % (i, gap, s['target']))
                            continue
                        if s['op'] == 'waituntil':
                            fh.write('%d\t%d\twaituntil\t%s\n' % (i, gap, s['code']))
                            continue
                        fh.write('%d\t%d\t%s\t%04X\t%06X\t%d\t%d\t%d\t%s\n' % (
                            i, gap, s['op'], s['shape'], s['strat'], s['x'], s['y'], s['zrel'],
                            ' '.join('%s:%s' % m for m in s.get('mods', []))))
        print('runtime choices: %s' % sorted(set((g[2], '%06X' % g[1]) for g in guesses)))
        if len(sys.argv) > 6:
            scene_check(groups, sys.argv[5], sys.argv[6])
    elif len(sys.argv) > 2:
        bk, ad = sys.argv[2].split(':')
        disasm(int(bk, 16), int(ad, 16))
    else:
        disasm(*LEVEL1_1)
