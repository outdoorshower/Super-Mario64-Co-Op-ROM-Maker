"""Rebase selected actor banks from the supplied image for Castle Grounds."""
from struct import unpack_from,pack,pack_into

def expand(image,start):
    d=memoryview(image)[start:]
    assert bytes(d[:4])==b'MIO0'
    n,a,b=unpack_from('>III',d,4)
    out=bytearray()
    i=0
    while len(out)<n:
        if d[16+i//8]&(128>>(i%8)):
            out.append(d[b]);b+=1
        else:
            z=d[a]*256+d[a+1];a+=2
            for _ in range((z>>12)+3):out.append(out[-1-(z&4095)])
        i+=1
    assert len(out)==n
    return out

def install(d):
    # Segment 11 is unused on the castle grounds. Its graph pool lives
    # outside the course heap so the original level loads without changes.
    bank=0xd43000
    art=bytearray(0x18400)
    script=bytearray(0x100)
    models=[]
    # Original actor code runs with local animation tables, leaving other courses intact.
    for index,(src,size,geo,length,model,bhv,anim) in enumerate([
        (0x1c4230,0x113a0,0x1d7ea4,0x144,104,0x4580,0x11364),
        (0x1e7ee0,0x15070,0x1f1ec4,0x33c,96,0x2b5c,0x15064),
        (0x1b9cc0,0x7df0,0x1c3db0,0x284,105,0x5468,0x7de0)
    ]):
        base=len(art)
        def relocate(buf):
            for i in range(0,len(buf),4):
                addr=unpack_from('>I',buf,i)[0]
                if len(buf)==size and i%8==0 and addr in (0x6000000,0x6010000):continue
                if 0x6000000<=addr<0x6000000+size and not addr&3:
                    pack_into('>I',buf,i,0x5000000+base+addr)
            return buf
        art+=relocate(expand(d,src)[:size])
        code=d[0x219e00+bhv:0x219e00+bhv+0x80]
        at=code.index(pack('>I',0x6000000+anim))
        pack_into('>I',code,at,0xb000000+base+anim)
        offset=0x18000+256*index
        art[offset:offset+128]=code
        models.append((model,0xb000000+len(script)))
        script+=relocate(d[geo:geo+length])
        if not index:
            models.append((191,0xb000000+len(script)))
            script+=relocate(d[0x1d7d60:0x1d7ea4])
    for i,(model,geo) in enumerate(models):
        pack_into('>II',script,i*8,model,geo)
    assert len(script)<0x18000 and len(art)==0x46600
    art[:len(script)]=script
    assert not any(d[bank:bank+len(art)])
    d[bank:bank+len(art)]=art
