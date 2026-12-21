# Flying character model

This optional conversion replaces SuperGuy in the expanded roster. Tap **D-pad left once** from solo Peach. Jump and press **B** to fly. Release to hover, hold **B** with up or down for altitude, and press **Z** for a ground pound. Hold **B** while standing for the eye beams.

## Emulator comparison

Both characters use the same camera, position and 2.1× preview scale. The game uses normal scale.

| New model | Luigi reference |
| --- | --- |
| ![New model](screenshots/fitted-front.png) | ![Reference](screenshots/height-reference.png) |

[Normal size](screenshots/fitted-play.png) · [Cape](screenshots/fitted-back.png) · [Beams](screenshots/fitted-beams.png)

## Attribution

The source model is [Superman(no rig)](https://sketchfab.com/3d-models/supermanno-rig-913ad9e322a64158b0b83d2200b4d80b) by [abimanyuraeshaka4](https://sketchfab.com/abimanyuraeshaka4), credited under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) in the supplied GLB. The conversion reduces the mesh, maps the parts to the existing skeleton, repairs missing boot colors, samples the original material for the face, chest and HUD tile, and adjusts scale and eye height. The cape moves with the torso. It has no separate cloth simulation.

## Reproducing the build

Use your own GLB and the red SuperGuy build from commit 042e536. Run these commands in a Python environment with MIPS binutils and the original build dependencies available.

```sh
python3 -m pip install numpy==2.5.5 scipy==1.18.1 Pillow==13.0.0 fast-simplification==0.2.0
python3 flight_model.py input.glb model.bin
python3 import_model.py sgred.z64 model.bin fitted.z64
```

The converter checks the exact GLB because the material offsets and joint cuts are specific to this mesh. The installer targets the verified red build. The eye height adjustment uses compiled differences for that build. The corresponding source diff is in `taller-eyes.patch`. Do not apply it before building the input ROM. Neither the source GLB nor the game files are bundled.
