"""Original copper-and-teal cruiser. Dimensions in unscaled game units."""
import math as m
from struct import pack,pack_into
from pathlib import Path
base=0x80764000
buf=bytearray(336)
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
        indices={}
        order=[]
        for k,line in enumerate(pts):
            rgb=tint(c,.86+.14*m.cos((start+k)*m.tau/len(a)))
            for p in line:
                key=tuple(round(x) for x in p)
                if key not in indices:
                    indices[key]=len(indices)
                    block.extend(pack('>hhhHhhBBBB',*key,0,0,0,*rgb,255))
                order.append(indices[key])
        cmd(0x04000000|(len(indices)-1)<<20|len(block),add(block))
        for j in range(0,len(order)-2,2):
            a0,b0,a1,b1=order[j:j+4]
            for x,y,z in [(a0,b0,a1),(b0,b1,a1)]:
                if len({x,y,z})==3:cmd(0xbf000000,10*((x<<16)|(y<<8)|z))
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
# SHADE times the driver's primitive color for painted parts only.
def enamel(on):
    cmd(0xe7000000,0)
    if on:cmd(0xfc000000|(4<<20)|(3<<15)|(7<<12)|(7<<9)|(4<<5)|3,0xfffff9fc)
    else:cmd(0xfcffffff,0xfffe793c)
white=(255,255,255)
begin()
for z,r in [(-66,35),(79,32)]:
    def ring(x,q):
        return [(x,r+q*m.cos(t),z+q*m.sin(t)) for t in (j*m.tau/12 for j in range(12))]
    strip(ring(-10,r),ring(10,r),black)
    for s in (-1,1):
        for x,a,b,c in [(10,r,r-9,rubber),(12,r-9,r-12,steel),(12,r-12,0,black)]:
            strip(ring(s*x,a),ring(s*12,b),c)
        strip(ring(s*14,9),ring(s*14,0),gold)
        tube((s*14,r,z),(s*14,99,44) if z>0 else (s*14,32,1),4,steel)
    enamel(True)
    strip([(x,y+4,w) for x,y,w in ring(-15,r)][-4:]+[(x,y+4,w) for x,y,w in ring(-15,r)][:5],
          [(x,y+4,w) for x,y,w in ring(15,r)][-4:]+[(x,y+4,w) for x,y,w in ring(15,r)][:5],white,False)
    enamel(False)
shape(45,0,25,24,36,black)
shape(73,-25,27,9,39,black)
enamel(True)
shape(77,29,25,16,30,white)
enamel(False)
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
    return [(43*r*m.cos(t),h,5+43*r*m.sin(t)) for t in (j*m.tau/12 for j in range(12))]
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
                def spoke(q):
                    return [(13*s,r+q*m.cos(t)+w*m.sin(t),z+q*m.sin(t)-w*m.cos(t)) for w in (-2,2)]
                strip(spoke(7),spoke(r-11),steel,False)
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
# Compact swept-wing aircraft. The pilot sits in the open cockpit.
begin()
cream=(255,238,202)
red=(220,52,43)
def panel(outline,h,color):
    top=[(x,y+h,z) for x,y,z in outline]
    mid=tuple(sum(v)/len(top) for v in zip(*top))
    strip(outline,top,tint(color,.6))
    strip(top,[mid]*len(top),color)
    strip(outline,[(mid[0],mid[1]-h,mid[2])]*len(top),tint(color,.76))
for sign in (-1,1):
    for w,z,c in [(124,18,sea),(55,-82,cream)]:
        panel([(sign*9,38,z+22),(sign*w,46,z-19),(sign*w,46,z-42),(sign*9,38,z-35)],7,c)
    tube((sign*69,49,-6),(sign*69,49,-53),12,black)
    tube((sign*69,49,-51),(sign*69,49,-59),9,gold)
    tube((sign*103,52,-18),(sign*103,52,-41),4,cream,4)
shape(45,-3,31,25,124,sea,8)
shape(65,0,26,10,49,black,6)
shape(49,92,21,17,31,gold,6)
tube((0,43,-88),(0,91,-117),11,red,4)
tube((0,91,-117),(0,92,-94),7,cream,4)
end(11)

# Standalone nodes for each thrown snack.
def snack(n):
    end(12+n)
    addr=base+64+32*n
    pack_into('>5I',buf,64+32*n,0x001b0101,addr,addr,0,0)
    buf[84+32*n:88+32*n]=buf[48+4*n:52+4*n]
begin()
tube((0,-28,0),(0,8,0),6,cream)
shape(-26,0,10,7,9,cream,5)
shape(10,0,18,23,17,(198,93,26),7)
snack(0)
begin()
for j in range(6):
    x=6*j-15
    tube((x,3,0),(x*1.35,22+(j*7)%11,0),4,(255,205,60),4)
panel([(-15,-21,-8),(15,-21,-8),(15,-21,8),(-15,-21,8)],28,red)
for s in (-1,1):
    tube((0,-13,s*9),(0,-2,s*9),4,gold,4)
