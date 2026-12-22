"""Convert the US cartridge's 13 material groups from a local big-endian
main-menu RAM capture into a quarter-scale 20-joint character."""
import sys,math
from pathlib import Path
from struct import pack,unpack_from
from collections import defaultdict,Counter
b=Path(sys.argv[1]).read_bytes()
base=0x807a0000
buf=bytearray(0x400)
def w(a):return unpack_from('>I',b,a)[0]
def addr(a):return w(a)&0x7fffff
def alloc(data):
    a=base+len(buf);buf.extend(data);return a
def words(*v):return pack('>'+len(v)*'I',*v)
start=b.find(words(0xff000000,0,13,64,264,464,776))
assert start>=0 and w(start+0x70)==0xda380003
groups=defaultdict(list)
images=[]
# Source Y is down, minus Z faces forward. Bind each seam to the
# dominant joint, retaining the relative offsets of adjacent joints.
origins=[(0,0,0),(0,-20,0),(0,-20,0),(35,-16,0),(35,-76,0),(35,18,0),(35,28,0),(0,-85,0),(-35,-16,0),(-35,-76,0),(-35,18,0),(-35,28,0),(-17,68,0),(-17,-32,0),(-17,155,0),(17,68,0),(17,-32,0),(17,155,0)]
slots=[1,2,2,6,5,7,7,3,10,9,11,11,18,17,19,14,13,15]
def fit(vertex,joint):
    bone,x,y,z,u,v=vertex
    a,c,d=origins[bone]
    ref=slots.index(joint)
    X,Y,Z=origins[ref]
    if joint in (7,11):Y=40
    if joint in (15,19):Y=172
    if joint in (13,17):Y=0
    if joint in (14,18):Y=78
    x,y,z=x+a-X,y+c-Y,z+d-Z
    if joint in (1,2,3):p=(-y,-z,x)
    elif joint in (13,14,17,18):p=(y*1.12 if joint in (13,17) else y,z,x)
    elif joint in (15,19):p=(-z,y,x)
    else:p=(y,-x,z)
    if joint==3:p=(-1.1*y-.27*z,.27*y-1.1*z,x*1.13)
    return pack('>hhhHhhBBBB',*(round(t*1.72) for t in p),0,u,v,255,255,255,255)
for k in range(13):
    p=start+w(start+12+4*k)+48
    tex=addr(addr(p-16)+4)
    wid,h=unpack_from('>HH',b,tex+56)
    pal,img=addr(tex+88),addr(tex+92)
    assert wid in (32,64) and h in (32,64)
    images.append((wid,h,alloc(b[pal:pal+32]),alloc(b[img:img+wid*h//2])))
    cache={}
    while b[p]!=223:
        a,c=w(p),w(p+4);p+=8;op=a>>24
        if op==218:bone=(c&0xffffff)//64
        elif op==1:
            n=(a>>12)&255
            for j in range(n):
                x,y,z,_,u,v=unpack_from('>hhhHhh',b,(c&0xffffff)+j*16)
                cache[(a&255)//2-n+j]=(bone,x,y,z,u,v)
        elif op==2:
            key=(a&65535)//2
            cache[key]=cache[key][:4]+unpack_from('>hh',b,p-4)
        elif op in (5,6):
            for t in ([a,c] if op==6 else [a]):
                tri=[cache[(t>>r&255)//2] for r in (16,8,0)]
                joint=Counter(slots[v[0]] for v in tri).most_common(1)[0][0]
                groups[joint,k].append(tri)
        else:raise ValueError(hex(a))
def mesh(joint):
    dl=bytearray()
    for k,(wid,h,pal,tex) in enumerate(images):
        tris=groups[joint,k]
        if not tris:continue
        dl+=words(0xe7000000,0,0xb6000000,0x23000,0xba000e02,0x8000,0xbb000001,0xffffffff,0xfc127e24,0xfffff9fc,
                  0xfd100000,pal,0xe8000000,0,0xf5000100,0x07000000,0xe6000000,0,0xf0000000,0x0703c000,0xe7000000,0,
                  0xfd500000,tex,0xf5500000,0x07000000,0xe6000000,0,0xf3000000,0x07000000|((wid*h//4-1)<<12)|(32768//wid),
                  0xe7000000,0,0xf5400000|(wid//16<<9),0x98000|(int(math.log2(wid))<<4),0xf2000000,((wid-1)<<14)|((h-1)<<2))
        for i in range(0,len(tris),5):
            vs=[fit(v,joint) for tri in tris[i:i+5] for v in tri]
            dl+=words(0x04000000|(len(vs)-1)<<20|len(vs)*16,alloc(b''.join(vs)))
            for j in range(0,len(vs),3):dl+=words(0xbf000000,10*((j<<16)|((j+1)<<8)|(j+2)))
    if not dl:return 0
    return alloc(dl+words(0xe7000000,0,0xba000e02,0,0xbb000000,0,0xfcffffff,0xfffe793c,0xb7000000,0x22000,0xb8000000,0))
geo=bytearray(words(0x1d000000,0x4000,0x04000000))
def node(j,x=0,y=0,z=0):
    geo.extend(pack('>BBhhhI',19,1,x,y,z,mesh(j)))
    if j not in (3,7,11,15,19):geo.extend(words(0x04000000))
def close(n):geo.extend(words(*([0x05000000]*n)))
node(0);node(1,0,116);node(2,34);node(3,112)
for j,s in [(4,1),(8,-1)]:
    node(j,96,0,60*s);node(j+1);node(j+2,103);node(j+3,96);close(3)
close(1)
for j,s in [(12,1),(16,-1)]:
    node(j,0,0,29*s);node(j+1);node(j+2,134);node(j+3,162);close(3)
close(3);geo+=words(0x03000000)
assert len(geo)<512 and len(buf)<0x10000
buf[:len(geo)]=geo
# Small mask silhouette in the HUD's native RGBA5551 format.
for i in range(256):
    x=abs(i%16-7.5);y=i//16
    c=0
    if (x/(6.9-.18*max(0,y-8)))**2+((y-7.5)/7.6)**2<1:
        c=0xe08b if (x+2*y)%5>1 else 0x9007
        if 1<=x<=5.7 and 6.6-x*.65<y<11.8-x*.65:c=0x841
        if 1.5<x<5.6 and 7.6-x*.65<y<10.9-x*.65:c=0xffff
    buf[512+2*i:514+2*i]=pack('>H',c)
Path('silk.bin').write_bytes(buf)
print(len(buf),sum(map(len,groups.values())))
