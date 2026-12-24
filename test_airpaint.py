"""Verify actual draw calls and engine audio, including simultaneous pilot slots."""
from test_servo import *
from jet_pack import PAINT,color
from unicorn.mips_const import UC_MIPS_REG_A0,UC_MIPS_REG_PC,UC_MIPS_REG_RA
import sys
rom=Path(sys.argv[1]).read_bytes()
m.mem_write(0x764000,rom[0xbb4000:0xbd0000])
m.mem_write(0x780000,rom[0xbd0000:0xbe0000])
m.mem_write(0x7b6000,rom[0xc06000:0xc0f000])
calls=[]
def draw(m,address,size,data):
    calls.append(m.reg_read(UC_MIPS_REG_A0))
    m.reg_write(UC_MIPS_REG_PC,m.reg_read(UC_MIPS_REG_RA))
m.hook_add(UC_HOOK_CODE,draw,begin=0x8027b904,end=0x8027b904)
for id in range(27):
    i=id%4
    g=0x80763f00+64*i
    write(0x80580004+i,id,'B')
    write(g,obj);write(g+8,i);write(g+16,id);write(g+28,4,'B')
    write(g+12,read(0x8032d5d4))
    for k in ((0,) if id==26 else range(6) if id==12 else range(4)):
        write(0x8071f480+id,int(k==1) if id==12 else k,'B')
        write(0x80580814+i,k if id==12 and k>=2 else 0,'B')
        calls.clear()
        call('rideDraw',i,obj)
        alt=id in (12,26) and 1<=k<=4
        p=PAINT+256*(12 if alt else id)+64*(k-1 if alt else k%4)
        rgb=(0xff2746,0xff74aa,0x68ba56,0x5ca7ed)[k-1] if alt else color(id,k%4)
        if id in (12,26) and k==5:p=PAINT+256*26+64;rgb=0x39cc51
        assert calls[0]==p and read(p+12)==rgb*256+255
        assert read(p+20)==read(0x80780000 if id in (10,11,12,26) else 0x807b6004 if 16<=id<20 else 0x8076402c)
        assert read(p+36)==0xffffffff and read(p+48)==0xb8000000
    heard.clear()
    write(P+12,0x0100088c)
    for t in range(60):
        write(g+12,5000+100*id+t);write(0x8032d5d4,read(g+12))
        write(g+42,71 if t==32 else 0,'B')
        call('prepare',i,ctrl)
        write(P+84,40 if t<30 else 0,'f')
        call('finishPose',i,obj)
    assert heard==[38,61,38,63],(id,heard)
print('27 pilots, 107 looks, takeoff/loop/fast/idle and state restoration verified')
