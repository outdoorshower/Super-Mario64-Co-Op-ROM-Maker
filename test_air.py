"""Linked flight tests use camera-space positions from the last render."""
from test_items import *
m.mem_write(0x780000,Path('wing.bin').read_bytes())
beam=base+1024+4*44
mate=pool+0x260*4
clock=0x8032d5d4
def launch(id,enemy,friend):
 call('itemReset')
 reset(id)
 for _ in range(4 if id==6 else 3):step(2048)
 assert read(gear+28,'B')==4
 write(slot-4,8,'B');write(slot-3,4,'B')
 write(other,mate);write(other+4,0);write(other+8,read(slot+1,'B'))
 write(other+36,0);write(other+40,0)
 write(other+48,-400,'f');write(other+52,0,'f');write(other+56,80,'f')
 write(pool+0x74,1,'H');write(pool+2,1,'H');write(pool+0x20c,0x8000472c)
 write(pool+0x134,0);write(pool+0x9c,0);write(pool+160,750,'f');write(pool+164,180,'f');write(pool+168,80,'f')
 for o,visible in [(pool,enemy),(mate,friend)]:
  write(o+84,0 if visible else 700,'f');write(o+88,0,'f');write(o+92,-900,'f')
 write(ray+0x20c,0x80002a48)
 sim.barrier=10000
 write(ctrl+16,0x4000,'H');write(ctrl+18,0x4000,'H')
 call('playHoop',0,ctrl,0,0)
 if id==15:
  assert read(0x807bf018)==9 and not read(beam)
  return
 assert read(beam)==ray,id
 call('itemTick')
for id in range(27):
 launch(id,True,True)
 if id==15:continue
 assert read(beam+16,'f')>110 and read(beam+20,'f')>85,id
 for _ in range(7):call('itemTick')
 assert read(pool+0x134)==0xc001 and not read(other+40)
 launch(id,False,True)
 assert read(beam+16,'f')< -110
 for _ in range(4):call('itemTick')
 assert read(other+40) and not read(pool+0x134)
 launch(id,False,False)
 assert abs(read(beam+24,'f')-(248 if id in (9,10) else 204))<.01,(id,read(beam+24,'f'))
 for _ in range(30):call('itemTick')
 assert read(beam+24,'f')>3800 and read(beam)==ray
 if id in (9,10):
  assert read(ray+20)==read(0x80780004)!=0
  write(clock,read(clock)+4)
  write(gear+12,read(clock))
  call('playHoop',0,ctrl,0,0)
  assert read(ray+20)==read(0x80780008)!=0
print('All 27 pilots, visible priority, long straight flight and both laser colors passed')
def force(kind):
 write(gear+12,read(clock))
 for n in range(1,300):
  r=n^(n<<13);r^=r>>17;r^=r<<5
  if (2 if r%100<4 else 0 if r%100<20 else 1)==kind:break
 write(base,n)
 write(ctrl+18,0x4000,'H')
 call('playHoop',0,ctrl,0,0)
shot(0)
force(0)
assert read(base+4)==1 and read(base+8)==1 and read(base+40)==149
shot(2)
write(clock,read(clock)+899);force(2)
assert read(base+12)==1 and read(base+8)==1
write(clock,read(clock)+1);force(2)
assert read(base+12)==2
print('Active star and 900-tick lightning cooldown passed')
