SECTIONS {
 . = 0x807e4000;
 .text : {
   *(.text .text.poll)
   . = 0x1100;
   *(.text.*)
   *(.rodata*)
 }
 /DISCARD/ : { *(.MIPS.abiflags .reginfo .pdr .comment .note*) }
}
