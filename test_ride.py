"""Simulate cruiser controls using compiled MIPS functions and real mesh data."""
from test_flight import m,call,read,write,obj,ctrl,P,Path
import test_flight as harness
from unicorn.mips_const import UC_MIPS_REG_V0
m.mem_write(0x760000,Path('ride.bin').read_bytes())
m.mem_write(0x764000,Path('cruiser.bin').read_bytes())
ride=0x80763f00
for j in range(16):
    dl=read(0x80764000+j*4)
    assert 0x80764000<dl<0x80780000 and read(dl)==0xe7000000
    while read(dl)!=0xb8000000:
        assert dl<0x80780000
        if read(dl)>>24==4:
            assert 0x80764000<=read(dl+4)<0x80780000
        dl+=8
for i in range(4):
    ride=0x80763f00+64*i
    m.mem_write(P&0x7fffff,bytes(192))
    m.mem_write(ctrl&0x7fffff,bytes(24))
    write(P+136,obj)
    write(P+174,0x880,'H')
    write(P+12,0xc008220)
    write(0x80580004+i,4,'B')
    def step(held=0,tap=0,mag=0):
        write(ctrl+16,held,'H')
        write(ctrl+18,tap,'H')
        write(ctrl+12,mag,'f')
        write(0x8032d5d4,read(0x8032d5d4)+1)
        call('rideInput',i,ctrl)
        return m.reg_read(UC_MIPS_REG_V0)
    assert not step(0x800,0x800) # low ceiling
    write(P+108,500,'f')
    assert not step(0x2000)
    assert not step(0x6000,0x4000)
    assert step(0x800,0x800)
    assert not read(ctrl+18,'H') and read(ride)==obj
    for _ in range(20):assert step(mag=64)
    assert read(P+84,'f')==49
    for _ in range(20):assert step()
    assert read(P+84,'f')==0 and read(ride)==obj
    assert step(0x8000,0x8000)
    assert not read(ride+28,"B") and read(P+76,'f')==46
    write(P+12,0x04000440)
    assert not step(0x4000,0x4000)
    assert not step(0x6000,0x4000)
    assert step(0x800,0x800)
    write(P+12,0x300024d2)
    assert not step() and not read(ride)
print('All slots passed activation, throttle, stop, dismount, low ceiling, water and mesh checks.')
