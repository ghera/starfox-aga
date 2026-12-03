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
         ('sfdata', 'sintab.py'), ('sfdata', 'stagepack.py'), ('sfdata', 'mapc.py'),
         ('sfdata', 'pathc.py'), ('sfdata', 'colldata.py'), ('sfdata', 'sf_decrunch.py'),
         ('src', 'models.h'), ('src', 'scene.h')]
sys.path.insert(0, os.path.dirname(where('sfdata', 'sf_decrunch.py')))
sys.path.insert(0, HERE)
import gen_rom  # noqa: E402

# Star Fox (USA), the ROM the tables were checked against (without a copier header)
ROM_CRC = 0x8FC4E6D0
ROM_SIZE = 1048576

# the C files in the order of the layout (do not reorder: the offsets follow it)
ORDER = ['scene_data.c', 'comms_data.c', 'sintab_data.c', 'hud_data.c', 'pal_data.c',
         'cleartext_data.c', 'stagetext_data.c', 'scrtext_data.c', 'bands_data.c', 'live_rom.c']
HEADERS = ['models.h', 'scene.h']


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

        cmd = [sys.executable, where('dat', 'datc.py'), '--seg', 'g_dat', '--out', a.out,
               '--syms', a.syms or os.path.join(tmp, 'syms.s'), '--roots', a.roots, '--rom', rom]
        if a.map:
            cmd += ['--map', a.map]
        for h in HEADERS:
            cmd += ['--header', where('src', h)]
        if not a.intro_only:
            r = subprocess.run(cmd + [c(n) for n in ORDER], capture_output=True, text=True)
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
