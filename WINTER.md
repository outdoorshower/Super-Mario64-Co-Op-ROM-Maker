## Water and snow release

D-pad Left and Right cycle groups. Down toggles Luigi and Waluigi, Mario and Wario, the Army squad, or the five snowboarders, skipping occupied members. Other players keep reverse vehicle selection. Up toggles the watercraft in ordinary swimming. Steer with the stick. Tap A at the surface to jump and hold A for throttle. Release and press A again for another jump after landing. Z brakes. Tap B to fire immediately or hold B to repeat every four game ticks, including in midair. Dismount with Up.

From Peach go left once for Kensuke, twice for Bowser. B gives Bowser a short flame burst. Z+A on the ground triggers a high jump with enemy damage and friendly knockback. The original three snowboarders use A to jump and attack with a randomized spin, flip or corkscrew.

### Build notes

Use the private Army build inputs with fit3 as the first installer argument. Run sh make-live.sh, rebuild army_art.py if needed, then install_robot.py with the fitted base and a fresh output name. bow.py reads the original boss bank directly from that base. It relocates the native geometry, display lists and 44-joint tracks. The playable version uses regular player collision and a subset of boss actions.

Run python3 ../src/winter/art.py from the private winter capture directory. The script reads compressed captures from the owner's Wave Race and 1080° backups. The watercraft uses the low-detail hull, custom trim, steering inertia, banking and buoyancy. The riders use five sampled poses each with gameplay rotations and hit checks. The steering and trick implementations are independent. Keep captures and binaries private.

The per-frame material arena uses eight bounded 64 KiB buffers. Expansion memory from 806e0000 to 8075ffff contains the boss, code at 80719000, state at 8071f000, art at 80720000 and master-list overflow from 8075d000. ROM C30000–CAFFFF is reserved. The character IDs are 20 for Bowser and 21–23 for Kensuke Kimachi, Rob Haywood and Akari Hayami. Future work should retain the emergency graphics links and test at the castle with four players.

## Snowboard Kids and kart items

From the first 1080° rider use Down three times for Slash or four for Nancy. Occupied riders are skipped. A launches an attacking jump. Airborne B repeats the attack. Slash flips and banks in a Banzai Bash variation and Nancy does a double spin for Spinning Star. The poses and timing are custom adaptations. Each trick jump, ground or air B attack, and ground-pound landing rolls Bomb, Freeze Shot, or Parachute. Bomb hits nearby targets, ice blocks enemies or stalls a friend, and parachute launches the target. Teammates drift down.

The six drivers in racing karts use B for a random five-second Star, homing red shell, or Lightning. Red shells seek the nearest active eligible enemy first and another player second. Empty courses allow straight shots. Lightning hits active ordinary enemies and other vulnerable players in the loaded area. Stars protect against items and ordinary contact. Bosses, scenery, sleeping objects and pickups are excluded by the normal combat filter.

Use a big-endian RDRAM capture of the first four-rider US demo race at frame 1680 with the default costume order. Run `python3 kids_art.py demo.ram` in the source directory with NumPy before installing. The converter reads the original joint transforms, vertex buffers, palettes and triangle commands. Keep the dump, converted assets, and built game private.

## Aircraft and kart balance

Hold **B** in a plane as the black-shirt pilot or 20Bot to alternate green twin and blue hyper lasers every four game ticks. The gunship also supports held fire. Other pilots tap **B** for their own projectile. Aircraft fire travels up to 5,952 game units, or 6,720 for lasers. Each pilot can have five shots in flight. Further shots replace the oldest. Wall impacts stop shots.

Shots track the closest visible eligible enemy, then a visible, vulnerable teammate outside the shooter's crew. They continue straight along their current path when there is no target. Visibility uses the last rendered camera coordinates and an approximate 4:3 view. A wall can still block a shot at a target inside that view.

Kart **B** rolls 80% red shells, 16% stars and 4% lightning. A star lasts five seconds and cannot refresh while active. Lightning has a shared 900-tick cooldown, about 30 seconds at full speed. Unavailable rolls become red shells.

Rebuild wing.bin with wing.py and the supplied US revision 1 flight cartridge. It converts the common segment twin and hyper beam meshes and textures as well as the plane. Keep the results private. The item code ends before 0x8058f400, followed by 1 KiB of targeting scratch and 2 KiB of item and flight state.

### Tail throws and watercraft

On foot, approach the playable boss from behind and face the tail. Press and hold B to grab. Rotate the stick in either direction to build speed and release B to throw. A tap launches forward at 53 units per tick. Full spin reaches about 122. The hold releases automatically after 270 ticks and cancels on a controller change. The existing sound bank supplies reactions, pickup and spin effects.

The installer seals the underside and stern with one shared mesh. 20Bot and rider 25 use white, the black-shirt rider uses black, and the trident swimmer uses orange. Both younger snowboarders stow their boards while riding. Run test_tail.py for grip and launch checks and pass a private built image to test_voice_route.py to check the native voice dispatcher.
