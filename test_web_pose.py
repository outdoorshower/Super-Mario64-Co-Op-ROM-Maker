"""Private pose regression checks for all controller banks."""
from test_flight import m, read, write, call, obj, P
import test_flight as sim
from unicorn.mips_const import UC_MIPS_REG_V0
now=0x8032d5d4
write(now,100)
write(P+136,obj)
write(P+144,0x80330000)
write(P+108,500,'f')
for slot in range(4):
    gear=0x80763f00+slot*64
    web=0x807bf000+slot*128
    meta=0x805a8000+slot*4096
    v=meta+768
    sim.pose_buffer=v
    write(0x80580004+slot,15,'B')
    m.mem_write(gear&0x7fffff,bytes(64))
    m.mem_write(web&0x7fffff,bytes(128))
    for k,val in enumerate((obj,0x80330000,slot,100,15)):write(gear+k*4,val)
    for k,val in enumerate((100,0x80330000,obj)):write(web+k*4,val)
    def sample(fill):
        m.mem_write((v-2)&0x7fffff,b'AB'+bytes([fill])*126+b'CD')
        call('ridePose',slot,obj,meta)
        assert m.reg_read(UC_MIPS_REG_V0)==1
        assert bytes(m.mem_read((v-2)&0x7fffff,2))==b'AB'
        assert bytes(m.mem_read((v+126)&0x7fffff,2))==b'CD'
        return bytes(m.mem_read(v&0x7fffff,126))
    poses=set()
    for vehicle in (1,2,4):
        write(gear+28,vehicle,'B')
        write(web+12,1)
        for act in (0x04000440,0x04000445,0x0c00023d,0x3000880,0x04000470,0xc000230):
            write(P+12,act)
            ref=sample(0)
            assert sample(0x77)==ref
            poses.add(ref)
    assert len(poses)==3
    write(gear+28,0,'B')
    for mode in range(1,7):
        write(web+12,mode)
        assert sample(0)==sample(0x77)
    write(web+12,0)
    write(web+24,6)
    assert sample(0)[60:78]==sample(0x77)[60:78]
    assert (read(v+58,'H')+read(v+22,'H'))&65535==49152
    write(web,99)
    call('ridePose',slot,obj,meta)
    assert not m.reg_read(UC_MIPS_REG_V0)
print("All slots, vehicle pose isolation, web actions, stale state and buffer bounds passed.")
