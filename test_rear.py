"""Punch-to-board, two independent back seats and mounted controls."""
from test_shoulders import setup,turn,obj,rider,l,call,write,read,who,P,ctrl,m,harness,g
gear=0x80763f00
def start():
    setup(15)
    m.mem_write(gear&0x7fffff,bytes(256))
    write(0x8032d5d4,400)
    write(0x80387000,1,'f')
    write(P+68,0,'f')
    write(P+46,0,'H')
def driver(i,id,body,z=100):
    write(who+i,id,'B')
    r=gear+i*64
    for k,val in enumerate((body,0,i,400,id)):write(r+k*4,val)
    write(r+28,1,'B')
    write(body+32,0,'f');write(body+36,0,'f');write(body+40,z,'f')
    write(body+28,0,'H')
def board(i,id,body):
    write(who+i,id,'B')
    write(P+136,body)
    write(P+12,0x0c400201)
    write(ctrl+16,0x4000,'H');write(ctrl+18,0x4000,'H')
    call('winterInput',i,ctrl,0)
for id in range(27):
    start()
    d=id%4
    i=(d+1)%4
    driver(d,8 if id!=8 else 15,obj)
    board(i,id,rider)
    assert read(l)==i+1 and not read(ctrl+18,'H'),id
    assert turn(i,rider)==1
    call('alignSeat',i)
    assert 0<read(rider+40,'f')<100 or id==20
    assert turn(i,rider,0x8000,0x8000)==2 and not read(l)
for id in range(27):
    start();driver(0,id,obj);board(1,2,rider)
    assert bool(read(l))==(id in [6,7,8,9,13,15,20,21,22,23,24,25]),id
start();driver(0,8,obj,240);board(1,1,rider);assert not read(l)
driver(0,8,obj,-100);board(1,1,rider);assert not read(l)
driver(0,8,obj);harness.barrier=1;board(1,1,rider);assert not read(l)
harness.barrier=900;board(1,1,rider);assert turn(1,rider)==1
board(3,10,rider+0x260);assert not read(l+128)
driver(2,7,obj+0x260);board(3,10,rider+0x260)
assert turn(3,rider+0x260)==1 and read(l)==2 and read(l+128)==4
write(gear+28,2,'B')
call('alignSeat',0)
assert not read(l) and read(l+128)==4
write(0x8032d5d4,404)
turn(3,rider+0x260)
assert not read(l+128)
print('All passengers, vehicle filtering, range, facing, walls, full seats, two bikes, jump-off and stale gear passed')
start();driver(0,8,obj);board(1,0,rider)
assert turn(1,rider)==1
for off in (44,48,52):write(rider+off,1,'f')
call("winterPose",1,rider)
assert .65<read(rider+48,'f')<.7
call("unpose",rider,1)
assert all(read(rider+off,'f')==1 for off in (44,48,52))
print("Passenger scale restored before the next frame.")
