"""Optional check of the installed event router using a local build."""
import sys
from pathlib import Path
from unicorn import Uc,UC_ARCH_MIPS,UC_MODE_MIPS32,UC_MODE_BIG_ENDIAN
from unicorn.mips_const import UC_MIPS_REG_A0
def check(path):
    data=Path(path).read_bytes()
    m=Uc(UC_ARCH_MIPS,UC_MODE_MIPS32|UC_MODE_BIG_ENDIAN)
    m.mem_map(0,0x800000)
    m.mem_write(0x25b000,data[0x16000:0x16600])
    m.mem_write(0x7e7400,data[0x977400:0x977600])
    for slot in (0,1):
        m.mem_write(0x33b20c,(0x8033af90+28*slot).to_bytes(4,'big'))
        m.mem_write(0x25b5dc,bytes([20,1] if not slot else [1,20]))
        for event in range(64):
            m.reg_write(UC_MIPS_REG_A0,0x24008081|(event<<16))
            m.emu_start(0x8025b460,0x8031eb08,count=60)
            result=m.reg_read(UC_MIPS_REG_A0)
            assert result in [0x50058081,0x50068081,0x50088081,0x50388081],(slot,event,hex(result))
        m.mem_write(0x25b5dc,bytes([1,1]))
        m.reg_write(UC_MIPS_REG_A0,0x24008081)
        m.emu_start(0x8025b460,0x8031eb08,count=60)
        assert m.reg_read(UC_MIPS_REG_A0)>>24==0x24
    print("Both native voice banks passed all 64 events and ordinary fallback.")
if __name__=="__main__" and len(sys.argv)>1:
    check(sys.argv[1])
