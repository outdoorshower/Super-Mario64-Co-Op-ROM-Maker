"""Pack the user's two Blender exports and an original plush on the shared rig."""
from pathlib import Path
import numpy as np,struct,sys
from scipy.spatial import ConvexHull,cKDTree
import fast_simplification as fs
import robot_mesh as gfx
from struct import pack_into,unpack_from
folder=Path(sys.argv[1])
gfx.BASE=0x80540000
gfx.bank=bytearray(4096)
parents=[-1,0,1,2,2,4,5,6,2,8,9,10,1,12,13,14,1,16,17,18]
def graph(index,parts):
 def addr(i):return gfx.BASE+index*1024+i*32
 for i,parent in enumerate(parents):
  sib=[k for k in range(20) if parents[k]==parent]
  j=sib.index(i)
  x,y,z,dl=parts.get(i,(0,0,0,0))
  pack_into('>6IhhhH',gfx.bank,addr(i)-gfx.BASE,0x190101,addr(sib[j-1]),addr(sib[(j+1)%len(sib)]),addr(parent) if i else 0,addr(parents.index(i)) if i in parents else 0,dl,x,y,z,0)
d=Path('trio.bin').read_bytes()
off=[k for k in range(0xc00,0xd78,4) if d[k:k+2]==b'\x13\x01']
assert len(off)==20
graph(0,{i:unpack_from('>hhhI',d,k+2) for i,k in enumerate(off)})
def oval(pos,size,color,n=18):
 a=np.arange(n)*2.399963;x=np.linspace(-.97,.97,n);r=np.sqrt(1-x*x)
 v=np.stack([x,r*np.cos(a),r*np.sin(a)],axis=1)
 return (v*size+pos,ConvexHull(v).simplices,np.clip(np.outer(.87+.16*v[:,0]+.13*v[:,1],color),0,255))
def dl(items):
 vs=[];ts=[];cs=[];off=0
 for v,t,c in items:
  vs.extend(v);ts.extend(t+off);cs.extend(c);off+=len(v)
 return gfx.mesh(np.array(vs),np.array(ts),np.array(cs))
pink=(255,104,161);rose=(218,54,112);cream=(255,223,202);brown=(72,30,50)
def teddy():
 parts={1:(0,-74,0,0)}
 head=[oval((66,0,0),(83,80,95),pink,60),oval((43,71,0),(33,29,47),cream,30),oval((55,98,0),(12,9,15),brown)]
 for s in (-1,1):
  head.extend([oval((124,-4,74*s),(35,24,34),rose,22),oval((124,14,74*s),(23,11,22),cream),
    oval((79,70,37*s),(13,9,10),brown),oval((84,78,37*s),(4,3,4),(255,255,255),8),oval((33,97,5*s),(3,3,7),brown,9)])
 parts[3]=(107,0,0,dl(head))
 parts[2]=(0,0,0,dl([oval((44,0,0),(74,62,64),pink,40),oval((42,50,0),(51,18,42),cream,26)]+[oval((95,51,s*16),(15,12,18),rose) for s in (-1,1)]))
 for s,j in ((1,4),(-1,8)):
  parts[j]=(80,0,s*51,0)
  parts[j+1]=(0,0,0,dl([oval((20,0,0),(37,23,24),pink,20)]))
  parts[j+2]=(40,0,0,dl([oval((16,0,0),(30,22,22),pink)]))
  parts[j+3]=(34,0,0,dl([oval((7,0,0),(27,27,26),rose),oval((12,0,-18),(16,17,10),cream)]))
  parts[j+8]=(0,0,s*29,0)
  parts[j+9]=(0,0,0,dl([oval((22,0,0),(39,29,28),pink)]))
  parts[j+10]=(44,0,0,dl([oval((10,0,0),(30,26,26),pink)]))
  parts[j+11]=(26,0,0,dl([oval((11,0,0),(41,27,30),rose,24),oval((22,19,0),(23,11,20),cream)]))
 graph(1,parts)
