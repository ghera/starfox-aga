# Star Fox AGA

A work-in-progress fan port of the SNES Star Fox (Corneria, course 1) to the Amiga 1200 AGA, written
from scratch in C and 68k assembly, with no Super FX.

Version 0.3.513.

## Files

| | |
|---|---|
| `StarFoxAGA/` | the game: copy it to your hard disk |
| `extractor/` | makes `StarFoxAGA/starfox.dat` from your ROM |
| `CHANGELOG.md` | what changed in each version |
| `README.md` | this file |

## Requirements

- Amiga 1200 (AGA), 68020 or better, Kickstart 3.1, 4 MB of Fast RAM, a hard disk. Tested in
  WinUAE (cycle-exact); real hardware still to be confirmed.
- On your PC: Python 3, and a Star Fox (USA) SNES ROM image that you own.

## Installing

The game does not contain the original's data (models, the stage, palettes, the HUD, the radio
messages). You make it from your own ROM, on your PC:

```
python3 extractor/extract.py starfox.sfc StarFoxAGA/starfox.dat
```

It takes a few seconds, checks that the ROM is the right one (Star Fox USA, with or without a copier
header) and sends nothing anywhere. Then copy the `StarFoxAGA` drawer, with `starfox.dat` in it, to
the Amiga's hard disk.

## How to use

Open a Shell, go to the drawer and start the menu:

```
cd Work:StarFoxAGA
menu
```

The controls and the menu appear. The number keys choose the settings (the one in brackets is the
current one):

```
Graphics
  Size     1) SNES   2) Full
  Shadows  3) None   4) Simple   5) Full
  Debris   6) Off    7) On
Video      8) NTSC   9) PAL

P) Play   B) Benchmark   Esc) Quit
```

- Size SNES: the 3D in the SNES's 224 x 192 area; Full: the whole screen.
- Shadows Simple: an ellipse under each object; Full: the game's own.
- Debris Off: a destroyed object shows only its explosion, no flying polygons.
- It starts with everything at its most and the machine's video standard.

The game can also be started directly: `starfox HELP` lists its options. It needs `starfox.dat`
next to it; `sfx.dat` (the sound effects) is optional.

The benchmark flies a fixed route from the launch tunnel to mid-course (about 65 s), then prints the
report: frames, average fps, 1% and 0.1% lows, polygons per second. In Play, Esc returns to the menu
with the same report.

## Controls

| Action | Keyboard (one hand / the other) | Joystick |
|---|---|---|
| fly | Arrows / WASD | stick |
| lasers | Ctrl / Return | 1st button |
| Nova Bomb | Space | |
| boost | left Shift / right Shift | 2nd + up |
| brake | left Alt / right Alt | 2nd + down |
| tilt (twice: barrel roll) | Z, X / N, M | 2nd + left, right |

Every action has a key for each hand: Arrows + Z/X + Ctrl + left Shift + left Alt, or WASD + N/M +
Return + right Shift + right Alt; Space between the two. 1st, 2nd: the joystick's fire buttons
(port 2; on a Master System pad buttons 1 and 2, on a Mega Drive pad B and C). 2nd held keeps the
tilt on the last side pushed.

CD32 pad (port 2, detected at startup): red lasers, blue Nova Bomb, green boost, yellow brake,
shoulders tilt (twice: barrel roll). The report shows "controller: CD32 pad" or "joystick".
Detection drives pin 5 of port 2 low for a moment, which the CD32 pad needs; the `NOCD32` option
skips it (pin 5 never driven).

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

## Benchmark of this version

WinUAE cycle-exact, A1200 68020 14 MHz + Fast RAM, everything at its most, NTSC:

```
  1011 frames in 65.18 s
  average    15.52 fps  (64.39 ms)
  1% low     7.32 fps  (136.46 ms)
  0.1% low   6.66 fps  (150.14 ms)
  polygons/s  average 1259, best second 2448
  polygons/frame  average 81, max 300
```

## Development

Developed with the help of AI coding assistants (Claude and DeepSeek): code, tools and analysis
were written with them, under the author's direction, and checked against the original game running
in an emulator.

Feedback welcome: please report your machine (CPU, Fast RAM, hard disk or emulator) and the report
printed at the end of the benchmark.

## Legal

Non-commercial fan project (PolyForm Noncommercial 1.0.0). Star Fox is (c) Nintendo. This is not an
official product.
