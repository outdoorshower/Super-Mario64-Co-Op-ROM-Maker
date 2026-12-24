from test_darkvoice import router
from lia_voice import EVENTS
from pathlib import Path
from struct import unpack_from
import sys
d=Path(sys.argv[1]).read_bytes()
assert d[0xee1e6] in (76,80)
r=router(d)
for s in (0,1):
    for i in range(27):
        row=[r(i,s,k,0)>>16&255 for k in range(64)]
        if i==12:
            assert set(row)=={15,*EVENTS}
            assert all((e==15)==(d[0xade580+k]==15) for k,e in enumerate(row))
        elif i!=20:assert not set(row).intersection(EVENTS)
seq,b=0x7b0980,0x580e50
def addr(a):return seq+unpack_from('>H',d,a)[0]
def ptr(a):return b+unpack_from('>I',d,a)[0]
for j,e in enumerate(EVENTS):
    p=addr(seq+0xbb4+e*2)
    v=ptr(b+4+d[p+3]*4)
    note=d[addr(p+5)]-64
    w=ptr(v+(8 if note<d[v+1] else 24 if note>d[v+2] else 16))
    assert unpack_from('>I',d,w+4)[0]+0x5936a0==0xd04000+8192*j
    assert unpack_from('>I',d,ptr(w+8)+4)[0]==unpack_from('>I',d,w+16)[0]//9*16
print('Lia isolated, five working sample routes')
