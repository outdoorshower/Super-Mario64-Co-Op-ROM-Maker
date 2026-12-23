"""Install four original nonverbal vocal effects on Shadow's alternate only."""
from pathlib import Path
from struct import pack,unpack_from,pack_into
import sys

def build(path):
    import wave
    with wave.open(path) as src:
        assert (src.getframerate(),src.getnchannels(),src.getsampwidth())==(16000,1,2)
        out=bytearray()
        for start,end in ((5880,6160),(3580,3930),(160,560),(5430,5860)):
            src.setpos(start*16)
            n=(end-start)*16
            values=unpack_from('<%dh'%n,src.readframes(n))
            gain=22500/max(map(abs,values))
            data=bytearray()
            for k in range(0,n,16):
                block=[round(gain*x) for x in values[k:k+16]]
                shift=(max(map(abs,block))//7).bit_length()
                data.append(shift << 4)
                codes=[max(-8,min(7,round(x/(1<<shift))))&15 for x in block]
                data.extend(a*16+b for a,b in zip(codes[::2],codes[1::2]))
            out+=pack('>I',len(data))+data
        Path('darkvoice.bin').write_bytes(out)

def install(d):
    data=Path('darkvoice.bin').read_bytes()
    base,seq=0x580e50,0x7b0980
    ptr=lambda p:base+unpack_from('>I',d,p)[0]
    # Share the identical single-predictor book; reclaimed headers stay in-bank.
    for j,(old,inst) in enumerate(zip((0,2,5,6),(13,16,17,18))):
        original=ptr(ptr(base+4+4*old)+16)
        w=ptr(original+12)
        assert d[w:w+40]==d[0x581050:0x581078]==pack('>II',2,1)+bytes(32)
        pack_into('>I',d,original+12,0x581050-base)
        size=unpack_from('>I',data)[0]
        wave,data=data[4:4+size],data[4+size:]
        dest=0xcf0000+8192*j
        assert 0<size<=8192 and len(wave)==size and not any(d[dest:dest+8192])
        assert size%9==0 and all(not (b&15) and b<=0xc0 for b in wave[::9])
        d[dest:dest+size]=wave
        pack_into('>10I',d,w,0,dest-0x5936a0,w+24-base,0x581050-base,size,0,0,size//9*16,0,0)
        v=ptr(base+4+4*inst)
        assert not d[v+1] and not any(d[v+8:v+16])
        d[v+1]=39
        pack_into('>If',d,v+8,w-base,(.60,.55,.57,.53)[j])
    assert not data
    # Native audio request filter at 8031eb30 checks the bank two count.
    assert d[0xee1e6]==64
    d[0xee1e6]=68
    # Extend the event table by eight bytes. Pack equivalent layers together.
    def event(i,p,bank,inst,layer):
        pack_into('>H',d,seq+0xbb4+i*2,p-seq)
        pack_into('>5BHB',d,p,198,bank,193,inst,144,layer-seq,255)
    assert d[0x7b15b4:0x7b15bc]==bytes.fromhex('c608c100900c3cff')
    for j,inst in enumerate((1,4,10,11)):
        event(46+j,0x7b17f4+8*j,10,inst,0x7b181c)
    event(2,0x7b1814,8,0,0x7b15bc)
    d[0x7b181c:0x7b1820]=bytes.fromhex('5b647fff')
    for j,(inst,layer) in enumerate(((16,0x7b176b),(17,0x7b176b),(18,0x7b18b5),(13,0x7b1777),(16,0x7b1777))):
        event((56,57,58,64,65)[j],0x7b188d+8*j,8 if j==2 else 10,inst,layer)
    d[0x7b18b5:0x7b18b9]=bytes.fromhex('5d2073ff')
    for j,(inst,layer) in enumerate(((23,0x7b177b),(9,0x7b181c),(23,0x7b1820),(17,0x7b1777),(18,0x7b1777))):
        event((61,62,63,66,67)[j],0x7b18db+8*j,10,inst,layer)
    # Reuse the remaining four bytes after the greeting layer.
    d[0x7b1820:0x7b1824]=bytes.fromhex('655560ff')
    # Only translate slot six while its Down alternate is active.
    assert not any(d[0x9775a0:0x9775c0]) and not any(d[0xade580:0xade600])
    pack_into('>I',d,0x1648c,0x081f9d68)
    pack_into('>8I',d,0x9775a0,0x240a0006,0x150affe2,0x3c0a8072,0x914af486,
              0x1140ffd3,0,0x081f9d40,0x2408001b)
    # Roster slot 26 uses Lia vocal cues; Shadow moves to virtual row 27.
    d[0xade580:0xade5c0]=d[0xade200:0xade240]
    for k,e in enumerate(d[0xade080:0xade0c0]):
        d[0xade5c0+k]=15 if e==15 else 66 if k in (8,10,11,16,20,21,32,35,48) else 65 if k in (5,6,9,19,30,31,34,36) else 67 if k in (2,3,4,12,17,34) else 64
if __name__=='__main__':build(sys.argv[1])
