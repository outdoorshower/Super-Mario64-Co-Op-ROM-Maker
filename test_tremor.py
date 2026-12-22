"""Run a heavy landing and the next two simulation turns in every slot."""
from test_flight import m,read,write,call,Path,P,obj,ctrl,pool
import test_flight
test_flight.barrier=900
m.mem_write(0x640000,Path('tide.bin').read_bytes())
camera=0x80470000
from unicorn import UC_HOOK_CODE
from unicorn.mips_const import UC_MIPS_REG_A0,UC_MIPS_REG_RA,UC_MIPS_REG_PC
kicks=[]
def shake(m,addr,size,data):
    kicks.append([m.reg_read(UC_MIPS_REG_A0+j)&65535 for j in range(3)])
    m.reg_write(UC_MIPS_REG_PC,m.reg_read(UC_MIPS_REG_RA))
m.hook_add(UC_HOOK_CODE,shake,begin=0x8028aef0,end=0x8028aef0)
for owner in range(4):
    m.mem_write(P&0x7fffff,bytes(192))
    m.mem_write(0x64e000,bytes(4096))
    write(P+148,camera)
    write(P+174,0x880,'H')
    write(P+144,0x80330000)
    write(P+136,obj)
    write(0x8032d5d4,400)
    write(0x80580004+owner,4,'B')
    write(P+12,0x008008a9)
    call('prepare',owner,ctrl)
    call('finishPose',owner,obj)
    write(P+12,0x0080023c)
    call('finishPose',owner,obj)
    assert read(0x64e700)==obj
    for j in range(1,5):
        i=(owner+j)%4
        body=obj+0x260*j if j<4 else obj
        write(P+136,body)
        write(P+12,0xc400201)
        write(P+68,570,'f')
        write(0x8032d5d4,400+int(i<=owner))
        write(P+76,0,'f')
        call('prepare',i,ctrl)
        assert read(P+76,'f')==(24 if j<4 else 0)
        assert read(P+174,'H')==0x880
        write(P+76,0,'f')
        call('prepare',i,ctrl)
        assert not read(P+76)
    assert kicks==[[160,20,32768]]*(owner+1)
write(P+68,0)
write(pool+0x74,1,'H')
write(pool+2,1,'H')
write(pool+0x9c,0)
write(pool+0x20c,0x800b472c)
write(0x8033b44c,0xb0000)
for z in (600,-600,660):
    write(pool+0x134,0)
    write(pool+168,z,'f')
    call('impactEnemies',1)
    assert read(pool+0x134)==(0xc004 if abs(z)<=640 else 0)
print("All four casters, friendly knockback, one camera impulse, front and rear damage passed.")
