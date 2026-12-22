from struct import unpack_from
import collections,sys
def get(b,start):
 def w(i):return unpack_from('>I',b,i)[0]
 def ptr(i):return w(i)&0x7fffff
 tri=[]
 for l in range(w(start)>>16):
  p=ptr(ptr(start+8)+l*4);cache={}
  if __name__=='__main__':print(hex(p),end=' ')
  for _ in range(1300):
   a,c=unpack_from('>II',b,p);p+=8;op=a>>24
   if op==223:break
   if op==218:joint=(c&0xffffff)//64
   elif op==1:
    n=(a>>12)&255
    if n>32:raise ValueError((n,hex(p)))
    for j in range(n):cache[(a&255)//2-n+j]=(joint,*unpack_from('>hhh6xbbb',b,start+(c&0xffffff)+j*16))
   elif op==5:tri.append(tuple(cache[(a>>r&255)//2] for r in (16,8,0)))
   else:raise ValueError((hex(a),hex(p)))
 return tri
if __name__=='__main__':
 b=open(sys.argv[1],'rb').read()
 for s in [0x6db9c0,0x6e38c0,0x6e38cc,0x6e38d8,0x736dc0,0x73e3c0,0x7460c0,0x775640]:
  print(hex(s),end=' ')
  try:t=get(b,s)
  except Exception as e:print(e);continue
  print(len(t),len(set(sum(t,()))),collections.Counter(x[0] for x in sum(t,())))
