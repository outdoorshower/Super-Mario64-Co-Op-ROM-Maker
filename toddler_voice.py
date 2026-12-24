"""CC0 recordings of toddlers. Pass a folder of Freesound ID.mp3 files."""
from pathlib import Path
from struct import pack_into,unpack_from
from baby_voice import build
import sys
SOURCES=(('395491.mp3','https://freesound.org/people/ATCraiger/sounds/395491/'),
 ('416696.mp3','https://freesound.org/people/FunWithSound/sounds/416696/'),
 ('416702.mp3','https://freesound.org/people/FunWithSound/sounds/416702/'))
CUTS=((0,2480,3090),(0,660,1340),(1,230,1010),(2,40,890))
def install(d):
    models=Path("tots.bin").read_bytes()
    assert len(models)<=0x18000 and not any(d[0xd28000:0xd40000])
    d[0xd28000:0xd28000+len(models)]=models
    for k,color in enumerate((0xff74aa,0x68ba56,0x5ca7ed),1):
        pack_into(">I",d,0xbcc000+256*12+64*k+12,(color<<8)|255)
    data=Path('totvoice.bin').read_bytes()
    base,seq=0x57f360,0x7b0980
    ptr=lambda p:base+unpack_from('>I',d,p)[0]
    index=lambda e:seq+0xbb4+2*e
    addr=lambda e:seq+unpack_from('>H',d,index(e))[0]
    assert d[0xee1e6]==76 and addr(0)==0x7b15d2
    # Reclaim duplicate layer commands without changing the existing sounds.
    def place(e,p,script,l):
        pack_into('>H',d,index(e),p-seq)
        d[p:p+5]=script[:5]
        pack_into('>HB',d,p+5,l-seq,255)
    assert d[0x7b1689:0x7b168d]==d[0x7b1697:0x7b169b]==d[0x7b1612:0x7b1616]
    for e in (13,14,0):
        a=addr(e)
        place(e,{13:0x7b1681,14:0x7b1689,0:0x7b1691}[e],d[a:a+8],0x7b1612 if e else 0x7b15da)
    old=[bytes(d[addr(e):addr(e)+12]) for e in range(50,56)]
    first=d[0x7b15cc:0x7b15d2]
    p=0x7b1824
    for j,s in enumerate(old):
        assert s[7]==255 and s[11]==255
        place(50+j,p,s,p+8 if j<3 else 0x7b176f)
        if j<3:d[p+8:p+12]=s[8:12];p+=4
        else:assert s[8:12]==d[0x7b176f:0x7b1773]
        p+=8
    pack_into('>H',d,addr(1)+5,p-seq);d[p:p+6]=first;p+=6
    for j,inst in enumerate((16,17,24,25)):
        place(76+j,p,bytes((198,8,193,inst,144)),0x7b17ef)
        p+=8
        v=ptr(base+4+inst*4);w=ptr(v+16)
        loop,book=ptr(w+8),ptr(w+12)
        assert base<w<book and book+40<=loop<0x5805e0
        size=unpack_from('>I',data)[0]
        wave,data=data[4:4+size],data[4+size:]
        dest=0xd20000+j*8192
        assert 0<size<=8192 and size%9==0 and len(wave)==size and not any(d[dest:dest+8192])
        d[dest:dest+size]=wave
        pack_into('>f',d,v+20,.5*2**(-9/12))
        pack_into('>I',d,w+4,dest-0x5936a0)
        pack_into('>I',d,w+16,size)
        pack_into('>4I',d,loop,0,size//9*16,0,0)
        pack_into('>II32x',d,book,2,1)
    assert p<=0x7b188d and not data
    d[0xee1e6]=80
    # Route only the two boy looks to virtual rows 28 and 29. Branch back
    # through the existing Shadow and boss dispatch for everyone else.
    assert not any(d[0x9775c0:0x977600]) and not any(d[0xade600:0xade680])
    pack_into('>I',d,0x1648c,0x081f9d70)
    route(d)
    for j in range(2):
        for k,e in enumerate(d[0xade200:0xade240]):
            d[0xade600+j*64+k]=15 if e==15 else 76+j*2+int(k in (2,3,4,8,10,11,12,16,17,20,21,32,35,43,44,45,48))
def route(d):
    # Slot is set by prepare, including ports three and four during bank swaps.
    code=[0x240a000c,0x150a0000,0x3c0a8065,0x8d4ae110,0x3c0b8058,
          0x314a0003,0x014b5021,0x914a0814,0x254afffd,0x2d4b0002,
          0x11600000,0,0x081f9d40,0x2548001c]
    for i in (1,10):code[i]|=(-9-i)&65535
    pack_into('>14I',d,0x9775c0,*code)
if __name__=='__main__':build(sys.argv[1],SOURCES,CUTS,'totvoice.bin')
