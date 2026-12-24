"""Simulate the native pool, delayed replacement and leaving the grounds."""
from test_flight import m,read,write,call,UC_HOOK_CODE,UC_MIPS_REG_PC,UC_MIPS_REG_RA,UC_MIPS_REG_V0,UC_MIPS_REG_A1,UC_MIPS_REG_A2,P,obj,pool
camp=0x80580900
clock=0x8032d5d4
calls=[]
def spawn(cpu,pc,size,user):
    b=cpu.reg_read(UC_MIPS_REG_A2)
    a=pool+608*(60+len(calls))
    calls.append((cpu.reg_read(UC_MIPS_REG_A1),b))
    write(a+116,1,'H')
    write(a+524,(0x80480000 if b>>24==11 else 0x80000000)+(b&0xffffff))
    cpu.reg_write(UC_MIPS_REG_V0,a)
    cpu.reg_write(UC_MIPS_REG_PC,cpu.reg_read(UC_MIPS_REG_RA))
m.hook_add(UC_HOOK_CODE,spawn,begin=0x8029edcc,end=0x8029edcc)
write(0x8033b438,0xfbcb0)
write(0x800fc1c0,0x44abc0)
write(0x8033b42c,0x480000)
write(P+136,obj)
write(P+144,0x8033b90c)
write(camp+128,read(P+144))
for j in range(11):write(camp+8*j,0);write(camp+8*j+4,0)
def tick(t):
    write(clock,t);call('courtyard')
for n in range(15):tick(100+n)
assert [c[0] for c in calls]==[192]*6+[104]*2+[96,220,105],calls
for j in range(11):
    a=read(camp+8*j)
    if j%2:write(a+524,0x80000002)
    else:write(a+116,0,'H')
tick(120)
for j in range(11):
    assert not read(camp+8*j)
    t=1020+31*j
    tick(t-1);assert len(calls)==11+j
    tick(t);assert len(calls)==12+j and calls[j]==calls[11+j]
write(0x8033b438,0)
tick(3000)
assert read(camp+128)==0 and len(calls)==22
print('All eleven courtyard patrols replaced once, with staggered timers and slot reuse')
