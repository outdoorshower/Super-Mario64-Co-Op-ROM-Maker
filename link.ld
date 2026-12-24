SECTIONS {
 . = 0x80571400;
 .ice : { bros.o(.ice) }
 . = 0x8058b000;
 .items : { items.o(.text* .rodata*) ride.o(.track) winter.o(.tail) }
 . = 0x80590000;
 .attack : { attack.o(.text* .rodata*) }
 . = 0x805a0000;
 .bros : { bros.o(.text* .rodata*) }
 . = 0x805ac100;
 .flight : { attack.o(.mounted) bros.o(.flight) }
 . = 0x805e0000;
 .hoop : { hoop.o(.text* .rodata*) }
 . = 0x80640000;
 .tide : { live.o(.selector) tide.o(.text* .rodata*) }
 . = 0x80719000;
 .winter : { winter.o(.text* .rodata*) }
 . = 0x80760000;
 .ride : { ride.o(.text* .rodata*) live.o(.party) }
 . = 0x80798000;
 .stunt : { ride.o(.stunt) }
 . = 0x807b0000;
 .silk : { silk.o(.text* .rodata*) }
 . = 0x807b3000;
 .army : { bros.o(.glide) ride.o(.glide) army.o(.text* .rodata*) }
 . = 0x807e4000;
 .text : {
   live.o(.text .text.poll)
   . = 0x1100;
   live.o(.text.* .rodata*)
 }
 /DISCARD/ : { *(.MIPS.abiflags .reginfo .pdr .comment .note*) }
}
