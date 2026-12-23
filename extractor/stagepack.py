#!/usr/bin/env python3
"""tools/sfdata/stagepack.py — per-stage archive (milestone 2).

  stagepack.py ROM pack BANK:ADDRESS OUT.sfs
  stagepack.py ROM check OUT.sfs MAP_TRACE.tsv OBJS.tsv [TICK]
  stagepack.py ROM branches OUT.sfs MAP_TRACE.tsv [TICK]

A per-stage archive holds everything the map logic needs on the Amiga, taken
from the user's ROM on the PC (derived data: it goes in out/, never in the repo):

1. the map as a GRAPH of nodes. A node is a group of events executed in the same tick, then
   a terminator:
     WAIT d, n       wait for a distance d travelled by the player, then node n
                     (game rule: MAPCNT -= player step per tick, it continues when
                     it goes below zero, the remainder is lost; verified in tools/sfdata/mapc.py)
     BRANCH s, a, b  runtime decision at site s (inline 65816 code with more than one exit,
                     comparison of a RAM variable): node a (the exit that continues) or b,
                     in the same tick
     WAITUNTIL s, n  wait for a game condition (mapif, e.g. boss dead), then n
     END
   Loops, jsr/rts and goto are unrolled into nodes; a state already seen (address, loop
   counters, stack) becomes a link: sections that go round in circles stay finite.
2. the events: resolved spawns (shape pointer, 24-bit strategy, x, y, z relative to the
   player, path pc, records that modify the object just created) and, for everything else,
   the raw record (music, background, fades, writes of game variables, calls to
   game code): the engine interprets them (milestone 3).
3. the ROM address -> node table, to restart from a checkpoint (the game restart
   puts the map pointer back on an address: $0D:8941 in course 1).
4. the paths reachable from the spawns of the stage (jumps, gosub, inline code, children created):
   only those bytes of PATHS, in ranges with their pc (the pcs stay those of the game).
5. the runtime sites: every point where the map or the paths depend on the game state, with
   what they read. It is the list of what the engine has to do by itself.

6. the collision data (milestone 3 step 5, tools/sfdata/colldata.py): extents and box lists of
   every shape the stage's spawns use and of the shapes the ported code creates (EXTRA_SHAPES:
   the player's lasers and bomb, the null shape, the enemies' laser), and the player's four
   ship shapes.

Format (big-endian, for the 68000):
  header        'SFST', u16 version (2), u16 nodes, u16 events, u16 sites, u16 addresses,
                u16 path ranges, u16 path bytes, u32 x6 section offsets
                (nodes, events, addresses, sites, paths, collision)
  collision     u16 shapes, u16 boxes, u16 x4 ship shapes, then per shape u16 shape, s16 xmax,
                s16 ymax, s16 zmax, s16 first box (-1 none), then per box s16 next (-1 end),
                u8 frames, u8 rot | scale, s16 xoff, yoff, zoff, s16 xmax, ymax, zmax, u8 flagset,
                u8 0 (18 bytes). For 1-3..1-6, 'META' and one row per collision
                shape in the same order: u16 size, u8 shift, u8 behaviour.
  paths         u16 ranges, for each u16 pc (offset from PATHS, as in the game), u16 length,
                bytes: only the bytes reachable from the spawns of the stage
  node          u16 first event, u8 number of events, u8 type (0 END, 1 WAIT, 2 BRANCH,
                3 WAITUNTIL), u16 a, u16 b, u16 c
  event         u8 type (0 spawn, 1 raw), u8 length of the rest, data:
                spawn: u16 shape, u8 x3 strategy, s16 x, y, zrel, u16 path pc ($FFFF
                none), u8 modifications, for each u8 opcode, u8 length, bytes
                raw: u8 opcode, bytes of the record
  address       u8 bank, u16 address, u16 node
  site          u8 type (0 inline code, 1 RAM comparison, 2 mapif, 3 call to game
                code, 4 inline code with a single exit, 5 path opcode), u8 bank,
                u16 address, u8 length, bytes (addresses read / opcode and pc)
"""
import sys, os, io, copy, struct, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_rom = sys.argv[1]
_args = sys.argv[2:]
sys.argv = [sys.argv[0], _rom]
import mapc, pathc
from colldata import CollData
from course_shapes import course_shapes
# shapes created by the ported code, not by the map: elaser2 and the Nova Bomb (src/game/shots.h),
# the null shape, elaser2a (the enemies' lasers, src/game/strat.h)
EXTRA_SHAPES = (0xB369, 0xAF41, 0xACA1, 0xB34D,
                0xAEED,       # weapon $38's shot ($06:A9BE), the pillar's fall object (step 6)
                # course 1's boss (src/game/boss.c, step 7): the body turned, its four parts, the
                # homing missile (weapon $12), the hatch's zacos (C2F0, also a map shape)
                0xC280, 0xC248, 0xC29C, 0xC2B8, 0xC2D4, 0xBABC,
                # created by paths (spawn / spawnchild, src/game/logic.c path_make, 2026-11-18):
                # the pillar the robots carry (carriedlog's P_SET shape,pillar3_ns), the tower tops,
                # the robots
                0xB882, 0xBD78, 0xBB9C,
                0xC4CC,   # the wing repair object an item7 pod makes (strat.c repair_run)
                0xB1FD)   # the beam ball's shot (playerbeam, src/game/shots.c SHOT_BEAM)
