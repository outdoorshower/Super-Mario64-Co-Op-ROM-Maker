"""Simulate wall probes and player inputs against the linked MIPS code."""
from test_flight import m,read,write,obj,ctrl,P,call
import test_flight as sim
# The board uses wall normals. Model a single flat wall looking down -Z.
from unicorn.mips_const import UC_MIPS_REG_A0,UC_MIPS_REG_V0,UC_MIPS_REG_PC,UC_MIPS_REG_RA
def plane(cpu,pc,size,user):
    q=cpu.reg_read(UC_MIPS_REG_A0)
    hit=read(q+8,'f')>=sim.barrier
    if hit:
        write(q+20,1)
        write(q+24,0x80488800)
        write(0x80488800+36,-1,'f')
    cpu.reg_write(UC_MIPS_REG_V0,int(hit))
    cpu.reg_write(UC_MIPS_REG_PC,cpu.reg_read(UC_MIPS_REG_RA))
plane_hook=m.hook_add(sim.UC_HOOK_CODE,plane,begin=0x80380e8c,end=0x80380e8c)
gear=0x80763f00
WALK=0x04000440
def reset(id):
    m.mem_write(P&0x7fffff,bytes(192))
    m.mem_write(ctrl&0x7fffff,bytes(24))
    write(gear,0)
    write(P+136,obj)
    write(P+174,0x880,'H')
    write(P+12,WALK)
    write(P+108,500,'f')
    write(P+84,32,'f')
    write(0x80580004,id,'B')
    write(0x80387000,1,'f')
    sim.barrier=100
def step(tap=0,mag=64):
    write(ctrl+16,tap,'H')
    write(ctrl+18,tap,'H')
    write(ctrl+12,mag,'f')
    write(0x8032d5d4,read(0x8032d5d4)+1)
    call('rideInput',0,ctrl)
    return read(gear+28,'B'),read(gear+29,'B')
reset(4)
write(P+68,45,'f')
step(0x4000)
assert read(P+76,'f')==54 and read(P+84,'f')<0
write(P+68,0,'f')
step();step();step(0x4000)
assert read(P+84,'f')==49 and read(gear+31,'B')
write(P+68,50,'f')
step()
assert read(P+76,'f')==54 and read(P+84,'f')<0
for id in (10,11,12,6):
    reset(id)
    mode=3 if id==6 else 2
    if mode==2: assert step(2048)==(1,0)
    assert step(2048)==(mode,0)
    write(P+68,72,'f')
    assert step()==(mode,1) and read(P+76,'f')>0
    write(P+100,1);write(P+64,320,'f')
    assert step()==(mode,2)
    assert step(mag=0)==(mode,0) and read(P+76,'f')<0
    if id!=6:assert step(2048)==(4,0)
    assert step(1024 if id==6 else 2048)==(0,0)
reset(6)
write(P+68,74,'f')
write(P+12,0x0188088a)
assert step()==(0,3)
for _ in range(6):assert step(mag=0)==(0,3)
assert read(P+76,'f')==0
step(0x4000)
assert read(P+76,'f')>0
assert step(0x8000)==(0,0) and read(P+76,'f')==52
reset(6)
write(P+68,74,'f')
write(P+12,0x0080045a)
write(0x805a8018,33,'B')
assert step()==(0,1)
assert step(0x8000)==(0,0) and read(P+76,'f')==52
print('Repeat ram, bike, board, skates, ceiling release, grip and spin jumps passed.')

# No trigger or attack button needed on ordinary contact.
for act in (WALK,0x0c400201,0x03000880,0x0100088c,0x0188088a,0x0c400209):
    reset(6)
    write(P+68,48 if act==0x0188088a else 74,'f')
    write(P+12,act)
    for off in (72,76,80,88,92):write(P+off,42,'f')
    for _ in range(25):
        assert step(mag=0)==(0,3)
        assert all(read(P+off,'f')==0 for off in (72,76,80,84,88,92))
    assert step(0x8000,0)==(0,0)
    assert step(mag=0)==(0,0)
reset(6)
write(P+68,2,'f')
assert step()==(0,0)
reset(2)
write(P+68,74,'f')
assert step()==(0,0)
print("Automatic walking, idle, airborne and swept glide contacts and hands-free hold passed.")
