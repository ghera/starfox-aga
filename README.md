# Star Fox AGA

A work-in-progress fan port of the SNES Star Fox to the Amiga 1200 AGA, written
from scratch in C and 68k assembly, with no Super FX.

**Version 0.8.1313**

### Status

- **Four playable stages on Route 1**. Fly through Corneria, Asteroids, Space
  Armada and Meteor, including their bosses and stage results. Lives, Nova Bombs,
  the laser upgrades, the wingmen's shields and the total score carry from one
  stage to the next, as in the original. The playable route ends after Meteor.
  Black Hole is reserved for a later release.
- **Music and sound effects**. Light Speed Player plays the music on three
  channels. Audio Mixer shares the fourth channel among sound effects.
  If you remove the songs from `StarFoxAGA/music/`, the effects still play.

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
- At least 1.25 MB of chip RAM free when the game starts,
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
tooltypes (select the icon, then Icons > Information...). Only `CLOSEWB` is active
initially. Remove the parentheses around a tooltype to activate it.

**Subpixel precision is on by default.** Leave `(NOSUBPIXEL)` in parentheses
for quarter-pixel precision. Change it to `NOSUBPIXEL` to use integer precision
for the opening, title, gameplay and shadows. Save the icon and restart the game.

| Tooltype | |
|---|---|
| `SNESVIEW` | the 3D in the SNES's 224 x 192 area (default: the whole screen) |
| `SIMPLESHADOWS` | an ellipse under each object instead of the game's own shadows |
| `NOSUBPIXEL` | Switch to integer precision. The icon ships with this option disabled. |
| `NODEBRIS` | a destroyed object shows only its explosion, no flying polygons |
| `NTSC` / `PAL` | 320x200 at 60 Hz / 320x256 at 50 Hz (default: the machine's) |
| `NOCD32` | no CD32 pad detection |
| `CLOSEWB` | closes the Workbench while playing, to free its chip RAM (see Requirements) |

At the end (Esc) a window shows the performance report; close it to go back.

### From the Shell (CLI)

Start the launcher from the game drawer. Replace `DH0:` with your drive if needed.

```
cd DH0:StarFoxAGA
launcher
```

The launcher shows the current settings in brackets. This example comes from an
NTSC machine. On a PAL machine, the Video line starts with `0) [PAL]` selected.

```text
Star Fox AGA 0.8.1313

Controls
        Fly: D-pad / Arrows / WASD
     Lasers: red / 1st / Ctrl / Return
  Nova Bomb: blue / Space
      Boost: green / 2nd + Up / L-Shift / R-Shift
      Brake: yellow / 2nd + Down / L-Alt / R-Alt
       Tilt: <<, >> / 2nd + Left, Right / Z, X / N, M
  (twice: barrel roll)
       View: Play / C / B

Graphics
  Size                1) SNES     2) [Full]
  Shadows             3) Simple   4) [Full]
  Debris              5) Off      6) [On]
  Subpixel precision  -) Off      +) [On]
  Video               9) [NTSC]   0) PAL

P) Play   Esc) Quit
Choice:
```

Press a key to change a setting immediately. For example, press `-` to switch
to integer precision or `+` to restore quarter-pixel precision. Press `P` to play
with the settings shown. Press `Esc` in the launcher to quit.

### Direct CLI examples

You can also run `starfox` directly from the game drawer. Use the same option
names as the Workbench tooltypes, without parentheses.

| Action | Command |
|---|---|
| Play with the defaults, including quarter-pixel precision | `starfox` |
| Explicitly enable quarter-pixel precision | `starfox SUBPIXEL` |
| Play with integer precision | `starfox NOSUBPIXEL` |
| List the available options | `starfox HELP` |

Replace `NTSC` with `PAL` for PAL or omit it to use the machine's video standard.
The performance report at exit includes average fps, 1% and 0.1% lows, frame
count and polygons per second.

Keep `starfox.dat` next to the executable. Without `intro.dat` the game skips
the opening and title. Without `sfx.dat` it plays without sound effects.

## Controls

| Action | CD32 pad | Joystick | Keyboard (one hand / the other) |
|---|---|---|---|
| fly | D-pad | stick | Arrows / WASD |
| lasers | red | 1st button | Ctrl / Return |
| Nova Bomb | blue | | Space |
| boost | green | 2nd + up | L-Shift / R-Shift |
| brake | yellow | 2nd + down | L-Alt / R-Alt |
| tilt (twice: barrel roll) | <<, >> | 2nd + left, right | Z, X / N, M |
| view (far, close; in space also the cockpit) | Play | | C / B |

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

The full-level WEAVEPAD benchmarks are the A1200-FAST full NTSC + `SNESVIEW`
flight (the table below) and the Blizzard 1230 full PAL flight, the
ideal-performance reference. WinUAE cycle-exact, A1200 68020 14 MHz + 4 MB Fast
RAM, NTSC, full drawing settings plus `SNESVIEW`: full shadows, debris, 24-bit
Copper bars, quarter-pixel precision and the 224 x 192 3D view. The same
`WEAVEPAD` flight (right and left 40 logic ticks each, laser five ticks of six,
ship HP protected) was flown on the Amiga port and on the original SNES
(snesref/snes9x oracle). The port runs fixed 20 Hz logic with uncapped
interpolation and its figures are rendered frames per second; the original's
logic slows under Super FX load, so its figures are logic updates per second.
1% and 0.1% lows are over drawn frames on the Amiga and over logic ticks on the
SNES.

| Course | A1200 frames | A1200 time | A1200 avg fps | A1200 1% / 0.1% low | SNES avg logic fps | SNES 1% / 0.1% low |
|---|---:|---:|---:|---:|---:|---:|
| Corneria (1-1) | 1,999 | 122.42 s | 16.33 | 7.40 / 6.30 | 14.32 | 8.53 / 8.01 |
| Asteroid Belt (1-2) | 3,402 | 150.18 s | 22.70 | 9.66 / 8.26 | 17.22 | 9.96 / 9.49 |
| Space Armada (1-3) | 5,147 | 220.88 s | 23.32 | 9.04 / 7.19 | 14.71 | 6.31 / 3.76 |
| Meteor (1-4) | 2,216 | 127.22 s | 17.42 | 8.35 / 7.49 | 14.87 | 8.84 / 7.51 |

The Amiga runs used full-level `WEAVEPAD` flights with the shield kept full and Paula output
disabled in WinUAE (the game's audio mixing still ran): each course is weaved
from its flight start until the boss appears, the boss is fought for 10 s with
the ship centred and killed, and the run continues through its death to the recap.
1-3 centres the weave to enter the carrier tunnels. The SNES column uses the
same structure (the boss's body HP zeroed after 200 ticks of fight, ending at the
first recap tick), with the original game on the snesref/snes9x oracle; its
Super FX timing is not hardware accurate. All rows were measured
in December 2026.

Blizzard 1230 full PAL (68030 50 MHz, 4 MB on board, whole screen, ideal
performance reference), same full-level WEAVEPAD flight:

| Course | Frames | Time | Avg fps | 1% / 0.1% low |
|---|---:|---:|---:|---:|
| Corneria (1-1) | 2,603 | 120.22 s | 21.73 | 11.76 / 10.00 |
| Asteroid Belt (1-2) | 4,713 | 149.82 s | 31.64 | 16.44 / 14.70 |
| Space Armada (1-3) | 7,211 | 219.80 s | 32.89 | 14.97 / 12.13 |
| Meteor (1-4) | 3,379 | 126.24 s | 26.88 | 14.08 / 12.50 |

The Amiga figures need confirmation on real hardware.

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

Special thanks to [**DJ Metune**](https://www.youtube.com/@DjMetune) for his outstanding ProTracker arrangement of Corneria! Check out his work [**here**](https://www.youtube.com/watch?v=as7BU0lpheA).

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
printed at the end of a run.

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
