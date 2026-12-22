set -eu
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -O2 -ffreestanding -ffunction-sections -fno-builtin -c live.c -o live.o
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -Os -ffreestanding -ffunction-sections -fno-builtin -c attack.c -o attack.o
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -Os -ffreestanding -ffunction-sections -fno-builtin -c bros.c -o bros.o
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -Os -ffreestanding -ffunction-sections -fno-builtin -c hoop.c -o hoop.o
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -Os -ffreestanding -ffunction-sections -fno-builtin -c tide.c -o tide.o
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -Os -ffreestanding -ffunction-sections -fno-builtin -c ride.c -o ride.o
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -Os -ffreestanding -ffunction-sections -fno-builtin -c silk.c -o silk.o
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -Os -ffreestanding -ffunction-sections -fno-builtin -c army.c -o army.o
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -Os -ffreestanding -ffunction-sections -fno-builtin -c winter.c -o winter.o
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -Os -ffreestanding -ffunction-sections -fno-builtin -c items.c -o items.o
mips-linux-gnu-ld -T link.ld -e poll live.o attack.o bros.o hoop.o tide.o ride.o silk.o army.o winter.o items.o -o live.elf
mips-linux-gnu-objcopy -j .text -j .rodata -O binary live.elf live.bin
mips-linux-gnu-nm live.elf | awk '$2=="T"{print $3,$1}' > offsets.txt
mips-linux-gnu-objcopy -j .attack -O binary live.elf attack.bin
mips-linux-gnu-objcopy -j .bros -O binary live.elf bros.bin
mips-linux-gnu-objcopy -j .hoop -O binary live.elf hoop.bin
mips-linux-gnu-objcopy -j .flight -O binary live.elf flight.bin
mips-linux-gnu-objcopy -j .tide -O binary live.elf tide.bin
mips-linux-gnu-objcopy -j .ice -O binary live.elf ice.bin

mips-linux-gnu-objcopy -j .ride -O binary live.elf ride.bin
python3 cruiser.py
mips-linux-gnu-objcopy -j .stunt -O binary live.elf stunt.bin
mips-linux-gnu-objcopy -j .silk -O binary live.elf silkcode.bin
mips-linux-gnu-objcopy -j .army -O binary live.elf armycode.bin
mips-linux-gnu-objcopy -j .winter -O binary live.elf wintercode.bin
mips-linux-gnu-objcopy -j .items -O binary live.elf items.bin
