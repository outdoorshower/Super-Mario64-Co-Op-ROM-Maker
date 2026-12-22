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
# The normal entry saved LR before calling PAD_ButtonsHeld. Use an inline
# N64 mask table to leave room for the mailbox-only stick aliases.
bl mapping
.short 0x200,0x100,0x800,0x400,0x8000,0x4000,0x1000,0x20,0x10,0x2000,2,1,8,4
mapping:
mflr 6
li 7,0
li 8,14
mtctr 8
button:
lwzx 8,29,7
lwz 8,4(8)
andc. 9,8,28
bne next
lhz 9,0(6)
slwi 9,9,16
or 5,5,9
next:
addi 6,6,2
addi 7,7,4
bdnz button
# Only the four co-op port words use this address range.
lis 8,0x80a5
addi 8,8,-14840
subf 9,8,30
cmplwi 9,12
bgt store
# In the wired profile CR points to entry 15. Read the masks of entries
# 13 and 14 from this same controller table, retaining X and Y bindings.
lwz 8,44(29)
lwz 9,0(8)
cmpwi 9,15
bne store
lwz 9,-20(8)
and. 9,9,28
beq no_up
oris 5,5,8
no_up:
lwz 9,-8(8)
and. 9,9,28
beq store
oris 5,5,2
store:
stw 5,0(30)
