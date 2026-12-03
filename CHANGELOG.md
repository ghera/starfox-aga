# Star Fox AGA - changes

Every distributed version, newest first: what changed in the engine and in the game (`tools/dist/make-dist.sh` copies this file into the distribution).

## 0.4.625 (2026-12-03)

Since 0.3.611.

### Graphics

- The Arwing's fins no longer jump in front of or behind its wings as it rolls. The original has
  the same flaw; the parts of a model the game cannot order are now sorted by depth.

### Memory

- The game needs 1.25 MB of chip RAM free (1.1 MB without the intro), down from 1.8 MB: the sky
  and its cloud strip take far less chip RAM, the Copper lists only what they use. That leaves
  room for music.
- The intro and the title screen have their own data file, `intro.dat`, made by the extractor next
  to `starfox.dat`: loaded only when the intro plays, freed with the intro's pictures when the
  game starts. Without it the game starts straight away.

### Speed

- About 2% slower on the benchmark (A1200 with fast RAM, in WinUAE): the depth sorting of the
  fins and the cloud strip drawn from fewer copies.

## 0.3.611 (2026-12-02)

Since 0.3.609.

### Game

- The game starts again from the icon and from the launcher's Play: 0.3.609 stopped at once with
  "unknown option", because its build did not accept the `INTRO` option they pass.

## 0.3.609 (2026-12-02)

Since 0.3.546.

### Game

- The space intro and the title screen before the game, as in the original: the launcher's Play
  and the icon start with them, the benchmark does not (the `INTRO` option and tooltype). The
  ships, the text, the star dust, the explosions and the fades were checked frame by frame against
  the original; the title screen uses the whole screen.

### Graphics

- The sky's colour bands are drawn with their full 24-bit colours, row by row, in the way Guardian
  AGA draws its background.
- Faces of large objects close to the view no longer vanish for one frame.

### Speed

- About 5 to 7% faster on the benchmark (A1200 with fast RAM, in WinUAE), from the new background
  and from faces wholly on screen drawn without clipping tests.

### Memory and options

- The game now needs 1.8 MB of chip RAM free with the intro, 1.65 MB without it (it was 1.5 MB);
  with less, it runs without sound effects.
- The icon has `INTRO` and `CLOSEWB` on by default, and a new picture: the title's logo.

## 0.3.546 (2026-11-30)

Since 0.3.539.

### Graphics

- Textured faces are drawn as in the original: the stray dark line under the towers' crest when the view is tilted is gone, and the crests on the base's walls are no longer distorted.

### Speed

- The opening tunnel is faster: its lines are drawn by new assembly code, and its slowest frame takes 111 ms instead of 128 ms (A1200 with fast RAM, in WinUAE).
- The frames with a screen flash (a hit) are about 7 ms quicker.

## 0.3.539 (2026-11-28)

Since 0.3.534.

### Game

- The ring just before the boss is a checkpoint, as in the original: flying through it gives shield and, after a death at the boss, the game restarts there instead of at the arches.
- After a death at the boss: the ground objects (tanks, robots) are hit by shots and collide again, no still and silent rings are left from the attempt before, the ENEMY bar stays hidden until the boss is back, and INCOMING ENEMY sounds at every approach.

### Memory and sound

- 286 KB less chip RAM used: the game now needs at least 1.5 MB of chip RAM free (without music).
- `CLOSEWB` (option and tooltype): closes the Workbench while playing, to free its chip RAM.
- When there is not enough chip RAM for the sound effects, the report says so (the game used to run silent with no explanation).
- The report started from the Workbench counts the program's memory correctly.
- `GOD` is no longer in the distribution.

## 0.3.534 (2026-11-28)

Since 0.3.529.

### Starting the game

- The launcher lists the controls in the same order and notation as the README: CD32 pad / joystick / keyboard.

## 0.3.529 (2026-11-28)

Since 0.3.525.

### Starting the game

- The launcher's controls are listed by action, with the CD32 pad, joystick and keyboard on each line, and its settings are lined up in columns.

## 0.3.525 (2026-11-28)

Since 0.3.522.

### Game

- A robot carrying a pillar drops it as soon as it is destroyed, as in the original (the pillar used to go on for about a second as if still carried).
- SCRAMBLE and STAGE n: no flash of the whole text just before the blinking starts and just after it ends.

## 0.3.522 (2026-11-27)