# shapes the ported strategies create on one course only, which neither its map nor the measured
# inventory (course_shapes.py, none for 1-2) reaches; by the course's retail map entry. Without
# their collision data they never enter the collision list (src/game/coll.c CollRun), while on the
# SNES every shape has it. Found on 2026-12-21 by a run-time survey of the four courses (every
# object with HP, not colldisable and not an explosion, without collision data): course 1-2's
# boss could not be hit at all (its lasers passed through the turrets and the cover).
CODE_SHAPES = {
    0xD18E: (0xBE3C,     # the boss's cover, boss1cov_Istrat $08:8AC7 (src/game/boss1.c)
             0xBE58,     # its eight turrets, boss1turretL / R $08:891A / $08:8945
             0xB021,     # ball_strat's shot, $06:9C1E (src/game/strat.c)
             0xDD30,     # the space pylon's parts, spacepilonP_Istrat $09:F79A
             0xE270,     # shou0_Istrat, $0A:D615
             0xE4D8),    # the gate, $0A:E8D5 (src/game/strat.c)
}
pathc.ROM = mapc.ROM
ROM = mapc.ROM

END, WAIT, BRANCH, WAITUNTIL = 0, 1, 2, 3
CONTROL = (2, 4, 18, 138, 40, 42, 46, 120, 44, 124, 126, 128)
SITE_INLINE, SITE_RAM, SITE_MAPIF, SITE_CALL, SITE_INLINE1, SITE_PATH = range(6)


def addr_of(p):
    return p // 0x8000, 0x8000 | (p & 0x7FFF)


def trace_addr(ptr):
    """Convert the trace's MAPBANK:MAPPTR to a LoROM address in the archive."""
    bank, addr = ptr.split(':')
    return int(bank, 16), int(addr, 16) | 0x8000


# ---- map -> graph ---------------------------------------------------------------------------

