# Lia and Braids

Press D-pad Down for toddler Luigi, pink teddy, Cody, then JJ. Only Lia gets Mini Lia next. Braids goes straight back to her original look. Neither slot cycles colors. A look in use by the other player is skipped. The starting slot determines movement, speed, abilities and HUD portrait. Skin 3 and 4 have their own CC0 voice rows. See toddler_voice.py for sources.

Keep the private model inputs and generated banks outside Git. Unzip the two owner-provided assets into a working directory containing Cody/SkM_Cody_Skeleton.gltf with its textures and source/rig_-_jj_baby.glb. From there run Blender in background mode with toddler_extract.py. From the project root run python3 toddler_mesh.py with the resulting NPZ directory and the normal trio.bin present. Run python3 toddler_voice.py with the CC0 MP3 directory. The private installer expects tots.bin and totvoice.bin.

RAM 80540000 through 80557fff holds the original four graphs and their geometry plus a toddler rig at 80557a00 referencing the supplied Luigi parts. Castle actor data starts at 80558000. The corresponding cartridge range is D28000 through D3FFFF. D20000 through D27FFF holds voice samples. Preserve the player-specific tables and the existing cap arena.
