"""Both controller orders, door entry, area change, exit and cap animation."""
from test_rally import banks,write,read,call
from test_flight import m,ctrl
s=0x80594100
seat=0x805e4900
frame=0x8032d5d4
for action in (0x1320,0x1321,0x1322,0x132e,0x132f,0x1331,0x133d):
 for carrier in range(4):
  for avatar in (3,10,11,8):
   rider=(carrier+1)%4
   a,b=banks[carrier],banks[rider]
   o,r=read(a+136),read(b+136)
   m.mem_write(0x5e4900,bytes(256));m.mem_write(0x594100,bytes(64))
   write(0x80580810,0);write(0x80580004+carrier,avatar,'B')
   write(0x80580004+rider,12,'B')
   write(a+12,action);write(b+12,0x0100088c)
   write(a+108,155,'f')
   write(a+60,700,'f');write(b+60,700,'f')
   gear=0x80763f00+carrier*64
   if avatar==3:
    for k,v in enumerate([1,carrier,rider+1,0x80330000,o,0,0]):write(s+4*k,v)
    write(s+44,r)
    key=s+8
   else:
    key=seat+128*(avatar==11)
    for k,v in enumerate([rider+1,carrier,o,r,0x80330000]):write(key+4*k,v)
    write(key+48,115,'f');write(key+92,1);write(key+100,12)
    if avatar==8:
     write(key+104,1)
     for k,v in enumerate([o,0x80330000,carrier,0,8]):write(gear+4*k,v)
     write(gear+28,1,'B')
   for tick in range(7):
    write(frame,300+tick)
    if tick==3 and action!=0x133d:
     write(a+60,-1500,'f')
     write(a+12,0x1322);write(b+12,0x1322)
     for k,p in enumerate(banks):
      if k!=1:write(p+144,0x80331000)
    if tick==5:write(a+12,0xc400201)
    call('doors')
    assert read(key)==rider+1,(action,avatar,tick)
    if avatar==3:
     assert read(s) and read(s+28,'f')==read(a+60,'f')
    else:
     assert read(key+28)==300+tick and read(key+32,'f')==read(a+60,'f')
     if avatar==8:assert read(gear+28,'B')==1
    if action!=0x133d and tick<=5:assert read(b+60,'f')==read(a+60,'f')
   for k,p in enumerate(banks):
    write(p+12,0xc400201)
    if k!=1:write(p+144,0x80330000)
   call('regroup',carrier,0)
   assert not read(s if avatar==3 else key)
print('Door and cap links, both shoulder seats, saddle, motorcycle and manual recall passed')
# The first character initialized at the destination can be the passenger.
p=banks[0]
for saddle in (True,False):
    write(s,int(saddle));write(s+4,0);write(s+8,2)
    write(seat,0 if saddle else 2);write(seat+4,0)
    write(p+12,0x1322)
    for k,v in enumerate([-1100,0,1902]):write(p+60+4*k,v,'f')
    call('resumeSeat',1,read(p+136))
    anchor=s+28 if saddle else seat+32
    assert [read(anchor+k,'f') for k in (0,4,8)]==[-1100,0,1902]
    assert read(p+12)==0x0100088c
print('Passenger-first castle entry uses the new room coordinates')