def compile_graph(bank, addr, limit=8000):
    nodes, seen, sites, site_ix = [], {}, [], {}
    work = []

    def site(kind, p, info):
        key = (kind, p)
        if key not in site_ix:
            site_ix[key] = len(sites)
            sites.append((kind, p, info))
        return site_ix[key]

    def node_for(sim):
        key = (sim.p, sim.bank, tuple(sorted(sim.loops.items())), tuple(sim.stack))
        if key not in seen:
            if len(nodes) >= limit:
                raise RuntimeError('too many nodes')
            seen[key] = len(nodes)
            nodes.append(None)
            work.append((seen[key], sim))
        return seen[key]

    def fork(sim, p):
        s2 = copy.deepcopy(sim)
        s2.p = p
        return s2

    node_for(mapc.MapSim(bank, addr))
    while work:
        ix, sim = work.pop()
        start = addr_of(sim.p)
        events, term, spawned = [], None, []
        while term is None:
            p, op = sim.p, ROM[sim.p]
            if op == 120:
                q, exits = mapc.inline_end(p + 1, sim.bank)
                targets = []
                for e in [q] + [mapc.off(sim.bank, e | 0x8000) for e in exits]:
                    if e not in targets:
                        targets.append(e)
                if len(targets) > 1:
                    reads = mapc.inline_reads(p, q)
                    # SFST branches are binary. A block with three or more exits tests
                    # the non-fallthrough exits in ROM order. Further tests have the
                    # address of their LDX #target / RTL, so the runtime can identify them.
                    decisions = [site(SITE_INLINE, p, reads)]
                    for target in targets[2:]:
                        load = next(i for i in range(p + 1, q - 3)
                                    if ROM[i] == 0xA2 and ROM[i+3] == 0x6B
                                    and mapc.off(sim.bank, mapc.w(i+1)) == target)
                        decisions.append(site(SITE_INLINE, load, reads))
                    continuation = node_for(fork(sim, targets[0]))
                    destinations = [node_for(fork(sim, target)) for target in targets[1:]]
                    for idx in reversed(range(len(decisions))):
                        term = (BRANCH, decisions[idx], continuation, destinations[idx])
                        if idx:
                            continuation = len(nodes)
                            nodes.append(dict(start=addr_of(sites[decisions[idx]][1]),
                                              events=[], term=term))
                else:
                    site(SITE_INLINE1, p, mapc.inline_reads(p, q))
                    events.append(('raw', 120, ROM[p + 1:q]))
                    sim.p = q
                continue
            if op in (124, 126, 128):
                ram = '$%06X' % mapc.l(p + 1)
                s = site(SITE_RAM, p, [ram, '%s #%d' % ({124: '<', 126: '>', 128: '=='}[op], ROM[p + 4])])
                jump = mapc.off(sim.bank, mapc.w(p + 5) | 0x8000)
                term = (BRANCH, s, node_for(fork(sim, p + 7)), node_for(fork(sim, jump)))
                continue
            if op == 44:
                s = site(SITE_MAPIF, p, ['$%06X' % mapc.l(p + 1)])
                jump = node_for(fork(sim, mapc.off(sim.bank, mapc.w(p + 4) | 0x8000)))
                # MAP1_3A1/A2 poll entry and miss separately. Each failed
                # mapif yields one unit before the following instruction.
                if addr_of(p) in ((13, 0xABF8), (13, 0xABFE), (13, 0xAE58), (13, 0xAE5E),
                                  (13, 0xD23F), (13, 0xD25D)):
                    resume = node_for(fork(sim, p + 6))
                    term = (BRANCH, s, len(nodes), jump)
                    nodes.append(dict(start=addr_of(p), events=[], term=(WAIT, 1, resume)))
                else:
                    term = (WAITUNTIL, s, jump)
                continue
            if op == 122:
                site(SITE_CALL, p, ['%02X:%04X' % (ROM[p + 3], (mapc.w(p + 1) + 1) & 0xFFFF)])
            # Armada's map_farships macros place speed, depth and score records AFTER
            # the spawn's wait. Keep them on the following node so they run at
            # the measured tick. Same-node modifiers still belong to the spawn.
            delayed = (bank == 0x0D and (addr | 0x8000) == 0xD1E9 and not spawned
                       and op in (50, 54, 56, 62, 90, 132))
            if delayed or (op not in CONTROL and op not in mapc.SPAWN_OPS and op not in mapc.MOD_OPS):
                events.append(('raw', op, ROM[p + 1:p + mapc.OPS[op][1]]))
            # the node's spawn list stays the same from one record to the next: the records that
            # modify the last object created (mapsetpath, rotations, variables) arrive in a
            # step after the spawn one and are attached to it
            n0 = len(spawned)
            wait = sim.step(0, 0, spawned)
            for sp in spawned[n0:]:
                events.append(('spawn', sp))
            if sim.ended:
                term = (END,)
            elif wait is not None:
                term = (WAIT, wait, node_for(copy.deepcopy(sim)))
        nodes[ix] = dict(start=start, events=events, term=term)
    return nodes, sites


# ---- reachable paths -----------------------------------------------------------------------

