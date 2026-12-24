"""Install six public domain baby voice clips on character 26 only.
Build with python3 baby_voice.py <directory of source recordings>.
"""
from pathlib import Path
from struct import pack,pack_into,unpack_from
import subprocess,sys,math

# Original recordings. Stephan's Commons files are public domain. BigSoundBank
# identifies all three recordings as CC0 on the corresponding sound pages.
SOURCES = (
 ('Gabbling_baby_2_months_old.ogg','https://commons.wikimedia.org/wiki/File:Gabbling_baby_2_months_old.ogg'),
 ('Baby_5_months_old_gabbling_laughing_practising_voice.ogg','https://commons.wikimedia.org/wiki/File:Baby_5_months_old_gabbling_laughing_practising_voice.ogg'),
 ('0231.mp3','https://bigsoundbank.com/baby-amused-1-s0231.html'),
 ('0233.mp3','https://bigsoundbank.com/crying-baby-s0233.html'),
 ('0883.mp3','https://bigsoundbank.com/two-months-baby-crying-s0883.html'))
CUTS=((0,2380,2880),(1,2660,3130),(1,5520,6100),(2,2700,3200),
      (3,2180,3070),(4,11200,11910))
BOOKS=(0x5812e0,0x5815a0,0x581820,0x5818e0,0x581ba0,0x581c20)
INST=(3,19,20,23,0,2)
def build(folder,sources=SOURCES,cuts=CUTS,output="babyvoice.bin"):
    data=bytearray()
    for i,start,end in cuts:
        f=Path(folder)/sources[i][0]
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-ac','1','-ar','16000',
             '-af','highpass=f=140','-f','s16le','-'])
        n=(end-start)*16
        pcm=unpack_from('<%dh'%n,raw,start*32)
        gain=(17000 if i>=3 else 20500)/max(map(abs,pcm))
        data+=pack('>I',9*(end-start))
        for j in range(0,n,16):
            vals=[round(pcm[k]*gain*min(1,k/140,(n-1-k)/480)) for k in range(j,j+16)]
            shift=max(0,math.ceil(math.log2(max(1,max(map(abs,vals))/7))))
            data.append(shift<<4)
            v=[round(x/(1<<shift))&15 for x in vals]
            data.extend(a*16+b for a,b in zip(v[::2],v[1::2]))
    Path(output).write_bytes(data)

def install(d):
    data=Path('babyvoice.bin').read_bytes()
    base,seq=0x580e50,0x7b0980
    ptr=lambda p:base+unpack_from('>I',d,p)[0]
    index=lambda e:seq+0xbb4+2*e
    addr=lambda e:seq+unpack_from('>H',d,index(e))[0]
    assert d[0xee1e6]==68 and addr(1)==0x7b15c4
    # Deduplicate zero prediction books to make room for six wave headers.
    for j,(w,inst) in enumerate(zip(BOOKS,INST)):
        refs=[k for k in range(base,0x582070,4) if ptr(k)==w]
        assert len(refs)==(3 if j==4 else 1)
        assert d[w:w+40]==d[0x581050:0x581078]==pack('>II',2,1)+bytes(32)
        for k in refs:pack_into('>I',d,k,0x581050-base)
        size=unpack_from('>I',data)[0]
        wave,data=data[4:4+size],data[4+size:]
        dest=0xcf8000+8192*j
        assert 0<size<=8192 and len(wave)==size and size%9==0 and not any(d[dest:dest+8192])
        d[dest:dest+size]=wave
        pack_into('>10I',d,w,0,dest-0x5936a0,w+24-base,0x581050-base,size,0,0,size//9*16,0,0)
        v=ptr(base+4+4*inst)
        high=j>=4
        field=v+(24 if high else 8)
        assert not any(d[field:field+8]) and d[v+1+high]==(127 if high else 0)
        d[v+1+high]=45 if high else 36
        pack_into('>If',d,field,w-base,.5*2**((-9 if high else 4)/12))
    assert not data
    # Compact the existing channel commands without changing their notes.
    # Only the two distinct layers below need local storage.
    old={e:bytes(d[addr(e):addr(e)+8]) for e in (1,31,32,33,35,36,40)}
    assert d[0x7b15bc:0x7b15c0]==d[0x7b1612:0x7b1616]
    pack_into('>H',d,addr(2)+5,0x7b1612-seq)
    p=0x7b1783
    for e,script in old.items():
        layer=seq+unpack_from('>H',script,5)[0]
        if e in (33,40):
            assert d[layer:layer+4]==d[0x7b176b:0x7b176f]
            layer=0x7b176b
        if e==36:
            d[0x7b17eb:0x7b17ef]=d[layer:layer+4]
            layer=0x7b17eb
        pack_into('>H',d,index(e),p-seq)
        d[p:p+8]=script[:5]+pack('>HB',layer-seq,255)
        p+=8
    for j,inst in enumerate(INST):
        pack_into('>H',d,index(68+j),p-seq)
        pack_into('>5BHB',d,p,198,10,193,inst,144,(0x7b17ef if j>=4 else 0x7b1777)-seq,255)
        p+=8
    assert p==0x7b17eb
    d[p+4:p+9]=bytes.fromhex('7080807fff')
    d[0xee1e6]=74
    for k,e in enumerate(d[0xade200:0xade240]):
        j=4 if k in (8,11,20,32,35,48) else 5 if k in (10,16,21) else 2 if k in (5,6,9,19,30,31,34,36) else 3 if k in (2,3,4,12,17,43,44,45) else k%2
        d[0xade580+k]=15 if e==15 else 68+j
if __name__=='__main__':build(sys.argv[1])
