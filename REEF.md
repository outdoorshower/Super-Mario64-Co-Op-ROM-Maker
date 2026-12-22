# Reef and shared power-ups

From Peach, tap **Left** on the gray D-pad five times. In multiplayer, characters already in use are skipped. Reef is between Aquaman and 20Bot. The supplied Zora Link model now uses the existing animation skeleton. A private build can use six reaction samples from a local US Majora’s Mask backup. The original form’s vibrato is not emulated. Without the optional voice file the swimmer whistles.

## Combat

Tap **B** on land to punch. The fin detaches during the punch and curves back toward Reef, striking nearby ordinary enemies. The arm uses an alternate mesh while the fin is away. Only one fin can be in flight. Changing characters or entering water cancels the throw.

From a standstill, hold **Z** and press **A**. At the top of the backflip Reef automatically lunges into a rolling downward kick. Leave room in front of you, especially near ledges.

![The new model enlarged for inspection](screenshots/reef-fin.png)

## Swimming and electric barrier

| Input | Effect |
| --- | --- |
| Z at the surface | Sink. Press A to swim again. |
| Hold A in water | Roll forward and accelerate. Release A to resume ordinary swimming. |
| Left or right | Steer while swimming. |
| Stick forward or back | Dive or climb. Pull back at speed near the surface to arc out of the water. Keep A held to carry the stroke and speed into the next dive. |
| Tap B while swimming | Fire a bolt and flash the electric barrier for 12 simulation ticks. |
| Hold R while swimming | Surround Reef with an electric barrier. |
| Crouch with Z and press B | Cast the barrier on land. Hold both to sustain it. R+B also works from a standstill. |

For an ordinary water jump, slow down at the surface, then pull back and tap A. For a dolphin jump, first build speed underwater with A. Reef carries his horizontal and upward motion across the surface and pitches forward as he descends. Releasing A in the air restores ordinary water entry. A low ceiling, a passenger grip or recent knockback can prevent a breach.

The swimming inputs follow [Nintendo’s N64 manual, page 21](https://www.nintendo.com/eu/media/downloads/games_8/emanuals/nintendo_8/Manual_Nintendo64_TheLegendOfZeldaMajorasMask_EN.pdf). This implementation uses the co-op game’s movement and collision system. The boost is disabled when carrying an object or wearing Metal. The barrier consumes no magic. It pushes nearby teammates away without dealing direct damage and strikes ordinary enemies. Be careful near ledges.

![A barrier hit defeats a Goomba](screenshots/reef-field.png)
![Reef jumping above the surface](screenshots/reef-leap.png)

## Building with a local model

Follow the [build instructions](MODEL.md#reproducing-the-fifteen-character-build). To use the illustrated model run `python3 reef_upload.py /path/to/reef.zip` after generating the default player and before installing. The converter targets the specific 335-vertex OBJ and PNG texture export by Zerox, with the original folder structure. Only the conversion code is provided. The default swimmer also supports the barrier.

For the optional voice pack run `python3 reef_voice.py /path/to/your-us-backup.z64` before the installer. Remove reef_voice.bin to restore whistles. The extractor reads soundfont zero and refits the four-predictor frames to the smaller instrument tables. The ROM and generated audio stay local.

## Caps

Metal gives the current model moving silver highlights. Vanish makes the body translucent. Wing adds a pair of white wings near the head. All three follow the game's cap flags independently for each controller. Wings use a height offset for each model and can move away from the head during a deep bend. The original cap timers and game physics still apply.

![Earlier build with the default swimmer. From left to right, wings, Vanish, Metal and a normal player](screenshots/mixed-caps.png)

## Pickups and flips

The renderer draws the game’s held object in front of characters without a working hand attachment. The offset depends on character size. Large items can obscure the player when viewed head-on. Press B to throw as usual.

![Earlier build with the default swimmer. Two players carrying live Bob-ombs](screenshots/grip.png)

Hold **Z** and press **A** as the blue dress player crouches to backflip. For a side flip, run on level ground, reverse direction and press A during the skid. Yoshi leans before rolling and 20Bot rotates its chassis.

## Testing

The images are emulator captures. The cap test sets the engine flags directly. It checks display and removal separately from finding and opening the boxes. The bomb test places live enemies in reach and sends B inputs. The water test compares swimmers with the same input in Dire, Dire Docks. Physical Wii testing is still open.

Follow the [fifteen-character build instructions](MODEL.md#reproducing-the-fifteen-character-build). Run `python3 test_breach.py`, `python3 test_fin.py` (includes tide tests) and `python3 test_motion.py` after compiling.