def path_reach(starts):
    """path bytes reachable from the given pcs (jumps, gosub, inline code, children created
    by the spawn opcodes); path opcodes that depend on the game"""
    seen, todo, lo, hi, psites = set(), list(starts), None, None, {}
    covered = set()
    runtime_ops = ('start65816', 'hitwall', 'findshape', 'findnextshape', 'shapedead',
                   'shapedistless', 'randomgoto', 'faceplayer', 'waitfaceplayer', 'notfriend',
                   'withinrange', 'ifleft', 'ifright', 'ifabove', 'ifbelow', 'importb', 'importw',
                   'iflevel', 'playerdead', 'almostdead', 'ifhitflag', 'ifflag', 'setrandomb', 'setrandomw')
    unknown = set()
    while todo:
        pc = todo.pop() & 0xFFFF
        while pc not in seen:
            seen.add(pc)
            op = pathc.semantic(pathc.r8(pc))
            if op not in pathc.OPS:
                unknown.add((pc, op))
                break
            name, n, tgt = pathc.OPS[op]
            if name in runtime_ops:
                psites[pc] = name
            if op == 113:
                q, exits = pc + 1, []
                while q < pc + 2048:
                    if pathc.r8(q) == 0xA9 and pathc.r8(q + 3) == 0x6B:
                        exits.append(pathc.r16(q + 1))
                        if pathc.r16(q + 1) == (q + 4) & 0xFFFF:
                            break
                    q += 1
                n = q + 4 - pc
                todo += exits
            if op in (63, 64, 65, 120):
                todo.append(pathc.r16(pc + 3))       # path of the child
            if op == 93:
                todo.append(pathc.r16(pc + 1))       # always: the trigger's routine (step 6k)
            if op == 95:
                todo.append(pathc.r16(pc + 1))       # force: where the path goes on after its trigger
            end = pc + n
            covered.update(range(pc, end))
            lo = pc if lo is None else min(lo, pc)
            hi = end if hi is None else max(hi, end)
            if tgt is not None:
                todo.append(pathc.r16(pc + tgt))
            if name in ('end', 'remove', 'goto', 'igoto', 'return', 'kill', 'break'):
                break
            pc = end & 0xFFFF
    # contiguous ranges of the reachable bytes (pc, length)
    ranges, cur = [], None
    for b in sorted(covered):
        if cur and b == cur[0] + cur[1]:
            cur[1] += 1
        else:
            cur = [b, 1]
            ranges.append(cur)
    return ranges, psites, unknown


# ---- writing and reading ----------------------------------------------------------------------

def istrat_path(strat):
    """the path an initial strategy sets itself (s_set_path x, path: REP #$20, LDA #pc, STA $28,X at its
    start), e.g. 1-2's break_meteor_istrat ($00:FAA5: path break2) and break_meteort_istrat ($00:FABA:
    break1), SF/STRAT/D3STRATS.ASM; None if it does not start so"""
    a = pathc.off(strat >> 16, strat & 0xFFFF)
    b = ROM[a:a + 7]
    if (strat & 0xFFFF) >= 0x8000 and b[0:3] == bytes((0xC2, 0x20, 0xA9)) and b[5:7] == bytes((0x95, 0x28)):
        return b[3] | b[4] << 8
    return None


# the mother maps (SF/MAPS/MOTHERS.ASM, run by $03:FB7C for an object the map's mapmother made,
# from its al_ptr: offsets from $05:8000): command byte (the offset in the jump table $03:FB9F),
# u16 wait, then by command (the runner's handlers, read with dis65816.py): 0 motherobj (s16 x, y,
# z, u16 shape, u24 strategy), 2 motherloop (u16 target, u8 count, u8 -), 4 motherend, 6 motherrnd
# (u16 x, y, z ranges, shape, strategy), 8 mothergoto (u16 target), 10 motherwait, 12 mothercnt
# (u16 shape), 14 motherjump (u16 value, u16 target, u8 test)
MOTHER_SIZE = {0: 14, 2: 6, 4: 3, 6: 14, 8: 5, 10: 3, 12: 5, 14: 8}


def mother_prog(x):
    """the mother program at $05:8000 + x: (first offset, its bytes, the strategies it spawns)"""
    rd = lambda q: ROM[5 * 0x8000 + q] | ROM[5 * 0x8000 + q + 1] << 8
    seen, todo, lo, hi, strats = set(), [x], x, x, set()
    while todo:
        q = todo.pop()
        while q not in seen:
            seen.add(q)
            c = ROM[5 * 0x8000 + q]
            if c not in MOTHER_SIZE:
                raise ValueError('mother command %d at $05:%04X' % (c, 0x8000 + q))
            n = MOTHER_SIZE[c]
            lo, hi = min(lo, q), max(hi, q + n)
            if c in (0, 6):
                a = 5 * 0x8000 + q
                strats.add(ROM[a + 11] | ROM[a + 12] << 8 | ROM[a + 13] << 16)
            if c == 4:
                break
            if c == 8:
                q = rd(q + 3)
                continue
            if c == 2:
                todo.append(rd(q + 3))
            if c == 14:
                todo.append(rd(q + 5))
            q += n
    return lo, ROM[5 * 0x8000 + lo:5 * 0x8000 + hi], strats


