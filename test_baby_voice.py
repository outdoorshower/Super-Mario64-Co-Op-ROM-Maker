"""Verify all event routes plus sample headers and note selection."""
import sys
from pathlib import Path
from struct import unpack_from
from baby_voice import INST,BOOKS
from test_darkvoice import router
d=Path(sys.argv[1]).read_bytes()
assert d[0xee1e6] in (74,76,80)
seq,base=0x7b0980,0x580e50
def addr(a):return seq+unpack_from('>H',d,a)[0]
def ptr(a):return base+unpack_from('>I',d,a)[0]
for j,(inst,w) in enumerate(zip(INST,BOOKS)):
    p=addr(seq+0xbb4+2*(68+j))
    assert d[p:p+5]==bytes([198,10,193,inst,144])
    note=d[addr(p+5)]-64
    instrument=ptr(base+4+inst*4)
    offset=8 if note<d[instrument+1] else 24 if note>d[instrument+2] else 16
    assert ptr(instrument+offset)==w
    start=0x5936a0+unpack_from('>I',d,w+4)[0]
    size=unpack_from('>I',d,w+16)[0]
    assert start==0xcf8000+j*8192 and 0<size<=8192 and size%9==0
    assert all(not (v&15) and v<=0xc0 for v in d[start:start+size:9])
    assert unpack_from('>I',d,ptr(w+8)+4)[0]==size//9*16
r=router(d)
for slot in (0,1):
    for k in range(64):
        e=(r(26,slot,k,0)>>16)&255
        assert e==d[0xade580+k],(slot,k,e)
        assert e==15 if d[0xade200+k]==15 else 68<=e<=73
assert set(d[0xade580:0xade5c0])=={15,*range(68,74)}
print('Baby-only routing, both banks, six distinct samples, silent cues preserved')
