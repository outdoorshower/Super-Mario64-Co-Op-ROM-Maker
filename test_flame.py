from test_army import *
reset(6)
choose(1024,6)
assert step()[0]==3
choose(1024,6)
assert step()[0]==0 and not read(0x8071f486,'B')
for skate in (False, True):
    reset(6)
    if skate:assert step(2048)[0]==3
    sim.barrier=900
    write(P+12,0x0c008220)
    write(0x805a8000,obj)
    write(0x805a801a,6,'B')
    for j in range(50):
        write(ctrl+16,0x6000,'H')
        write(ctrl+18,0 if j else 0x4000,'H')
        call('moves',0,ctrl)
    assert read(0x805a8028,'B')==48
    write(ctrl+16,0,'H')
    write(pool+0x74,1,'H');write(pool+2,1,'H');write(pool+0x20c,0x8000472c)
    write(pool+0x134,0);write(pool+168,85,'f');write(pool+164,20,'f')
    for j in range(125):
        write(ctrl+12,64,'f')
        call('moves',0,ctrl)
        call('extras',obj,0)
    assert read(P+84,'f')>85 and read(pool+0x134)
    write(ctrl+12,0,'f')
    for j in range(36):call('moves',0,ctrl)
    assert read(P+84,'f')==0 and not read(0x805a8018,'B')
for held,vy,speed in [(0x6000,82,32),(0xc000,48,-78)]:
    reset(19)
    call('armyReset')
    write(ctrl+16,held,'H');write(ctrl+18,0x4000,'H')
    call('playHoop',0,ctrl,0,0)
    assert read(P+76,'f')==vy and read(P+84,'f')==speed
    assert read(0x807bf200+892)==7
print('Both spin modes, enemy contact, braking and two shotgun boosts passed')
