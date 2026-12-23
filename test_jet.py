"""Mounted input tests for all four virtual controllers."""
from test_trio import call,read,write,m,g,ctrl,P,obj,who,ray
from pathlib import Path
m.mem_write(0x780000,Path("wing.bin").read_bytes())
art=0x80764000
m.mem_write(art&0x7fffff,Path("cruiser.bin").read_bytes())
for n in range(4):
    node=art+64+32*n
    assert read(node)==0x001b0101 and read(node+4)==read(node+8)==node
    assert read(node+20)==read(art+48+4*n)
for i,id in enumerate((4,10,11,12)):
    m.mem_write(P&0x7fffff,bytes(192))
    m.mem_write(ctrl&0x7fffff,bytes(24))
    write(P+136,obj)
    write(P+174,0x880,"H")
    write(P+108,900,"f")
    write(P+64,150,"f")
    write(P+12,0x0c400201)
    write(who+i,id,"B")
    ride=0x80763f00+i*64
    write(ride,0)
    def step(tap=0,held=0):
        write(ctrl+16,tap|held,"H")
        write(ctrl+18,tap,"H")
        write(0x8032d5d4,read(0x8032d5d4)+1)
        call("playHoop",i,ctrl,0,0)
        call("rideInput",i,ctrl)
    items=[]
    for mode in ([1] if id==4 else [1,2,4]):
        step(0x800)
        assert read(ride+28,"B")==mode
        for j in range(32 if id==4 else 1):
            write(ray+0x114,0)
            count=read(g)
            step(0x4000)
            assert read(g)==count+(id!=4) and not read(ctrl+18,"H")&0x4000
            assert read(ctrl+16,"H")&0x4000
            if id==4:
                item=read(ray+20)
                assert item in range(0x80581140,0x805811a0,32)
                items.append(item)
            else:
                assert read(ray+20)=={10:read(0x80780004) if mode==4 else 0x80610e00,11:0x805e5000,12:0x80610e20}[id]
            step(held=0x4000)
            assert read(g)==count+(id!=4)
    if id==4:
        assert items.count(0x80581160)>16 and items.count(0x80581140)<=1 and items.count(0x80581180)<=1
        continue
    write(ctrl+12,64,"f")
    for n in range(14):step(held=0x8000)
    assert read(P+76,"f")==32 and read(P+84,"f")==72
    step()
    assert read(P+76,"f")==0
    step(held=0x2000)
    assert read(P+76,"f")==-26
    step(0x800)
    assert read(ride+28,"B")==0
print("Instant shots, three random kart items, plane climb, cruise, descent and dismount passed.")
# Both seats shoot on a tap, including modified B without losing the passenger.
from test_shoulders import setup,turn,rider,l
setup(12)
gear=0x80763f00
write(gear,0)
turn(0,obj,0x4000,0x4000)
assert read(l)==2
assert turn(1,rider)==1
write(P+12,0x0C400201)
turn(0,obj,0x800,0x800)
call("rideInput",0,ctrl)
assert read(gear+28,"B")==1
for slot,body in ((0,obj),(1,rider)):
    write(P+12,0x0100088c if slot else 0x0C400201)
    write(ray+0x114,0)
    count=read(g)
    turn(slot,body,0x4000,0x4000)
    if not slot:call("playHoop",0,ctrl,0,0)
    assert read(g)==count+1 and read(l)==2
write(P+12,0x0C400201)
turn(0,obj,0x6000,0x4000)
write(P+12,0x0100088c)
assert turn(1,rider)==1 and read(l)==2
assert turn(1,rider,0x8000,0x8000)==2 and not read(l)
print("Driver and shoulder passenger can shoot independently and A releases.")
