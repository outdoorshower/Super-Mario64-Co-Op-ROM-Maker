"""Verify every native voice event on both toggle states on both channels."""
from pathlib import Path
import sys
from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_BIG_ENDIAN
from unicorn.mips_const import UC_MIPS_REG_A0
def router(d):
    m=Uc(UC_ARCH_MIPS,UC_MODE_MIPS32|UC_MODE_BIG_ENDIAN)
    m.mem_map(0,0x800000)
    for to,src,n in ((0x25b000,0x16000,0x600),(0x7e7400,0x977400,0x200),(0x63e000,0xade000,0x680)):
        m.mem_write(to,d[src:src+n])
    def run(i,slot,k,shadow,skin=0):
        m.mem_write(0x64e110,slot.to_bytes(4,"big"))
        m.mem_write(0x580814+slot,bytes([skin]))
        m.mem_write(0x33b20c,(0x8033af90+28*slot).to_bytes(4,'big'))
        m.mem_write(0x25b5dc,bytes([i,1] if not slot else [1,i]))
        m.mem_write(0x71f486,bytes([shadow]))
        m.reg_write(UC_MIPS_REG_A0,0x24008081|(k<<16))
        m.emu_start(0x8025b460,0x8031eb08,count=60)
        return m.reg_read(UC_MIPS_REG_A0)
    return run
if __name__=='__main__':
    d=Path(sys.argv[1]).read_bytes()
    assert d[0xee1e6] in (68,74,76,80)
    for i,w in enumerate((0x580ee0,0x581020,0x581160,0x581220)):
        size=int.from_bytes(d[w+16:w+20],"big")
        start=0xcf0000+8192*i
        assert 0<size<=8192 and size%9==0
        assert all(not (b&15) and b<=0xc0 for b in d[start:start+size:9])
    new=router(Path(sys.argv[1]).read_bytes())
    for slot in (0,1):
        for i in range(27):
            events=set()
            for k in range(64):
                a=new(i,slot,k,0)
                b=new(i,slot,k,1)
                if i==6:
                    events.add((b>>16)&255)
                    assert (a>>16)&255 in (50,58,15)
                else:assert a==b
            if i==6:assert events=={15,64,65,66,67},events
    print('Shadow and Knuckles have isolated voice routes.')
