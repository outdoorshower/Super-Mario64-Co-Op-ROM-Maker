"""Outer ledges, controllable release, bilateral stride and glide chaining."""
from test_board import *
from unicorn.mips_const import UC_MIPS_REG_A2,UC_MIPS_REG_A3,UC_MIPS_REG_F0
shadow=0x8071f486
def fp(value):return struct.unpack('>f',struct.pack('>I',value&0xffffffff))[0]
def floor(cpu,addr,size,user):
    z=fp(cpu.reg_read(UC_MIPS_REG_A2))
    write(cpu.reg_read(UC_MIPS_REG_A3),0x80488880)
    cpu.reg_write(UC_MIPS_REG_F0,struct.unpack('>I',struct.pack('>f',0 if z<25 else -600))[0])
    cpu.reg_write(UC_MIPS_REG_PC,cpu.reg_read(UC_MIPS_REG_RA))
m.hook_add(sim.UC_HOOK_CODE,floor,begin=0x80381900,end=0x80381900)
def edge(cpu,addr,size,user):
    q=cpu.reg_read(UC_MIPS_REG_A0)
    z=read(q+8,'f')
    hit=outside and read(q+4,'f')<0 and 25<z<25+read(q+16,'f')
    if hit:
        write(q+20,1);write(q+24,0x80488800)
        write(0x80488800+36,1,'f')
        write(q+8,25+read(q+16,'f'),'f')
    cpu.reg_write(UC_MIPS_REG_V0,int(hit))
    cpu.reg_write(UC_MIPS_REG_PC,cpu.reg_read(UC_MIPS_REG_RA))
# Replace the infinite upward wall in the generic fixture.
m.hook_del(plane_hook)
m.hook_add(sim.UC_HOOK_CODE,edge,begin=0x80380e8c,end=0x80380e8c)
for alt in (0,1):
    reset(6);write(shadow,alt,'B')
    write(P+136,obj);write(0x805a8000,obj);write(0x805a801a,6,'B')
    write(P+12,0x0188088a)
    write(P+84,42,'f');write(P+76,-3.5,'f')
    for button,expected in [(0x8000,0x010008a6),(0x4000,0x0188088a)]*3+[(0x2000,0x008008a9)]:
        write(ctrl+16,button,'H');write(ctrl+18,button,'H')
        call('moves',0,ctrl)
        assert read(P+12)==expected,(alt,hex(read(P+12)))
        if button==0x8000:assert read(P+76,'f')==-3.5 and read(P+84,'f')==42
        if button==0x2000:assert read(P+84,'f')==0
write(shadow,1,'B')
def setup():
    reset(6);write(P+104,0x80488880);sim.barrier=1000
for outside in (False,True):
    setup()
    assert steer(0,64,0x8000)==0
    setup()
    assert steer(0,64)==int(outside)
    if outside:
        assert read(P+76,'f')<0 and read(P+68,'f')==75
        write(P+112,-600,'f')
        assert steer(0,64)==1 and read(P+76,'f')<0
        assert steer(0,64,0x8000)==0 and read(P+76,'f')>0
print("Outside lip, no-wall drop, jump priority and repeated glide exits passed.")
# Verify half-cycle symmetry, knee lift on alternate strokes, smooth transitions.
sim.pose_buffer=0x80450000
def pose(t):
    write(0x8032d5d4,t)
    call('skateStride',sim.pose_buffer)
    return [read(sim.pose_buffer+2*j,'h') for j in range(63)]
poses=[pose(t) for t in range(45)]
for j in (5,13,14,15):
    left=5+3*j
    right=left+12
    assert max(abs(poses[t][left]-poses[t+22][right]) for t in range(23))<40
    assert max(abs(poses[t][left]-poses[t+1][left]) for t in range(44))<1800
assert poses[11][44]+17000<poses[11][56]
assert poses[33][44]>poses[33][56]+17000
print("Alternating skate leads, knee recovery and smooth stride passed.")
for arm,leg in ((20,44),(32,56)):
    assert abs(poses[11][arm]-poses[33][arm])>23000
    for t in (11,33):
        assert (poses[t][arm]+13500)*(poses[t][leg]+20800)<0
assert poses[11][0]-poses[33][0]>=66
