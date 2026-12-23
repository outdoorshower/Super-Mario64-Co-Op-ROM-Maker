# Experimental wired controller support

Use one to four wired GameCube controllers. The game reads the ports in numerical order and assigns the corners in this order.

| Player | Health portrait |
| --- | --- |
| 1 | Upper left with the shared star total above |
| 2 | Upper right |
| 3 | Lower left |
| 4 | Lower right |

  Player two lines up with the shared stars. Players three and four use the bottom row.

  ![Four-player HUD with the portraits and counters at the screen edges](screenshots/corners.png)

Leave at least one pad attached at boot. Plug another in during play to join. The remaining players move up when a pad leaves. Unplugging the last pad leaves the lead on screen. Play continues. The gray D-pad cycles through available characters. The cycle is Peach, Luigi, Mario, Yoshi, Wario, Waluigi, then Knuckles, the basketball player, the flying hero, 20Bot, the blond player, the woman and the girl. It skips anyone another player is using. In the thirteen-character roster, tap right five times from solo Peach for Waluigi or four times for Wario. See the [three miniatures and controls](FAMILY.md).

Peach floats, Luigi jumps higher, Mario uses standard movement and Yoshi gets one flutter per jump. Stand still to see Yoshi look around with both boots planted. Tap A for a jump. Hold A as Yoshi starts descending to kick upwards. His legs run at double speed during the flutter, then settle back into a landing pose. The game caches Yoshi’s model and animations from the castle grounds. The builder reads the portrait and voice sample from the supplied Kart image.

### Player and object collisions

All four slots participate in the native player collision pass. Each active body can make contact with teammates, enemies, pickups, doors and other interactive objects. The player who touches a star or walks through a warp door can trigger a transition for the group. A character’s special move still takes precedence over a standard punch, including Yoshi’s tongue.

The extra bodies join the player list during collision detection only. The game then restores the original list before updating objects. The punch handler follows the body that was hit, including the lead player whose state is temporarily stored while an extra player moves. The engine still limits each body to four simultaneous contacts.

### Flying characters

[Controls, normal-scale lineup and build steps](MODEL.md)

From solo Peach, press D-pad left four times for 20Bot or five times for the flying hero. Jump and press B to fly. Hold B on the ground for the robot's laser or the hero's ice breath.

### Basketball player

Tap **D-pad left** six times from solo Peach. Look for the red jersey with **JESU** on both sides. Press and release **B** to shoot in the direction you face, on foot or on Yoshi. The usual close-range grab still works. When carrying something, throw it first. Normal basketball shots have an 18-tick cooldown and a limit of three in play. A blocked shot is not queued.

The ball follows the right wrist through turns, jumps and charging. It leaves the hand when you shoot and returns after the cooldown. Picking up another object frees the hand.

![Basketball held on the right](screenshots/grip.png)
![Preparing a shot](screenshots/charge.png)

Jump and press **Z** in the air to slam. Six basketballs spread out on landing, separately from the three normal shots. A second slam replaces the first burst. The balls push teammates without dealing direct damage. Watch for ledges.

### Knuckles

Tap **D-pad right** four times from solo Peach to select Knuckles if he is free. The first jump uses the standard jump height. Each player has independent steering and charge state.

| Input | Move |
| --- | --- |
| Tap B on the ground | Punch |
| Keep holding B after the punch | Curl into a spinning ball. Release B to launch. Charge builds for up to about 1.6 seconds. |
| Crouch and press B while running | Launch immediately without waiting for a full charge |
| Jump and press B in the air | Glide forward with a slow descent until contact |

Walk, jump or glide into a wall on foot to grab it automatically. Center the stick to hang without holding a button. Move up, down or sideways to climb. Tap **B** for a climbing boost or **A** to jump away. Spin attacks and vehicle traversal keep their own wall movement.

![Knuckles beside Mario at normal gameplay size](screenshots/glider.png)

[Close-up with the model enlarged for inspection](screenshots/glider-detail.png). The emulator harness selected Knuckles with the D-pad and tested the punch, glide, charged launch and running crouch launch in each slot. Wii testing is pending.

