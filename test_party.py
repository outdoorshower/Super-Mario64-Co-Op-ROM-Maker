"""Mount from a punch or a landing, aim in both axes, and cycle colors."""
from test_rear import start,driver,board,turn,call,write,read,obj,rider,l,gear,P,ctrl,who
import math

for j in range(5120):
    write(0x80386000+4*j,math.sin(j*math.pi/2048),'f')
for adult in (10,11):
    for jump in (False,True):
        start()
        driver(0,adult,obj,90)
        write(gear+28,0,'B')
        if jump:
            write(who+1,12,'B')
            write(P+136,rider)
            write(P+12,0x0100088c)
            write(P+64,115,'f')
            write(P+76,-1,'f')
            write(ctrl+18,0,'H')
            call('winterInput',1,ctrl,0)
        else:
            board(1,12,rider)
        assert read(l+128*(adult-10))==2,(adult,jump)
        assert turn(1,rider)==1
        v=0x8071f940
        for x,y in [(0,0),(60,60),(-60,-60),(0,64),(64,0)]:
            write(ctrl,x,'h');write(ctrl+2,y,'h')
            for j,n in enumerate([0,0,60]):
                write(v+4*j,n,'f')
            call('aimShot',1,ctrl,v)
            dx,dy,dz=[read(v+4*j,'f') for j in range(3)]
            assert (dx*x<0 if x else dx==0) and (dy*y>0 if y else dy==0)
            assert abs(dx*dx+dy*dy+dz*dz-3600)<1
        assert turn(1,rider,0x8000,0x8000)==2
start()
driver(0,3,obj,95)
write(gear+28,0,'B')
s=0x80594100
for j,val in enumerate([1,0,0,0,obj,0,0]):
    write(s+4*j,val)
board(1,12,rider)
assert read(s+8)==2 and read(s+44)==rider
for avatar in (0,3,6,7,8,9,10,11,12,26,13,14,15,20):
    for n in ((1,2,3,4,0) if avatar==12 else (1,2,3,4,5,6,7,0) if avatar==26 else (1,2,3,0)):
        call('changeLook',avatar)
        assert read(0x8071f480+avatar,'B')==n
print("Passenger boarding, diagonal aim, saddle and reversible palettes passed.")
