"""Linked tests. Fake one effect object and retain the actual targeting code."""
from test_army import *
for j in range(1,4):write(slot-4+j,0,'B')
reset(21)
for n in [22,23,24,25,10,21]:choose(1024,n)
write(slot-3,4,'B');write(slot+1,24,'B')
choose(1024,22);choose(1024,23);choose(1024,25)
base=0x8058f800
players=0x805e4020
other=players+60
q=base+188
def shot(kind,enemy=True,friend=True):
 call('itemReset')
 reset(1 if kind<3 else 24)
 write(slot-4,8,'B')
 write(slot-3,4 if friend else 0,'B')
 write(slot+1,2,'B')
 write(other,obj+0x1000);write(other+4,0);write(other+8,2)
 write(other+36,0);write(other+40,0)
 write(other+48,-400,'f');write(other+52,0,'f');write(other+56,0,'f')
 write(pool+0x74,int(enemy),'H');write(pool+2,1,'H');write(pool+0x20c,0x8000472c)
 write(pool+0x134,0);write(pool+0x9c,0);write(pool+160,750,'f');write(pool+164,0,'f');write(pool+168,0,'f')
 write(ray+0x20c,0x80002a48)
 sim.barrier=2000
 if kind<3:assert step(2048)[0]==1
 for n in range(1,200):
  r=n^(n<<13);r^=r>>17;r^=r<<5
  result=3+r%3 if kind>=3 else 2 if r%100<4 else 0 if r%100<20 else 1
  if result==kind:break
 write(base,n)
 write(ctrl+18,0x4000,'H')
 call('playHoop',0,ctrl,0,0)
 assert read(base+4+4*kind)==1,kind
 assert read(q)==ray
 call('itemTick')
shot(1)
assert read(q+20,'f')>40
shot(1,False)
assert read(q+20,'f')< -40
shot(1,False,False)
assert read(q+28,'f')==44 and read(q+20,'f')==0
shot(2)
assert read(pool+0x134) and read(other+40)
shot(0)
call('playHoop',0,ctrl,0,0)
assert read(P+38,'H')>=3
for k in [3,4,5]:shot(k)
print('Both riders, occupied skip, six items, star, lightning and three red shell target cases passed')
