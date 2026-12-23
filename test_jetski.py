"""Surface firing, jump, throttle and re-entry through compiled hooks."""
from test_water import clear, turn, call, read, write, ctrl, P, g
jump=0x01000889
idle=0x380022c0
for id in range(27):
    i=id%4
    jet=0x8071f010+i*128
    clear()
    call('winterReset')
    write(P+64,-80,'f')
    write(P+108,500,'f')
    write(P+112,-600,'f')
    turn(i,id,200,tap=0x800)
    def tick(t,tap=0,held=0):
        write(0x8032d5d4,t)
        write(ctrl+16,held|tap,'H')
        write(ctrl+18,tap,'H')
        call('prepare',i,ctrl)
        call('playHoop',i,ctrl,0,0)
    assert read(jet)
    tick(201,0x4000)
    assert read(g)==1,(id,read(g))
    tick(202,0xc000)
    assert read(g)==2 and read(P+12)==jump and read(P+76,'f')>0
    write(P+64,90,'f')
    for t in range(203,211):tick(t,held=0xc000)
    assert read(g)==4 and read(jet)
    write(P+64,-64,'f')
    write(P+76,-30,'f')
    tick(211,held=0x8000)
    assert read(jet) and read(P+12)==idle
    tick(212,held=0x8000)
    assert read(P+12)==idle
    tick(213,0x800)
    assert not read(jet)
print("All 27 riders passed B taps, repeat, simultaneous jump and fire, landing, throttle and dismount")
