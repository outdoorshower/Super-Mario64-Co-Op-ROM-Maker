"""Rig the supplied multiplayer model on the two children's animation slots."""
from struct import pack_into,unpack_from
def install(d):
    # The free tail of the shared child bank precedes the castle actor.
    base=0x80557a00
    start=0xd3fa00
    assert not any(d[start:start+1536])
    parents=[-1,0,1,2,2,4,5,6,2,8,9,10,1,12,13,14,1,16,17,18]
    offsets=[None,0x1ac4,0x1ad4,0x1b00,0x1b2c,0x1b3c,0x1b4c,0x19b0,
             0x1b70,0x1b80,0x1b90,0x1a28,0x1bbc,0x1bcc,0x1bdc,0x1bec,
             0x1c04,0x1c14,0x1c24,0x1c34]
    def addr(i):return base+32*i
    for i,par in enumerate(parents):
        sib=[k for k in range(20) if parents[k]==par]
        j=sib.index(i)
        child=addr(parents.index(i)) if i in parents else 0
        x=y=z=dl=0
        if i:
            a=0x1279b0+offsets[i]
            assert d[a:a+2]==b'\x13\x01',i
            x,y,z,dl=unpack_from('>hhhI',d,a+2)
        if i==3:x=48
        if i==0:y=-16
        if i==1:y=0
        if i in (3,7,11,15,19):
            ix=(3,7,11,15,19).index(i)
            child=addr(20+ix)
            model=(0x807fd9a0,0x807f98f0,0x807fa458,dl,0x807fb4e8)[ix]
            pack_into('>6IfI',d,start+32*(20+ix),0x1c0101,child,child,addr(i),0,model,1.66 if i==3 else 1.18,0)
            dl=0
        pack_into('>6IhhhH',d,start+32*i,0x190101,addr(sib[j-1]),addr(sib[(j+1)%len(sib)]),addr(par) if i else 0,child,dl,x,y,z,0)
    # Skin 5 uses the spare green Arwing wrapper.
    pack_into('>I',d,0xbcc000+256*26+64+12,0x39cc51ff)