def mother_mod(sp):
    """a mapmother spawn's program as a record of its own (opcode 10: u16 start, u16 first offset,
    the bytes; little-endian like the map's), None for the other spawns"""
    if sp.get('op') != 'mapmother':
        return None
    x = mapc.w(sp['at'] + 14) & 0x7FFF
    lo, prog, _ = mother_prog(x)
    data = struct.pack('<HH', x, lo) + prog
    if len(data) > 200:
        raise ValueError('mother program at $05:%04X: %d bytes' % (0x8000 + x, len(data)))
    return ('mapmother', data.hex())


def pack(nodes, sites, path_starts):
    evs, node_recs = [], []
    for nd in nodes:
        first = len(evs)
        for e in nd['events']:
            if e[0] == 'spawn':
                sp = e[1]
                mm = mother_mod(sp)
                if mm:
                    sp = dict(sp, mods=[mm] + sp.get('mods', []))
                mods = b''.join(struct.pack('>BB', mapc.OPS_BY_NAME[m[0]], len(bytes.fromhex(m[1]))) +
                                bytes.fromhex(m[1]) for m in sp.get('mods', []))
                pcs = [m[1] for m in sp.get('mods', []) if m[0] == 'mapsetpath']
                pc = int(pcs[0][2:4] + pcs[0][0:2], 16) if pcs else (istrat_path(sp['strat']) or 0xFFFF)
                body = struct.pack('>HBBBhhhHB', sp['shape'], sp['strat'] >> 16, (sp['strat'] >> 8) & 255,
                                   sp['strat'] & 255, sp['x'], sp['y'], sp['zrel'], pc,
                                   len(sp.get('mods', []))) + mods
                evs.append(struct.pack('>BB', 0, len(body)) + body)
            else:
                body = struct.pack('>B', e[1]) + bytes(e[2])
                evs.append(struct.pack('>BB', 1, len(body)) + body)
        t = nd['term']
        a = b = c = 0
        if t[0] == WAIT: a, b = t[1], t[2]
        elif t[0] == BRANCH: a, b, c = t[1], t[2], t[3]
        elif t[0] == WAITUNTIL: a, b = t[1], t[2]
        node_recs.append(struct.pack('>HBBHHH', first, len(evs) - first, t[0], a & 0xFFFF, b, c))
    addrs = sorted({(nd['start'], i) for i, nd in enumerate(nodes)}, key=lambda x: (x[0], x[1]))
    first_of = {}
    for (bk, ad), i in addrs:
        first_of.setdefault((bk, ad), i)
    addr_recs = [struct.pack('>BHH', bk, ad, i) for (bk, ad), i in sorted(first_of.items())]
    # Preserve reverse lookup for Meteor's building and recap loops.
    # SfsNodeOfAddr still selects the first occurrence when starting from an address.
    for (bk, ad), i in addrs:
        if (nodes[0]['start'] == (13, 0xD4AC) and bk == 13
                and ad in (0xB79C, 0xB7A7, 0xCF67) and i != first_of[bk, ad]):
            addr_recs.append(struct.pack('>BHH', bk, ad, i))
    ranges, psites, unknown = path_reach(path_starts)
    paths = struct.pack('>H', len(ranges)) + b''.join(
        struct.pack('>HH', pc, n) + bytes(pathc.r8(pc + i) for i in range(n)) for pc, n in ranges)
    base, plen = len(ranges), sum(n for _, n in ranges)
    site_recs = []
    for kind, p, info in sites:
        bk, ad = addr_of(p)
        txt = ' '.join(info).encode()
        site_recs.append(struct.pack('>BBHB', kind, bk, ad, len(txt)) + txt)
    for pc, name in sorted(psites.items()):
        txt = name.encode()
        site_recs.append(struct.pack('>BBHB', SITE_PATH, 0x04, pc, len(txt)) + txt)
    cd = CollData(ROM)
    ship = cd.ship()
    measured = course_shapes(nodes[0]['start'])
    shapes = {e['shape'] for e in unpack_spawns(evs)} | set(EXTRA_SHAPES) | set(ship) | set(measured)
    entry = nodes[0]['start']
    shapes |= set(CODE_SHAPES.get(entry[1], ())) if entry[0] == 0x0D else set()
    for sh in sorted(shapes):
        cd.shape(sh)
    coll = struct.pack('>HH4H', len(cd.shapes), len(cd.boxes), *ship) + b''.join(
        struct.pack('>Hhhhh', sh, *v) for sh, v in sorted(cd.shapes.items())) + b''.join(
        struct.pack('>hBBhhhhhhBB', b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7], b[8], b[9], 0) for b in cd.boxes)
    if measured:
        # Header offsets as in logic_aux.py. The collision row already contains sh_zmax.
        coll += b'META' + b''.join(
            struct.pack('>HBB', struct.unpack_from('<H', ROM, (sh & 0x7fff) + 16)[0],
                        ROM[(sh & 0x7fff) + 7], measured.get(sh, 0)) for sh in sorted(shapes))
    secs = [b''.join(node_recs), b''.join(evs), b''.join(addr_recs), b''.join(site_recs), paths, coll]
    hdr_len = 4 + 2 * 7 + 4 * 6
    offs, o = [], hdr_len
    for s in secs:
        offs.append(o)
        o += len(s)
    hdr = b'SFST' + struct.pack('>HHHHHHH', 2, len(nodes), len(evs), len(site_recs), len(addr_recs),
                                base, plen) + struct.pack('>6I', *offs)
    return hdr + b''.join(secs), dict(nodes=len(nodes), events=len(evs), sites=len(site_recs),
                                      addrs=len(addr_recs), paths=plen, path_ranges=base,
                                      sections=[len(s) for s in secs], unknown=unknown,
                                      coll_shapes=len(cd.shapes), coll_boxes=len(cd.boxes))


