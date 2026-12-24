"""Exercise the actual selector and snowboard attack hooks."""
from test_winter import *

looks = 0x8071f480
write(slot-3,0,'B')
for n in (0,3,7,8,9,10,11,12,26,13,14,15,20):
    reset(n)
    write(looks+n,0,'B')
    choose(1024,n)
    assert read(looks+n,'B')==(5 if n in (12,26) else 1)
    call('choose',0,256)
    assert read(slot,'B')!=n and read(looks+n,'B')==0
    choose(512,n)
    assert read(looks+n,'B')==0

for n in range(21,26):
    for act in (WALK,0x03000880):
        reset(n)
        call('winterReset')
        call('itemReset')
        write(P+12,act)
        write(ctrl+12,64,'f')
        press(0x4000,0x4000)
        speed=read(P+84,'f')
        call('playHoop',0,ctrl,0,0)
        assert not read(ctrl+18,'H')&0x4000
        if n>=24: assert sum(read(0x8058f804+4*k) for k in range(3,6))==1
        for t in range(1,18):
            write(obj+26,0,'H');write(obj+28,2000,'H');write(obj+30,0,'H')
            write(obj+36,75,'f')
            call('winterPose',0,obj)
            call('itemPose',0,obj)
            assert read(obj+28,'H')==(2000+min(t,16)*4096)&65535
            assert read(obj+26,'H')==0 and read(obj+36,'f')==75
            assert read(P+84,'f')==speed and read(P+12)==act
print('All outfit resets and five grounded and airborne board spins passed')