teddy()
print('plush',len(gfx.bank))
for idx,name in enumerate(('cody','jj'),2):
 a=np.load(folder/(name+'.npz'));v=a['v'];t=a['t'];c=a['c'];b=a['b']
 v[:,1]-=14
 # The eye material uses a shader colour mask. Remove its baked sockets
 # from the reducer and give each eye a separate white, iris and catchlight.
 t=t[~np.any(np.char.find(b[t],'Eye')>=0,axis=1)]
 if idx==2:
  skin=(v[:,2]>195)&(v[:,2]<288)&(v[:,1]<0)&(c[:,0]>60)
  c[skin]=np.clip(c[skin]*[1.13,1.10,1.09],0,255)
 else:
  bib=(v[:,2]>90)&(v[:,2]<187)&(abs(v[:,0])<35)&(c[:,2]>165)
  c[bib]=[86,168,230]
 neck=194 if name=='cody' else 204
 hip=92;shoulder=175 if idx==2 else 182
 f=v[t].mean(1);x,y,z=f.T
 label=np.full(len(f),2)
 label[z>=neck]=3
 for s,j in ((1,4),(-1,8)):
  arm=(x*s>36)&(z<shoulder+21)&(z>shoulder-26)
  label[arm]=j+1;label[arm&(x*s>=56)]=j+2;label[arm&(x*s>=92)]=j+3
  leg=(x*s>=0)&(z<hip-3)
  label[leg]=j+9;label[leg&(z<55)]=j+10;label[leg&(z<27)]=j+11
 parts={1:(0,hip-183,0,0)}
 def piece(k,origin,axis,count):
  tris=t[label==k];ids,faces=np.unique(tris,return_inverse=True)
  pts=v[ids]-origin;cols=c[ids]
  faces=faces.reshape(-1,3)
  # Weld UV seams before reducing. Nearest source samples preserve clothing.
  p,m=np.unique(pts.round(2),axis=0,return_inverse=True)
  tr=m.flatten()[faces]
  if len(tr)>count:p,tr=fs.simplify(p,tr.astype('i'),target_count=count)
  col=cols[cKDTree(pts).query(p)[1]].copy()
  if k==3:
   # Prevent the dark eyebrow pixels from interpolating across a forehead.
   x,y,z=p.T
   face=(abs(x)<62)&(y<0)&(z>22)&(z<(92 if idx==2 else 115))
   col[face]=[151,95,67] if idx==2 else [244,192,158]
  if k==2:
   shirt=p[:,2]>18
   col[shirt]=[63,171,88] if idx==2 else [78,158,228]
   col[~shirt]=[17,110,115] if idx==2 else [236,181,74]
  if k in (7,11):
   p[:,0]=np.clip(p[:,0],-12,31)
   p[:,1:]=np.clip(p[:,1:],-18,18)
  col=np.clip(col*(.95+.13*np.clip(p[:,2:3]/60,-1,1)-.10*np.clip(p[:,1:2]/55,-1,1)),4,255)
  x,y,z=p.T
  vv={'body':(z,-y,x),'leg':(-z,y,x),'foot':(-y,-z,x),'arm':(x*axis,-z,y) if type(axis)==int else ()}
  return (np.stack(vv['arm' if type(axis)==int else axis],1),tr,col)
 parts[2]=(0,0,0,dl([piece(2,(0,0,hip),'body',132)]))
 head=[piece(3,(0,0,neck),'body',354)]
 skin=[148,90,64] if idx==2 else [244,192,158]
 head.extend([oval((57,36,0),(41,26,57),skin,38),oval((39,68,0),(8,9,10),skin,12)])
 for s in (-1,1):
  head.append(oval((86,59,25*s),(3,4,12),[68,32,28] if idx==2 else [167,94,42],10))
  head.append(oval((26,66,7*s),(3,3,9),(132,50,45),10))
  head.extend([oval((61,52,26*s),(20,13,17),(255,249,228),16),oval((61,63,25*s),(15,8,12),(69,37,29) if idx==2 else (45,99,148),14),oval((62,68,25*s),(12,6,9),(24,17,27),12),oval((67,73,23*s),(4,3,4),(255,255,255),7)])
 if idx==3:
  head.extend([oval((139,25,0),(17,12,11),(255,198,45),18),oval((151,23,9),(9,9,13),(255,211,76),14)])
 parts[3]=(neck-hip,0,0,dl(head))
 for s,j in ((1,4),(-1,8)):
  parts[j]=(shoulder-hip,0,s*34,0);parts[j+8]=(0,0,s*27,0)
  for n,(pos,length) in enumerate(((34,0),(56,22),(92,36))):
   k=j+1+n
   parts[k]=(length,0,0,dl([piece(k,(pos*s,3,shoulder),s,[35,29,39][n]),oval((0,0,0),(11,12,12),[137,178,65] if idx==2 and n==0 else [135,78,58] if idx==2 else [244,183,146],9)]))
  for n,(pos,length) in enumerate(((hip,0),(55,hip-55),(27,28))):
   k=j+9+n
   parts[k]=(length,0,0,dl([piece(k,(27*s,0,pos),'leg' if n<2 else 'foot',[38,27,44][n])]))
 graph(idx,parts)
 print(name,len(gfx.bank))
assert len(gfx.bank)<=0x18000
Path('tots.bin').write_bytes(gfx.bank)
