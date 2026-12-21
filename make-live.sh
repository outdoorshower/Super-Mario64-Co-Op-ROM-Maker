set -eu
clang -target mips-unknown-elf -EB -march=mips3 -mabi=32 -mno-abicalls -G0 -fno-pic -O2 -ffreestanding -fno-builtin -c live.c -o live.o
mips-linux-gnu-ld -Ttext=0x807e4000 -e poll live.o -o live.elf
mips-linux-gnu-objcopy -j .text -j .rodata -O binary live.elf live.bin
mips-linux-gnu-nm live.elf | awk '$2=="T"{print $3,$1}' > offsets.txt
