from test_darkvoice import router
from adult_voice import EVENTS,CUTS
from pathlib import Path
from struct import unpack_from
import sys
d=Path(sys.argv[1]).read_bytes()
r=router(d)
for s in (0,1):
    for i in range(27):
        row=[r(i,s,k,0)>>16&255 for k in range(64)]
        if i in (10,11):
            assert set(row)=={15,*EVENTS[i-10]}
            assert [row[k] for k in (0,5,10)]==list(EVENTS[i-10])
            assert all((e==15)==(d[0xade200+k]==15) for k,e in enumerate(row))
        elif i!=20:assert not set(row).intersection(EVENTS[0]+EVENTS[1])
seq,b=0x7b0980,0x580e50
def addr(a):return seq+unpack_from('>H',d,a)[0]
def ptr(a):return b+unpack_from('>I',d,a)[0]
clips=set()
for j,e in enumerate(EVENTS[0]+EVENTS[1]):
    p=addr(seq+0xbb4+e*2)
    v=ptr(b+4+d[p+3]*4)
    note=d[addr(p+5)]-64
    assert d[v+1]<=note<=d[v+2] and unpack_from('>f',d,v+20)[0]==.5
    w=ptr(v+16)
    dest=0xb30000+8192*j
    assert unpack_from('>I',d,w+4)[0]+0x5936a0==dest
    size=unpack_from('>I',d,w+16)[0]
    assert size==9*(CUTS[j][2]-CUTS[j][1])
    assert unpack_from('>I',d,ptr(w+8)+4)[0]==size//9*16
    clips.add(d[dest:dest+size])
assert len(clips)==6
print('Independent adult routes and six clips checked')