def unpack_spawns(evs):
    """the spawns of packed event records (for the shapes of the collision section)"""
    out = []
    for e in evs:
        if e[0] == 0:
            out.append(dict(shape=struct.unpack('>H', e[2:4])[0]))
    return out


def unpack(data):
    assert data[:4] == b'SFST'
    ver, nn, ne, ns, na, base, plen = struct.unpack('>HHHHHHH', data[4:18])
    o_nodes, o_evs, o_addr, o_sites, o_paths = struct.unpack('>5I', data[18:38])
    assert ver == 2
    nodes = [struct.unpack('>HBBHHH', data[o_nodes + 10 * i:o_nodes + 10 * i + 10]) for i in range(nn)]
    evs, p = [], o_evs
    for _ in range(ne):
        kind, ln = data[p], data[p + 1]
        body = data[p + 2:p + 2 + ln]
        if kind == 0:
            shape, s0, s1, s2, x, y, zr, pc, nm = struct.unpack('>HBBBhhhHB', body[:14])
            evs.append(dict(kind='spawn', shape=shape, strat=s0 << 16 | s1 << 8 | s2, x=x, y=y, zrel=zr,
                            pc=pc, nmods=nm))
        else:
            evs.append(dict(kind='raw', op=body[0], data=body[1:]))
        p += 2 + ln
    addrs = {}
    for i in range(na):
        bk, ad, nd = struct.unpack('>BHH', data[o_addr + 5 * i:o_addr + 5 * i + 5])
        addrs.setdefault((bk, ad), nd)
    sites, p = [], o_sites
    for _ in range(ns):
        _, bank, addr, length = struct.unpack_from('>BBHB', data, p)
        sites.append((bank, addr))
        p += 5 + length
    return dict(nodes=nodes, events=evs, addrs=addrs, sites=sites,
                path_base=base, paths=data[o_paths:o_paths + plen])


def read_trace(path):
    with open(path) as trace:
        next(trace)
        for line in trace:
            _, tick, ptr, cnt, lz, pz, *_ = line.split()
            yield int(tick), ptr, int(cnt), int(lz), int(pz)