The builder reads the life icon and palette from a local Genesis cartridge image. The model uses a new low-poly mesh on the existing skeleton. The audio combines a synthesized jump chirp with spin and launch effects. The [Sonic Retro disassembly](https://github.com/sonicretro/skdisasm/blob/master/sonic3k.asm) documents the cartridge layout. No cartridge image is included.

### Shared coins

Every player adds to one course total under the top-left life portrait. Blue coins contribute five and red coins contribute two. The total stays in place when the lead changes or all pads disconnect. The normal level reset still applies. Red coin progress and short puzzle counts appear below the total for about two seconds.

![Player four collected a red coin](screenshots/team-coins.png)

[The last player keeps the team total](screenshots/solo-coins.png). In the emulator test, the harness positioned pickups near each player and assigned a five-coin value to one pickup. Disconnecting all four controllers and reconnecting them preserved the ten coins collected.

Life portraits use transparent backgrounds. The builder removes the Kart frames and black backdrops before resizing the faces to 16×16. New portraits should also use the full space with clear corners.

![Yoshi, Peach, Wario and Waluigi life portraits over gameplay](screenshots/lives.png)

## Wario and Waluigi

| Character | Controls |
| --- | --- |
| Wario | Run and press **B** for a straight shoulder charge. Jump and press **N64 Z** for a heavy ground pound. A ring of stars marks the impact. |
| Waluigi | Release **A** after takeoff and tap it again for one extra jump in the air. Crouch and jump for a higher backflip with the same automatic twirl as Luigi. |

Waluigi carries a purple and lime tennis racket. Face an incoming shot and tap **B** just before it arrives. The seven active ticks follow a one-tick windup. A ball behind him or traveling away keeps going. The swing works on foot, during ordinary jumps and as an empty-handed rider. Normal grabs, throws and mounted charge shots remain available.

| Incoming shot | Return |
|---|---|
| Basketball, slam ball or mounted charge shot | Reverses at 1.35 times its horizontal speed. Ownership transfers to Waluigi. |
| Yoshi fireball | Reverses at 1.24 times its speed. The fire keeps its original friendly-fire rules. |
| Enemy thrown by a passenger | Reverses at 1.2 times its horizontal speed. |

The racket also knocks ordinary enemies forward and upward once per swing. Walls limit the extra shove. Bosses, NPCs and level-specific hazards are excluded. The racket is original geometry generated by the builder and attached to the forearm that includes the glove. No additional game file is required.

Wario is wider and reaches roughly Mario’s jump height in less time. The charge and shockwave use the same common-enemy list as Yoshi’s tongue. Waluigi uses a taller, narrower stance and bends his arms and knees while moving. Yoshi now looks around and moves his tail at rest.

The builder reads both playable models from your US Mario Party 3 image. It converts the FORM meshes, indexed textures and palettes into Fast3D display lists and maps them onto the co-op game's animation skeleton. Expressions and glove poses are fixed. See [PartyPlanner64’s FORM reader](https://github.com/PartyPlanner64/PartyPlanner64/blob/master/packages/lib/models/FORM.ts) for the file format. Wario’s portrait and voice come from Mario Kart 64. Waluigi’s portrait and two voice samples come from Mario Party 3. The portrait uses the full face down to the pointed chin. These are experimental adaptations for the N64 build. The PC Character Select plugin is not required. The sound bank layout is documented by [PartyPlanner64](https://github.com/PartyPlanner64/PartyPlanner64/blob/master/packages/lib/audio/SBF0.ts).

![Wario and Waluigi enlarged for model inspection in the emulator](screenshots/brothers-six.png)

The emulator test enlarged the two foreground models for inspection. [View their normal gameplay size](screenshots/party-gameplay.png).

## Luigi’s backflip

Crouch with N64 Z and press **A**. As soon as Luigi reaches the top of his backflip, he automatically twirls down. Steer with the stick. You can release A or hold it for a slower descent. Ordinary jumps stay the same.

![Luigi twirling above Bob-omb Battlefield](screenshots/luigi-twirl.png)

## Crouch, crawl and flip

These controls use the N64 button names. On a GameCube pad, use the trigger assigned to N64 Z.

| Input | Move |
| --- | --- |
| Hold Z while standing | Crouch |
| Keep Z held and ease the stick forward | Crawl with a small bob |
| Crouch and press A | Backflip |
| Crouch and press B | Spin and sweep nearby enemies with the tail |
| Run, reverse the stick and press A during the skid | Side flip |

The game advances the underlying animation while it draws Yoshi. This lets actions that depend on the final animation frame finish normally. Yoshi uses his actual heading during turns and slides.

## Boots-first stomp

Jump with **A** and press the control mapped to **N64 Z** in midair. Yoshi winds up, drops boots first even if A is held, and compresses on landing. The move uses the regular ground pound for switches, enemies and impact effects. Release the trigger after landing to stand up.

## Riding Yoshi

Aim at a teammate and tap **B** with empty cheeks to put them on Yoshi’s back. If another player is riding, they bounce off behind Yoshi and the new player takes the seat. The swap itself deals no damage. Leave room behind you near ledges. When Yoshi has swallowed an enemy, B fires first.

You can also jump onto Yoshi’s back on the way down. One teammate can ride at a time. Yoshi’s player keeps control of walking, jumping, fluttering and the tongue attack. The passenger stays seated even if they hold A during landing. Release A and press it again to jump forward off Yoshi. There is a brief delay before the same saddle can be used again.

While riding, tap **B** to swing an arm. The punch hits nearby enemies on all sides once per swing. Face a wall and punch close to it to push both players backward. The rider stays seated and teammates are safe from the punch.

Empty-handed riders can hold **B** through the punch for half a second, then release to shoot once. Mario fires red, Luigi green, Wario yellow and Waluigi purple. Peach’s skirt flashes green and she throws a turnip. Turnips can push teammates. Aim with Yoshi before release. Shots rebound from walls and the floor and expire after a few seconds. Knuckles keeps the ordinary mounted punch.

When Yoshi catches a supported enemy, the rider holds it. Turn Yoshi to aim. The rider can tap **B** to throw the catch forward, or Yoshi can tap **B** to fire the usual three fireballs. Either move spends the catch. If the rider jumps off first, Yoshi keeps the charge. Teammates, bosses and collectibles do not become ammunition.

Start on open ground. A controller roster change clears the seat, as do area changes, low ceilings and entering swimming or scripted actions. Dismount before going through doors. Use a fresh boot for this build.

![Luigi riding Yoshi during a jump in Bob-omb Battlefield](screenshots/riding.png)

## Yoshi’s B attack

1. Face a nearby enemy and tap **B**. A pink tongue reaches forward. Without a rider, a caught enemy shrinks into Yoshi’s mouth and his cheeks puff out.
2. Turn toward another group and tap **B** again. Three fireballs spread left, center and right. Each supported enemy hit drops a yellow coin. A miss leaves the tongue ready for another try.
3. In solo play, start as Peach and tap D-pad right three times to select Yoshi. With all four players connected from launch, the fourth pad starts as Yoshi.

| Reach | Three-way fire |
| --- | --- |
| ![Yoshi extending his tongue](screenshots/tongue.png) | ![Yoshi firing three projectiles](screenshots/fire.png) |

The attack targets a list of common enemies, including Goombas and unheld hostile Bob-ombs. The fire visuals have no player damage interaction. The tongue can pick up one teammate per swing. It cannot swallow a player. Bosses, friendly NPCs and pickups cannot be eaten. Swimming, scripted actions and carrying objects keep their normal controls.

In a Mupen64Plus-Next test on Bob-omb Battlefield, an emulator harness positioned enemies for repeatable hits. Each of the four player slots caught a Goomba and fired. A separate four-player test placed a Goomba and two Bob-ombs in the three paths. Three collectible yellow coins appeared and the other players stayed idle. The Wii test and tests of the other enemy types are pending.

## File A

This experimental build applies a completed 120-star unlock profile to File A in memory at startup. It enables the cap switches, cannons and door flags. Regular in-game saving can persist these changes. Back up your save before testing. Files B through D remain untouched by the profile.

## Local build

Build the standard co-op image with build.py first. Use the same US Mario Kart 64 input as the standard build for kart.z64. Supply a US Mario Party 3 image as party3.z64 or a byte-swapped .v64 for both character models and Waluigi’s voice. Use a fresh directory with this repository’s sources and an unmodified boot.dol from [Not64 20200605](https://github.com/extremscorner/not64/releases/tag/20200605). On Linux install Clang with MIPS and PowerPC targets, GNU binutils for mips-linux-gnu, Python 3, pyelftools and unicorn. Use an environment with assertions enabled.

```sh
sh make-live.sh
python3 install.py standard.z64 live.z64 kart.z64 party3.z64 "Sonic & Knuckles.bin"
python3 adapter.py boot.dol join.dol
python3 check.py
```

The optional final input is the standalone 2 MiB US Genesis Sonic & Knuckles dump. Omit it for the six-character roster. Keep a copy of the stock launcher. Run live.z64 with join.dol as the launcher and 8 MiB of emulated RDRAM. The adapter only reports wired ports to an image carrying the matching request word. Without that signal the game defaults to two players. Use a fresh boot for each build. Loading an older emulator state can restore older code.

## Test sequence

1. Start with a single pad on port 3. Check that Peach appears with 120 stars. Add port 1 and verify that it takes the left slot.
2. Walk apart, unplug the second player, reconnect and walk apart again. Both players should stay in view.
3. Plug in all four. Remove a middle controller and check the portraits and characters. Take the other pads out until only port 4 remains.
4. Stand on level ground with only two characters touching. Punch in each direction and check that the correct character reacts. Repeat with the other pairs.
5. Walk through the castle entrance from each slot. In a course, collect a star with the third or fourth player and check that everyone returns together.
6. Try character changes and hold A after a jump. Report the level, controller order and last action for any problem.

![Reconnected players moving apart](screenshots/rejoin.png)

## Test results and limits

Mupen64Plus-Next with simulated reports passed 46 controller configurations in sequence, covering all 16 connection masks. The checks compared physical port order, uniqueness of active characters, presence of the extra players and the shared star counter. Additional tests checked switching, the camera after rejoining and a four-pad start. A forced level transition loaded all four characters in Bob-omb Battlefield. The screenshots are emulator captures.

![Four characters after loading Bob-omb Battlefield](screenshots/battlefield.png)

The separate PowerPC test compares 16,384 simulated calls with the stock input mapping. Physical Wii testing confirmed hot-plug on the earlier two-player build and revealed a camera issue on reconnect. This version removes the single-target lock in co-op and adds framing margin.

In all 12 ordered pairs of player slots, the intended target entered knockback and the other two players did not. The emulator harness positioned the players and sent punch inputs. In separate tests the harness positioned each player at the castle entrance in turn. All four triggered the door and reached the lobby. Players three and four each collected a star in Bob-omb Battlefield and triggered the group return to the castle. The harness placed a level star next to the test player. These tests used the unlocked file.

Wii performance, audio quality, interior doors, special enemies, water and campaign completion still need testing. Players three and four use additional actor states and a shared level progression system. Their health displays assume the assisted eight-health setting. Lead changes can reset the current action. A new player spawns near the lead, which can be awkward beside a ledge. Start on open ground.

The earlier two-port test source is preserved in [the first hot-plug revision](https://github.com/outdoorshower/Super-Mario64-Co-Op-ROM-Maker/tree/e3b18c4). The [two-player revision with the shared camera](https://github.com/outdoorshower/Super-Mario64-Co-Op-ROM-Maker/tree/e8d6043) uses the same four-port adapter as this build.

## Two-player fall regression

In Cool, Cool Mountain let the red-dress player fall off first, wait for the other player to take over, then jump off with the black-shirt player. Repeat with the controllers reversed. Both players should finish the exit animation at the castle painting, regain control and be able to re-enter the level.

In the emulator the original failure stopped the game timer during action `0x1928`. The current animation's ROM address was cached but the active buffer's index and value pointers were both zero. The renderer tried to read from `0x7ffffffe`. The player step now invalidates an empty entry before selecting an animation. Run `python3 test_exit.py` after building to exercise the compiled check.


## Regroup

On the saved wired GameCube profile, hold **Y**, fully click and hold **L**, then tap **D-pad Down**. Any player can call active teammates in the same area. Release the combination before calling again. With standard N64 controls use **Z + C-left + D-pad Down**. The caller stays in place. Teammates appear on either side relative to the caller’s facing direction. If there is no safe spot nearby they land at the caller’s feet. Recalled players dismount. The caller keeps their vehicle.

## Doors and bicycles

Any active player can lead the group through a door. The group gathers when the game begins a push, pull, key unlock, star unlock, star entry or warp arrival. The opener controls the normal door animation and any level loading. The group spreads out when the opener finishes. Locked doors still need the usual key or stars.

From on foot, press **D-pad Up** once for a bicycle with the black-shirt rider (black and gold), the blue-dress rider (black and blue) or the red-dress rider (black and red). Motorcycle paint follows the driver. Karts, tanks and the wave keep their existing vehicle slots.

## Hoverboard steering

Ride into a solid wall and keep holding the stick in the approach direction to climb. Turn the stick sideways to cross the wall, steer diagonally, or reverse to ride down. Continuing up an inside corner carries you onto the ceiling. You can steer there and ride back onto a wall. Center the stick to drop or press **A** to jump off. The board needs a continuous collision surface and clearance for the rider.

The lives display chooses the row and column together when the engine swaps controller banks. Run `python3 test_lives.py /path/to/your/build.z64` after compiling to check both bank orders and all four positions.

### Shared controls and riding

* Any connected player can use Start during gameplay. Move the stick to Exit Course and press A to return the whole group to the sun in the castle lobby. Dialogs and active transitions retain their pause guards.
* A solo cannon uses first person while aiming. Adding a player restores the shared camera. Returning to one player restores aiming.
* On foot, face a nearby adult carrier or player dinosaur and tap B, or land on their back. The carrier steers. A jumps off. On shoulders, use the passenger stick as you fire to aim sideways, up, down or diagonally. Center it for the ordinary shot.
* The blue dinosaur on the castle roof accepts the same boarding inputs. The rider steers and A dismounts.
* D-pad Down cycles the existing character group or, for a character without alternates, three color variations and the original look. D-pad Up cycles vehicles.

D-pad Down is handled separately from movement, including during a swim. The roster receives one press per physical controller. Holding the button does not repeat the color change. The recall chord takes priority.
