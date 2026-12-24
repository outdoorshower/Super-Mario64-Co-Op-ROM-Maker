"""Ray direction, hostile bind, friendly immobilization and release."""
from test_army import *
import math
for n in range(5120):write(0x80386000+4*n,math.sin(n*math.pi/2048),'f')
web=0x807bf000
clock=0x8032d5d4
mate=0x805e4020+60
for seat in (2,1,0):
    reset(15)
    sim.barrier=5000
    write(slot-4,0x08040000)
    write(clock,800)
    if not seat:assert step(2048)[0]==1
    write(pool+116,0,'H');write(mate,0)
    def shoot(x,y):
        write(ctrl,x,'h');write(ctrl+2,y,'h')
        write(ctrl+18,0x4000,'H')
        call('playHoop',0,ctrl,seat,0)
        assert read(web+24)==9 and read(web+96)==1
    shoot(40,40)
    assert read(web+84,'f')<0 and read(web+88,'f')>0
    shoot(-40,-40)
    assert read(web+84,'f')>0 and read(web+88,'f')<0
    write(pool+116,1,'H');write(pool+2,1,'H')
    write(pool+0x20c,0x8000472c);write(pool+0x9c,0);write(pool+0x134,0)
    for n,z in enumerate([0,0,410]):write(pool+160+n*4,z,'f')
    shoot(0,0)
    assert read(web+36)==pool and read(web+56)==1
    write(mate,obj+608);write(mate+4,0)
    for n,z in enumerate([0,0,280]):write(mate+48+n*4,z,'f')
    shoot(0,0)
    assert not read(web+36) and read(web+128+100)==read(clock)+42
    write(P+136,obj+608);write(P+84,25,'f')
    call('webSlow',1,ctrl);assert not read(P+84,'f')
    write(clock,read(clock)+42);write(P+84,25,'f')
    call('webSlow',1,ctrl);assert read(P+84,'f')==25
print('Mounted web tests passed')