def check_branches(arc, rows):
    """Compare each observed transition from a branch to its next wait.

    Start each check from the preceding snapshot so a wait or a missed decision
    elsewhere in the recording cannot affect it.
    """
    nodes, addrs = arc['nodes'], arc['addrs']
    matched = ambiguous = unmatched = 0
    for before, after in zip(rows, rows[1:]):
        _, ptr, cnt, lz, _ = before
        tick, next_ptr, next_cnt, next_lz, _ = after
        start = addrs.get(trace_addr(ptr))
        dz = mapc.wrap16(next_lz - lz)
        if start is None or abs(dz) > 2000 or cnt - dz >= 0 or nodes[start][2] != BRANCH:
            continue
        expected = addrs.get(trace_addr(next_ptr))
        pending = [(start, (), frozenset())]
        candidates = set()
        while pending:
            node, choices, visited = pending.pop()
            if node in visited:
                continue
            _, _, kind, a, b, c = nodes[node]
            if kind == WAIT and (a, b) == (next_cnt, expected):
                candidates.add(choices)
            elif kind == BRANCH:
                pending.append((b, choices + ((a, 0),), visited | {node}))
                pending.append((c, choices + ((a, 1),), visited | {node}))
        if len(candidates) == 1:
            matched += 1
            choices = ', '.join('%02X:%04X=%d' % (*arc['sites'][site], choice)
                                for site, choice in candidates.pop())
            print(f'tick {tick}: {choices} -> {next_ptr} count {next_cnt}')
        elif candidates:
            ambiguous += 1
            print(f'tick {tick}: {len(candidates)} paths to {next_ptr} count {next_cnt}')
        else:
            unmatched += 1
            print(f'tick {tick}: no branch path to {next_ptr} count {next_cnt} from {ptr}')
    print(f'branch transitions: {matched} unique, {ambiguous} ambiguous, {unmatched} unmatched')


def replay(arc, rows, choices=None):
    """the archive on the recorded player z (rows of tools/oracle/map_trace.py from the
    first tick of the stage): spawns with tick and z, like mapc.py sim. Restarts from the checkpoint
    like mapc.py (jump of the player z): restart from the node of the recorded address.
    choices: {BRANCH node: 0/1}, default 0 (the exit that continues)."""
    choices = choices or {}
    nodes, evs = arc['nodes'], arc['events']
    t0, ptr0, cnt, lz, _ = rows[0]
    cur = arc['addrs'][trace_addr(ptr0)]
    spawns = []

    start_of = {nd: ad for ad, nd in arc['addrs'].items()}
    decisions = []

    def run(ix, t, lzn, out, want=None):
        """runs node ix and those that follow in the same tick; returns (wait, next).
        want = (pointer, counter) recorded at the end of the tick: at a BRANCH the chosen exit
        is tried first (choices, by default the one that continues), and if it does not lead to the
        recorded state the other one; the choice taken is recorded in decisions"""
        guard = 0
        while True:
            guard += 1
            if guard > 1000:
                raise RuntimeError('nodes without wait')
            first, n, kind, a, b, c = nodes[ix]
            for e in evs[first:first + n]:
                if e['kind'] == 'spawn':
                    out.append(dict(e, tick=t, z=mapc.wrap16(lzn + e['zrel'])))
            if kind == END:
                return None, None
            if kind == WAIT:
                return a, b
            if kind == BRANCH:
                order = [c, b] if choices.get(ix, 0) else [b, c]
                if want is not None:
                    for nxt in order:
                        tmp = []
                        w_, p_ = run(nxt, t, lzn, tmp, None)
                        st = start_of.get(p_) if p_ is not None else None
                        if st is not None and (st, w_) == want:
                            if nxt != order[0]:
                                decisions.append((t, ix, nxt == c))
                            out.extend(tmp)
                            return w_, p_
                ix = order[0]
                continue
            if kind == WAITUNTIL:
                return 1, ix               # false condition: retry at the next tick

    pending = cur                          # node to run when the counter goes below zero
    prev_lz = lz
    for t, ptr, rcnt, lzn, _ in rows[1:]:
        if abs(mapc.wrap16(lzn - prev_lz)) > 2000:
            pending = arc['addrs'][trace_addr(ptr)]
            cnt, prev_lz, lz = rcnt, lzn, lzn
            continue
        prev_lz = lzn
        cnt -= mapc.wrap16(lzn - lz)
        lz = lzn
        while cnt < 0 and pending is not None:
            wait, pending = run(pending, t, lzn, spawns, (trace_addr(ptr), rcnt))
            if wait is None:
                break
            cnt = wait
    replay.decisions = decisions
    return spawns


