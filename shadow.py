"""Fit the owner's DS Shadow DAE to our joint tree. Input is a local export folder."""
import sys,struct,math
from pathlib import Path
from struct import pack,pack_into
from PIL import Image
import robot_mesh as gfx
from flight_model import words
gfx.BASE=0x80602000
bank=gfx.bank=bytearray(1024)
store=gfx.store
folder=Path(sys.argv[1])
import numpy as np,xml.etree.ElementTree as ET
root=ET.parse(folder/"shadow_S.dae")
def a(key,n):return np.fromstring(root.find('.//*[@id="'+key+'-array"]').text,sep=' ').reshape(-1,n)
p=a('positions',3);uv=a('texcoords',2);color=a('colors',3)
j=np.fromstring(root.find('.//{*}v').text,sep=' ',dtype=int)[::2]
def texture(image):
    q = image.resize((64, 64), Image.Resampling.LANCZOS).quantize(16)
    pal = np.array(q.getpalette()).reshape(-1, 3)[:16].astype(np.uint16) >> 3
    r, g, b = pal.T
    ptr = store(((r << 11) | (g << 6) | (b << 1) | 1).astype(">u2").tobytes())
    x = np.array(q).ravel()
    pixels = store((x[::2] * 16 + x[1::2]).tobytes())
    return words(
        0xE7000000,
        0,
        0xB6000000,
        0x23000,
        0xBA000E02,
        0x8000,
        0xBB000001,
        0xFFFFFFFF,
        0xFC127E24,
        0xFFFFF9FC,
        0xFD100000,
        ptr,
        0xE8000000,
        0,
        0xF5000100,
        0x07000000,
        0xE6000000,
        0,
        0xF0000000,
        0x0703C000,
        0xE7000000,
        0,
        0xFD500000,
        pixels,
        0xF5500000,
        0x07000000,
        0xE6000000,
        0,
        0xF3000000,
        0x073FF200,
        0xE7000000,
        0,
        0xF5400800,
        0x98260,
        0xF2000000,
        (63 << 14) | (63 << 2),
    )


tex=[texture(Image.open(folder/f).convert("RGB")) for f in ['DS_face_S_0.png','Shadow_Col_s.png']]
groups={}
for e in root.findall('.//{*}polylist'):
 for face in np.fromstring(e.find('{*}p').text,sep=' ',dtype=int).reshape(-1,3):
  b=np.bincount(j[face]).argmax()
  if b in [4,5,7,8]:continue # alternate hand shapes
  s=1 if p[face,0].mean()>0 else -1
  if b in (3,6,20,24):key='hand',s
  elif b in (17,18,21,22):key='upper',s
  elif b in (19,23):key='fore',s
  elif b in (14,25):key='thigh',s
  elif b in (15,26):key='shin',s
  elif b in (16,27,32,33):key='foot',1 if b in (27,33) else -1
  elif b in (13,29,31):key=('face' if e.get('material')=='material0' else 'head'),0
  else:key='torso',0
  groups.setdefault(key,[]).append([(int(k),int(k)) for k in face])
scale=32
def part(name,pivot,s=0):
 faces=groups[name,s].copy()
 dl=bytearray(tex[0 if name=='face' else 1])
 while faces:
    cache={}
    tri=bytearray()
    while faces:
        f=max(faces,key=lambda f:sum(k in cache for k in f))
        if len(set(f).union(cache))>16:break
        faces.remove(f)
        a,b,c=(10*cache.setdefault(k,len(cache)) for k in f)
        tri+=words(0xbf000000,a<<16|b<<8|c)
    verts=bytearray()
    for a,t in cache:
        x,y,z=p[a]-pivot
        if name in ('fore','hand','upper'):v=(s*x,-s*y,-z)
        elif name in ('thigh','shin'):v=(-y,-z,x)
        elif name=='foot':v=(z,-y,x)
        else:v=(y,z,x)
        u,w=uv[t]
        col=np.clip(100+155*color[a],0,255).astype(int)
        verts+=pack('>hhhHhhBBBB',*np.rint(np.array(v)*scale).astype(int),0,round(u*2048-16),round((1-w)*2048-16),*col,255)
    dl+=words(0x04000000|(len(cache)-1)<<20|len(verts),store(verts))+tri
 dl+=words(0xe7000000,0,0xba000e02,0,0xbb000000,0xffffffff,0xfcffffff,0xfffe793c,0xb7000000,0x22000,0xb8000000,0)
 return store(dl)
