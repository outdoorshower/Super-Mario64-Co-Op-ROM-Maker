"""Pack locally captured rider geometry and original item effects."""
from kids_source import riders
from pathlib import Path
import math,sys,struct
import cruiser as c
from cruiser import batch,begin,end,box,tube,shape
c.base=0x80581000
c.buf=bytearray(0x800)
def emit(tris):
 pts={};faces=[]
 for tri in tris:
  if len(set(pts).union(tri))>16:
   batch(list(pts),faces);pts={};faces=[]
  faces.append([pts.setdefault(v,len(pts)) for v in tri])
 if pts:batch(list(pts),faces)
def node(j):
 a=c.base+256+j*32
 struct.pack_into('>5I',c.buf,a-c.base,0x001b0101,a,a,0,0)
 c.buf[a-c.base+20:a-c.base+24]=c.buf[j*4:j*4+4]
kids=list(riders(Path(sys.argv[1]).read_bytes()))
for i,ts in enumerate([kids[3],kids[2]]):
 begin()
 # Y up, long board axis becomes forward. Retain the captured lean.
 def fit(j,v):
  (x,y,z),rgb=v
  if j==6:
   x*=.78;y=92+(y-92)*.78;z*=.78
  return ((-z*.56,5+y*.56,x*.56),tuple(max(12,min(255,round(a*1.1))) for a in rgb))
 emit([[fit(j,v) for v in t] for j,t in ts])
 color=(39,167,238) if not i else (252,63,156)
 box(0,4,0,22,3,66,color)
 for s in (-1,1):
  box(0,8,s*70,20,3,6,(252,210,63))
  box(0,6,s*47,22,1,6,(245,250,255))
 end(i)
 struct.pack_into('>III',c.buf,0x80+16*i,0x15010000,struct.unpack_from('>I',c.buf,4*i)[0],0x03000000)
 for y in range(16):
  for x in range(16):
   r=x-7;v=y-8
   col=None
   if i and 0<y<7 and abs(abs(r)-3-(6-y)//2)<2:col=color
   if not i and y<6 and abs(r)<7-y%3:col=(22,27,42)
   if r*r+v*v<42:
    col=(255,177,96)
    if v< -2:col=(250,209,46) if i else (25,25,32)
    elif v<1:
     if i:col=(22,15,37) if abs(r)==2 else col
     else:col=(69,200,255) if abs(r)<5 else (242,58,14)
    elif v<4 and abs(r)<4:col=(255,142,52)
    elif abs(r)>3:col=color
   if col:struct.pack_into('>H',c.buf,0x400+512*i+32*y+2*x,1+sum((v>>3)<<k for v,k in zip(col,[11,6,1])))
print('riders',len(c.buf))
yellow=(255,229,32);red=(225,26,20);white=(245,252,255);black=(26,31,42)
for j in range(6):
 begin()
 if j==0:
  for a in (0,math.pi/2):
   pts=[((0,0,0),yellow)]
   for k in range(10):
    t=math.pi*k/5;r=35 if k%2==0 else 17
    pts.append(((r*math.sin(t)*math.cos(a),r*math.cos(t),r*math.sin(t)*math.sin(a)),(255,165,10) if k%2 else yellow))
   batch(pts,[(0,k+1,1+(k+1)%10) for k in range(10)])
 elif j==1:
  shape(1,0,26,20,26,red,8);shape(-8,0,30,7,30,white,8)
  for s in (-1,1):tube((0,20,0),(24*s,0,0),2,black,4)
 elif j==2:
  for s in (-1,1):tube((0,165,0),(s*18,87,0),7,yellow,4);tube((s*18,87,0),(0,0,0),5,white,4)
 elif j==3:
  shape(0,0,22,22,22,black,7);tube((0,19,0),(11,34,0),3,yellow,5);shape(34,0,7,7,7,red,5)
 elif j==4:
  for x,y,z in [(0,28,0),(28,0,0),(0,0,28),(20,20,20),(-20,20,20)]:tube((-x,-y,-z),(x,y,z),4,(95,222,255),4)
 else:
  shape(16,0,31,15,31,(255,92,42),7)
  for s in (-1,1):tube((s*28,14,0),(0,-26,0),2,white,4)
  box(0,-25,0,9,7,9,(68,122,230))
 end(j+2);node(j+2)
print('art',len(c.buf));assert len(c.buf)<65536
Path('kids.bin').write_bytes(c.buf)
