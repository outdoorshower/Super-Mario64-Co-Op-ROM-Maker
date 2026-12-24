"""Lia's five CC0 reactions. Build with python3 lia_voice.py swim/lia."""
from pathlib import Path
from struct import pack_into,unpack_from
import sys
from baby_voice import build

SOURCES=(
 ('461790.mp3','https://freesound.org/people/viktorullri/sounds/461790/'),
 ('219769.mp3','https://freesound.org/people/mvVoiceActing/sounds/219769/'),
 ('427715.mp3','https://freesound.org/people/lemigoga/sounds/427715/'),
 ('1148.mp3','https://bigsoundbank.com/kids-scream-1-s1148.html'))
CUTS=((0,3100,3520),(1,0,234),(0,0,790),(3,6720,7210),(2,350,1110))
EVENTS=(40,56,57,74,75)
def install(d):
    data=Path('liavoice.bin').read_bytes()
    base,seq=0x580e50,0x7b0980
    ptr=lambda p:base+unpack_from('>I',d,p)[0]
    index=lambda e:seq+0xbb4+2*e
    addr=lambda e:seq+unpack_from('>H',d,index(e))[0]
    assert d[0xee1e6]==74 and addr(1)==0x7b1783
    # Channel 5,6,7 share the same four-byte note. Keep the first copy.
    scripts=[]
    for e in (6,7):
        a=addr(e)
        assert d[a:a+5]==bytes((198,8,193,e,144))
        assert d[a+8:a+12]==d[0x7b1612:0x7b1616]
        scripts.append(d[a:a+5])
    for j,e in enumerate((6,7,74,75)):
        p=0x7b1616+j*8
        pack_into('>H',d,index(e),p-seq)
        d[p:p+5]=scripts[j] if j<2 else bytes((198,10,193,13+j,144))
        pack_into('>HB',d,p+5,(0x7b1612 if j<2 else 0x7b17ef)-seq,255)
    d[0xee1e6]=76
    # Keep the three original midrange slots. The two high notes use
    # spare space after prediction books and before the next loop headers.
    for j,e in enumerate(EVENTS):
        a=addr(e)
        v=ptr(base+4+4*d[a+3])
        size=unpack_from('>I',data)[0]
        wave,data=data[4:4+size],data[4+size:]
        dest=0xd04000+8192*j
        assert 0<size<=8192 and len(wave)==size and size%9==0 and not any(d[dest:dest+8192])
        d[dest:dest+size]=wave
        if j<3:
            w=ptr(v+16)
            loop=ptr(w+8)
            assert w==(0x581780,0x581800,0x5818c0)[j]
            pack_into('>f',d,v+20,.5)
        else:
            w=(0x581618,0x581898)[j-3]
            loop=0x581c90+16*(j-3)
            assert d[v+2]==127 and not any(d[v+24:v+32])
            d[v+2]=45
            pack_into('>If',d,v+24,w-base,.5*2**(-9/12))
        pack_into('>5I',d,w,0,dest-0x5936a0,loop-base,0x581050-base,size)
        pack_into('>4I',d,loop,0,size//9*16,0,0)
    assert not data
    for k,e in enumerate(d[0xade200:0xade240]):
        j=3 if k in (10,16,21) else 4 if k in (8,11,20,32,35,48) else 1 if k in (5,6,9,19,30,31,34,36) else 2 if k in (2,3,4,12,17,43,44,45) else k%2
        d[0xade200+k]=15 if e==15 else EVENTS[j]
if __name__=='__main__':build(sys.argv[1],SOURCES,CUTS,'liavoice.bin')
