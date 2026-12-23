"""Private Sarge's Heroes action samples. Use the local ROM and menu RAM."""
from pathlib import Path
from struct import pack,unpack_from
import sys

def build(ram,rom):
    word=lambda x:unpack_from('>I',ram,x)[0]
    out=bytearray()
    for i in (34,39,72,35,44):
        p=word(0x21f3f0+4*i)&0x7fffff
        src=word(p)-0xb0000000
        n=word(p+4)
        book=word(p+16)&0x7fffff
        assert 0x3a8948<=src<len(rom)-n and n%9==0 and word(book)==2
        samples=[0,0]
        for j in range(src,src+n,9):
            k=rom[j]&15
            assert k<word(book+4)
            coeff=unpack_from('>16h',ram,book+8+32*k)
            for block in (j+1,j+5):
                x,y=samples[-2:]
                residual=[]
                for t in range(8):
                    q=(rom[block+t//2]>>(0 if t&1 else 4))&15
                    residual.append((q if q<8 else q-16)<<(rom[j]>>4))
                    a=x*coeff[t]+y*coeff[8+t]+sum(coeff[7+t-u]*residual[u] for u in range(t))
                    samples.append(max(-32768,min(32767,residual[t]+(a>>11))))
        pcm=samples[2:]
        gain=25500/max(map(abs,pcm))
        data=bytearray()
        for j in range(0,len(pcm),16):
            vals=[round(gain*x) for x in pcm[j:j+16]]
            shift=(max(map(abs,vals))//7).bit_length()
            data.append(shift)
            z=[max(-8,min(7,round(x/(1<<shift))))&15 for x in vals]
            data.extend(a*16+b for a,b in zip(z[::2],z[1::2]))
        out+=pack('>I',len(data))+data
    Path('squadvoice.bin').write_bytes(out)

def install(d):
    data=Path('squadvoice.bin').read_bytes()
    base,seq=0x580e50,0x7b0980
    ptr=lambda p:base+unpack_from('>I',d,p)[0]
    assert d[0x581050:0x581078]==pack('>II',2,1)+bytes(32)
    # Use unreferenced tails of compacted books and spare low instrument ranges.
    for j,(event,inst,w,loop) in enumerate(zip((46,47,62,48,49),(1,4,9,10,11),
        (0x5816a8,0x5816c0,0x5817d0,0x581bc8,0x581c48),
        (0x5816d8,0x581be0,0x581c60,0x581c70,0x581c80))):
        size=unpack_from('>I',data)[0]
        wave,data=data[4:4+size],data[4+size:]
        dest=0xcd0000+8192*j
        assert 0<size<=8192 and len(wave)==size and not any(d[dest:dest+8192])
        d[dest:dest+size]=wave
        d[w:w+20]=pack('>5I',0,dest-0x5936a0,loop-base,0x581050-base,size)
        d[loop:loop+16]=pack('>4I',0,size//9*16,0,0)
        v=ptr(base+4+inst*4)
        assert not d[v+1] and not any(d[v+8:v+16])
        d[v+1]=28
        d[v+8:v+16]=pack('>If',w-base,1.0)
        a=seq+unpack_from('>H',d,seq+0xbb4+2*event)[0]
        assert d[a:a+3]==bytes([198,8,193])
        assert unpack_from(">H",d,a+5)[0]==a+8-seq
        d[a+1]=10;d[a+3]=inst
        d[a+8:a+12]=bytes([91,100,127,255])
    assert not data
    for i in range(4):
        for k in (10,11,16,20,21,32,35):
            d[0xade300+i*64+k]=49
if __name__=='__main__':
    build(*(Path(x).read_bytes() for x in sys.argv[1:]))
