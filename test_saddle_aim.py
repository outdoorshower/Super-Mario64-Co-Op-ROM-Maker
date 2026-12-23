"""Drive a real passenger launch from each bank using its controller."""
from test_party import start,driver,board,call,write,read,obj,rider,gear,P,ctrl,who,s
from test_rear import g
for slot in range(4):
    mount=(slot+1)%4
    for yaw in (0,16384):
        for x,y in [(0,0),(60,60),(-60,-60),(64,0),(0,-64)]:
            start()
            write(0x80594148,0)
            driver(mount,3,obj,95)
            write(gear+64*mount+28,0,'B')
            for j,val in enumerate([1,mount,slot+1,read(P+144),obj,0,0,0,0,0,yaw,rider]):
                write(s+4*j,val)
            write(who+slot,12,'B')
            write(P+12,0x0100088c)
            write(P+136,rider)
            write(P+156,ctrl)
            write(ctrl,x,'h');write(ctrl+2,y,'h')
            write(ctrl+16,0x4000,'H');write(ctrl+18,0x4000,'H')
            call('rideAction',ctrl,rider,slot)
            assert read(g)==1,(slot,read(g),read(s),read(s+8))
            q=g+32+60*4+48*12+48+48+12+8+48*3
            dx,dy,dz=[read(q+k,'f') for k in (36,40,44)]
            side=dx if yaw==0 else -dz
            assert (side*x<0 if x else abs(side)<.01),(slot,yaw,x,y,dx,dy,dz)
            assert (dy*y>0 if y else dy==0)
            assert abs(dx*dx+dy*dy+dz*dz-39**2)<1
            assert read(s+40)==yaw
print('Saddle rider launches, neutral and diagonal aim, all slots and rotated mount passed')
