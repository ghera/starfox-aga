# Star Fox AGA

A work-in-progress fan port of the SNES Star Fox to the Amiga 1200 AGA, written
from scratch in C and 68k assembly, with no Super FX.

**Version 0.5.695**

### Status

- **Level 1 playable**: Corneria, from the launch to the boss and the course clear.
- **Music and sound effects**: the songs of the intro, the title, the launch, Corneria, its boss
  and the course clear, converted from the original's and played by Light Speed Player on three
  channels; the effects are mixed onto the fourth by the Audio Mixer. The songs are in
  `StarFoxAGA/music/`: without them the game plays with no music, the effects still on.

This repository holds the distribution only: when the project is complete, all of its source
code will be released too.

## Files

| | |
|---|---|
| `StarFoxAGA/` | the game: copy it to your hard disk |
| `extractor/` | makes `StarFoxAGA/starfox.dat` and `StarFoxAGA/intro.dat` from your ROM |
| `LICENSE.md` | the game's licence (also in `StarFoxAGA/Licenses/`, with the MIT notices of the music and effects players) |
| `CHANGELOG.md` | what changed in each version |
| `README.md` | this file |

## Requirements

- Amiga 1200 (AGA), 68020 or better, Kickstart 3.1, 4 MB of Fast RAM, a hard disk. Tested in
  WinUAE (cycle-exact); real hardware still to be confirmed.
- At least 1.25 MB of chip RAM free when the game starts (1.1 MB with the `INTRO` tooltype off),
  plus up to 95 KB for the song playing. A Workbench in many
  colours, with a backdrop picture or many windows open, can leave too little: the game then runs
  without sound effects (the report says so). Close windows, use fewer colours, or set the
  `CLOSEWB` tooltype, which closes the Workbench while you play.
- On your PC: Python 3, and a Star Fox (USA) SNES ROM image that you own.

## Installing

The game does not contain the original's data (models, the stage, palettes, the HUD, the radio
messages). You make it from your own ROM, on your PC:

```
python3 extractor/extract.py starfox.sfc StarFoxAGA/starfox.dat
```

It takes a few seconds, checks that the ROM is the right one (Star Fox USA, with or without a copier
header) and sends nothing anywhere. It writes `starfox.dat` and, next to it, `intro.dat` (the space
intro and the title screen). Then copy the `StarFoxAGA` drawer, with both files in it, to the
Amiga's hard disk.

## How to use

There are two ways to start it.

### From the Workbench

Open the `StarFoxAGA` drawer and double-click the `starfox` icon. The options are the icon's
tooltypes (select the icon, then Icons > Information...): it comes with all of them off, in
parentheses; remove the parentheses to turn one on.

