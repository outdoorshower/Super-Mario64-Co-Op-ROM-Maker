"""Steer on a vertical wall and its adjoining ceiling in the actual MIPS build."""
from test_traction import *
import math, struct
from unicorn.mips_const import UC_MIPS_REG_F12, UC_MIPS_REG_F14

# Supply the trig tables and engine angle routine for this synthetic stage.
for j in range(5120):
    write(0x80386000+4*j,math.sin(math.tau*j/4096),"f")

def angle(cpu):
    def fp(reg):
        return struct.unpack('>f',struct.pack('>I',cpu.reg_read(reg)&0xffffffff))[0]
    return round(math.atan2(fp(UC_MIPS_REG_F14),fp(UC_MIPS_REG_F12))*65536/math.tau)&65535
sim.angle_hook=angle

def steer(x,y,tap=0):
    write(ctrl,x,'h');write(ctrl+2,y,'h')
    return step(tap,min(64,math.hypot(x,y)))[1]
def attach():
    reset(10)
    step(2048);step(2048)
    write(P+68,72,'f');write(P+64,140,'f')
    assert steer(0,64)==1 and read(P+76,'f')>40
attach()
for x,y in [(64,0),(-64,0),(35,35),(-35,-35),(0,-64)]:
    assert steer(x,y)==1
    assert (abs(read(P+76,'f'))<.01 if not y else y*read(P+76,'f')>0)
    if x:
        assert read(P+46,'H')==(49152 if x>0 else 16384)
        assert read(P+84,'f')>15
write(P+100,1);write(P+64,320,'f')
assert steer(0,64)==2
write(P+68,-100,'f')
for x,y,heading in [(0,64,32768),(64,0,49152),(0,-64,0),(-64,0,16384)]:
    assert steer(x,y)==2
    assert read(P+46,'H')==heading and read(P+76,'f')==0
write(P+68,72,'f')
assert steer(0,-64)==1 and read(P+76,'f')<0
write(P+64,26,'f')
assert steer(0,-64)==0
attach()
assert steer(0,64,0x8000)==0 and read(P+76,'f')>0
print("Wall, both diagonals, ceiling, reverse seam, floor and jump-off passed.")