if __name__ == '__main__':
    mapc.OPS_BY_NAME = {v[0]: k for k, v in mapc.OPS.items()}
    cmd = _args[0]
    if cmd == 'pack':
        bk, ad = _args[1].split(':')
        nodes, sites = compile_graph(int(bk, 16), int(ad, 16))
        starts = set()
        for nd in nodes:
            for e in nd['events']:
                if e[0] == 'spawn':
                    for m in e[1].get('mods', []):
                        if m[0] == 'mapsetpath':
                            starts.add(int(m[1][2:4] + m[1][0:2], 16))
                    if istrat_path(e[1]['strat']) is not None:
                        starts.add(istrat_path(e[1]['strat']))
                    if e[1].get('op') == 'mapmother':       # what its program spawns
                        for st in mother_prog(mapc.w(e[1]['at'] + 14) & 0x7FFF)[2]:
                            if istrat_path(st) is not None:
                                starts.add(istrat_path(st))
        data, info = pack(nodes, sites, sorted(starts))
        open(_args[2], 'wb').write(data)
        print('%s: %d bytes; nodes %d, events %d, addresses %d, sites %d, paths %d bytes in %d ranges '
              '(%d starts)' % (_args[2], len(data), info['nodes'], info['events'], info['addrs'],
                              info['sites'], info['paths'], info['path_ranges'], len(starts)))
        print('  sections (nodes, events, addresses, sites, paths): %s bytes' % info['sections'])
        kinds = {}
        for k, p, inf in sites:
            kinds[k] = kinds.get(k, 0) + 1
        print('  map sites: %d inline code with more than one exit, %d RAM comparisons, %d mapif, '
              '%d calls to game code, %d inline code with one exit' % tuple(
                  kinds.get(k, 0) for k in range(5)))
        for k, p, inf in sites:
            if k in (SITE_INLINE, SITE_RAM, SITE_MAPIF):
                print('    %s %02X:%04X reads %s' % (['inline', 'RAM', 'mapif'][k], *addr_of(p), ' '.join(inf)))
        if info['unknown']:
            print('  undecoded path opcodes: %s' % sorted(info['unknown'])[:10])
    elif cmd == 'branches':
        arc = unpack(open(_args[1], 'rb').read())
        first_tick = int(_args[3]) if len(_args) > 3 else 0
        check_branches(arc, [r for r in read_trace(_args[2]) if r[0] >= first_tick])
    elif cmd == 'check':
        arc = unpack(open(_args[1], 'rb').read())
        trace_tsv, objs_tsv = _args[2], _args[3]
        tick = int(_args[4]) if len(_args) > 4 else None
        with contextlib.redirect_stdout(io.StringIO()):
            ref = mapc.compare(trace_tsv, objs_tsv, tick)
        rows = list(read_trace(trace_tsv))
        start = next(i for i, r in enumerate(rows) if r[1].startswith('0D:') and (tick is None or r[0] >= tick))
        rows = rows[start:]
        missing = [(t, ptr) for t, ptr, *_ in rows if trace_addr(ptr) not in arc['addrs']]
        print('trace pointers in archive: %d of %d (from tick %d)' %
              (len(rows) - len(missing), len(rows), rows[0][0]))
        if missing:
            print('  first missing pointer: tick %d %s' % missing[0])
        got = replay(arc, rows)
        key = lambda s: (s['tick'], s['shape'], s['x'], s['y'], s['z'])
        a, b = sorted(map(key, ref)), sorted(map(key, got))
        print('spawns from the map simulator %d, from the archive %d: %s' % (
            len(a), len(b), 'equal' if a == b else 'DIFFERENT'))
        for t, ix, alt in replay.decisions:
            print('  tick %d: BRANCH at node %d, the game took the other exit' % (t, ix))
        if a != b:
            sa, sb = set(a), set(b)
            print('  simulator only: %s' % sorted(sa - sb)[:5])
            print('  archive only: %s' % sorted(sb - sa)[:5])
