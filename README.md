# Super Mario64 Co-Op ROM Maker!

[Aquaman, underwater attacks and carrying](WATER.md)

[Reef, shared cap effects and carrying objects](REEF.md)

[Three new playable miniatures and controls](FAMILY.md)

[20Bot and the flying hero — controls, screenshots and build steps](MODEL.md)

**Two players · one camera · Peach, Luigi and Mario**

Start as Peach and Luigi. Tap left or right on either controller’s D-pad to take the free character. The other player keeps theirs. To trade characters, switch to the free one first, let your partner take your old character, then switch again.

![Peach and Luigi outside the castle in a shared-screen emulator session](screenshots/castle.png)

This unofficial **Nintendo 64 mod builder** produces a single 16 MiB image for local co-op. Earlier builds were played on a Wii through Not64. The latest build was tested with Mupen64Plus-Next. Once built, it runs without a PC server, online account or Lua mod loader.

## Experimental drop-in co-op

[Build the experimental one-to-four player version](HOTPLUG.md). Start solo as Peach or plug in up to four wired GameCube controllers. The lowest port leads. The other players move up when someone leaves. The shared star total sits above the first portrait. Back up saves before testing because this build applies 120 stars to File A.

With a local Sonic & Knuckles cartridge dump, [Knuckles](HOTPLUG.md#knuckles) can glide, charge a spin dash and steer while rolling.

The experimental roster includes [Wario and Waluigi](HOTPLUG.md#wario-and-waluigi). Their models and textures come from your Mario Party 3 image. Run and press **B** for Wario’s shoulder charge. As Waluigi, tap **A** again in midair for an extra jump.

As Yoshi, tap **B** to [pick up or swap a rider](HOTPLUG.md#riding-yoshi), or aim at an enemy to swallow it. [Crouch and press B](HOTPLUG.md#crouch-crawl-and-flip) for a tail spin. When his cheeks puff up, tap **B** again for [three-way fire](HOTPLUG.md#yoshis-b-attack).

![Four players and four HUD corners in the N64 emulator](screenshots/four.png)

The earlier two-player version was played on Wii. The four-player build has been tested with simulated controller changes in Mupen64Plus-Next. [See the playtest checklist and character plans](ROADMAP.md).

## Playing together in the standard build

Connect both controllers before launching. In an N64 emulator, enable two standard controllers and **8 MiB of RDRAM** (Expansion Pak). Assign a real D-pad to both players. On the Wii setup used here, the controllers were wired GameCube pads in ports 1 and 2. Use the gray D-pad for switching. The yellow C-stick controls the camera.

| Input | During play |
| --- | --- |
| D-pad left or right | Switch to the character neither player is using. Release before tapping again. |
| D-pad up or down as Peach | Toggle the dress between pink and lavender. |
| Hold A while descending as Peach | Float briefly. |
| A, then Z in midair | Ground pound. Use the button mapped to N64 Z. |

Luigi falls more slowly and jumps higher than Mario. Both face icons change with the players. The lower counters show health. The upper left star shows the shared lives counter and the upper right star shows collected stars. The family assist settings automatically refill health and shared lives.

| Mario and Luigi | Luigi and Peach |
| --- | --- |
| ![Mario and Luigi sharing the screen](screenshots/brothers.png) | ![Luigi on player one, Peach on player two](screenshots/swapped.png) |

## Build locally

Use Python 3.9 or newer with the standard library. The builder reads **four uncompressed, big-endian .z64 files** that you provide. Keep them outside the checkout. No games, third-party patches, extracted audio or character models are distributed here.

1. Start with your own US images of Super Mario 64 and Mario Kart 64.
2. Use a BPS patcher to apply Skelux’s `SM64 Multiplayer 1.4.bps` to a clean copy of Super Mario 64. Save that result as `multi.z64`. The Dynamic 1.4.2 build has a different layout.
3. Separately apply Kaze Emanuar’s `SM3DW64 V3.bps` to another clean copy of Super Mario 64. Save that result as `world.z64`. Each patch starts from the original game.
4. Run this from the repository root, adjusting paths to your files.

```sh
python3 build.py --sm64 ../sm64.z64 --multiplayer ../multi.z64 --world ../world.z64 --kart ../kart.z64 --out ../jugadores.z64
```

The builder checks each input against the SHA-256 values at the top of [build.py](build.py). It checks the completed image before writing and refuses to replace an existing file. If you see a digest mismatch, check the region, byte order and patch versions. Leave Python optimizations off so layout checks run.

Expected output SHA-256

```text
ec81a10afbb34c592bd466894d126a10dc7924a23b2009a16b922256a9aeba88
```

### On Wii

Use an existing working Not64 setup. Back up your saves, copy the output to the folder where you keep N64 games and open it in Not64. WiiFlow is optional. If using WiiFlow, point the N64 plugin at Not64 and refresh its game list. This builder leaves the launcher, controller profiles and SD card alone.

## What has been tested

| Environment | Evidence |
| --- | --- |
| Mupen64Plus-Next, cached interpreter, Angrylion and cxd4 | All six ordered pairings, simultaneous presses, Peach floating on either pad, dress changes and matching HUD faces in the character-switching build. |
| Latest eye fix, same emulator | Compared blinking and sleeping Luigi on both player slots. The seven alternate eye poses now read Luigi’s texture bank. |
| Wii with Not64 and two wired GameCube controllers | Hands-on play of earlier co-op builds confirmed shared-screen play, Peach’s float and player-two switching. The latest revision still needs a Wii playthrough. |
| Portable builder | Reproduced the latest emulator-tested image byte for byte and rejected an existing output path. |

The screenshots are emulator captures. Frame rate and latency have yet to be benchmarked. Original N64 hardware, other emulators, long sessions and a complete campaign remain unverified. A useful smoke test is to enter the castle grounds, swap until each player has tried all three characters, then let Luigi fall asleep and check his eyes.

## Lineage and credits

- **Skelux** created [SM64 Multiplayer](https://www.youtube.com/watch?v=RMATgQgD5L8), the shared-screen foundation. This build uses version 1.4.
- **Kaze Emanuar** created Super Mario 3D World 64. Its V3 build supplies Peach and character-specific behavior.
- **Nintendo** created the original games and characters. The builder reads Luigi voice clips from the supplied Mario Kart 64 image, including alternate reactions for ground pounds and damage.
- [SM64CoopDX](https://github.com/coop-deluxe/sm64coopdx) and [Character Select](https://github.com/Squishy6094/character-select-coop) inspired the switching experience. This project implements local switching in the N64 game itself. It has no CoopDX networking or Lua compatibility.
- The [SM64](https://github.com/n64decomp/sm64) and [Mario Kart 64](https://github.com/n64decomp/mk64) community research projects helped identify actions and audio events.

This fan project is independent of Nintendo and the upstream mod authors. Please share the builder and your test results. Keep game images, patches, save files and extracted assets out of commits and issue reports.
