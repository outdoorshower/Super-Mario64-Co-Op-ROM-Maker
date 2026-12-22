# 20Bot and the flying hero

![Mario, Luigi, the flying hero and 20Bot at normal gameplay scale](screenshots/lineup.png)

The emulator harness positioned the players together on the same patch of ground. All four use gameplay scale. The hero has a dedicated upright idle pose and uses the base game animations for ordinary movement.

From solo Peach, tap **D-pad left four times for 20Bot** or **five times for the hero**. Occupied characters are skipped.

| Control | 20Bot | Flying hero |
| --- | --- | --- |
| Tap B on the ground | Mechanical punch | Punch |
| Hold B on the ground | Eye lasers | Freeze ordinary enemies in a cone |
| Jump, then press B | Fly with blue exhaust | Fly |
| Release the stick and B | Hover | Hover |
| Stick alone | Steer at 65% speed | Steer at normal flight speed |
| Hold B and steer up or down | Climb 15 or descend 11 units per tick | Climb 24 or descend 16 units per tick |
| Z in flight | Ground pound | Ground pound with a shockwave |

![Blue exhaust in flight](screenshots/jet.png)

## 20Bot chest and visor

The digits share the chest surface. The first capture shows the model enlarged 2.6× for inspection. The second shows the beam at gameplay scale.

![Chest detail](screenshots/chest.png)

![Visor firing in profile](screenshots/visor.png)

## Animation checks

![Normal-scale stance and racket preview](screenshots/stance.png)

Mounted punches use both arms, wrists, the chest and the head. The seated hip and leg channels stay unchanged. R2c has separate wheelbase, chassis, helmet and shoulder pivots. Let the stick go to see its mechanical dance. Tap B to punch, crouch and jump for a backflip, or press Z in the air to flip into a ground pound.

![R2c mid-flip](screenshots/flip.png)

The flight model discards disconnected mesh fragments before reduction and closes the limb cuts. The torso now turns above the waist. The cape still has a fixed attachment, so it can intersect the legs in deep bends.

## Ice

Run into a frozen enemy or punch it to send it sliding. A wall impact destroys it. A Yoshi fireball or a mounted fire shot thaws it alive. Basketball shots do not melt ice. Up to 12 ordinary enemies can be frozen at once. Teammates, bosses, pickups and NPCs are excluded. If a sliding enemy loses the floor, it returns to normal behavior.

![A frozen enemy during an emulator test](screenshots/ice.png)

The robot uses the owner's miniature two-material print with its wheeled base and raised 20. The conversion simplifies the geometry and enlarges the helmet and badge for the N64 display. The number can be hard to read at a distance.

## Attribution

