"""Exercise the actual port mailbox and all four banks in the MIPS build."""
from test_flight import m, Path, read, write, call, UC_HOOK_CODE, hook

m.mem_write(0x640000,Path("tide.bin").read_bytes())
m.mem_write(0x7e4000,Path("live.bin").read_bytes())
m.hook_add(UC_HOOK_CODE,hook,begin=0x80381900,end=0x80381900)
banks=[0x8033b170,0x807ff100,0x80500000,0x80520000]
write(0x80580000,0x08040201)
write(0x802ac590,0x01080f04)
for caller in range(4):
    pad=0x807e5008+4*caller
    for i,p in enumerate(banks):
        write(p+136,0x8033d488+i*608)
        write(p+144,0 if i==1 else 0x80330000)
        write(p+12,0x0c400201)
        write(p+174,0x880,"H")
        for j in (124,128,132):write(p+j,0)
        write(p+60,500*i,"f")
        write(p+64,0,"f")
    for key in (0,0x2400,0x2002,0x402):
        write(pad,key<<16)
        call("gather")
        assert read(banks[3]+60,"f")==1500
    write(pad,0x24020000)
    call("gather")
    for i,p in enumerate(banks):
        assert read(p+60,"f")==500*caller
        assert read(p+64,"f")== (0 if caller==i else 4)
    other=banks[(caller+1)%4]
    write(other+60,-456,"f")
    call("gather")
    assert read(other+60,"f")==-456
    write(pad,0)
    call("gather")
print("Four callers, partial inputs, fallback landing and held combo passed.")
