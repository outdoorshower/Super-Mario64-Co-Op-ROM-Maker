"""Lia and Braids can play together and only tagged accessories change."""
from test_winter import *
from unicorn.mips_const import UC_MIPS_REG_V0
reset(12)
write(slot-3,0,'B')
choose(256,26)
choose(256,15)
choose(512,26)
choose(512,12)
write(slot-3,4,'B')
write(slot+1,26,'B')
choose(256,15)
choose(512,12)
for i in range(4):
    model,portrait=[(12,0x80610400),(26,0x805b6a00)][i%2]
    write(slot+i,model,'B')
    graph=0x80521000 if i==3 else 0x80501000
    for n in range(4):
        call('changeLook',model)
        call('select'+str(min(i+1,3)),1,graph)
        assert read(graph+30,'H')==model
        call('icon',model)
        assert m.reg_read(UC_MIPS_REG_V0)==portrait
bank=0x805b6800
m.mem_write(bank&0x7fffff,Path('braids.bin').read_bytes())
def vertices(dl):
    for k in range(2200):
        op=read(dl,'B')
        if op==0xb8:return
        if op==4:
            for j in range((read(dl)>>20&15)+1):
                yield read(dl+4)+j*16
        dl+=8
    raise AssertionError('missing end')
write(0x8071f49a,4,'B')
write(0x8071f48c,0,'B')
colors=set()
for look in (1,2,3,0):
    call('changeLook',26)
    call('dressFrame',26,0x80660000,0)
    changed=set()
    for off in (0x34,0x44,0x60,0x70,0x80,0xa8,0xb8,0xc8,0xf4,0x104,0x114,0x13c,0x14c,0x15c):
        dl=read(bank+off)
        call('outfit',26,dl)
        out=m.reg_read(UC_MIPS_REG_V0)
        for a,b in zip(vertices(dl),vertices(out),strict=True):
            tag=read(a+6,'H')
            assert (read(a+12)!=read(b+12))==bool(tag and look)
            if tag:
                colors.add((look,read(b+12)))
                changed.add(off)
    assert changed=={0x44,0x114,0x15c},changed
print('Distinct roster slots, occupied slot skip, portraits and accessory-only palettes passed.')
