"""Check actual linked selection and draw calls for all rider and slot combinations."""
from test_flight import m,read,write,obj,ctrl,P,call,Path,UC_HOOK_CODE
from unicorn.mips_const import UC_MIPS_REG_A0,UC_MIPS_REG_RA,UC_MIPS_REG_PC
art=0x80764000
kart=0x80799000
for addr,name in [(art,'cruiser'),(kart,'kart'),(0x80790000,'surf')]:
    raw=Path(name+'.bin').read_bytes()
    m.mem_write(addr&0x7fffff,raw)
assert len(Path('stunt.bin').read_bytes())<=4096
assert len(Path('ride.bin').read_bytes())<=0x3f00
assert kart+len(Path('kart.bin').read_bytes())<=0x807a0000
lists=[read(kart+4*n) for n in range(11)]
assert len(set(lists))==11
colors=[]
for n,dl in enumerate(lists):
    assert kart<dl<0x807a0000 and read(dl)==0xe7000000
    count=0
    while read(dl)!=0xb8000000:
        assert kart<dl<0x807a0000
        op=read(dl)>>24
        if op==4:
            count=((read(dl)>>20)&15)+1
            base=read(dl+4)
            assert kart<base and base+count*16<=0x807a0000
            if 1<=n<=6 and len(colors)<n:colors.append(read(base+4*16+12))
        if op==0xbf:
            for j in (0,8,16):
                idx=(read(dl+4)>>j)&255
                assert not idx%10 and idx//10<count
        dl+=8
assert len(set(colors))==6
seen=[]
def draw(m,addr,size,user):
    seen.append(m.reg_read(UC_MIPS_REG_A0))
    m.reg_write(UC_MIPS_REG_PC,m.reg_read(UC_MIPS_REG_RA))
m.hook_add(UC_HOOK_CODE,draw,begin=0x8027b904,end=0x8027b904)
for slot in range(4):
    gear=0x80763f00+slot*64
    for rider in [*range(16),*range(20,26)]:
        write(0x80580004+slot,rider,'B')
        write(gear,obj)
        write(gear+8,slot)
        write(gear+12,read(0x8032d5d4))
        write(gear+16,rider)
        write(gear+28,5 if rider==14 else 1,'B')
        for phase in range(4):
            write(gear+20,phase<<10)
            seen.clear()
            call('rideDraw',slot,obj)
            if rider<6:assert seen==[lists[0],lists[1+rider],lists[7+phase]]
            elif rider==14:assert seen==[read(0x80790000+4*((read(0x8032d5d4)>>2)&1))]
            else:
                cycle=10<=rider<=12
                wrapper=read(art+4*(53+rider))
                assert seen==[wrapper,read(art+4*((49 if cycle else 1)+phase))]
                assert read(wrapper+24)==0xfa000000
                assert read(wrapper+36)==read(art+(192 if cycle else 0))
        write(0x80580004+slot,255,'B')
        seen.clear()
        call('rideDraw',slot,obj)
        assert not seen
print('All 352 rider/slot/wheel combinations and stale-slot resets passed.')
