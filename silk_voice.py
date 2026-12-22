"""Private sound pack. Supply the big-endian menu RAM capture and local ROM."""
from pathlib import Path
from struct import pack,unpack_from
import sys

def build(b,r):
    from reef_voice import compact
    get=lambda a:unpack_from('>I',b,a)[0]
    out=bytearray()
    for i in (827,645,641):
        a=get(0x17e6dc+4*i)&0x7fffff
        j=get(a)-0xb0000000
        n=get(a+4)
        p=get(a+16)&0x7fffff
        assert n%9==0 and 0<n<8192 and 0<j<len(r)-n
        encoded,book=compact(r[j:j+n],b[p:p+136])
        out+=pack('>I',n)+encoded+book
    Path('silksound.bin').write_bytes(out)

def install(d):
    data=Path('silksound.bin').read_bytes()
    base=0x580e50
    ptr=lambda p:base+unpack_from('>I',d,p)[0]
    seq=0x7b0980
    addr=lambda e:seq+unpack_from('>H',d,seq+0xbb4+2*e)[0]
    for j,event in enumerate((31,32,35)):
        n=unpack_from('>I',data)[0]
        wave,book,data=data[4:4+n],data[4+n:76+n],data[76+n:]
        assert len(wave)==n and len(book)==72 and n<=8192
        dest=0xc10000+j*8192
        assert not any(d[dest:dest+8192])
        d[dest:dest+n]=wave
        script=addr(event)
        assert d[script:script+3]==bytes([198,10,193])
        voice=ptr(base+4+4*d[script+3])
        w=ptr(voice+16)
        loop,p=ptr(w+8),ptr(w+12)
        assert p+72<=loop
        d[p:p+72]=book
        d[loop:loop+16]=pack('>4I',0,n//9*16,0,0)
        d[voice+20:voice+24]=pack('>f',.36)
        d[w+4:w+8]=pack('>I',dest-0x5936a0)
        d[w+16:w+20]=pack('>I',n)
        d[script+5:script+8]=d[addr(39)+5:addr(39)+8]
    assert not data
    # Consolidate six reactions in the two original rows within the 64-event bank.
    for row in (0x163c0,0x16580):
        for k in range(row,row+64):
            d[k]={31:3,32:9,35:59}.get(d[k],d[k])
    for k,event in enumerate(d[0x16400:0x16440]):
        d[0xade2c0+k]=15 if event==15 else 35 if k in (8,10,11,16,20,21,32,35,48) else 32 if k in (5,6,9,19,30,31,34,36) else 31

if __name__=='__main__':
    build(*(Path(x).read_bytes() for x in sys.argv[1:]))
