# Reef and shared power-ups

From Peach, tap **Left** on the gray D-pad four times. In multiplayer, skip anyone already taken. Reef is the turquoise swimmer with a gold fin and goggles, between the black shirt player and 20Bot. Reef runs, jumps and carries objects on land and has three synthesized whistle sounds.

## Swimming

Hold **A** in open water to roll forward and accelerate. Keep holding A and steer left or right. Push the stick forward to dive and pull it back to climb. Pull back near the surface with room overhead to jump out of the water. Release A to swim normally. Carrying an object or wearing the Metal Cap disables the boost.

![Reef jumping above the surface](screenshots/breach.png)

## Caps

Metal gives the current model moving silver highlights. Vanish makes the body translucent. Wing adds a pair of white wings near the head. All three follow the game's cap flags independently for each controller. Wings use a height offset for each model and can move away from the head during a deep bend. The original cap timers and game physics still apply.

![From left to right, wings, Vanish, Metal and a normal player](screenshots/mixed-caps.png)

## Pickups and flips

The renderer draws the game’s held object in front of characters without a working hand attachment. The offset depends on character size. Large items can obscure the player when viewed head-on. Press B to throw as usual.

![Two players carrying live Bob-ombs](screenshots/grip.png)

Hold **Z** and press **A** as the blue dress player crouches to backflip. For a side flip, run on level ground, reverse direction and press A during the skid. Yoshi leans before rolling and 20Bot rotates its chassis.

## Testing

The images are emulator captures. The cap test sets the engine flags directly. It checks display and removal separately from finding and opening the boxes. The bomb test places live enemies in reach and sends B inputs. The water test compares swimmers with the same input in Dire, Dire Docks. Physical Wii testing is still open.

Follow the [fourteen-character build instructions](MODEL.md#reproducing-the-fourteen-character-build). Run `python3 test_tide.py` and `python3 test_motion.py` after compiling.
