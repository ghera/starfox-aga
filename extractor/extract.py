#!/usr/bin/env python3
"""tools/extract/extract.py ROM [OUT.dat]: the game's data files, starfox.dat and intro.dat, from your own ROM.

The program does not contain the original game's data (models, the stage, palettes, the HUD, the
radio messages): it loads them from starfox.dat at start (src/dat.c), and this script makes that
file from a Star Fox (USA) ROM image you own. Python 3, standard library only; nothing is sent
anywhere. Put the resulting starfox.dat in the same folder as the program. intro.dat, written next
to it, holds the space intro and the title screen: loaded only when they play, freed when the game
starts (2026-12-02); without it the game starts without the intro.

  python3 extract.py starfox.sfc                 writes starfox.dat in the current folder
  python3 extract.py starfox.sfc path/starfox.dat

How (2026-11-27, the user's decision for the distribution): the generators write the data as C
files (tools/sfdata/models_retail.py, comms_data.py, sintab.py, stagepack.py, and gen_rom.py here
for what used to be measured on emulator dumps), then tools/dat/datc.py lays them out as the
program expects. The program's build (src/Makefile) runs this same script on the developers' ROM,
so the layout is the same by construction; the list of the symbols the program uses is
tools/dat/starfox.syms (the build checks it), and the program refuses a file with another layout.

Options for the build: --cdir DIR keeps the C files there (src/Makefile compiles them to check
datc.py against gcc); --syms OUT.s and --map OUT.map are datc.py's; --roots FILE replaces
tools/dat/starfox.syms; --intro-h OUT.h and --intro-map OUT.map intro.dat's layout (datc.py --offsets).
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
SRC = os.path.join(os.path.dirname(TOOLS), 'src')


def where(sub, name):
    """a file next to this script (the distribution's flat folder, tools/dist/make-dist.sh), or
    in the repository's tree (tools/<sub>/name, or src/name for the headers)"""
    if os.path.exists(os.path.join(HERE, name)):
        return os.path.join(HERE, name)
    return os.path.join(SRC, name) if sub == 'src' else os.path.join(TOOLS, sub, name)


# every file the extraction needs besides this one (make-dist.sh copies them next to it)
FILES = [('extract', 'gen_rom.py'), ('dat', 'datc.py'), ('dat', 'starfox.syms'),
         ('sfdata', 'models_retail.py'), ('sfdata', 'comms_data.py'), ('sfdata', 'comms_render.py'),
         ('sfdata', 'sintab.py'), ('sfdata', 'planets.py'), ('sfdata', 'stars.py'),
         ('sfdata', 'stagepack.py'), ('sfdata', 'course_shapes.py'), ('sfdata', 'mapc.py'),
         ('sfdata', 'pathc.py'), ('sfdata', 'colldata.py'), ('sfdata', 'sf_decrunch.py'),
         ('src', 'models.h'), ('src', 'scene.h')]
sys.path.insert(0, os.path.dirname(where('sfdata', 'sf_decrunch.py')))
sys.path.insert(0, HERE)
import gen_rom  # noqa: E402

# Star Fox (USA), the ROM the tables were checked against (without a copier header)
ROM_CRC = 0x8FC4E6D0
ROM_SIZE = 1048576

# the C files in the order of the layout (do not reorder: the offsets follow it)
ORDER = ['scene_data.c', 'comms_data.c', 'sintab_data.c', 'planets_data.c', 'hud_data.c', 'pal_data.c',
         'cleartext_data.c', 'stagetext_data.c', 'scrtext_data.c', 'bands_data.c', 'live_rom.c']
HEADERS = ['models.h', 'scene.h']
# The data per course (AMIGA-PLAN.md 1-2, the user's decision of 2026-12-08: a shape used by more
# than one course of the route is resident, one used by a single course goes in that course's
# section). One entry per course: its SFAR section ID, the retail map its archive is packed from
# (docs/ROUTE-1-DATA.md) and the symbols its section carries. The current model library is also
# used by the intro and remains in the startup section.
COURSES = [
    # section 1: course 1-1, Corneria ($0D:CF8E). The column offsets (g_bg2tab) are
    # read by play.c on space courses too, so they must stay resident.
    (1, '0D:CF8E', 'g_stage_sfs', 'corneria1.sfs', True, 'course 1-1, Corneria ($0D:CF8E)',
     ['g_stage_sfs', 'g_stage_sfs_size', 'g_depth_thr',  # g_depth_off is resident for all courses
      'g_palette24',  # g_pal24_level also serves the planar text fallback on other courses
      'g_bandimg_row0', 'g_bandimg_rows', 'g_bandpal_n', 'g_bandpal', 'g_bandimg',
      # the course's own models (models_retail.py COURSE1_SHAPES, models.h ModelSet)
      'g_c_models', 'g_c_model_count', 'g_c_shadow_simple', 'g_c_model_retail',
      'g_c_model_retail_count', 'g_c_tex', 'g_c_tex_count', 'g_c_anim', 'g_c_anim_col']),
    # Section 3: the asteroid belt. Its star field is resident.
    (3, '0D:D18E', 'g_stage_sfs12', 'asteroid1.sfs', False, 'course 1-2, the asteroid belt ($0D:D18E)',
     ['g_stage_sfs12', 'g_stage_sfs12_size', 'g_c2_meta_be3c', 'g_c2_meta_d320', 'g_c2_meta_bf70',
      'g_c2_meta_d940', 'g_c2_meta_c344', 'g_c2_meta_e270', 'g_c2_meta_be58', 'g_c2_meta_d748', 'g_c2_meta_b26d',
      'g_c2_models', 'g_c2_model_count', 'g_c2_shadow_simple', 'g_c2_model_retail',
      'g_c2_model_retail_count', 'g_c2_tex', 'g_c2_tex_count', 'g_c2_anim', 'g_c2_anim_col',
      'g_c2_depth_thr']),
    (4, '0D:D1E9', 'g_stage_sfs13', 'armada1.sfs', False, 'course 1-3, the space armada ($0D:D1E9)',
     ['g_stage_sfs13',
      'g_stage_sfs13_size',
      'g_c3_models',
      'g_c3_model_count',
      'g_c3_shadow_simple',
      'g_c3_model_retail',
      'g_c3_model_retail_count',
      'g_c3_tex',
      'g_c3_tex_count',
      'g_c3_anim',
      'g_c3_anim_col',
      'g_c3_depth_thr']),
    (5, '0D:D4AC', 'g_stage_sfs14', 'meteor1.sfs', False, 'course 1-4, the meteor course ($0D:D4AC)',
     ['g_stage_sfs14',
      'g_stage_sfs14_size',
      'g_c4_models',
      'g_c4_model_count',
      'g_c4_shadow_simple',
      'g_c4_model_retail',
      'g_c4_model_retail_count',
      'g_c4_tex',
      'g_c4_tex_count',
      'g_c4_anim',
      'g_c4_anim_col',
      'g_c4_depth_thr']),
    (6, '0D:D528', 'g_stage_sfs15', 'venus1.sfs', False, "course 1-5, Venom's orbit ($0D:D528)",
     ['g_stage_sfs15',
      'g_stage_sfs15_size',
      'g_c5_models',
      'g_c5_model_count',
      'g_c5_shadow_simple',
      'g_c5_model_retail',
      'g_c5_model_retail_count',
      'g_c5_tex',
      'g_c5_tex_count',
      'g_c5_anim',
      'g_c5_anim_col',
      'g_c5_depth_thr']),
    (7, '0D:D5A5', 'g_stage_sfs16', 'venus2.sfs', False, "course 1-6, Venom's surface and final base ($0D:D5A5)",
     ['g_stage_sfs16',
      'g_stage_sfs16_size',
      'g_c6_models',
      'g_c6_model_count',
      'g_c6_shadow_simple',
      'g_c6_model_retail',
      'g_c6_model_retail_count',
      'g_c6_tex',
      'g_c6_tex_count',
      'g_c6_anim',
      'g_c6_anim_col',
      'g_c6_depth_thr']),
]
# the route map's and the briefing's data (planets.py, 2026-12-12): section 2 of starfox.dat, in
# the course's place while the map shows (the user: RAM as low as it goes; src/main.c loads it)
MAPSCREEN_ROOTS = ['g_map_rows', 'g_map_sphere_x', 'g_map_sphere_y', 'g_map_sphere_rotz',
                   'g_map_sphere_xc', 'g_map_sphere_yc', 'g_map_planetex', 'g_map_pal', 'g_map_comet',
                   'g_map_iconmask', 'g_map_route', 'g_map_ship', 'g_map_glyphs', 'g_map_planetnames',
                   'g_map_planetpos', 'g_map_planetsprs', 'g_map_nodes', 'g_map_travel',
                   'g_map_nodedots', 'g_map_legdots', 'g_map_legway', 'g_map_startpos',
                   'g_map_endpos', 'g_map_sphereslot', 'g_map_icons', 'g_map_brief', 'g_map_brief_px',
                   'g_map_uvtab', 'g_map_planes', 'g_over_planes', 'g_over_changes', 'g_over_pal']


def run(script, *args):
    r = subprocess.run([sys.executable, where('sfdata', script)] + list(args),
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if r.returncode:
        sys.exit('extract: %s failed:\n%s' % (script, r.stderr))


def main():
    ap = argparse.ArgumentParser(description='Makes starfox.dat from your Star Fox (USA) ROM.')
    ap.add_argument('rom', nargs='?')
    ap.add_argument('out', nargs='?', default='starfox.dat')
    ap.add_argument('--cdir')
    ap.add_argument('--syms')
    ap.add_argument('--map')
    ap.add_argument('--roots', default=where('dat', 'starfox.syms'))
    ap.add_argument('--intro-h')
    ap.add_argument('--intro-map')
    ap.add_argument('--intro-only', action='store_true', help=argparse.SUPPRESS)   # src/Makefile: OUT is intro.dat
    ap.add_argument('--no-intro', action='store_true', help=argparse.SUPPRESS)     # src/Makefile: starfox.dat only
    ap.add_argument('--files', action='store_true', help=argparse.SUPPRESS)   # make-dist.sh
    a = ap.parse_args()
    if a.files:
        print('\n'.join(where(s, n) for s, n in FILES))
        return
    if not a.rom:
        ap.error('the ROM is missing: python3 extract.py starfox.sfc')

    data = open(a.rom, 'rb').read()
    if len(data) % 1024 == 512:            # a copier header
        data = data[512:]
    crc = zlib.crc32(data) & 0xFFFFFFFF
    if len(data) != ROM_SIZE or crc != ROM_CRC:
        sys.exit('extract: %s is not the Star Fox (USA) ROM this program needs (size %d, CRC-32 %08X;'
                 ' expected %d, %08X)' % (a.rom, len(data), crc, ROM_SIZE, ROM_CRC))

    tmp = tempfile.mkdtemp(prefix='sfextract')
    try:
        rom = os.path.join(tmp, 'rom.sfc')
        open(rom, 'wb').write(data)
        cdir = a.cdir or tmp
        os.makedirs(cdir, exist_ok=True)
        c = lambda n: os.path.join(cdir, n)
        run('models_retail.py', rom, c('scene_data.c'))
        run('comms_data.py', rom, c('comms_data.c'))
        run('sintab.py', rom, c('sintab_data.c'))
        run('planets.py', rom, c('planets_data.c'))   # the route map's picture (course 1-2)
        run('stars.py', rom, c('stars12_data.c'))     # course 1-2's star field
        sfs = os.path.join(tmp, 'corneria1.sfs')
        run('stagepack.py', rom, 'pack', '0D:CF8E', sfs)
        isfs = os.path.join(tmp, 'intro.sfs')
        run('stagepack.py', rom, 'pack', '0D:F796', isfs)
        r = gen_rom.Rom(data)
        gen_rom.hud(r, c('hud_data.c'))
        gen_rom.pal(r, c('pal_data.c'))
        gen_rom.texts(r, cdir)
        gen_rom.band(r, c('bands_data.c'))
        gen_rom.stage(r, sfs, c('live_rom.c'), isfs, c('intro_rom.c'))
        for sid, addr, sym, name, tabs, comment, _ in COURSES[1:]:   # the later courses' archives
            sf = os.path.join(tmp, name)
            run('stagepack.py', rom, 'pack', addr, sf)
            gen_rom.stage(r, sf, c('course%d_rom.c' % sid), sym=sym, comment=comment, tabs=tabs)
            if not a.intro_only and sid - 1 in gen_rom.BACKGROUNDS:
                gen_rom.course_backgrounds(r, sid - 1, c('course%d_rom.c' % sid))

        cmd = [sys.executable, where('dat', 'datc.py'), '--seg', 'g_dat', '--out', a.out,
               '--syms', a.syms or os.path.join(tmp, 'syms.s'), '--roots', a.roots, '--rom', rom]
        if a.map:
            cmd += ['--map', a.map]
        for h in HEADERS:
            cmd += ['--header', where('src', h)]
        if not a.intro_only:
            for sid, _, _, _, _, _, roots in COURSES:
                cmd += ['--section', '%d:%s' % (sid, ','.join(roots + list(gen_rom.bg_names(sid - 1))))]
            for root in MAPSCREEN_ROOTS:
                cmd += ['--mapscreen-root', root]
            files = [c(n) for n in ORDER] + [c('course%d_rom.c' % sid) for sid, _, _, _, _, _, _ in COURSES[1:]]
            files.append(c('stars12_data.c'))
            r = subprocess.run(cmd + files, capture_output=True, text=True)
            if r.returncode:
                sys.exit('extract: datc.py failed:\n' + r.stdout + r.stderr)
            print(r.stdout.strip().split('\n')[-1])
        if a.no_intro:
            return
        # intro.dat (2026-12-02): the intro's and the title's data, next to starfox.dat
        iout = a.out if a.intro_only else os.path.join(os.path.dirname(os.path.abspath(a.out)), 'intro.dat')
        cmd = [sys.executable, where('dat', 'datc.py'), '--seg', 'g_introdat', '--out', iout,
               '--offsets', a.intro_h or os.path.join(tmp, 'intro.h'), '--rom', rom]
        if a.intro_map:
            cmd += ['--map', a.intro_map]
        for h in HEADERS:
            cmd += ['--header', where('src', h)]
        r = subprocess.run(cmd + [c('intro_rom.c')], capture_output=True, text=True)
        if r.returncode:
            sys.exit('extract: datc.py failed (intro.dat):\n' + r.stdout + r.stderr)
        print(r.stdout.strip().split('\n')[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
