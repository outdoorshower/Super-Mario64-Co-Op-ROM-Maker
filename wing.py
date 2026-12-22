"""Private vehicle bank converter for the supplied US revision 1 cartridge."""
from pathlib import Path
from struct import pack,pack_into,unpack_from
import sys
def mio(src,expected=0x19df0):
    tag,size,copy,raw=unpack_from('>4sIII',src)
    assert tag==b'MIO0' and size==expected
    data=bytearray()
    for i in range(size):
        if src[16+i//8] & (128>>(i%8)):
            data.append(src[raw]);raw+=1
        else:
            token=unpack_from('>H',src,copy)[0];copy+=2
            for _ in range((token>>12)+3):
                data.append(data[-1-(token&4095)])
        if len(data)==size:return data
    raise ValueError('incomplete bank')
src=mio(Path(sys.argv[1]).read_bytes()[0x899870:])
import math as m
# US 1.1 segment 03 offsets per Starship ast_arwing.yaml. Bake the neutral
# flight pose and translate F3DEX triangle batches to the 16-slot Fast3D cache.
base=0x80780000
bank=bytearray(16)
dl=bytearray()
def add(data):
    a=base+len(bank)
    bank.extend(data)
    return a
def emit(a,b):
    dl.extend(pack('>II',a,b))
def read(fmt,a):
    return unpack_from('>'+fmt,src,a&0xffffff)
def identity(v):return v
def render(a,transform,laser=False):
    points={}
    verts=[]
    tris=[]
    def flush():
        if not verts:return
        data=b''.join(points[k] for k in verts)
        emit(0x04000000|(len(verts)-1)<<20|len(data),add(data))
        for tri in tris:
            i,j,k=[verts.index(x)*10 for x in tri]
            emit(0xbf000000,(i<<16)|(j<<8)|k)
        verts.clear()
        tris.clear()
    while True:
        word,arg=read('II',a)
        a+=8
        op=word>>24
        if op in (0xb1,0xbf):
            for t in ((word,arg) if op==0xb1 else (arg,)):
                tri=[(t>>s&255)//2 for s in (16,8,0)]
                if len(set(verts+tri))>16:flush()
                verts.extend(k for k in tri if k not in verts)
                tris.append(tri)
            continue
        flush()
        if op==0xb8:break
        if op==4:
            for i in range((word>>10)&63):
                x,y,z,_,u,v,nx,ny,nz,_=read('hhhHhhbbbB',arg+i*16)
                X,Y,Z=transform((x,y,z))
                lum=min(255,215+round((transform((nx,ny,nz))[1]-transform((0,0,0))[1])*.32))
                if laser:lum=255
                points[i+((word>>17)&127)]=pack('>hhhHhhBBBB',round(X*2.0),round(42+Y*2.0),round(Z*2.0),0,u,v,lum,lum,lum,255)
        else:
            assert op in (0xfd,0xf5,0xe6,0xf3,0xe7,0xf2,0xe8),hex(op)
            if op==0xfd:
                assert word==0xfd100000
                if arg not in textures:textures[arg]=add(src[arg&0xffffff:(arg&0xffffff)+2048])
                arg=textures[arg]
            emit(word,arg)
textures={}
limbs=read('18I',0x16610)
_,_,angles,keys=read('HHII',0x15af4)
def visit(addr,parent):
    if not addr:return
    ix=limbs.index(addr)+1
    mesh,dx,dy,dz,side,child=read('Ifff8xII',addr)
    rot=[read('H',angles+2*j)[0]*m.tau/65536 for j in read('6H',keys+12*ix)[1::2]]
    def transform(v):
        x,y,z=v
        for axis,t in enumerate(rot):
            s,c=m.sin(t),m.cos(t)
            if axis==0:y,z=y*c-z*s,z*c+y*s
            if axis==1:z,x=z*c-x*s,x*c+z*s
            if axis==2:x,y=x*c-y*s,y*c+x*s
        return parent((x+dx,y+dy,z+dz))
    if mesh:
        print(hex(mesh),tuple(round(v) for v in transform((0,0,0))),tuple(round(v) for v in transform((80,0,0))))
        render(mesh,transform)
    visit(child,transform)
    visit(side,parent)
emit(0xe7000000,0)
emit(0xb6000000,0x23000)
emit(0xbb000001,0xffffffff)
emit(0xfc127e24,0xfffff9fc)
visit(limbs[0],identity)
emit(0xe7000000,0)
emit(0xbb000000,0)
emit(0xfcffffff,0xfffe793c)
emit(0xb7000000,0x22000)
emit(0xb8000000,0)
pack_into('>I',bank,0,add(dl))
# Common segment, US rev 1. The shot origin is already above the plane.
src=mio(Path(sys.argv[1]).read_bytes()[0x873cb0:],0x32c10)
textures={}
for index,mesh in enumerate((0x101aed0,0x101ad20)):
    dl.clear()
    emit(0xe7000000,0)
    emit(0xb6000000,0x23000)
    emit(0xbb000001,0xffffffff)
    emit(0xfc127e24,0xfffff9fc)
    for side in (-1,1):
        render(mesh,lambda v:(v[0]+side*15,v[1]-21,-v[2]*1.15),True)
    emit(0xe7000000,0)
    emit(0xbb000000,0)
    emit(0xfcffffff,0xfffe793c)
    emit(0xb7000000,0x22000)
    emit(0xb8000000,0)
    address=add(dl)
    node=base+len(bank)
    pack_into('>I',bank,4+4*index,add(pack('>8I',0x001b0101,node,node,0,0,address,0,0)))
assert len(bank)<0x10000
Path("wing.bin").write_bytes(bank)
