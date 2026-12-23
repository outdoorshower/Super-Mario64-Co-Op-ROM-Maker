import cruiser as c
from cruiser import begin,end,box,tube,shape,disk,tint,black,steel,gold
from struct import pack_into
from pathlib import Path
import math
def strip(a,b,col,closed=True):
 n=len(a);c.batch([(p,tint(col,.72 if i<n else 1)) for i,p in enumerate(a+b)],[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)])
c.strip=strip
c.base=0x807b6000
c.buf=bytearray(512)
olive=(91,136,54);dark=(50,72,41);yellow=(255,219,57);red=(240,62,20);glass=(74,171,211)
begin()
box(0,39,0,66,21,96,olive)
for s in (-1,1):
 box(67*s,27,0,18,24,101,black)
 box(67*s,54,0,20,5,104,dark)
 for z in range(-75,76,38):
  disk(86*s,26,z,19,olive);disk(87*s,26,z,8,steel)
 box(44*s,65,91,10,6,6,yellow)
box(0,71,13,51,19,50,olive)
tube((0,78,43),(0,78,155),11,dark)
tube((0,78,138),(0,78,163),14,olive)
tube((0,78,162),(0,78,164),10,black)
end(0)
begin()
shape(52,12,62,46,99,olive,8)
tube((0,57,-50),(0,110,-192),13,dark)
box(0,119,-185,6,28,12,olive);box(0,127,-184,40,4,9,olive)
box(0,111,-54,8,74,8,dark);box(0,181,-25,8,6,32,olive)
for s in (-1,1):
 tube((s*47,4,-78),(s*47,4,83),5,dark,5)
 for z in (-42,42):tube((s*47,4,z),(s*32,42,z),4,steel,4)
 box(s*55,54,32,14,10,38,dark)
 tube((s*55,54,65),(s*55,54,110),6,black)
 box(s*32,70,69,12,6,10,glass)
end(1)
for k in range(4):
 begin()
 for j in range(4):
  a=(k*.125+j*.5)*math.pi
  def pt(d,k=0):return d*math.cos(a)-k*math.sin(a),194,d*math.sin(a)+k*math.cos(a)
  c.batch([(pt(d,w),yellow if d>150 else black) for d in (0,148,167) for w in (-7,7)],[(0,1,3,2),(2,3,5,4)])
 end(2+k)
for i in range(4):
 begin()
 # Wrist-local +X points down the barrel, -Y is up. Grip center x=20.
 if i==2:
  box(34,-14,0,27,24,24,dark)
  box(34,-44,0,13,7,12,steel)
 else:
  box(38,-26,0,72,17,17,dark if i==1 else black)
  box(20,0,0,12,25,11,(148,80,40) if i==3 else olive)
  box(86,-9,0,22,10,14,dark)
  for z in ([-11,11] if i==3 else [0]):
   tube((80,-28,z),(214 if i==1 else 185,-28,z),24 if i==1 else 10,olive if i==1 else steel)
  if i==1:tube((201,-28,0),(228,-28,0),18,red)
 end(6+i)
for i,(r,col) in enumerate([(7,yellow),(14,red),(14,olive),(5,gold),(18,black),(7,yellow),(42,red)]):
 begin();shape(0,0,r,r,r,col,5)
 if i in (1,4,6):shape(0,0,r*.7,r*1.42,r*.7,yellow,5)
 end(12+i)
 addr=c.base+256+i*32
 pack_into('>5I',c.buf,addr-c.base,0x001b0101,addr,addr,0,0)
 c.buf[addr-c.base+20:addr-c.base+24]=c.buf[48+i*4:52+i*4]
print(len(c.buf));assert len(c.buf)<=0x9000
Path("armyart.bin").write_bytes(c.buf)
