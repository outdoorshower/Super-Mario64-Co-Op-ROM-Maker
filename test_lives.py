"""Run the native two-bank HUD path, including the multiply-sign trampoline."""
from test_flight import m,read,write,call,hook,UC_HOOK_CODE,symbols,Path
from unicorn.mips_const import *
import sys

symbols['renderLives']=0x802e3654
for start,end in ((0x9e654,0x9e6e8),(0x67598,0x675ac)):
    block=bytearray(Path(sys.argv[1] if len(sys.argv)>1 else "kidsTest.z64").read_bytes()[start:end])
    m.mem_write(0x245000+start,bytes(block))
out=[]
def draw(cpu,pc,size,user):
    out.append((pc,*(cpu.reg_read(UC_MIPS_REG_A0+j) for j in range(4))))
    cpu.reg_write(UC_MIPS_REG_PC,cpu.reg_read(UC_MIPS_REG_RA))
for addr in (0x802d62d8,0x802d6554,0x802e2cf0):
    m.hook_add(UC_HOOK_CODE,draw,begin=addr,end=addr)
for count in range(1,5):
    write(0x802ac590,int(count>1),'B')
    write(0x8050f000,int(count>=3),'B')
    write(0x8052f000,int(count==4),'B')
    for swap in range(2 if count>1 else 1):
        write(0x8033b20c,0x8033af90+28*swap)
        write(0x8033b21e,12 if swap else 9,'B')
        write(0x807ff1ae,9 if swap else 12,'B')
        out.clear()
        call('renderLives')
        calls=sorted((x,y,n) for f,x,y,_,n in out if f==0x802d62d8)
        signs=sorted((x,y) for f,x,y,_,n in out if f==0x802d6554)
        expected=[(54,191,9),(274,209,12),(54,14,8),(274,14,8)][:count]
        assert calls==sorted(expected),(count,swap,calls,out)
        assert signs==sorted((x-16,y) for x,y,_ in expected)
print("All four HUD slots, single and double digits and both player bank orders passed")
