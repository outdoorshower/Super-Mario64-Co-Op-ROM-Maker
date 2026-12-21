.text
# GetKeys(port, output, config). Only publish inputs when the game requests them.
lis 6,0x80a5
lwz 7,-14848(6)
xoris 7,7,0x4a32
cmplwi 7,0x4750
bne normal
stwu 1,-40(1)
mflr 0
stw 0,44(1)
stmw 26,16(1)
addi 27,6,-14848
mr 28,3
mr 29,4
mr 30,5
scan:
nop
srwi 3,3,28
oris 3,3,0xa504
stw 3,4(27)
li 26,0
li 31,0
each:
mr 3,26
slwi 4,26,2
add 4,4,27
addi 4,4,8
mr 5,30
bl normal
or 31,31,3
addi 26,26,1
cmpwi 26,4
blt each
mr 3,31
slwi 28,28,2
addi 28,28,8
lwzx 4,27,28
stw 4,0(29)
lmw 26,16(1)
lwz 0,44(1)
mtlr 0
addi 1,1,40
blr
normal:
.space 88
mr 28,3
li 5,0
.set idx,0
.irp bits,0x200,0x100,0x800,0x400,0x8000,0x4000,0x1000,0x20,0x10,0x2000,2,1,8,4
lwz 8,idx(29)
lwz 8,4(8)
andc. 9,8,28
bne 1f
oris 5,5,\bits
1:
.set idx,idx+4
.endr
stw 5,0(30)