| Tooltype | |
|---|---|
| `SNESVIEW` | the 3D in the SNES's 224 x 192 area (default: the whole screen) |
| `SIMPLESHADOWS` | an ellipse under each object instead of the game's own shadows |
| `12BITBARS` | the sky as 12-bit Copper bars instead of the 24-bit sky: faster in the explosions on an A1200 |
| `NODEBRIS` | a destroyed object shows only its explosion, no flying polygons |
| `NTSC` / `PAL` | 320x200 at 60 Hz / 320x256 at 50 Hz (default: the machine's) |
| `BENCH` | the benchmark instead of the game |
| `NOCD32` | no CD32 pad detection |
| `CLOSEWB` | closes the Workbench while playing, to free its chip RAM (see Requirements) |
| `NOSLOWDOWN` | the game keeps its speed when a frame takes too long |

At the end (Esc, or the benchmark's end) a window shows the report; close it to go back.

### From a Shell

Go to the drawer and start the launcher, a text menu of the same settings:

```
cd DH0:StarFoxAGA
launcher
```

The controls and the menu appear. The number keys choose the settings (the one in brackets is the
current one):

```
Graphics
  Size     1) SNES     2) [Full]
  Shadows  3) Simple   4) [Full]
  Bars     5) 12-bit   6) [24-bit]
  Debris   7) Off      8) [On]
  Video    9) [NTSC]   0) PAL

P) Play   B) Benchmark   Esc) Quit
```

- Size SNES: the 3D in the SNES's 224 x 192 area; Full: the whole screen.
- Shadows Simple: an ellipse under each object; Full: the game's own.
- Bars 12-bit: the sky as 12-bit Copper bars, faster in the explosions on an A1200; 24-bit: the
  24-bit sky.
- Debris Off: a destroyed object shows only its explosion, no flying polygons.
- It starts with every setting at maximum and the machine's video standard.

The game can also be started directly, the tooltypes' words as options: `starfox HELP` lists
them, for example `starfox SNESVIEW SIMPLESHADOWS 12BITBARS NODEBRIS` (the light settings of an A1200).

It needs `starfox.dat` next to it; `intro.dat` (the intro and the title, without it the game starts
straight away) and `sfx.dat` (the sound effects) are optional.

The benchmark flies a fixed route from the launch tunnel to mid-course (about 65 s), then prints the
report: frames, average fps, 1% and 0.1% lows, polygons per second. In Play, Esc returns to the
launcher (or the Workbench) with the same report.

## Controls

| Action | CD32 pad | Joystick | Keyboard (one hand / the other) |
|---|---|---|---|
| fly | D-pad | stick | Arrows / WASD |
| lasers | red | 1st button | Ctrl / Return |
| Nova Bomb | blue | | Space |
| boost | green | 2nd + up | L-Shift / R-Shift |
| brake | yellow | 2nd + down | L-Alt / R-Alt |
| tilt (twice: barrel roll) | <<, >> | 2nd + left, right | Z, X / N, M |

CD32 pad: port 2, detected at startup. The report shows "controller: CD32 pad" or "joystick".
Detection drives pin 5 of port 2 low for a moment, which the CD32 pad needs; the `NOCD32` option
skips it (pin 5 never driven).

Joystick: port 2; 1st, 2nd are its fire buttons (on a Master System pad buttons 1 and 2, on a Mega
Drive pad B and C). 2nd held keeps the tilt on the last side pushed.

Keyboard: every action has a key for each hand: Arrows + Z, X + Ctrl + L-Shift + L-Alt, or
WASD + N, M + Return + R-Shift + R-Alt; Space between the two.

## Technical notes

- 320x200 (NTSC) or 320x256 (PAL), 16 colours
- flat-shaded polygons with the original SNES dither and shadows
- game logic at the original's 20 Hz, rendering uncapped with interpolation, triple buffering
- mountain / cloud strip in a second playfield (dual playfield, 64-bit fetch)
- tilting sky and ground gradients rebuilt by the Copper
- the Blitter clears the screen buffers and redraws the mountain strip in parallel with the CPU,
  chained by its interrupt; the polygons are filled by the 68020
- HUD on hardware sprites
- explosions, smoke and Super FX particles drawn by the 68020 in the 3D playfield, scaled and
  depth-sorted with the polygons

## Benchmarks of this version

WinUAE cycle-exact, NTSC, 4 MB of Fast RAM.

A1200, 68020 14 MHz, `SNESVIEW SIMPLESHADOWS 12BITBARS NODEBRIS`:

```
  1243 frames in 65.14 s
  average    19.08 fps  (52.38 ms)
  1% low     9.51 fps  (105.10 ms)
  0.1% low   7.99 fps  (125.12 ms)
  polygons/s  average 1280, best second 2724
  polygons/frame  average 67, max 271
```

Blizzard 1230, 68030 50 MHz, maximum settings:

```
  1629 frames in 65.14 s
  average    25.07 fps  (39.87 ms)
  1% low     14.58 fps  (68.56 ms)
  0.1% low   11.98 fps  (83.41 ms)
  polygons/s  average 2213, best second 4715
  polygons/frame  average 88, max 305
```

## Thanks

This port would not exist without three projects. Star Fox AGA is not a fork of any of them,
but they were essential throughout its development:

- [**ultrastarfox**](https://github.com/Sunlitspace542/ultrastarfox): the game's own source code, which
  can be built again; we read it to port the original's logic and the way it draws, routine by
  routine.
- [**StarFoxSNESRecomp**](https://github.com/mstan/StarFoxSNESRecomp): its static recompilation of the game
  and its framework let us run the original on a PC and compare our port with it frame by frame, and
  taught us the layout of the retail ROM.
- [**starfox-enhanced**](https://github.com/kandowontu2/starfox-enhanced): its source port, built on
  ultrastarfox, was our reference for how the original draws its scenes and how its game logic
  works.

Thank you to their authors.

The game has two players built in, both under the MIT licence, whose notices are in
`StarFoxAGA/Licenses/`: [**Light Speed Player**](https://github.com/arnaud-carre/LSPlayer) by Arnaud
Carré (the music) and the [**Audio Mixer**](https://github.com/DutchRetroGuy/AmigaAudioMixer) by
Jeroen Knoester (the sound effects).

## Licence

Star Fox AGA is free for non-commercial use under the
[PolyForm Noncommercial License 1.0.0](LICENSE.md). Of the original game it contains only the
sound effects and the songs, converted for the Amiga; the rest (models, the stage, palettes, the
HUD, the radio messages) you make from your own ROM. Star Fox is a trademark of Nintendo; this is an unofficial fan
project.

Required Notice: Copyright (c) 2026 ghera

## Development

Developed with the help of AI coding assistants (Claude and DeepSeek): code, tools and analysis
were written with them, under the author's direction, and checked against the original game running
in an emulator.

Feedback welcome: please report your machine (CPU, Fast RAM, hard disk or emulator) and the report
printed at the end of the benchmark.

## Reporting a bug

Please open an issue at [github.com/ghera/starfox-aga/issues](https://github.com/ghera/starfox-aga/issues) with:

- **the machine**: the Amiga model, processor and its speed, Fast and Chip RAM, Kickstart and
  Workbench versions; on an emulator, which one and its settings (its configuration file is best);
- **the version** (the first line of `starfox HELP`, or the report's) and the options or tooltypes
  used;
- **what happened and what you expected**, with **screenshots**, and the report printed at the end
  if there is one;
- **the steps that make it happen again**.

## Legal

Non-commercial fan project (PolyForm Noncommercial 1.0.0). Star Fox is (c) Nintendo. This is not an
official product.
