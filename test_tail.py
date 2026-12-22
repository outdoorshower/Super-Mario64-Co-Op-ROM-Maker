"""Simulate a grab, a tap release, a spin and an interrupted grab."""
from test_party import start,call,write,read,who,ctrl,obj,rider,P
import test_flight as sim
state=0x8071f000
tail=state+0x500
def trial(slot,spinner,behind=True,disconnect=False):
    start()
    call('winterReset')
    write(ctrl,0)
    owner=(slot+1)%4
    write(who,0x01020304)
    write(who+slot,20,'B')
    write(who+owner,10,'B')
    write(0x80594100,0)
    write(obj+28,0,'H')
    write(obj+32,0,'f')
    write(obj+36,0,'f')
    write(obj+40,185 if behind else -185,'f')
    def input(i,body,held=0,tap=0):
        write(P+136,body)
        write(ctrl+16,held,'H');write(ctrl+18,tap,'H')
        call('winterInput',i,ctrl,0)
    input(slot,obj)
    input(owner,rider,0x4000,0x4000)
    if not behind:
        assert not read(tail)
        return
    assert read(tail)==owner+1
    if disconnect:
        write(who-4+owner,0,'B')
        input(slot,obj)
        assert not read(tail)
        return
    write(ctrl,50,'h')
    for t in range(1,9):
        write(0x8032d5d4,400+t)
        sim.angle_hook=lambda m: (t*12000)&65535
        input(owner,rider,0x4000 if spinner and t<8 else 0)
        input(slot,obj)
        if not read(tail):break
        write(P+60,0,'f');write(P+64,0,'f');write(P+68,0,'f')
        write(P+12,0xc400201)
    assert not read(tail) and read(P+12)==0x100088c
    return read(P+84,'f'),read(P+76,'f')
for slot in range(4):
    trial(slot,False,False)
    trial(slot,False,disconnect=True)
    q=trial(slot,False);assert q==(53,36),(slot,q)
    x,y=trial(slot,True)
    assert x>100 and y>55,(x,y)
print("All four slots passed rear-only grabs, quick release, spin and disconnect.")
