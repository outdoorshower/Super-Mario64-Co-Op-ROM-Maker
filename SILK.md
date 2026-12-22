## Web traversal

From Peach, tap D-pad left once in solo play. Occupied characters are skipped in co-op. Use the N64 inputs below.

| Input | Action |
| --- | --- |
| A, then A in the air | Start a swing |
| A during a swing, then A again | Jump off, then catch a new line |
| Airborne Z | Kick diagonally forward and down |
| Airborne B | Alternate aerial strikes |
| Jump into a wall | Grab automatically. Steer up, down, sideways or diagonally. Center the stick to hold position. |
| Z against a wall on foot | Attach manually. Walking alone stays on the ground. Climb into a ceiling to cross it. |
| Hold Z on the ground, tap B beneath a ceiling | Zip up to the underside |
| A on a surface | Detach |
| B facing a normal enemy | Web it, get close, then tap B to lift and B again to throw |

Web targeting uses the normal enemy whitelist and checks walls. A swing uses a virtual high anchor outdoors. The zip requires an actual ceiling. These are custom actions and poses on the co-op skeleton. The three voice samples share the limited event bank by consolidating six reaction triggers in two other rows.

### Local build

Supply your own US Spider-Man cartridge backup in big-endian byte order. Capture a big-endian RDRAM dump on the 3D main menu with the default costume visible. For a little-endian libretro memory dump, reverse bytes within each 32-bit word first. The sound table addresses are specific to this build.

```sh
python3 silk_mesh.py menu.ram
python3 silk_voice.py menu.ram spider.z64
bash make-live.sh
python3 test_silk.py
python3 test_web_climb.py
```

Include the resulting silk.bin, silksound.bin and silkcode.bin with the other local inputs to install_robot.py. Keep all dumps, converted assets, and built games private.

### Vehicle and web poses

The motorcycle, board and plane each use a separate full-body pose. While a vehicle is equipped it takes priority over web actions, including during braking and landing. Swinging, climbing and kicking also initialize the complete joint frame. Ground web shots preserve the walking stride and compensate for torso lean at the shoulder.

Run `python3 test_web_pose.py` after building to check all four slots for stale poses, cross-action rotation leaks and writes outside the joint buffer.
