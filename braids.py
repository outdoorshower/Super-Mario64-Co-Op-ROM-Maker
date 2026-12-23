"""Pack the approved Braids GLB and a sampled crawl cycle into one DMA bank."""
from pathlib import Path
import struct,json,sys
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import ConvexHull
import fast_simplification as fs
import robot_mesh as gfx
from flight_model import words
gfx.BASE=0x805b6800
gfx.bank=bytearray(1024)
d=Path(sys.argv[1]).read_bytes()
n=struct.unpack_from('<I',d,12)[0]
doc=json.loads(d[20:20+n])
def array(i):
 a=doc['accessors'][i];b=doc['bufferViews'][a['bufferView']]
 return np.frombuffer(d,{5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],a['count']*(3 if a['type']=='VEC3' else 1),28+n+b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3)
parts={}
scale=115
for node in doc['nodes']:
 if 'mesh' not in node:continue
 name=node['name'].split('.')[0]
 p=doc['meshes'][node['mesh']]['primitives'][0]
 color=255*np.array(doc['materials'][p['material']]['pbrMetallicRoughness']['baseColorFactor'][:3])**.455
 color=np.maximum(color,[19,16,27])
 shift=node.get('translation',[0,0,0])
 sign=1 if shift[0]>0 else -1
 if 'scale' in node:
  count=20 if name in ['Leg','Knee','Calf','Hand','Sneaker','Forearm','Upper arm','Eye','Sole'] else 6 if name=='Plait' else 8
  v=np.vstack((np.eye(3),-np.eye(3)))
  if name=='Plait':v=np.array([[1,1,1],[-1,-1,1],[1,-1,-1],[-1,1,-1]])*.99
  if count>6:
   a=np.arange(count)*2.399963;z=(np.arange(count)+.5)*2/count-1;r=np.sqrt(1-z*z)
   v=np.stack([r*np.cos(a),r*np.sin(a),z],axis=1)
  t=ConvexHull(v).simplices
  v=Rotation.from_quat(node.get('rotation',[0,0,0,1])).apply(v*node['scale'])+shift
 else:
  v,ix=np.unique(array(p['attributes']['POSITION']).round(5),axis=0,return_inverse=True)
  t=ix.ravel()[array(p['indices'])]
  v,t=fs.simplify(v,t,target_count={'Head':148,'Hair':108,'Torso':80,'Cotton diaper':72,'Waistband':40}[name])
 v=v[:,[0,2,1]]*[1,-1,1]
 q=(v-v.mean(0))/np.maximum(v.std(0),.001)
 light=.88+.19*(q@[-.35,-.4,.85])
 col=np.clip(light[:,None]*color,0,255)
 if name in ['Cotton diaper','Waistband','Torso','Fastening']:
  key='torso';v[:,2]-=1.03;v=v[:,[2,1,0]]*[1,-1,1]
 elif name in ['Upper arm','Forearm','Hand','Thumb']:
  k={'Upper arm':0,'Forearm':1}.get(name,2);key=(sign,k)
  x,y,z=(v-[sign*.318,0,1.805]).T
  v=np.stack([(.60*sign*x-.8*z)*1.25-[0,.4,.7][k],-(.8*x+.6*sign*z),y],axis=1)
 elif name in ['Leg','Calf','Knee','Cuff','Sneaker','Sole','Toe','Strap']:
  k=3 if name=='Leg' else 4 if name in ['Knee','Calf'] else 5
  key=(sign,k);v-=[sign*.23,0,[1.03,.53,.235][k-3]]
  v=v[:,[1,2,0]]*[-1,-1,1] if k==5 else v[:,[2,1,0]]*[-1,1,1]
 else:
  key='head';v[:,2]-=1.96;v=v[:,[2,1,0]]*[1,-1,1]
 tag=int(name in ('Bead','Cuff','Sneaker','Toe','Strap'))
 parts.setdefault(key,[]).append((v*scale,t,col,tag))
# Pacifier shield, center button and loop on the head joint.
def binky(center,radii,count,rgb,tag):
 a=np.arange(count)*2.399963;z=(np.arange(count)+.5)*2/count-1;r=np.sqrt(1-z*z)
 v=np.stack([r*np.cos(a),r*np.sin(a),z],axis=1)
 parts['head'].append(((center+v*radii)*scale,ConvexHull(v).simplices,
                       np.clip(np.outer(.86+.24*v[:,0],rgb),0,255),tag))
binky([.245,.597,0],[.114,.061,.17],22,[46,248,213],1)
binky([.245,.657,0],[.065,.044,.068],14,[255,246,218],0)
for angle in np.arange(10)*np.pi/5:
 binky([.18+.075*np.cos(angle),.69,.075*np.sin(angle)],[.035,.023,.035],7,[46,248,213],1)
def dl(key):
 vs=[];ts=[];cs=[];tags=[];off=0
 for v,t,c,tag in parts[key]:
  tags.extend([tag]*len(v))
  vs.extend(v);ts.extend(t+off);cs.extend(c);off+=len(v)
 return gfx.mesh(np.array(vs),np.array(ts),np.array(cs),tags)
geo=bytearray(words(0x1d000000,0x4000,0x04000000))
def node(x=0,y=0,z=0,m=0,child=True):
 geo.extend(struct.pack('>BBhhhI',19,1,round(x),round(y),round(z),m))
 if child:geo.extend(words(0x04000000))
def close(n):geo.extend(words(*([0x05000000]*n)))
node();node(0,-65);node(m=dl('torso'));node(107,0,0,dl('head'),False)
for s in (1,-1):
 node(89,-6,s*37);node(m=dl((s,0)));node(46,0,0,dl((s,1)));node(34,0,0,dl((s,2)),False);close(3)
close(1)
for s in (1,-1):
 node(0,0,s*26);node(m=dl((s,3)));node(58,0,0,dl((s,4)));node(34,0,0,dl((s,5)),False);close(3)
close(3);geo+=words(0x03000000)
gfx.bank[:len(geo)]=geo
palette={'h':0x21182b,'o':0xffcb58,'b':0xa05d40,'s':0xc47e50,'w':0xffffff,'r':0xec6861}
for j,row in enumerate("""
.......hh.......
...hh.hhhh.hh...
..hhhhhhhhhhhh..
.ohhhhhhhhhhhho.
.hhhhhhhhhhhhhh.
hhhbhsssssshbhhh
ohhbssssssssbhho
.hhsshhsshhsshh.
hbbsswhsswhssbbh
obbsshsssshssbbo
.hbssssssssssbh.
.ohbrsshhssrbho.
...bbssrrssbb...
....hbbssbbh....
....o.hbbh.o....
................
""".strip().replace(' ','s').splitlines()):
 for k,c in enumerate(row[:16]):
  if c=='.':continue
  x=palette[c];struct.pack_into('>H',gfx.bank,512+32*j+2*k,(x>>8&0xf800)|(x>>5&0x7c0)|(x>>2&62)|1)
cycle=Path(sys.argv[2]).read_bytes()
assert len(cycle)==23*126
print(len(gfx.bank),len(geo))
assert len(gfx.bank)<=0xcc00
Path('braids.bin').write_bytes(gfx.bank.ljust(0xcc00,bytes(1))+cycle+b'\0\0')
