import os,sys,struct,math
from pathlib import Path
from snow import *
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.chdir(Path(__file__).resolve().parents[1])
import cruiser as c
os.chdir('../winter')
c.base=0x80720000;c.buf=bytearray(0x1000)
palette=[0xff579d,0x20bd44,0xef2014,0x7ad128,0xffd827,0x8e37e8,0xda1423,0xe02231,0x1858ce,0x20bbc5,0xf5a120,0xd73189,0xfdd927,0x13b6e2,0x11a6a4,0xd21b39,0x5ba634,0x307cec,0xafbcc3,0xe1ad65,0x449143,0xeb3232,0x2362af,0xffc60a]
def rgb(n):return (n>>16,n>>8&255,n&255)
def build(ts):
 c.begin()
 while ts:
  cache={};ix=[]
  while ts:
   t=ts[0]
   if len(cache.keys()|set(t))>16:break
   ts.pop(0);ix.append(tuple(cache.setdefault(v,len(cache)) for v in t))
  c.batch(list(cache),ix)
def paint(p,n):
 return c.tint(rgb(p),n)
g.load('w1800')
hull=g.tris(0x3370a8,0x316800)
for i,p in enumerate(palette):
 ts=[]
 for tex,r in hull:
  col=0x273342 if tex in (0x335390,0x334b90) else p
  ts.append([((x*.32,68+y*.30,z*.32),paint(col,.78+y*.002)) for x,y,z,*_ in r])
 build(ts)
 c.hull([(-40,75,-114),(40,75,-114),(40,75,47),(19,83,158),(-19,83,158),(-40,75,47)],[(-35,85,-92),(35,85,-92),(35,85,47),(11,107,118),(-11,107,118),(-35,85,47)],rgb(p))
 c.box(0,89,-28,20,6,56,(35,38,53))
 c.box(0,102,57,15,12,23,rgb(p))
 c.end(i)
c.begin()
for s in (-1,1):
 c.box(36*s,79,-34,3,3,59,(238,243,235))
 c.tube((0,105,66),(0,128,45),4,c.black,4) if s==1 else None
 c.tube((0,128,45),(s*32,128,43),4,c.black,4)
 c.tube((s*20,128,43),(s*34,128,43),5,c.steel,4)
c.end(24)
for i in range(4):
 c.begin()
 for side in (-1,1):
  for j in range(3):
   a=side*(39+j*10+i*3)
   c.tube((a,64,-84-j*14),(a*1.5,73+(j*4+i*3)%17,-116-j*26),3,(193,241,255),3)
 c.end(25+i)
print('Wave',len(c.buf))
for i in range(4):
 col=rgb(palette[20+i])
 for k in range(256):
  x=abs(k%16-7.5);y=k//16;v=0
  if (x<6 and 2<y<14) or (i==0 and 4<x<7 and 0<y<7):
   r,h,b=col
   if 6<=y<=8 and x<5:r,h,b=(40,48,68)
   if (i==0 and x<4 and y>9) or (i>0 and x<4 and 9<=y<13):r,h,b=(255,190,103)
   if 6<y<9 and 1<x<3:r,h,b=(245,249,255)
   v=(r>>3)<<11|(h>>3)<<6|(b>>3)<<1|1
  struct.pack_into('>H',c.buf,0x400+i*512+2*k,v)
struct.pack_into('>II',c.buf,0x300,0x0b000000,0x03000000)
# Shared shock ring.
c.begin()
for r in (150,176):
 def ring(a):return [(a*math.cos(j*math.pi/12),8,a*math.sin(j*math.pi/12)) for j in range(24)]
 c.strip(ring(r),ring(r+12),(255,216,83) if r==150 else (255,253,215))
c.end(30)
def riderArt(n,i,slot):
 ts=[]
 for tex,r,pts in rider(n):
  t=[]
  for (x,y,z),v in zip(pts,r):
   u,w=v[4:6]
   size,h=widths.get(tex,(32,32))
   j=tex+2*((round(w/32)%h)*size+round(u/32)%size)
   val=int.from_bytes(g.b[j:j+2],'big')
   col=tuple(((val>>k)&31)*8 for k in (11,6,1))
   t.append(((round(z*.248),round(y*.248+8),round(x*.248)),col))
  ts.append(t)
 build(ts)
 p=rgb(palette[21+i])
 c.box(0,4,0,21,3,76,c.black)
 for s in (-1,1):
  c.box(0,8,79*s,19,3,9,p)
  c.box(0,8,40*s,21,2,14,p)
 c.end(32+i*5+slot)
for i,n in enumerate('023'):
 for slot,t in enumerate(["3160","3325","3345","3360","3380"]):riderArt("j"+n+t,i,slot)
 print('snow',i,len(c.buf))
assert len(c.buf)<=0x40000
Path('../src/winterart.bin').write_bytes(c.buf)
