SECTIONS {
 . = 0x80590000;
 .attack : { attack.o(.text* .rodata*) }
 . = 0x805a0000;
 .bros : { bros.o(.text* .rodata*) }
 . = 0x807e4000;
 .text : {
   live.o(.text .text.poll)
   . = 0x1100;
   live.o(.text.* .rodata*)
 }
 /DISCARD/ : { *(.MIPS.abiflags .reginfo .pdr .comment .note*) }
}
