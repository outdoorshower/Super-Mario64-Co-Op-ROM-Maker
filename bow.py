import struct,re
from pathlib import Path
from build import unpack
import sys;d=Path(sys.argv[1]).read_bytes()
b=unpack(d[0x188440:])
def w(i):return struct.unpack_from('>I',b,i)[0]
geo=d[0x1b9070:0x1b9cc0]
def locate(p):
 if p in seen:return
 seen.add(p)
 for i in range(p,p+8000,8):
  op=b[i];t=w(i+4)&0xffffff
  if op in (3,4,6,0xfd):
   assert b[i+4]==6,(hex(i),hex(w(i+4)))
   refs.add(i+4)
   if op==6:locate(t)
  if op==0xb8:return
 raise AssertionError(hex(p))
seen=set();refs=set()
for j in range(0xe4,0x420,4):
 if geo[j]==6:locate(int.from_bytes(geo[j+1:j+4],'big'))
def install(d):
 base=0x6e0000
 delta=base-0x1f438
 def ptr(x):return (x&0xffffff)+delta
 data=bytearray(b[0x1f438:0x57850])
 for i in refs:struct.pack_into('>I',data,i-0x1f438,ptr(w(i)))
 # Preserve native skeleton, replace NPC-only tail callback and eye selector.
 g=bytearray(geo[0xe4:0x188]+geo[0x190:0x24c]+geo[0x258:0x264]+geo[0x2c8:0x41c]+bytes.fromhex('03000000'))
 for i in range(0,len(g),4):
  if g[i]==6:struct.pack_into('>I',g,i,ptr(int.from_bytes(g[i:i+4],'big')))
 assert g.count(bytes.fromhex("04000000"))==g.count(bytes.fromhex("05000000"))
 print("Boss",len(data),len(g),g.count(bytes.fromhex("1301")))
 assert len(data)<=0x38500 and len(g)<=0x400
 for j in range(27):
  a=w(0x577e0+j*4)&0xffffff
  assert 0x43850<=a<0x577e0
  struct.pack_into('>I',data,0x577e0-0x1f438+4*j,ptr(a))
  for k in (12,16):struct.pack_into('>I',data,a-0x1f438+k,ptr(w(a+k)))
 d[0xc30000:0xc30000+len(data)]=data
 d[0xc68500:0xc68500+len(g)]=g
