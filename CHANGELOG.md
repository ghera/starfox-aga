# Star Fox AGA - changes

Every distributed version, newest first: what changed in the engine and in the game (`tools/dist/make-dist.sh` copies this file into the distribution).

## 0.8.1313 (2026-12-23)

Since 0.8.1309.

- PAL: the ground and the mountains no longer vanish for a moment when the view
  climbs, as at the end of Corneria.
- The map: after a course the green route lights up with the ship and stays on,
  as in the original. Before the first course it blinks at the original's pace
  in PAL too.
- `starfox HELP` is clearer and lists all the defaults.

## 0.8.1309 (2026-12-23)

Since 0.8.1307.

- Skipping the intro during an explosion no longer leaves sparks over the
  title's ship.

## 0.8.1307 (2026-12-23)

Since 0.8.1302.

- The fire button leaves the Game Over screen, which before lasted about a
  minute.
- The report printed at exit is shorter: the machine and settings, the memory
  and the speed.

## 0.8.1302 (2026-12-23)

Since 0.8.1298.

- The fire button now confirms the first route map and leaves its briefing.
  Before, only the Nova Bomb and brake buttons did.
- The briefing's music plays once, as in the original, instead of repeating.
- The shield of Corneria's boss no longer stays in the air after the boss
  explodes.

## 0.8.1298 (2026-12-23)

Since 0.7.1174, Route 1 has four playable stages: Meteor follows Space Armada.

**Make `starfox.dat` again** with this version's extractor: the file of an
earlier version does not work with it.

### Flight and progression

- Fly over the battle base Meteor, past its walkers, fog buildings, carriers
  and checkpoint gate, and fight the Spider. The playable route ends after
  Meteor. Venom and Black Hole are still unavailable.
- Confirming the title now opens the route map at Corneria and its briefing,
  as a new game does in the original.
- The double laser and the beam ball now carry over to the next stage with
  lives, Nova Bombs, the wingmen's shields and the total score, as in the
  original. Losing a life still removes them.
- Restarts after a lost life match the original on every stage. The stage
  music now restarts with them.
- The ship can no longer be hit during Asteroid Belt's clear sequence.
- The view button (Play, C or B) follows the original: far and close views, and
  the cockpit in space, each stage starting in the original's view.
- The cover of Asteroid Belt's boss deflects the lasers, and the boss dies in
  the original's stages.

### Graphics

- Meteor's sky: the galaxy, the stars and the half-planet on a 24-bit Copper
  sky, its strip drawn in 14 fixed colours with dithering.
- Each terrain stage builds its own sky, also when it is reached from the map
  after another stage.
- Walkers and other animated shapes move as in the original.
- The bosses flash while they die. Space Armada's core bursts with its fire,
  shards and circle, seen from inside and then from outside.
- Space Armada: the carriers' floor and ceiling lines stay aligned with their
  walls, and the large asteroid is back in the clear and the recap.
- Objects at the same depth overlap in the original's order, and up to 56 are
  drawn at once.
- The title is centred on NTSC and PAL.
- The flight starts sooner after the briefing: about 3 seconds for
  Corneria, 2 for Meteor.
- The stage texts sit as far down the picture as in the original, in proportion,
  on NTSC and PAL. In PAL with `SNESVIEW`, "STAGE-n CLEAR" is no longer cut.

### Sound

- Meteor and the Spider have their music, and missing sound effects are back.
- Each stage loads only the sound effects it can play, so they take less
  memory. Asteroid Belt's bonus ring bird and Space Armada's distant gates
  are no longer silent.
- Radio voices start a tick after their message, and the player-down jingle
  plays at each death, as in the original.

### Speed

- Faster drawing on every stage: polygon filling, the Arwing and its lasers,
  scaled sprites and textures, collision tests, the HUD sprites and the Nova
  Bomb's explosion.
- Space Armada draws open space and the carriers' tunnels in a faster display
  mode, and its core scrolls with the hardware. The README's benchmark tables give
  the current figures.

## 0.7.1174 (2026-12-16)

Since 0.5.695, Route 1 now spans three playable stages, from the launch on
Corneria to the escape from Space Armada.

### Flight and progression

- The opening and title lead into the route map and mission briefing.
  Corneria is the starting point. On later legs the ship turns as it travels
  to the next planet or sector.
- Fly through the asteroid belt and fight its boss, then cross the Space
  Armada fleet, navigate the carriers and destroy the reactor.
- Lives, bombs and the accumulated score carry over between stages. Losing
  the last life leads to Game Over and a return to the title.
- The playable route ends after Space Armada. Black Hole is still unavailable.

### Graphics

- Quarter-pixel precision is now on by default for the opening, title,
  flight and shadows. Select `NOSUBPIXEL` to use integer precision.
- The distant asteroid field stays together when the ship banks. Inside
  the carriers, the ship casts a shadow and the Copper shades the corridors
  and reactor chamber.
