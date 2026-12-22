"""Original copper-and-teal cruiser. Dimensions in unscaled game units."""
import math as m
from struct import pack,pack_into
from pathlib import Path
base=0x80764000
buf=bytearray(48)
def add(b):
    pos=base+len(buf)
    buf.extend(b)
    return pos
def cmd(a,b):
    dl.extend(pack('>II',a,b))
def begin():
    dl.clear()
    cmd(0xe7000000,0);cmd(0xb6000000,0x23000);cmd(0xfcffffff,0xfffe793c)
def end(i):
    cmd(0xb7000000,0x22000);cmd(0xb8000000,0)
    pack_into('>I',buf,4*i,add(dl))
def tint(c,f):
    return tuple(min(255,int(x*f)) for x in c)
def strip(a,b,c,closed=True):
    pairs=list(zip(a,b))
    if closed:pairs.append(pairs[0])
    for start in range(0,len(pairs)-1,7):
        pts=pairs[start:start+8]
        block=bytearray()
        for k,line in enumerate(pts):
            rgb=tint(c,.86+.14*m.cos((start+k)*m.tau/len(a)))
            for p in line:
                block.extend(pack('>hhhHhhBBBB',*(round(x) for x in p),0,0,0,*rgb,255))
        n=len(pts)*2
        cmd(0x04000000|(n-1)<<20|len(block),add(block))
        for j in range(0,n-2,2):
            for x,y,z in [(j,j+1,j+2),(j+1,j+3,j+2)]:cmd(0xbf000000,10*((x<<16)|(y<<8)|z))
def tube(a,b,r,c,n=6):
    def unit(v):
        return [x/m.hypot(*v) for x in v]
    def cross(a,b):
        x,y,z=a;u,v,w=b
        return (y*w-z*v,z*u-x*w,x*v-y*u)
    d=unit([x-y for x,y in zip(a,b)])
    u=unit(cross(d,(0,1,0) if abs(d[1])<.9 else (1,0,0)))
    v=cross(d,u)
    def ring(p):
        return [tuple(x+r*(y*m.cos(t)+z*m.sin(t)) for x,y,z in zip(p,u,v)) for t in (j*m.tau/n for j in range(n))]
    A,B=ring(a),ring(b)
    strip(A,B,c)
    strip(B,[b]*n,tint(c,1.12))
def shape(y,z,rx,ry,rz,c,n=10):
    def ring(h):
        r=m.sqrt(max(0,1-h*h))
        return [(r*rx*m.cos(t),y+h*ry,z+r*rz*m.sin(t)) for t in (j*m.tau/n for j in range(n))]
    for a,b,f in [(-1,-.48,.61),(-.48,.38,.9),(.38,.82,1.13),(.82,1,1.27)]:
        strip(ring(a),ring(b),tint(c,f))
dl=bytearray()
black=(32,34,45);rubber=(46,49,60);steel=(184,208,220);gold=(245,135,49);sea=(13,158,156)
begin()
for z,r in [(-66,35),(79,32)]:
    def ring(x,q):
        return [(x,r+q*m.cos(t),z+q*m.sin(t)) for t in (j*m.tau/16 for j in range(16))]
    strip(ring(-10,r),ring(10,r),black)
    for s in (-1,1):
        for x,a,b,c in [(10,r,r-9,rubber),(12,r-9,r-12,steel),(12,r-12,0,black)]:
            strip(ring(s*x,a),ring(s*12,b),c)
        strip(ring(s*14,9),ring(s*14,0),gold)
        tube((s*14,r,z),(s*14,99,44) if z>0 else (s*14,32,1),4,steel)
    strip([(x,y+4,w) for x,y,w in ring(-15,r)][-4:]+[(x,y+4,w) for x,y,w in ring(-15,r)][:5],
          [(x,y+4,w) for x,y,w in ring(15,r)][-4:]+[(x,y+4,w) for x,y,w in ring(15,r)][:5],sea,False)
