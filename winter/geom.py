import numpy as np,struct,sys,collections
def load(n):
 global b
 from pathlib import Path
 import gzip
 path=Path(n+'.ram')
 b=path.read_bytes() if path.exists() else gzip.decompress(Path(n+'.ram.gz').read_bytes())
def w(i):return struct.unpack_from('>I',b,i)[0]
def matrix(i):
 a=np.frombuffer(b,dtype='>i2',count=16,offset=i).astype(float)+np.frombuffer(b,dtype='>u2',count=16,offset=i+32)/65536
 return a.reshape(4,4)
def tris(addr,base=0):
 cache={};out=[];tex=0
 for i in range(addr,addr+32000,8):
  k=b[i];t=w(i+4)
  if k==0xb8:return out
  if k==0xfd:tex=(t&0xffffff)+base
  if k==4:
   n=((w(i)&1023)+1)//16;p=base+(t&0xffffff);idx=b[i+1]//(5 if base else 2)
   for j in range(n):cache[j+idx]=struct.unpack_from('>hhhHhhBBBB',b,p+j*16)
  if k==0xbf:
   a=b[i+5:i+8];f=5 if base else 2
   if not all(j%f==0 and j//f in cache for j in a):continue
   out.append((tex,[cache[j//f] for j in a]))
 return out
if __name__=='__main__':
 load(sys.argv[1])
 for a in sys.argv[2:]:
  p=int(a,16);base=0x316800 if p<0x100000 else 0
  ts=tris(p+base,base)
  if not ts:continue
  ar=np.array([v[:3] for t,r in ts for v in r]);print(a,len(ts),ar.min(0),ar.max(0),len(set(t for t,r in ts)))
