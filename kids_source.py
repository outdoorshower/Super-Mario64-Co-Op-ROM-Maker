"""Read the four native riders from the first demo race of the US backup."""
import struct,sys
import numpy as np
from pathlib import Path
def riders(b):
 def w(a):return struct.unpack_from('>I',b,a)[0]
 def matrix(a):
  return (np.frombuffer(b,'>i2',16,a)+np.frombuffer(b,'>u2',16,a+32)/65536).reshape(4,4)
 for root in [0x1251f8,0x125368,0x1254d8,0x125648]:
  base=w(root+4)&0xffffff;ver=w(root+12)&0xffffff
  assert w(root)==0xbc000806 and w(root+8)==0xbc000c06
  inv=np.linalg.inv(matrix(w(root-0x7c)&0xffffff))
  tris=[]
  for j in range(13):
   m=matrix(w(root+20+16*j)&0xffffff)@inv
   p=base+(w(root+28+16*j)&0xffffff)
   cache={};texture=False
   for _ in range(1200):
    a,d=w(p),w(p+4);p+=8;op=a>>24
    if op==184:break
    if op==4:
     for k in range((a>>10)&63):
      x,y,z,_,s,t,r,g,h,_=struct.unpack_from('>hhhHhhBBBB',b,ver+(d&0xffffff)+16*k)
      cache[k+((a>>17)&127)]=[tuple(np.rint((np.array([x,y,z,1])@m)[:3]*2).astype(int)),s,t,(r,g,h)]
    if op==187:texture=bool(a&1)
    if op==253:
     if a==0xfd500000:tex=ver+(d&0xffffff)
     else:pal=ver+(d&0xffffff)
    if op==242:width,height=1+(d>>14&1023),1+(d>>2&1023)
    if op==178:
     v=cache[(a&65535)//2]
     if a>>16&255==20:v[1:3]=struct.unpack_from('>hh',b,p-4)
     else:v[3]=tuple(b[p-4:p-1])
    if op in (177,191):
     for t in ((a,d) if op==177 else (d,)):
      tri=[]
      for shift in (16,8,0):
       pos,u,v,col=cache[(t>>shift&255)//2]
       if texture:
        q=min(height-1,max(0,v//32))*width+min(width-1,max(0,u//32))
        n=(b[tex+q//2]>>(0 if q&1 else 4))&15
        rgb=struct.unpack_from('>H',b,pal+n*2)[0]
        col=tuple(min(255,round(((rgb>>s)&31)*8.22*(.52+.55*c/255))) for s,c in zip((11,6,1),col))
       tri.append((pos,col))
      tris.append((j,tri))
   else:raise ValueError('missing end')
  yield tris
if __name__=='__main__':
 import collections
 for tris in riders(Path(sys.argv[1]).read_bytes()):
  vs=[p for j,t in tris for p,c in t]
  print(len(tris),np.min(vs,0),np.max(vs,0),collections.Counter(tuple(x//48 for x in c) for j,t in tris for p,c in t).most_common(6))
