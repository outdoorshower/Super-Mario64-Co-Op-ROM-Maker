"""Fit two outward-reading JESU wordmarks inside the old jersey crest bank."""
from struct import pack

# Rectangles in a four-by-seven varsity alphabet, measured from the top left.
LETTERS = {
    'J': [(0,0,4,1),(2,1,3.3,6),(0,5,1.2,6),(0,6,3.3,7)],
    'E': [(0,0,1.25,7),(1.25,0,4,1),(1.25,3,3.7,4),(1.25,6,4,7)],
    'S': [(0,0,4,1),(0,1,1.25,3),(0,3,4,4),(2.75,4,4,6),(0,6,4,7)],
    'U': [(0,0,1.25,6),(2.75,0,4,6),(0,6,4,7)],
}


def install(d):
    start=0xA80000
    mesh=bytearray()
    draw=bytearray()
    def cmd(a,b):
        draw.extend(pack('>II',a,b))

    for face in (1,-1):
        for i,letter in enumerate('JESU'):
            for l,t,r,b in LETTERS[letter]:
                cmd(0x04300040,0x805E67B0+len(mesh))
                for u,v in ((l,t),(r,t),(r,b),(l,b)):
                    x=face*round((5*i+u-9.5)*7.0)
                    y=round(145-10*v)
                    # Follow the octagonal chest and taper below its widest ring.
                    depth=71-.215*abs(x)-max(0,101-y)*.10
                    mesh.extend(pack('>hhhHhhBBBB',y,face*round(depth),x,0,0,0,
                                     255,254,242,255))
                cmd(0xBF000000,0x000A14)
                cmd(0xBF000000,0x00141E)
    cmd(0xB7000000,0x22000)
    cmd(0xB8000000,0)
    # Keep every later limb and the right-hand ball attachment at its old address.
    assert d[start+0x7940:start+0x7948]==pack('>II',0x04D000E0,0x805E67B0)
    assert d[start+0x8298:start+0x82a0]==pack('>II',0xB8000000,0)
    assert len(mesh)<=0x7390-0x67b0 and len(draw)<=0x82a0-0x7940
    d[start+0x67b0:start+0x7390]=mesh.ljust(0x7390-0x67b0,b'\0')
    d[start+0x7940:start+0x82a0]=draw.ljust(0x82a0-0x7940,b'\0')
