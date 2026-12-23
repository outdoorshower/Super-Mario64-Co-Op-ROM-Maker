"""Upgrade an older family bank without requiring another mesh conversion."""
import struct

def fit(data):
    def ptr(offset):
        address=struct.unpack_from(">I",data,offset)[0]-0x80610000
        assert 0<=address<len(data)
        return address
    # Visit only the head's material groups. The orange source uses the
    # same per-vertex shading factor in each RGB channel.
    p=ptr(0xc44)
    while data[p]==6:
        q=ptr(p+4)
        while data[q]!=0xb8:
            if data[q]==4:
                src=ptr(q+4)
                for k in range(src+12,src+16*(1+(data[q+1]>>4)),16):
                    r,g,b=data[k:k+3]
                    if r>=115 and abs(g-r*78/202)<1.1 and abs(b-r*32/202)<1.1:
                        data[k:k+3]=bytes(min(255,round((r+.5)*v/202)) for v in (224,135,57))
            q+=8
        p+=8
    for p in range(1024,1536,2):
        c=struct.unpack_from(">H",data,p)[0]
        r,g,b=c>>11,(c>>6)&31,(c>>1)&31
        if c&1 and r>15 and abs(g-r*78/202)<2 and abs(b-r*32/202)<2:
            struct.pack_into(">H",data,p,(min(31,round(r*224/202))<<11)|(round(r*135/202)<<6)|(round(r*57/202)<<1)|1)
