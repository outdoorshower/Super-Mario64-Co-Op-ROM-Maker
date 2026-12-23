"""Linked movement logic for climb speeds, wall exits and seam tolerance."""
from test_board import *
shadow=0x8071f486
write(shadow,0,'B')
reset(6)
write(P+68,74,'f');write(P+64,150,'f')
assert steer(0,64)==3 and read(P+76,'f')==39
assert steer(64,0)==3 and read(P+84,'f')==39
assert steer(0,0,0x8000)==0 and read(P+46,'H')==0
assert read(P+84,'f')<0 and read(P+76,'f')==52
write(ctrl+18,0x4000,'H')
write(0x805a8000,obj);write(0x805a801a,6,'B')
call('moves',0,ctrl)
assert read(P+12)==0x0188088a and read(P+46,'H')==0
write(shadow,1,'B')
reset(6)
write(P+68,74,'f');write(P+64,150,'f')
assert steer(0,64)==1 and 61<read(P+76,'f')<62
for _ in range(3):
    sim.barrier=1000
    assert steer(0,64)==steer(0,64)==1
    sim.barrier=100
    assert steer(0,64)==1
sim.barrier=1000
assert [steer(0,64) for _ in range(3)]==[1,1,0]
print('Fast climb, facing wall, immediate re-glide, short seams and true gaps passed')
for alt in (0,1):
    reset(6);write(shadow,alt,'B')
    write(0x805a8000,obj);write(0x805a801a,6,'B')
    write(0x805a8018,2,'B');write(0x805a802d,35,'B')
    write(ctrl+12,64,'f')
    for act,tap,expected in [(0x0080045a,0x8000,0x0100088c),
                              (0x0100088c,0,0x0100088c),
                              (0x04000471,0,0x0080045a)]:
        write(P+12,act)
        write(ctrl+18,tap,'H')
        call('moves',0,ctrl)
        assert read(P+12)==expected and read(P+84,'f')>80
        assert read(0x805a8018,'B')==(2 if expected==0x0080045a else 3)
print('Both charged jumps preserve spin, speed and native landing recovery')
# Shallow approach, with the wall normal 75 degrees from the travel axis.
reset(6);write(shadow,1,'B')
write(P+68,74,'f');write(P+64,150,'f')
write(P+46,round(65536*75/360),'H')
sim.barrier=80
assert steer(0,64)==1 and read(gear+36,'H')==0
write(P+100,1);write(P+64,320,'f')
assert steer(0,64)==2
write(P+68,-100,'f');write(P+100,0)
assert steer(0,64)==2
write(P+100,1)
assert steer(0,64)==2
assert steer(0,64,0x8000)==0
print('Shallow wall contact, ceiling seam and intentional jump passed')
