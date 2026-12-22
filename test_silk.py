"""Drive the compiled Spider-Man hooks without any copyrighted assets."""
from test_traction import reset,step,call,P,ctrl,read,write,sim
from test_flight import pool
web=0x807bf000
def play(tap=0,held=0):
    step(tap)
    write(ctrl+16,tap|held,"H")
    call("silkInput",0,ctrl)
    call("silkTick")
    return read(web+12)
reset(15)
sim.barrier=10000
write(P+12,0x03000880)
assert play(0x8000)==1
assert play()==1
assert play(0x8000)==0 and read(P+76,'f')>0
assert play(0x8000)==1
assert play(0x2000)==5 and read(P+76,'f')<0 and read(P+84,'f')>0
write(P+12,0x0c008220)
write(P+100,0x80300000)
assert play(0x4000,0x2000)==2
write(P+108,170,'f')
assert play()==4
assert play(0x8000)==0 and read(P+76,'f')<0
reset(15)
write(P+68,45,'f')
for _ in range(7):play()
sim.barrier=60
assert play(0x2000)==3
assert play(0x8000)==0
reset(15)
sim.barrier=10000
write(pool+0x74,1,"H")
write(pool+2,1,"H")
write(pool+0x20c,0x8000472c)
write(pool+0x1cc,0x80022222)
write(pool+0x9c,0)
write(pool+0x134,0)
write(pool+168,150,'f')
write(pool+160,0,'f')
write(pool+164,0,'f')
play(0x4000)
assert read(web+56)==1
play(0x4000)
assert read(web+56)==2
play()
assert read(pool+164,'f')==144
play(0x4000)
assert read(web+56)==3
write(0x8032d5d4,read(0x8032d5d4)+3)
call('silkTick')
assert not read(web+56) and read(pool+0x1cc)==0x80022222 and not read(pool+0x9c)
print('swing, release, reattach, slam, ceiling zip, cling, bind, lift, throw and disconnect passed')
