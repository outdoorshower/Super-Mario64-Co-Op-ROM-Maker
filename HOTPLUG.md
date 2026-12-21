# Experimental wired controller support

Use GameCube ports 1 and 2. Start with at least one pad attached. A second pad can join without pressing Start. Unplug either pad to go solo. The survivor keeps their character and becomes the lead. Plug the other pad back in to join nearby. The shared star count remains at the upper right. The face counters show health.

## Local build

Build the standard co-op image with build.py first. Use a fresh directory with this repository’s sources and an unmodified boot.dol from [Not64 20200605](https://github.com/extremscorner/not64/releases/tag/20200605). On Linux install Clang with MIPS and PowerPC targets, GNU binutils for mips-linux-gnu, Python 3, pyelftools and unicorn. Use an environment with assertions enabled.

```sh
sh make-live.sh
python3 install.py standard.z64 live.z64
python3 adapter.py boot.dol join.dol
python3 check.py
```

Keep a copy of the stock launcher. Run live.z64 with join.dol as the launcher and 8 MiB of emulated RDRAM. The adapter only reports wired ports to an image carrying the matching request word. Without that signal the game defaults to two players. Use a fresh boot for each build. Loading an older emulator state can restore older code.

## How to test

1. Start with each port separately. Leave the pad idle and verify the character stays visible.
2. On open level ground connect the other pad. Check movement, jumps and switching independently.
3. Disconnect the original pad. Check that the survivor keeps their location and takes the left HUD slot. Reconnect and repeat in reverse.
4. Record the location, controller order and last action for any problem.

The Wii adapter reads physical presence separately from button input. The game waits for three equal reports before changing mode. The inactive actor stays initialized but hidden. Promotion copies movement and position into the lead state and resets the action to freefall so the game can resolve ground contact. A newcomer spawns 165 world units along the X axis. Narrow ledges, water, carrying objects, cutscenes, doors and level transitions need further testing. Disconnecting both pads does not pause the game. There are no third or fourth slots.

## Evidence

Mupen64Plus-Next with simulated reports exercised solo starts, joins, handoffs and reconnects on the castle grounds. The PowerPC test runs the compiled input routine with simulated hardware calls. It compares 2,048 cases against the stock mapping and checks both input words and the connection bits. Physical hot-plug on Wii remains unverified. Please include the emulator revision in reports.