- The game loads graphics, music and sound effects as each scene needs
  them, keeping the three stages within the 4 MB Fast RAM target.

### Sound

- New music accompanies the map, briefings, Asteroids, Space Armada,
  their bosses and Game Over.
- The complete "Good luck" voice plays when leaving a briefing, including
  when a button skips the remaining text.

## 0.5.695 (2026-12-07)

Since 0.5.679.

- Speed improvements to the boss's death, the Nova Bomb frames and the sky's Copper lists; the
  picture is unchanged.

## 0.5.679 (2026-12-06)

Since 0.5.652.

### Sound

- The music is included: the songs play through Light Speed Player from the `music` drawer
  (`.lsmusic` + `.lsbank`, a pair per song), replacing the ProTracker modules.
- The objects' continuous sounds, as the original plays them: the approaching ships, the plasma
  shots and the homing missiles, each louder as it gets closer, the nearest one at a time.
- The boss's hovering sound plays, and is cut by the sounds that cut it in the original.
- When all four effect voices are busy, a new effect takes the voice of an older one the original
  could not have been playing alongside it, instead of being dropped.

### Game

- Corneria's background scrolls sideways with the player's position, as in the original (it
  followed the camera).
- The towers die as in the original, in a column of explosions.
- The intro runs at the game's speed on a fast machine (it imitated the original's slowdowns).
- The summary printed when you quit counts the effects (played, dropped, cut) and the continuous
  sounds.

## 0.5.652 (2026-12-05)

Since 0.5.640.

### Game

- The summary printed when you quit lists the controller first, then the music, the sound effects
  and the memory. The memory line shows chip and fast RAM without a total, and splits the
  program's own share into the engine and the data files (it read "program" before, though most
  of it is the space for `starfox.dat` and `sfx.dat`).

## 0.5.640 (2026-12-04)

Since 0.4.625.

### Sound

- The sound effects are mixed onto one Paula channel (Audio Mixer 3.7), leaving the other three
  free for music.
- The boost, the brake and the fly-bys use the level's own versions of their sounds.
- The game can play 3-channel ProTracker modules from a `music` drawer next to it, one per song,
  started and stopped at the points where the original changes its music. No modules are included.

### Graphics

- The intro's far ships no longer vanish for half a second while a ship explodes: up to 32 objects
  are drawn per frame (24 before).
- The Arwing on the title screen shows its animated colours.

### Options

- `NOSHADOWS` removed: shadows are `SIMPLESHADOWS` or the game's own.
- `SHIELD1` (testing): the shield held at 1, so the first hit is fatal.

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

## 0.3.611 (2026-12-02)

Since 0.3.609.

### Game

- The game starts again from the icon and from the launcher's Play: 0.3.609 stopped at once with
  "unknown option", because its build did not accept the `INTRO` option they pass.

## 0.3.609 (2026-12-02)

Since 0.3.546.

### Game

- The space intro and the title screen before the game, as in the original: the launcher's Play
  and the icon start with them. The ships, the text, the star dust, the explosions and the fades
  were checked frame by frame against the original; the title screen uses the whole screen.

### Graphics

- The sky's colour bands are drawn with their full 24-bit colours, row by row, in the way Guardian
  AGA draws its background.
- Faces of large objects close to the view no longer vanish for one frame.

### Memory and options

- The game now needs 1.8 MB of chip RAM free with the intro, 1.65 MB without it (it was 1.5 MB);
  with less, it runs without sound effects.
- The icon has `INTRO` and `CLOSEWB` on by default, and a new picture: the title's logo.

## 0.3.546 (2026-11-30)

Since 0.3.539.

### Graphics

- Textured faces are drawn as in the original: the stray dark line under the towers' crest when the view is tilted is gone, and the crests on the base's walls are no longer distorted.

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

- From the Workbench: double-click the `starfox` icon. Its options are the icon's tooltypes, the same words as the Shell's (`SNESVIEW`, `SIMPLESHADOWS`, `NOSHADOWS`, `NODEBRIS`, `NTSC`, `PAL`, `NOCD32`, `GOD`), all off in parentheses to begin with. The report opens in a window at the end.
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
- The game slows down like the SNES's when a frame takes longer than a tick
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
- The menu has a line per setting (size, shadows, debris, video)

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
- Fixed (PAL): in some banks the lowest ground band turned a lighter green down to the bottom of the screen
- Fixed: a stray dark texel on the base's crest

- Faster enemy path interpreter, scaled sprites (explosions, smoke) and polygon set-up
- The opening tunnel's lines drawn by the Blitter and the CPU in parallel
- The Nova Bomb's disc and palette work made cheaper

## 0.1.289 (2026-11-18)

- Fixed: at the end of the intro the scene shrank towards the centre for a moment, when the camera moves behind the ship

## 0.1.288 (2026-11-18)

First public release: Corneria, course 1, from the launch to mid-course; play from the boot menu.
