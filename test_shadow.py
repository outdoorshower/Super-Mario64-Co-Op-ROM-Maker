"""Selector, render root, spin mode and HUD must agree on each port."""
from test_winter import *
from unicorn.mips_const import UC_MIPS_REG_V0
m.mem_write(0x602000,Path('shadow.bin').read_bytes())
for i in range(4):
    graph=0x80521000 if i==3 else 0x80501000
    write(slot+i,6,'B')
    write(graph,0x010c0001)
    write(graph+16,graph+64)
    for k in range(5):write(graph+64+k*32+8,graph+96+k*32)
    root=graph+224
    write(root,0x1c0001)
    for alt in (1,0):
        write(0x8071f486,alt,'B')
        for ball in (0,1):
            write(0x805a802c+4096*i,ball,'B')
            call('select'+str(min(i+1,3)),1,graph)
            assert read(graph+30,'H')==5+ball
            assert read(root+16)==(0x8060d000 if alt else root+28)
            assert read(root+24)==(0x3e940000 if alt else 0x3e800000)
            call('icon',6)
            assert m.reg_read(UC_MIPS_REG_V0)==(0x80602200 if alt else 0x805a4600)
print("Shadow model swap, spin and portrait on all ports passed.")
