from army_source import get
from struct import pack
from pathlib import Path
from collections import Counter,defaultdict
b=bytes(0x600000)+Path('../f2000.seg').read_bytes()
buf=bytearray(4096)
def words(*v):return pack('>'+len(v)*'I',*v)
def alloc(data):
 a=0x807c2000+len(buf);buf.extend(data);return a
def fit(v):
 k,x,y,z,n,m,h,material,group=v
 s=-1 if k%2 else 1
 j=[1,17,13,2,18,14,2,19,15,2,2,2,3,2,2,9,5,10,6,11,7][k]
 l=.365
 if k in (1,2,4,5,7,8):
  u=-(0 if k<4 else 172 if k<7 else 346)-x*(.35 if k<4 else .39)
  # Shin joints 4 and 5 belong to legs 1 and 2 respectively.
  r=(-s if k in (4,5) else s)*36+z*l
 elif k>=15:
  u=168-(0 if k<17 else 100 if k<19 else 202)-x*l;r=s*70+z*l
 elif k>=13:u=170-x*.12;r=s*x*.42+z*.2
 else:u=[0,0,0,16,0,0,83,0,0,126,136,198,205][k]+x*l;r=z*l
 f=y*l
 # The pelvis is authored facing the opposite local Z direction.
 if k==0:r=-r
 shade=(.86+.25*(n if k in (0,3,6,9,10,11,12) else -n)/127+.22*m/127+.16*h/127)
 if i!=2 and (k in (0,7,8) or k==12 and x>160):shade*=.74
 rgb=tuple(max(8,min(255,round(a*shade))) for a in (material if i==2 or i==3 and group in (2,5) else color))
 return j,u,f,r,rgb
def convert(v,j):
 _,u,f,r,c=v
 if j<4:p=(u-[0,0,82,208][j],f,r)
 elif j<12:p=(168-u-[0,0,100,202][j%4],(70 if j<8 else -70)-r,-f)
 else:
  r-=36 if j<16 else -36
  p=(f,-u-346,r) if j%4==3 else (-u-(172 if j%4==2 else 0),-f,r)
 return pack('>hhhHhhBBBB',*map(round,p),0,0,0,*c,255)
def mesh(j):
 ts=groups[j][:]
 if not ts:return 0
 dl=words(0xe7000000,0,0xb6000000,0x23000,0xfcffffff,0xfffe793c)
 while ts:
  cache={};ix=[]
  while ts:
   t=max(ts,key=lambda t:sum(v in cache for v in t))
   if len(set(t)|cache.keys())>16:break
   ts.remove(t)
   a,b,c=[cache.setdefault(v,len(cache)) for v in t];ix.extend((0xbf000000,10*((a<<16)|(b<<8)|c)))
  dl+=words(0x04000000|(len(cache)-1)<<20|len(cache)*16,alloc(b''.join(cache)),*ix)
 return alloc(dl+words(0xb7000000,0x22000,0xb8000000,0))
for i,(addr,color) in enumerate(zip((0x75df00,0x73e3c0,0x7460c0,0x736dc0),[(87,193,65),(65,136,246),(180,185,196),(237,177,98)])):
 groups=defaultdict(list)
 for t in get(b,addr,True):
  vs=list(map(fit,t));j=Counter(v[0] for v in vs).most_common(1)[0][0]
  # Hip-to-shin skirt folds bend about the thigh, never the knee.
  if j in (14,18) and any(v[0]==1 for v in vs):j-=1
  groups[j].append(tuple(convert(v,j) for v in vs))
 geo=bytearray(words(0x1d000000,0x4000,0x04000000))
 def node(j,x=0,y=0,z=0):
  geo.extend(pack('>BBhhhI',19,1,x,y,z,mesh(j)))
  if j not in (3,7,11,15,19):geo.extend(words(0x04000000))
 def close(n):geo.extend(words(*([0x05000000]*n)))
 node(0);node(1,0,148);node(2,82);node(3,126)
 for j,s in [(4,1),(8,-1)]:
  node(j,86,0,70*s);node(j+1);node(j+2,100);node(j+3,102);close(3)
 close(1)
 for j,s in [(12,1),(16,-1)]:
  node(j,0,0,36*s);node(j+1);node(j+2,172);node(j+3,174);close(3)
 close(3);geo+=words(0x03000000)
 buf[i*512:i*512+len(geo)]=geo
 for k in range(256):
  x=abs(k%16-7.5);y=k//16;c=0
  if (2<=y<=6 and x<=(6 if i==1 else 3+y*.6)) or (y==7) or (8<=y<14 and x<6-.35*(y-8)):
   r,g,h=[round(a*(.65 if y==7 or x>4 else 1))>>3 for a in color];c=r<<11|g<<6|h<<1|1
   if i==2:
    r,g,h=(4,13,6) if y<7 else (11,6,3) if x>3 else (30,20,17)
    c=r<<11|g<<6|h<<1|1
   if y in (8,9) and 1<x<4:c=0x841
   if y in (4,5) and x<1:c=0xffc1
  off=2048+i*512+k*2;buf[off:off+2]=pack('>H',c)
 print(i,len(buf))
Path('army.bin').write_bytes(buf)