snack(1)
begin()
tube((0,-22,0),(0,18,0),15,(30,96,194),8)
tube((0,-3,0),(0,4,0),16,cream,8)
tube((0,18,0),(0,22,0),17,cream,8)
tube((0,22,0),(7,37,0),3,red,4)
snack(2)
begin()
for s in (-1,1):
    tube((s*9,0,-24),(s*9,0,24),10,(241,160,63))
tube((0,6,-30),(0,6,30),9,(194,61,24))
for j in range(5):
    x=4*(-1)**j
    tube((x,15,8*j-20),(-x,15,8*j-12),2,(255,228,45),3)
snack(3)
# Diamond frame and split forks. Animated pedals share a wheel phase.
begin()
for z in [-63,63]:
    def tire(x,r):
        return [(x,34+r*m.cos(t),z+r*m.sin(t)) for t in (j*m.tau/14 for j in range(14))]
    strip(tire(-4,34),tire(4,34),black)
    for side in (-1,1):
        strip(tire(side*4,34),tire(side*4,29),rubber)
        strip(tire(side*4,29),tire(side*4,27),steel)
    tube((-6,34,z),(6,34,z),5,steel,4)
tube((0,82,-23),(0,92,-23),3,steel,4)
shape(91,-23,14,4,19,black,6)
tube((0,89,41),(0,113,36),3,steel,4)
tube((-33,113,36),(33,113,36),3,black,4)
for side in [-1,1]:
    tube((33*side,113,36),(33*side,113,20),4,black,4)
enamel(True)
a,b,c,d,e=(0,35,0),(0,82,-23),(0,89,41),(0,73,46),(0,34,-63)
for u,v in [(a,b),(b,c),(c,d),(d,a),(e,b),(e,a)]:
    tube(u,v,4,white,4)
for side in [-1,1]:tube((6*side,34,63),d,3,white,4)
enamel(False)
end(48)
for n in range(4):
    begin()
    for z in [-63,63]:
        for j in range(8):
            t=m.tau*(j+n/4)/8
            def bar(q):
                return [(0,34+q*m.cos(t)+w*m.sin(t),z+q*m.sin(t)-w*m.cos(t)) for w in (-1,1)]
            strip(bar(2),bar(28),steel,False)
    for side in [-1,1]:
        t=n*m.pi/2
        y,z=35+side*15*m.cos(t),side*15*m.sin(t)
        tube((7*side,35,0),(9*side,y,z),2,steel,3)
        tube((9*side,y,z),(25*side,y,z),4,black,4)
    end(49+n)
from struct import unpack_from
# Set the color per draw, never modify a mesh another player is using.
for rider,paint in {6:0xd92b22,7:0xb31635,8:0xff392a,9:0xe9f3ff,
    10:0xffc33b,11:0x2267f4,12:0xf11a39,13:0x25dadd,15:0x244bec,
    20:0x30a548,21:0xf48326,22:0x2479ce,23:0x974de7,24:0xffda23,25:0xff68ae}.items():
    begin()
    cmd(0xfa000000,(paint<<8)|255)
    cmd(0x06000000,unpack_from('>I',buf,4*48 if 10<=rider<=12 else 0)[0])
    cmd(0xe7000000,0)
    cmd(0xfa000000,0xffffffff)
    end(53+rider)
assert len(buf)<0x1c000,len(buf)
Path('cruiser.bin').write_bytes(buf)
base=0x80790000
buf=bytearray(32)
foam=(206,252,255)
for phase in range(2):
    begin()
    def line(z,y,w):
        return [(w*t/5,y+5*m.sin(t+phase*2+z/20),z-12*(t/5)**2) for t in range(-5,6)]
    for a,b,col in [((82,2,26),(30,14,49),(19,139,220)),((30,14,49),(-35,18,59),(26,202,233)),
                    ((-35,18,59),(-80,55,64),(9,155,227)),((-80,55,64),(-78,72,62),foam),
                    ((-78,72,62),(-55,67,58),foam),((-78,72,62),(-110,3,50),(20,105,185))]:
        strip(line(*a),line(*b),col,False)
    for s in (-1,1):
        for j in range(4):
            h=(phase+j)%3*9
            tube((s*(43+j*4),10,33-j*24),(s*(47+j*6),24+h,18-j*24),4,foam,4)
    end(phase)
# A forked spear in wrist-local coordinates, inside the quarter-scale skeleton.
begin()
shaft=len(buf)
brass=(253,182,32)
tube((36,-290,0),(36,369,0),12,brass,8)
for s in (-1,0,1):
    tube((36+s*64,240,0),(36+s*64,354-abs(s)*28,0),10,brass)
    tube((36,215,0),(36+s*64,240,0),11,brass)
    h=355-abs(s)*28
    strip([(36+s*64+22*m.cos(t),h,19*m.sin(t)) for t in range(6)],[(36+s*64,h+58,0)]*6,(255,223,83))
# The hand's local X is upright during the surf stance.
from struct import unpack_from
for vertex in range(shaft,len(buf),16):
    x,y,z=unpack_from('>hhh',buf,vertex)
    pack_into('>hhh',buf,vertex,36+y,round((x-36)*1.25),round(z*1.25))