def oval(r,c):
 a=np.arange(48)*2.399963;z=(np.arange(48)+.5)/24-1;w=np.sqrt(1-z*z)
 v=np.stack([w*np.cos(a),w*np.sin(a),z],axis=1)
 from scipy.spatial import ConvexHull
 return gfx.mesh(v*r,ConvexHull(v).simplices,np.clip(np.outer(.84+.27*v[:,1],c),0,255))
joint=oval([13]*3,[38,35,43])
geo=bytearray(words(0x1d000000,0x4000,0x04000000))
def node(x=0,y=0,z=0,m=0,child=True):
 geo.extend(struct.pack('>BBhhhI',19,1,round(x),round(y),round(z),m))
 if child:geo.extend(words(0x04000000))
def close(n):geo.extend(words(*([0x05000000]*n)))
node();node(0,30);node(m=part('torso',(0,6.65,0)))
node(88,0,0,gfx.group(part('head',(0,9.4,0)),part('face',(0,9.4,0))),False)
for s in (1,-1):
 node(71,0,s*28);node(m=gfx.group(joint,part('upper',(.88*s,8.87,0),s)))
 node(45,0,0,gfx.group(joint,part('fore',(2.28*s,8.87,0),s)))
 node(68,0,0,part('hand',(4.4*s,8.87,0),s),False);close(3)
close(1)
for s in (1,-1):
 node(0,0,s*20);node(m=part('thigh',(.625*s,6.65,0),s))
 node(64,0,0,gfx.group(joint,part('shin',(.625*s,4.65,0),s)))
 node(79,0,0,part('foot',(.625*s,2.18,0),s),False);close(3)
close(3);geo+=words(0x03000000)
assert len(geo)<0x180
bank[:len(geo)]=geo
ball=gfx.group(oval([196]*3,[43,39,48]),oval([71,205,205],[235,18,33]))
bank[384:412]=words(0x1d000000,0x4000,0x04000000,0x15010000,ball,0x05000000,0x03000000)
# Profile, using the supplied face texture and a red quill stripe.
icon=Image.new("RGBA",(64,64))
from PIL import ImageDraw
pen=ImageDraw.Draw(icon)
pen.polygon([(49,20),(35,1),(24,9),(3,5),(12,20),(0,26),(10,32),(2,49),(19,47),(17,60),(36,55),(55,39)],fill='#25232e')
pen.line([(44,19),(28,15),(9,9)],fill='#ee1521',width=6)
pen.line([(34,29),(18,34),(8,44)],fill='#ed1321',width=5)
patch=Image.open(folder/'DS_face_S_0.png').convert('RGB').transpose(Image.Transpose.FLIP_LEFT_RIGHT).resize((39,44))
mask=Image.new('L',patch.size)
ImageDraw.Draw(mask).ellipse((0,0,38,43),fill=255)
icon.paste(patch,(23,16),mask)
pen.ellipse((56,40,63,46),fill='black')
for k,(r,g,b,a) in enumerate(icon.resize((16,16)).getdata()):
 pack_into('>H',bank,512+2*k,(r>>3)<<11|(g>>3)<<6|(b>>3)<<1|1 if a>112 else 0)
# Construct animated-part nodes ahead of time, outside the level geometry pool.
# Depth-first order matches the shared animation indices.
parents=[-1,0,1,2,2,4,5,6,2,8,9,10,1,12,13,14,1,16,17,18]
def addr(i):return 0x8060d000+32*i
assert len(bank)<=0xb000
bank.extend(bytes(0xb000-len(bank)))
offsets=[i for i in range(0,len(geo),4) if geo[i:i+2]==b'\x13\x01']
assert len(offsets)==20
for i,k in enumerate(offsets):
 parent=parents[i]
 siblings=[a for a in range(20) if parents[a]==parent]
 pos=siblings.index(i)
 child=addr(parents.index(i)) if i in parents else 0
 x,y,z,dl=struct.unpack_from('>hhhI',geo,k+2)
 bank.extend(pack('>6IhhhH',0x190101,addr(siblings[pos-1]),addr(siblings[(pos+1)%len(siblings)]),addr(parent) if i else 0,child,dl,x,y,z,0))
assert len(bank)<=0xe000
Path('shadow.bin').write_bytes(bank)
