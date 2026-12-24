from test_army import *
from test_flight import UC_HOOK_CODE
from unicorn.mips_const import UC_MIPS_REG_PC,UC_MIPS_REG_RA
state=0x8071f000
m.mem_write(0x720000,Path('winterart.bin').read_bytes())
write(slot-3,0,'B')
for aa,bb in [(2,1),(1,4),(4,5),(5,2),(13,14),(14,13),(15,8),(8,15),(21,22),(22,23),(23,24),(24,25),(25,10),(10,21),(16,17),(19,16)]:
 reset(aa);choose(1024,bb)
 assert step(1024)[0]==0
reset(20);choose(256,0);choose(512,20);reset(21);choose(256,11);choose(512,10)
def press(held,tap,wet=0):
 write(ctrl+16,held,'H');write(ctrl+18,tap,'H')
 write(0x8032d5d4,read(0x8032d5d4)+1)
 call('winterInput',0,ctrl,wet)
for n in range(27):
 call('winterReset');reset(n);write(P+12,0x380022c0)
 press(2048,2048,1);assert read(state+16)
 write(ctrl+12,64,'f')
 for k in range(18):press(0,0,1)
 call('jetStep',0,0x80488000)
 assert read(0x80488008,'f')>22
 write(P+36,0x3000,'H');press(0,0,1)
 assert read(state+56,'f')>0
 press(2048,2048,1);assert not read(state+16)
 if n<24:assert read(read(0x80720000+4*n))==0xe7000000
print('All 27 jet ski controls, surface movement, steering, dismount and family controls passed')
def enemy(z):
 write(pool+0x134,0);write(pool+168,z,'f');write(pool+164,20,'f')
for n in [21,22,23]:
 reset(n);tricks=set()
 for j in range(24):
  write(P+12,WALK);press(0x8000,0x8000)
  assert read(P+76,'f')==77
  tricks.add(read(state+36));enemy(45);call('winterPose',0,obj)
  assert read(pool+0x134)==0xc004
 assert tricks=={1,2,3,4}
print('Three 1080 riders, rolls of all four tricks, jumping and attacking passed')
reset(20);sim.barrier=900;enemy(290)
press(0x4000,0x4000)
for k in range(6):press(0,0)
assert read(pool+0x134)==0xc001
m.hook_add(UC_HOOK_CODE,hook,begin=0x8028aef0,end=0x8028aef0)
press(0xa000,0xa000)
assert read(P+76,'f')==94 and read(P+12)==0x01000883
enemy(390);write(P+12,WALK)
call('winterPose',0,obj)
assert read(pool+0x134)==0xc004 and read(0x8064e700)==obj
write(P+136,obj+0x260*7);write(slot+1,1,'B')
call('prepare',1,ctrl);assert read(P+76,'f')==24
print('Bowser fire, high jump, enemy impact and friendly shock passed')

# Outer edge of the widened flame, then beyond the outer edge.
reset(20)
call('winterReset')
sim.barrier=900
for lateral,expected in [(205,0xc001),(275,0)]:
 enemy(489)
 write(pool+160,lateral,'f')
 write(P+60,0,'f');write(P+64,0,'f');write(P+68,0,'f')
 write(P+46,0,'H')
 write(P+12,WALK)
 call('winterReset')
 press(0x4000,0x4000)
 for k in range(5):press(0,0)
 assert read(pool+0x134)==expected,(lateral,read(pool+0x134))
print('Outer flame contact and misses passed.')