end(3)
# Chrome exhausts and a high backrest distinguish the heavy motorcycle.
begin()
for s in (-1,1):
    tube((s*28,26,10),(s*36,55,-107),9,steel)
    tube((s*36,55,-107),(s*36,56,-110),7,black)
    tube((s*20,63,-54),(s*20,104,-69),4,steel)
shape(99,-69,28,12,8,black)
end(4)
assert len(buf)<0x8000
Path("surf.bin").write_bytes(buf)

# Open-wheel racers, separate immutable lists so simultaneous racers don't
# recolor each other. Paint matched to the local US Kart portrait palettes.
base=0x80799000
buf=bytearray(48)
paint=[(255,16,123),(8,172,8),(255,8,8),(82,213,0),(255,222,0),(139,46,213)]
ivory=(255,250,226)
def batch(points,faces):
    assert 0<len(points)<=16
    data=b''.join(pack('>hhhHhhBBBB',*(round(x) for x in p),0,0,0,*rgb,255) for p,rgb in points)
    cmd(0x04000000|(len(points)-1)<<20|len(data),add(data))
    for face in faces:
        for i in range(1,len(face)-1):
            cmd(0xbf000000,10*((face[0]<<16)|(face[i]<<8)|face[i+1]))
def hull(a,b,c,top=True):
    n=len(a)
    faces=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    if top:faces.append(tuple(range(n,2*n)))
    batch([(p,tint(c,.52)) for p in a]+[(p,tint(c,1 if p[0]>0 else .88)) for p in b],faces)
def box(x,y,z,w,h,d,c):
    def layer(t):
        return [(x+u*w,y+t*h,z+v*d) for u,v in [(1,1),(1,-1),(-1,-1),(-1,1)]]
    hull(layer(-1),layer(1),c)
def disk(x,y,z,r,c):
    batch([((x,y+r*m.cos(t),z+r*m.sin(t)),c) for t in (j*m.tau/10 for j in range(10))],[tuple(range(10))])
begin()
# Chassis, seat, crankcase, air intake and central steering column.
box(0,24,1,39,7,80,black)
box(0,42,-7,31,11,30,rubber)
box(0,67,-37,31,23,6,black)
box(0,51,-60,26,17,17,steel)
for y in (41,50,59):box(0,y,-78,23,2,2,black)
box(0,71,-61,18,4,13,rubber)
tube((0,35,52),(0,91,36),5,steel,5)
def rimwheel(r):
    return [(r*m.cos(t),91+r*.55*m.sin(t),36+r*.84*m.sin(t)) for t in (j*m.tau/10 for j in range(10))]
strip(rimwheel(24),rimwheel(18),black)
box(0,91,36,21,3,2,black)
box(0,92,36,6,4,5,gold)
for s in (-1,1):
    tube((s*20,53,-62),(s*30,65,-97),8,steel,6)
    tube((s*30,65,-97),(s*31,66,-99),6,black,6)
    box(s*49,34,2,12,6,25,black)
    box(s*41,31,-87,9,5,3,(255,46,16))
    for z,r,w in [(-55,31,16),(55,24,12)]:
        def edge(x,q):
            return [(s*x,r+q*m.cos(t),z+q*m.sin(t)) for t in (j*m.tau/10 for j in range(10))]
        strip(edge(54-w,r),edge(54+w,r),black)
        strip(edge(54+w,r),edge(56+w,r*.67),rubber)
        disk(s*(56+w),r,z,r*.67,steel)
        disk(s*(57+w),r,z,r*.49,black)
        disk(s*(58+w),r,z,r*.24,gold)
        disk(s*(54-w),r,z,r,rubber)
end(0)
# Nose fairing, side pods, wraparound bumpers, white racing stripe.
for i,color in enumerate(paint):
    begin()
    hull([(-36,27,84),(36,27,84),(32,27,30),(-32,27,30)],
         [(-30,43,82),(30,43,82),(24,68,39),(-24,68,39)],color)
    batch([((x,y,z),ivory) for y,z in [(44,83),(70,39)] for x in [-5,5]],[(0,1,3,2)])
    for s in (-1,1):
        box(s*47,43,2,13,9,22,color)
    for s in (-1,1):
        box(0,26,s*86,54,8,5,color)
    box(0,80,-44,32,8,4,color)
    end(1+i)
# Four rotational phases driven by distance traveled.
for phase in range(4):
    begin()
    for s in (-1,1):
        for z,r,w in [(-55,31,16),(55,24,12)]:
            pts=[]
            for j in range(3):
                t=m.tau*(j+phase/4)/3
                for q,d in [(.2,-.4),(.56,-.17),(.56,.17),(.2,.4)]:
                    pts.append(((s*(59+w),r+r*q*m.cos(t+d),z+r*q*m.sin(t+d)),ivory))
            batch(pts,[tuple(range(k,k+4)) for k in (0,4,8)])
    end(7+phase)
assert len(buf)<=0x7000,len(buf)
Path('kart.bin').write_bytes(buf)