shape(45,0,25,24,36,black)
shape(73,-25,27,9,39,black)
shape(77,29,25,16,30,sea)
shape(98,60,15,14,13,steel,8)
shape(99,69,12,11,6,(255,239,155),8)
for s in (-1,1):
    tube((s*14,93,42),(s*36,112,30),4,steel)
    tube((s*36,112,30),(s*36,112,16),5,black)
    tube((s*22,24,16),(s*28,35,-91),6,steel)
    tube((s*22,24,16),(s*28,35,-92),4,black)
    tube((s*22,44,0),(s*28,44,0),16,steel,8)
    tube((s*28,44,0),(s*30,44,0),10,gold,8)
    tube((s*17,30,25),(s*42,30,25),4,black)
    tube((s*12,74,6),(s*15,80,54),3,gold)
end(0)
begin()
# Open-face helmet with a contrasting crown stripe and short peak.
def cap(h,r):
    return [(43*r*m.cos(t),h,5+43*r*m.sin(t)) for t in (j*m.tau/16 for j in range(16))]
for y,r,h,q,c in [(151,1,157,1,black),(157,1,174,.91,sea),(174,.91,187,.59,(24,192,185)),(187,.59,192,0,sea)]:
    strip(cap(y,r),cap(h,q),c)
for side in [-1,1]:
    tube((side*39,151,1),(side*44,151,1),11,gold,8)
line=[(161,-38),(176,-34),(189,-19),(194,5),(189,31),(176,45),(160,49)]
strip([(-5,y,z) for y,z in line],[(5,y,z) for y,z in line],gold,False)
shape(157,43,32,3,14,black)
end(5)
for frame in range(4):
    begin()
    for s in (-1,1):
        for z,r in [(-66,35),(79,32)]:
            for j in range(5):
                t=m.tau*(j+frame/4)/5
                tube((13*s,r+7*m.cos(t),z+7*m.sin(t)),(13*s,r+(r-11)*m.cos(t),z+(r-11)*m.sin(t)),2,steel,3)
    end(1+frame)
# Cut-away deck with two glowing rails.
begin()
def rim(y,k):
    return [(x*k,y,z*k) for x,z in [(17,78),(31,48),(26,-46),(15,-72),(-15,-72),(-26,-46),(-31,48),(-17,78)]]
for y,z,a,b,c in [(4,9,.78,1,black),(9,13,1,1,(70,255,255)),(13,17,1,.91,sea),(17,18,.91,0,rubber),(4,4,.78,0,steel)]:
    strip(rim(y,a),rim(z,b),c)
for s in (-1,1):
    tube((s*20,17,-47),(s*20,17,47),3,gold)
end(6)
for phase in (0,1):
    begin()
    for s in (-1,1):
        for dx,y,r,l,c in [(0,10,9,65,(22,13,30)),(4,11,7,48,(232,23,36)),(8,11,4,29,(255,105,19))]:
            x=s*(23+dx)
            strip([(x+r*m.cos(t),y+r*m.sin(t),8) for t in (j*m.tau/6 for j in range(6))],
                  [(x+s*8,18,-l-phase*19)]*6,c)
    end(7+phase*3)
# Local X points from shoulder to elbow and from elbow to wrist.
for index,length,r in [(8,103,84),(9,78,73)]:
    begin()
    def band(x,k):
        return [(x,r*k*m.sin(t),r*k*m.cos(t)) for t in (j*m.tau/10 for j in range(10))]
    for x,k,z,q,c in [(-38,0,-12,.82,(182,93,57)),(-12,.82,35,1,(249,166,104)),(35,1,length,.74,(235,145,86)),(length,.74,length+21,0,(199,103,67))]:
        strip(band(x,k),band(z,q),c)
    end(index)
assert len(buf)<0x1c000
Path('cruiser.bin').write_bytes(buf)
