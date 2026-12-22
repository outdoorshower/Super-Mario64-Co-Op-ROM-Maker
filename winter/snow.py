widths={}
import geom as g,numpy as np,sys
def groups(n):
 g.load(n);out=[]
 for i in range(0x1d2800,0x1d7990,8):
  if g.w(i)==0x01020040:
   out.append([g.matrix(g.w(i+4)),[]]);tex=0
  if not out or g.w(i)!=0x06000000:continue
  p=g.w(i+4)&0x7fffff
  if not 0x1e0000<=p<0x200000:continue
  for a in range(p,p+512,8):
   if g.b[a] in (0xb8,4):break
   if g.b[a]==0xfd:tex=g.w(a+4)
   if g.b[a]==0xf2:widths[tex]=(((g.w(a+4)>>12)&4095)//4+1,(g.w(a+4)&4095)//4+1)
  try:ts=g.tris(p)
  except:continue
  for t,r in ts:out[-1][1].append((tex,r))
 return out
if __name__=='__main__':
 for n in sys.argv[1:]:
  print(n)
  for i,(m,ts) in enumerate(groups(n)):
   if len(ts)<6:continue
   a=np.array([v[:3] for _,r in ts for v in r]);print(i,len(ts),a.min(0),a.max(0),m[3,:3].round(1))
def rider(n):
 groups0=groups(n)
 k=max((i for i,(m,t) in enumerate(groups0) if len(t)==8 and max(v[0] for _,r in t for v in r)==350),key=lambda i:sum(len(t) for _,t in groups0[i+1:i+3] if len(t)>100))
 mat=np.linalg.inv(groups0[k][0]);out=[]
 for m,t in groups0[k+1:]:
  if len(t)<10:break
  for tex,r in t:
   pts=np.array([(*v[:3],1) for v in r])@m@mat
   out.append((tex,r,pts[:,:3]))
 return out
