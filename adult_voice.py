"""CC0 field recordings. Run python3 adult_voice.py <directory of MP3s>."""
import sys
from pathlib import Path
from struct import pack_into,unpack_from
from baby_voice import build

SOURCES=(
 ('474651.mp3','https://freesound.org/people/Nox_Sound/sounds/474651/'),
 ('218908.mp3','https://freesound.org/people/martian/sounds/218908/'))
# Jump, punch, hurt for black shirt and blue dress respectively.
CUTS=((0,2370,2780),(0,1280,1760),(0,3450,4210),
      (1,4160,4500),(1,1210,1560),(1,4800,5320))
EVENTS=((16,18,19),(20,23,33))
def install(d):
    data=Path('adultvoice.bin').read_bytes()
    base,seq=0x580e50,0x7b0980
    ptr=lambda p:base+unpack_from('>I',d,p)[0]
    for i,events in enumerate(EVENTS):
        for j,event in enumerate(events):
            a=seq+unpack_from('>H',d,seq+0xbb4+2*event)[0]
            assert d[a:a+3]==bytes((198,10,193)) and d[a+4:a+8]==bytes.fromhex('900debff')
            v=ptr(base+4+4*d[a+3])
            assert d[v+1]<=39<=d[v+2]
            w=ptr(v+16)
            dest=0xb30000+8192*(3*i+j)
            assert ptr(w+12)==0x581050 and unpack_from('>I',d,w+4)[0]==dest-0x5936a0
            size=unpack_from('>I',data)[0]
            wave,data=data[4:4+size],data[4+size:]
            assert 0<size<=8192 and size%9==0 and len(wave)==size
            assert not any(d[dest+unpack_from('>I',d,w+16)[0]:dest+8192])
            d[dest:dest+8192]=wave.ljust(8192,b'\0')
            pack_into('>f',d,v+20,.5)
            pack_into('>I',d,w+16,size)
            pack_into('>4I',d,ptr(w+8),0,size//9*16,0,0)
        row=0xade180+64*i
        for k,e in enumerate(d[row:row+64]):
            assert e==15 or e in events
            if e!=15:
                j=2 if k in (8,10,11,16,20,21,32,35,48) else 1 if k in (5,6,9,19,30,31,34,36) else 0
                d[row+k]=events[j]
    assert not data
if __name__=='__main__':build(sys.argv[1],SOURCES,CUTS,'adultvoice.bin')
