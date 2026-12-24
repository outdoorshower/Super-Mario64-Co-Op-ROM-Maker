"""CC0 clips from Freesound. Run python3 jet_pack.py <folder of ID.mp3 files>."""
from pathlib import Path
from struct import unpack_from,pack_into
from baby_voice import build
import sys
SOURCES=tuple((n+'.mp3','https://freesound.org/people/'+owner+'/sounds/'+n+'/') for owner,n in (
    ('IENBA','770124'),('DreamArtSoundDesigners','717537'),('dslrguide','321481'),
    ('SamsterBirdies','491407'),('Sanderboah','803852')))
CUTS=((0,1000,1330),(0,2010,2390),(0,5010,5470),
      (1,0,410),(1,3950,4530),(1,7300,8150),(2,0,510),(3,0,820),(4,80,540))
EVENTS=(39,41,42,25,26,37,30,61,38)
# Each wrapper sets its own primitive colour before calling the shared mesh.
PAINT=0x8077c000
BASE=(0xff519c,0x33c541,0xf33022,0x68df42,0xffd534,0x933be8,0xda3226,0xc21939,0xf53038,
      0xe9f3ff,0x464859,0x337bff,0xff2746,0x24dcee,0xff8a16,0x2850ff,
      0x83b34d,0xc19b57,0x66af68,0x648357,0x40b152,0xf48326,0x2479ce,0x974de7,0xffda23,0xff68ae,0xff83c7)
def color(i,k):
    if not k:return BASE[i]
    if i==6:return 0x38202b
    if i==26:return (0xff468d,0x9362ff,0x339aff)[k-1]
    return (0x24d4bc,0xf6ac24,0x985aff,0xf84284,0x389aff,0x51d84c)[(k-1+{11:1,12:4,3:3,13:5}.get(i,0))%6]
def install(d):
    data=Path('jetvoice.bin').read_bytes()
    base,seq=0x580e50,0x7b0980
    ptr=lambda p:base+unpack_from('>I',d,p)[0]
    for j,e in enumerate(EVENTS):
        p=seq+unpack_from('>H',d,seq+0xbb4+2*e)[0]
        v=ptr(base+4+4*d[p+3])
        note=d[seq+unpack_from('>H',d,p+5)[0]]-64
        f=8 if note<d[v+1] else 16
        w=ptr(v+f)
        assert w==(0x581080,0x581340,0x5817a0,0x581b80,0x581c00,0x581190,0x580f30,0x581cc0,0x5811c0)[j]
        size=unpack_from('>I',data)[0]
        wave,data=data[4:4+size],data[4+size:]
        dest=0xd0e000+j*8192
        assert 0<size<=8192 and len(wave)==size and size%9==0 and not any(d[dest:dest+8192])
        d[dest:dest+size]=wave
        pack_into('>f',d,v+f+4,.5*2**((39-note)/12))
        pack_into('>I',d,w+4,dest-0x5936a0)
        pack_into('>II',d,w+12,0x581050-base,size)
        pack_into('>4I',d,ptr(w+8),0,size//9*16,0,0)
    assert not data
    for k,e in enumerate(d[0xade140:0xade180]):
        d[0xade140+k]=15 if d[0xade200+k]==15 else 26 if k in (8,10,11,16,20,21,32,35,48) else 37 if k in (2,3,4,12,17,43,44,45) else 30 if k in (5,6,9,19,30,31,34,36) else 25
    aircraft=[]
    for kind,(rom,ram,offset) in enumerate(((0xbb4000,0x80764000,44),(0xbd0000,0x80780000,0),(0xc06000,0x807b6000,4))):
        dl=unpack_from('>I',d,rom+offset)[0]
        aircraft.append(dl)
        p=rom+dl-ram
        assert d[p]==0xe7 and d[p+(24 if kind==1 else 16)]==0xfc
        for _ in range(600):
            a,b=unpack_from('>II',d,p)
            if a>>24==184:break
            if a==0xfc127e24 and kind==1:
                pack_into('>I',d,p,0xfc11fe23) # texture times primitive
            if a==0xfcffffff and kind!=1:
                pack_into('>II',d,p,0xfc41fe83,0xfffff9fc) # shade times primitive
            if a>>24==4 and kind!=1:
                for q in range(rom+b-ram+12,rom+b-ram+(a&0xffff),16):
                    r,g,blue=d[q:q+3]
                    if g>r and (g>=blue or kind==2):
                        level=min(255,g*3//2)
                        d[q:q+3]=bytes([level])*3
            p+=8
        else:raise ValueError('unterminated aircraft')
    for i in range(27):
        for k in range(4):
            p=0xbb4000+PAINT-0x80764000+64*(4*i+k)
            assert not any(d[p:p+64]) and p+64<=0xbd0000
            mesh=aircraft[2 if 16<=i<20 else 1 if i in (10,11,12,26) else 0]
            pack_into('>16I',d,p,0xe7000000,0,0xfa000000,color(i,k)*256+255,0x06000000,mesh,
                0xe7000000,0,0xfa000000,0xffffffff,0xfcffffff,0xfffe793c,0xb8000000,0,0,0)
if __name__=='__main__':build(sys.argv[1],SOURCES,CUTS,'jetvoice.bin')
