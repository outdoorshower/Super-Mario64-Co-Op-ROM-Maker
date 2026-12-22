"""Optional action voices from The Battle for Wesnoth core sounds.
Run with the path to data/core/sounds and ffmpeg on PATH to build heavy.bin.
"""
from pathlib import Path
from struct import pack, unpack_from, iter_unpack
import subprocess,sys

def build(folder):
    data=bytearray()
    for name in ('human-hit-3','human-hit-5','human-hit-1',
                 'dwarf-hit-4','dwarf-hit-1','dwarf-hit-2'):
        pcm=subprocess.check_output(['ffmpeg','-loglevel','error','-i',
             str(folder/(name+'.ogg')),'-ac','1','-ar','16000','-f','s16le','-'])
        vals=[x for x, in iter_unpack('<h',pcm)]
        amp=26000/max(map(abs,vals))
        vals += [0]*(-len(vals)%16)
        raw=bytearray()
        for i in range(0,len(vals),16):
            block=[round(x*amp) for x in vals[i:i+16]]
            shift=max(0,(max(map(abs,block))//7).bit_length())
            assert shift<=12
            raw.append(shift)
            n=[round(x/(1<<shift))&15 for x in block]
            raw.extend(a*16+b for a,b in zip(n[::2],n[1::2]))
        data+=pack('>I',len(raw))+raw
    Path('heavy.bin').write_bytes(data)

def install(d):
    data=Path('heavy.bin').read_bytes()
    base=0x580e50
    ptr=lambda p:base+unpack_from('>I',d,p)[0]
    seq=0x7b0980
    index=lambda e:seq+0xbb4+2*e
    addr=lambda e:seq+unpack_from('>H',d,index(e))[0]
    inst=lambda j:ptr(base+4+4*j)
    # Share identical layers. Keep the originals of aliased scripts intact.
    events=[39,41,42,43,44,45]
    voices=[0,2,7,8,14,15]
    scripts={e:bytes(d[addr(e):addr(e)+12]) for e in range(64)
             if 0x7b16ab<=addr(e)<0x7b1783}
    assert len(scripts)==18
    book=0x581050
    for j in (15,23):
        w=ptr(inst(j)+16)
        old=ptr(w+12)
        assert d[old:old+40]==d[book:book+40]==pack('>II',2,1)+bytes(32)
        d[w+12:w+16]=pack('>I',book-base)
    headers=[0x581080,0x581340,0x5817a0,0x581ce0,0x581d10,0x581d40]
    for j,(event,instrument,w) in enumerate(zip(events,voices,headers)):
        size=unpack_from('>I',data)[0]
        wave,data=data[4:4+size],data[4+size:]
        assert size==len(wave) and 0<size<=8192 and size%9==0
        dest=0xba0000+j*8192
        assert not any(d[dest:dest+8192])
        d[dest:dest+size]=wave
        v=inst(instrument)
        assert not d[v+1] and not any(d[v+8:v+16])
        d[w:w+48]=pack('>12I',0,dest-0x5936a0,w+32-base,book-base,size,0,0,0,0,size//9*16,0,0)
        d[v+1]=39
        rate=(1.03,1.00,.97,.92,.89,.86)[j]
        d[v+8:v+16]=pack('>If',w-base,.5*rate*2**(4/12))
        scripts[event]=bytes([198,10,193,instrument,144,0,0,255,99,100,127,255])
    assert not data
    start=0x7b16ab
    layers={}
    for j,(e,s) in enumerate(scripts.items()):
        assert s[4]==144 and s[7]==s[11]==255
        p=start+j*8
        layer=layers.setdefault(s[8:],start+8*len(scripts)+4*len(layers))
        assert layer+4<=0x7b1783
        d[layer:layer+4]=s[8:]
        d[p:p+8]=s[:5]+pack('>H',layer-seq)+b'\xff'
        d[index(e):index(e)+2]=pack('>H',p-seq)
    for row,offset in ((0xade100,0),(0xade280,3)):
        for k,event in enumerate(d[0x16400:0x16440]):
            action=2 if k in (8,10,11,16,20,21,32,35,48) else 1 if k in (5,6,9,19,30,31,34,36) else 0
            d[row+k]=15 if event==15 else events[offset+action]

if __name__=='__main__':
    build(Path(sys.argv[1]))
