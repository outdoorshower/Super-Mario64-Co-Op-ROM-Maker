# The three miniatures

![All three beside Luigi at gameplay scale](screenshots/family.png)

Start with one controller as Peach. Tap and release the gray D-pad between presses. In multiplayer, the game skips characters already taken.

| D-pad left | Character | Moves |
| --- | --- | --- |
| Once | Girl in the red flower dress | Run at full stick for the fastest foot speed. Punch with B to shoot flowers. Jump and press Z to send six flowers out on landing. She jumps high and drops quickly. |
| Twice | Woman in the blue dress | Hold A while descending to float for up to 48 ticks. She descends faster than Peach. |
| Three times | Blond player in the black shirt | Hold B to throw a flying disc and keep holding for repeat throws. Tap A again in midair for a second jump. Crouch and jump to spin down from the top of a backflip. |

![A flying disc in the castle grounds](screenshots/disc.png)

![Six flowers on landing](screenshots/bloom.png)

Flowers and discs hit ordinary enemies and can push teammates. They skip the thrower. The game has room for three moving discs, three punch flowers and six flowers from a ground pound at once. The existing basketball and mounted shots have separate slots.

Each figure has a transparent life portrait and three synthesized vocal reactions. The blond player has a lower voice, the woman has a sharper, rougher attack and the girl has the highest pitch. The faces and clothes use simplified geometry. The dresses are rigid and may intersect the legs in deep bends.

## Shoulder rides

With the black shirt or blue dress, get close to a teammate with room overhead. Tap **B** to lift the nearest available teammate. Tap again to set them down. The rider can press **A** to jump off. Both adults can carry someone at the same time. See [swimming](WATER.md) for underwater rides.

![Mario riding on the blond player's shoulders](screenshots/shoulders.png)

The carrier steers and jumps. To charge a disc, start holding B away from teammates. The rider can tap **B** to punch or hold **B** for about half a second and release to shoot. The girl shoots flowers and the basketball player keeps his basketball shot. The robot rests on its base and Yoshi bobs forward to attack.

![Jumping with a teammate](screenshots/shoulder-jump.png)

Yoshi can carry a separate teammate at the same time. Each carrier holds one rider. Low ceilings, controller changes and area transitions can end a ride.

## Red dress update

The three flowers on the hem have dark purple petals and plum centers. Both thighs now follow the legs without picking up nearby pieces of the print. These emulator views enlarge the characters for inspection.

![Purple flowers from the front](screenshots/hem-front.png)
![The hem from behind during a stride](screenshots/hem-run.png)

## Blue dress hair update

These emulator views show the revised hair at three times normal size for inspection. The game keeps the original character size.

![Front view of the revised hair](screenshots/hair-front.png)
![Back view of the revised hair](screenshots/hair-back.png)

## Detail views

These three earlier emulator captures enlarge the figures to twice their gameplay scale for inspection.

![Red flower dress](screenshots/red-dress.png)
![Blue dress](screenshots/blue-dress.png)
![Black shirt](screenshots/black-shirt.png)

## Building locally

Use the [build steps](MODEL.md#reproducing-the-fifteen-character-build). The argument to `trio.py` is a directory containing these sets of binary STL parts from the individual prints. The combined statue cannot substitute for the separate colors.

| Directory | Parts |
| --- | --- |
| `person-four-color/sketchfab-v12` | White.stl, Black.stl, Blue.stl, Yellow.stl |
| `girl-avatar-50mm` | Black.stl, Hair-black.stl, Blue.stl, Red.stl |
| `bloom-statue-35mm` | White.stl, Orange.stl, Red.stl, Blue.stl |

Run `python3 test_trio.py` after compiling. The simulation tests the disc, extra jump limit, float release, sprint, flower attacks, enemy hits and teammate knockback. The screenshots are from Mupen64Plus-Next. The lineup harness positions the characters together. Physical Wii testing remains open.

## Model credits

These adaptations use the owner's print files derived from three [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) works. The game conversion removes the bases, separates and mirrors limbs, reduces geometry, changes proportions and colors, adds facial details and fits each model to the animation skeleton.

- [Male Tshirt and Shorts – Plain Texture](https://sketchfab.com/3d-models/male-tshirt-and-shorts-plain-texture-06b9009696a64e1f87b5400ddbab1cdd) by kane_sk06 (kanesk06), with a custom portrait in the print.
- [Black Girl Avatar with Animated Hand Motions](https://sketchfab.com/3d-models/e731f25ce17a48bb9dc26297249dce09) by norrellewalker.
- [Bloom of Silence – statue](https://sketchfab.com/3d-models/bloom-of-silence-statue-8bddb9d553894871b350411789d8a41d) by Brian Trepanier (CMBC).

## Vehicles and wall moves

On land, tap **D-pad Up** to cycle through ground ride, hoverboard, aircraft and walking. **D-pad Down** goes in reverse, so one tap on foot selects flight. The three family members pilot the Arwing. Everyone else flies the standard plane. The first six drivers get open-wheel karts with spinning wheels. Peach drives pink, Luigi green, Mario red, Yoshi lime, Wario yellow and Waluigi purple. The ocean swimmer rides a wave with a trident. Other characters keep their bikes. All 15 characters have a hoverboard.

In flight, flick **C-Up** for a tall loop, **C-Left** or **C-Right** for a rolling attack, or **C-Down** to land. Give the loop plenty of vertical clearance. Landing takes priority over an active maneuver.

Karts and bikes turn sharply and the board takes wider turns. Keep pushing the stick into a wall to ride up it and onto the underside of an overhang. Release the stick to fall or press **A** to launch away. On the plane, steer with the stick, hold A to climb and hold L to descend. Leave both buttons up for level flight. A shoulder passenger keeps riding when the carrier switches equipment. Pickup clears the passenger’s own vehicle.

The glider can punch or dive into a wall to grip it. Steer to climb or move sideways, tap **B** for a climbing stroke and press **A** to jump away. The glider gets flame skates as an extra step before the bike. Skates carry through jumps. A charged spin can climb a wall until its momentum runs out.

The heavyweight can rebound off a wall during a running shoulder charge. Push forward and tap **B** during the rebound to charge again.


On karts, bikes, boards and airplanes, tap **B** for an immediate projectile. A shoulder passenger on a vehicle can fire with B too. Use **L + B** for pickup or release while driving. On foot B still picks up and drops riders. Wario throws a different snack on each B press, chosen from a drumstick, fries, soda and a hot dog.

### Motorcycle passengers

On foot, face a nearby motorcycle driver and press B to hop onto the back. The driver steers. The passenger can fire with B and jump off with A. Switching the driver to another vehicle releases the passenger. Each motorcycle has one rear seat. Two pairs can ride at once.

Only the motorcycle model accepts a passenger this way. Karts, bicycles, tanks and waves keep their existing controls. The family shoulder carry and motorcycle seats share the two passenger records. Run `python3 test_rear.py` after building.
