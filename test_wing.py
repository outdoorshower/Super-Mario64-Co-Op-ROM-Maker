"""Simulate selection, maneuvers and attack collisions on linked MIPS."""
from test_traction import *
import math
for idx in range(5120):
    write(0x80386000+idx*4,math.sin(math.tau*idx/4096),"f")
for id in range(15):
    reset(id)
    order=([3] if id==6 else [])+[5 if id==14 else 1,2,4,0]
    for mode in order:assert step(2048)[0]==mode
    if id in (1,2,4,5,8,10,13,14,15):
        assert step(1024)[0]==0
    else:
        for mode in reversed([0]+order[:-1]):assert step(1024)[0]==mode
    assert step(0x2402)[0]==0
    if id in (1,2,4,5,8,10,13,14,15):
        for mode in order[:-1]:assert step(2048)[0]==mode
    else:assert step(1024)[0]==4
    write(P+64,400,"f");write(P+108,5000,"f")
    heights=[]
    for j in range(72):
        step(8 if j==0 else 0)
        write(P+64,read(P+64,"f")+read(P+76,"f"),"f")
        heights.append(read(P+64,"f"))
    assert max(heights)>1650 and abs(heights[-1]-400)<1 and not read(gear+38,"H")
    for press in [1,2]:
        step(press)
        assert read(gear+40,"h")*(1 if press==2 else -1)>0
        assert read(P+4)&0x200000
        for _ in range(17):step()
        assert not read(gear+40,"H")
    step(4)
    assert read(P+76,"f")<0
    write(P+64,26,"f")
    assert step()[0]==0
print("All 15 vehicle orders, reverse selection, regroup, tall loops, roll attacks and landings passed.")
