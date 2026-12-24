# Character controls

Use Left and Right for the main roster. Lia, Braids, toddler Luigi, pink bear, Cody and JJ each have a separate place in that order. The four newly independent children share Lia’s movement and portrait. The selector keeps their individual models exclusive across all four ports. Cody and JJ have separate CC0 voice rows. See toddler_voice.py for sources.

Down switches Zora and Aquaman, Spider-Man and Super Guy, or cycles Mario, Luigi, Wario and Waluigi. Occupied choices are skipped. Lia keeps Mini Lia on Down. Braids keeps her original palette.

While riding or driving as Spider-Man, aim with the stick and tap B. A web can hold one enemy or briefly immobilize another player. The driver carrying Spider-Man is excluded.

Battlefield has ten extra Koopa patrols. Each patrol also uses the native group of three Goombas, which activates near players to limit object pressure.

Keep the private model inputs and generated banks outside Git. Unzip the two owner-provided assets into a working directory containing Cody/SkM_Cody_Skeleton.gltf with its textures and source/rig_-_jj_baby.glb. From there run Blender in background mode with toddler_extract.py. From the project root run python3 toddler_mesh.py with the resulting NPZ directory and the normal trio.bin present. Run python3 toddler_voice.py with the CC0 MP3 directory. The private installer expects tots.bin and totvoice.bin.

RAM 80540000 through 80557fff holds the original four graphs and their geometry plus a toddler rig at 80557a00 referencing the supplied Luigi parts. Castle actor data starts at 80558000. The corresponding cartridge range is D28000 through D3FFFF. D20000 through D27FFF holds voice samples. Preserve the player-specific tables and the existing cap arena.

From the black-shirt character, tap Down for the five snowboarders and again to return. Left and Right use the black-shirt position for the whole group.

Castle Grounds adds six Goombas, two Koopas, a Scuttlebug in the moat, a Fly Guy above the roof and a Skeeter on the lake. They return after 900 to 1200 gameplay frames, staggered by position. The new bank uses segment 11 on Castle Grounds only. ROM D43000 through D895FF is rebuilt locally from the supplied image. RAM 80480000 through 804C65FF holds the bank, 804D0000 through 804DFFFF holds the model graph pool, and 80580900 holds patrol state.