Since 0.3.513.

### Starting the game

- From the Workbench: double-click the `starfox` icon. Its options are the icon's tooltypes, the same words as the Shell's (`SNESVIEW`, `SIMPLESHADOWS`, `NOSHADOWS`, `NODEBRIS`, `NTSC`, `PAL`, `BENCH`, `NOCD32`, `NOSLOWDOWN`, `GOD`), all off in parentheses to begin with. The report opens in a window at the end.
- An icon for the game, after the SNES logo.
- From a Shell: the menu is now called `launcher`.

## 0.3.513 (2026-11-27)

Since 0.2.389.

### Installing

- The game no longer contains the original's data: you make `starfox.dat` from your own Star Fox (USA) ROM with the included extractor (Python 3, on your PC). For hard disks: there is no floppy in this version.
- 4 MB of Fast RAM required.

### Sound

- Sound effects: the original's, recorded from its own sound driver (`sfx.dat`), played where the original plays them: shots, hits, explosions, the Nova Bomb, items, boosts, fly-bys, the boss, the radio voices. No music yet.

### Game

- The player's hits: screen flash, white flash on the ship, sparks when a wing touches something
- The course clear as the original's: the wingmen's messages, the game going on behind the recap, the ship and its boost flames, the end wipe
- The death: the red circle at the explosion, the restart's STAGE 1 over black
- The game slows down like the SNES's when a frame takes longer than a tick (`NOSLOWDOWN` to keep the speed; off in the benchmark)
- A destroyed object's faces fly apart, as in the original (`NODEBRIS` to show only the explosion)
- Items: the wireframe flash over the ship after a pickup
- HUD: the limit arrows
- The recap: fire restarts the course
- Boss fixes; two more enemy path commands

### Graphics

- STAGE 1, STAGE-1 CLEAR and SCRAMBLE as hardware sprites, blinking on the original's timeline
- `SNESVIEW`: the 3D in the SNES's 224 x 192 area, with a black border
- `SIMPLESHADOWS`: an ellipse under each object
- The boss keeps its colours far away
- The explosion circle grows to the screen's corners
- The intro opens with a band and a fade

### Controls and menu

- Joystick with two buttons: 2nd tilts (twice: barrel roll), 2nd + up / down boosts / brakes
- CD32 pad, detected at startup (`NOCD32` skips the check)
- Keyboard: a key for every action for each hand
- The menu has a line per setting (size, shadows, debris, video); the `FULL` and `LIGHT` presets are gone

### Speed

A1200 020 + Fast RAM, FULL NTSC benchmark: 15.52 fps average, 1% low 7.32; 0.2.389: 15.98, 8.24.

## 0.2.389 (2026-11-22)

Since 0.1.289.

### Game

- Enemies spawned by other objects: the pillar robots, the carrier's drops
- Enemy paths that react to the player's position
- Power-ups: Nova Bomb item, double laser pod (taken twice: the beam ball), wing repair
- The ring gates spin and give back 20 shield
- Explosion circles drawn with the original's circle programs
- Laser hit flash; the player's shot at its full length
- Opening sequence: the SCRAMBLE tunnel with the escort ships and their boost, pillars and arches in the right order, the closed floor; the team's messages when leaving the base
- Fixed: the freeze at the third Nova Bomb; the intro no longer shows the stage's objects
- Fixed: the course recap on 68030/68060 builds

### Graphics

- Nova Bomb: the translucent disc, with the sky and ground bands under it exactly as without it
- Lit faces shaded by rotation, with the game's sine table
- Engine flame in the intro, boost glow
- FULL uses the 3-plane mountain strip too
- Fixed (PAL): in some banks the lowest ground band turned a lighter green down to the bottom of the screen
- Fixed: a stray dark texel on the base's crest

### Speed

A1200 020 + Fast RAM, FULL NTSC benchmark: 15.98 fps average, 1% low 8.24.

- Faster enemy path interpreter, scaled sprites (explosions, smoke) and polygon set-up
- The opening tunnel's lines drawn by the Blitter and the CPU in parallel
- The Nova Bomb's disc and palette work made cheaper

## 0.1.289 (2026-11-18)

- Fixed: at the end of the intro the scene shrank towards the centre for a moment, when the camera moves behind the ship

## 0.1.288 (2026-11-18)

First public release: Corneria, course 1, from the launch to mid-course; benchmark and play from the boot menu.