The source model is [Superman(no rig)](https://sketchfab.com/3d-models/supermanno-rig-913ad9e322a64158b0b83d2200b4d80b) by [abimanyuraeshaka4](https://sketchfab.com/abimanyuraeshaka4), credited under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) in the supplied GLB. The conversion reduces the mesh, maps the parts to the existing skeleton, repairs missing boot colors, samples the original material for the face, chest and HUD tile, and adjusts scale and eye height. The cape moves with the torso. It has no separate cloth simulation.

## Reproducing the fifteen-character build

1. Build the [nine-character input at 2f933f4](https://github.com/outdoorshower/Super-Mario64-Co-Op-ROM-Maker/blob/2f933f4/MODEL.md) in a separate checkout with your local inputs. Keep its fitted ROM.
2. On this branch, use the same Python dependencies, Clang and big-endian MIPS binutils. Supply the miniature's uncompressed binary STL parts named `chest20_white.stl` and `chest20_black.stl` in one directory. These files are specific to this conversion.
3. Supply the [three sets of individual model parts](FAMILY.md#building-locally). Run the following from the project root. The final command creates a new file at the chosen output path. Use a fresh filename.

```sh
sh make-live.sh
python3 robot_mesh.py /path/to/parts
python3 flight_model.py /path/to/hero.glb hero.bin
python3 trio.py /path/to/individual-prints
python3 reef.py
python3 aqua.py /path/to/Aquaman.glb
python3 barrier.py
python3 sonar.py
# Optional local model conversion
# python3 reef_upload.py /path/to/reef.zip
python3 install_robot.py /path/to/fitted.z64 game-with-robot.z64
```

Run `python3 test_motion.py` for the seated and robot animation checks. With Unicorn 2.1.4 installed, `python3 test_racket.py` runs the compiled flight, ice, fireball and racket checks. Emulator testing used Mupen64Plus-Next. This build still needs a physical Wii test. ROMs, the hero GLB and the original print files are excluded.

### 20Bot movement and sound

Tap B to punch without interrupting a run. Keep B held for the laser. Crouching folds the knee under an upright torso. The arms swing in opposite directions during a crawl. Reversing into a side flip pitches the body vertically. A jump from a sliding kick uses a forward roll on the custom robot and dinosaur rigs.

Install eSpeak NG with its English voices, NumPy and SciPy before running `python3 sonar.py`. The generator makes four short vocal reactions with ring modulation and delayed echoes. Keep speech.bin next to the installer. The flight booster has a louder rising turbine sound under power and a quieter hover. The installer uses a shared instrument bank with separate low keys for the extra reactions.

After compiling, run `python3 test_sonar.py` and `python3 test_servo.py` to check the moving punch, roll axes, folded stance, crawl and sound dispatch.

### Ledges, swimming and recovery

The native climbing clip controls the pull-up timer. Characters with a standard skeleton keep both hands free of custom swing poses during grabs. The alternate rigs use the private animation buffer to lower the visible body below the lip, then raise it through the climb. Swimming blends treading and paddling with forward speed. A rider or an active punch takes priority. The robot's painting-exit landing uses the existing 80-frame sequence and returns to the wheels at frame 68. These offsets leave collision coordinates unchanged.

Run `python3 test_posture.py` after building to exercise all four slots.

### Floor contact

During grounded knockback, painting-exit landings and prone deaths, the renderer projects the animated vertices onto world up. It lowers the queued joint matrices together when a gap exceeds one unit. The reference brothers retain their native motion. The racket is excluded from the measurement, and the robot keeps its initial bounce and restart hop. The adjustment uses the floor at the player's position. It does not conform individual limbs to uneven slopes. Run `python3 test_contact.py` after building.

### Heavy landing and optional hero voices

The heavy ground pound reaches 640 units horizontally and 180 vertically. It applies the ordinary enemy hit flag, pushes nearby free teammates without subtracting health, and uses an eight-tick camera shake. Bosses, pickups and friendly NPCs remain outside the normal target list. Run `python3 test_tremor.py` to check the compiled hooks.

For the optional voice bank, run `python3 heavy_voice.py /path/to/wesnoth/data/core/sounds` with FFmpeg on PATH before building the ROM. The six recordings are from [The Battle for Wesnoth](https://github.com/wesnoth/wesnoth/tree/master/data/core/sounds), human-hit-3/5/1 and dwarf-hit-4/1/2. See the [project copyright](https://github.com/wesnoth/wesnoth/blob/master/copyright) and [license](https://github.com/wesnoth/wesnoth/blob/master/COPYING). The converter resamples and normalizes the efforts, encodes them for N64 playback and tunes each set separately. The recordings and generated bank are excluded from this source tree.

### Copper cruiser

The heavy class can summon a teal cruiser on clear ground. Tap D-pad Up on foot. D-pad Down cycles in reverse. Aim with the stick, ease off to brake, and press A to jump clear. The vehicle and open-face helmet share one draw state. The wheel animation follows speed. Knockdowns, swimming, a roster change or an area transition end the ride.

The build runs `cruiser.py` for the geometry and links `ride.c` separately. Keep `stunt.bin`, `ride.bin`, `surf.bin`, `wing.bin` and `cruiser.bin` with the other local banks when installing. Run `python3 test_ride.py` for the four-slot controls and display-list bounds checks.

### Private aircraft conversion

Run `python3 wing.py "/path/to/your/Star Fox 64 (USA) (Rev 1).z64"` before installation. Use an uncompressed big-endian cartridge file. The script reads the compressed aircraft bank, bakes the flight pose, and converts the textured triangles to Fast3D. Only the local build uses the resulting wing.bin. Keep both the original cartridge and generated bank private. Segment reference from [Starship](https://github.com/HarbourMasters/Starship/blob/main/assets/yaml/us/rev1/ast_arwing.yaml).

Use the updated wired adapter for yellow-stick maneuvers. It also recognizes the physical C-stick up and left directions when the wired profile maps those actions to X and Y. The aliases apply only to the four co-op controller words. Run `python3 test_wired.py` with Clang, pyelftools and Unicorn to verify the compiled PowerPC mapping.
