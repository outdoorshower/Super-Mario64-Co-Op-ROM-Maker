"""Feed a tiny tilted-camera scene to the compiled drawing callbacks."""
from test_flight import m, call, read, write, Path, P, obj, symbols, UC_HOOK_CODE
from unicorn.mips_const import UC_MIPS_REG_PC, UC_MIPS_REG_RA, UC_MIPS_REG_A1

m.mem_write(0x640000,Path('tide.bin').read_bytes())
m.mem_write(P&0x7fffff,bytes(192))
def intercept(m,addr,size,data):
    if addr==0x8027dea8:
        m.reg_write(UC_MIPS_REG_A1,1)
        m.reg_write(UC_MIPS_REG_PC,symbols['material'])
    else:
        m.reg_write(UC_MIPS_REG_PC,m.reg_read(UC_MIPS_REG_RA))
for addr in (0x8027dea8,0x8027b904):
    m.hook_add(UC_HOOK_CODE,intercept,begin=addr,end=addr)
write(0x8032df00,obj)
write(0x8064e120,0x52454546)
write(0x8033bae0,3,'H')
fixed=0x80210000
write(0x8033c2e8+12,fixed)
dl=0x80560000
write(dl,0x04100020)
write(dl+4,dl+64)
write(dl+8,0xb8000000)
write(dl+66,48,'h')
write(dl+82,20,'h')
for n in (1,3):
    row=0x8033bae8+64*n
    write(row+20,.8,'f')
    write(row+24,.6,'f')
write(P+104,0x80100000)
write(P+112,0,'f')
for i in range(4):
    v=0x8064e000+i*64
    write(v,obj)
    write(v+12,read(0x8032d5d4))
    for action in [*range(0x20460,0x20468),0x21315,0x21316,0x1928,0x100088c,0xc400201]:
        for id in (1,2,10,11,12):
            write(v+16,id)
            write(P+12,action)
            m.mem_write(fixed&0x7fffff,bytes(64))
            write(obj+64,30,'H');write(obj+36,0,'f')
            call('finishPose',i,obj)
            call('character',dl)
            correct=id>2 and action in (*range(0x20460,0x20468),0x21315,0x21316)
            if id==10 and action==0x20467:
                assert read(obj+36,"f")==-24
                correct=False
            for k,amount in [(26,16),(28,12)]:
                delta=read(fixed+k,'h')+read(fixed+k+32,'H')/65536
                assert abs(delta+(amount if correct else 0))<.001,(i,action,id,k,delta)
            assert read(P+64,'f')==0
    write(v,0)
print("Ground offsets, camera tilt, unaffected originals and airborne states passed.")
