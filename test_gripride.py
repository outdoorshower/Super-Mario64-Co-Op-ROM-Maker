"""Simulate repeated knockback, collision displacement and tight overhead clearance."""
from test_rear import start,driver,board,turn,call,write,read,obj,rider,l,gear,P,ctrl,who
hits=(0x20464,0x010208b0,0x00020462,0x00800380,0x00800457,0x0100088c)
for avatar in (10,11,8):
    start()
    driver(0,avatar,obj,95)
    rear=avatar==8
    if rear:board(1,12,rider)
    else:
        write(gear+28,0,'B')
        write(who+1,12,'B')
        call('playHoop',1,ctrl,0,0)
        turn(0,obj,0x4000,0x4000)
    key=l+128*(avatar==11)
    assert read(key)==2 and turn(1,rider)==1
    for mode in ([1] if rear else [0,1,2,4]):
        write(gear+28,mode,'B')
        for action in hits:
            write(P+12,action);write(P+108,100,'f')
            turn(0,obj,0x4000,0x4000)
            call('rideInput',0,ctrl)
            assert read(key)==2 and read(gear+28,'B')==mode,(avatar,mode,hex(action),read(key),read(gear+28,'B'))
            write(P+12,action);write(P+60,900,'f')
            assert turn(1,rider)==1 and read(P+12)==0x0100088c
            assert read(P+60,'f')==read(key+32,'f')
            assert read(rider+0x9c)==2
    assert turn(1,rider,0x8000,0x8000)==2 and not read(key)
print("Shoulder and rear seat collision recovery and rider-only dismount passed")
