# Swimming and carrying

In solo play from Peach, tap the gray D-pad left four times for Aquaman, or five times for Reef. The selector skips anyone in use.

| Swimmer | Controls |
| --- | --- |
| Aquaman | Move the stick to swim fast automatically. A also drives forward. Center the stick and release A to slow down. |
| Reef | Hold A for fast swimming. Z sinks from the surface. B also flashes the electric barrier. Hold R to sustain it. |
| Either swimmer | Tap B to fire a blue bolt. It knocks teammates back and hits ordinary enemies on the projectile target list. |
| Black shirt or blue dress | Tap B near a swimmer for a shoulder ride. Tap again to release. |
| Flying hero and 20Bot | Face another swimmer and tap B within reach to carry them in front. Tap B again to release. |
| Passenger | A to break free. Use B for an available throw. Hold B for the disc, tap B for flowers or bolts, release B for basketball. |
| Other custom characters | B punches while swimming. Peach, Luigi and Mario keep their ordinary swimming controls when swimming alone. |

Carrying ends when either player leaves normal swimming, switches characters or disconnects. The passenger follows through the game's water collision checks. A wall or a large gap can break the hold. Two separate pairs can swim together.

## Local build

Supply the C029 rigged Aquaman.glb with its embedded color texture to the [build procedure](MODEL.md#reproducing-the-fifteen-character-build). The converter simplifies the body, fits the limbs to the shared skeleton and creates a transparent portrait. It omits the separate trident. The original model and generated banks are private.

Run `python3 test_water.py` after compiling. This exercises the MIPS hooks with simulated engine calls. The target list excludes bosses and scenery. The bolts use the normal projectile pool, so heavy simultaneous fire can briefly exhaust the available shots.

The C029 converter moves misplaced finger triangles from the torso and thighs into each wrist’s local coordinates after simplification. Run `python3 test_aqua.py` after building aqua.bin to check the glove seams and limb bounds.
