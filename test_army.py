from test_traction import *
from test_flight import Path,UC_HOOK_CODE,pool,ray,hook
for name,addr in [('army',0x7c2000),('armyart',0x7b6000),('tide',0x640000),('hoop',0x5e0000)]:m.mem_write(addr,Path(name+'.bin').read_bytes())
m.hook_add(UC_HOOK_CODE,hook,begin=0x80381900,end=0x80381900)
write(0x80570ffc,0x594f5348);write(0x805a45ff,1,'B')
slot=0x80580004
reset(15)
def choose(button,expected):
 call('choose',0,button);assert read(slot,'B')==expected,(read(slot,'B'),expected)
choose(256,16)
assert step(2048)[0]==1
for n in [17,18,19,16]:
 choose(1024,n);assert step(1024)[0]==1
for n in [2,4,0]:assert step(2048)[0]==n
write(slot+1,17,'B');write(slot-3,1,'B');choose(1024,18);choose(512,15);choose(256,16);choose(256,20);choose(256,21);choose(256,0)
print('Roster, occupied soldier skip and vehicle preservation passed')
base=0x807bf200
for k in range(6):
 call('armyReset')
 reset(16+min(k,3))
 write(ctrl+16,0x4000,'H');write(ctrl+18,0x4000,'H')
 if k==3:write(P+12,0x0100088c)
 if k==4:assert step(2048)[0]==1
 if k==5:
  for _ in range(3):step(2048)
 write(ctrl+16,0x4000,'H');write(ctrl+18,0x4000,'H')
 call('playHoop',0,ctrl,0,0)
 if k==5:assert read(0x8058f800+1008)==1
 else:assert read(base+880+4*k)==(7 if k==3 else 1),k
 assert read(ray+20)==0x807b6100+32*k
 if k==3:assert read(P+76,'f')==38 and read(P+84,'f')==-32
 write(ray+0x20c,0x80002a48)
 write(pool+0x74,1,'H');write(pool+2,1,'H');write(pool+0x20c,0x8000472c);write(pool+0x134,0)
 write(pool+168,135,'f');write(pool+164,26,'f')
 sim.barrier=900
 if k==5:write(pool+92,-500,'f');call('itemTick')
 else:call('armyTick')
 assert read(pool+0x134)==0xc001,k
 if k in (1,2,4):assert read(ray+20)==0x807b61c0
print('All six projectile types, impacts, shotgun recoil and blast nodes passed')

# The model contains one distinct wrist node per soldier. Only that node
# gets equipment, and poses must leave native leg tracks untouched.
from unicorn.mips_const import UC_MIPS_REG_V0
for i in range(4):
    reset(16+i)
    write(slot+i,16+i,'B')
    wrist=read(0x807c2080+512*i)
    other=read(0x807c20c8+512*i)
    art=read(0x807b6018+4*i)
    assert wrist and other and art
    avatar=0x805a8000+4096*i
    write(obj+60,avatar+256)
    value=avatar+768
    for action in (0x0c400201,WALK,0x03000880):
        write(P+12,action)
        m.mem_write((value+30)&0x7fffff,b'\x11'*48)
        write(value+84,0x1234,'H')
        call('squadPose',i,obj)
        assert read(value+84,'H')==0x1234
        assert read(value+30,'h')==-6133 and read(value+54,'h')==(6553 if i==2 else 6204)
        for dl in (wrist,other):
            call('squadWeapon',i,obj,dl)
            assert m.reg_read(UC_MIPS_REG_V0)==(art if dl==wrist else 0)
    write(P+124,ray)
    call('squadPose',i,obj)
    call('squadWeapon',i,obj,wrist)
    assert not m.reg_read(UC_MIPS_REG_V0)
print('All four wrist attachments, free legs and item pickup passed.')
