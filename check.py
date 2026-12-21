from unicorn import *
from unicorn.ppc_const import *
import struct,lzma,random
def pack(x):return struct.pack('>I',x)
box=0x80a4c600
def build(src):
 m=Uc(UC_ARCH_PPC,UC_MODE_PPC32|UC_MODE_BIG_ENDIAN)
 m.mem_map(0,0x200000)
 m.mem_map(box&~4095,4096)
 m.mem_write(0,lzma.LZMADecompressor().decompress(open(src,'rb').read()[0x27c0:]))
 for i in range(16):
  m.mem_write(0x190000+4*i,pack(0x191000+8*i))
  m.mem_write(0x191004+8*i,pack(1 if i==14 else 1<<i))
 def hook(m,addr,size,data):
  i=m.reg_read(UC_PPC_REG_3)
  m.reg_write(UC_PPC_REG_3,{0xc336c:mask<<28,0xc36b8:keys[i%4],0xc375c:15+i,0xc3794:45-i}[addr])
  m.reg_write(UC_PPC_REG_PC,m.reg_read(UC_PPC_REG_LR))
 for pc in (0xc336c,0xc36b8,0xc375c,0xc3794):m.hook_add(UC_HOOK_CODE,hook,begin=pc,end=pc)
 return m
def run(m,port,live=False):
 m.mem_write(box,pack(0x4a324750 if live else 0)+bytes(20))
 for i,x in [(1,0x180000),(3,port),(4,0x188000),(5,0x190000)]:m.reg_write(UC_PPC_REG_0+i,x)
 m.reg_write(UC_PPC_REG_LR,0x1a0000)
 m.emu_start(0x10fc4,0x1a0000,count=1000)
 assert m.reg_read(UC_PPC_REG_PC)==0x1a0000
 return m.mem_read(0x188000,4),m.reg_read(UC_PPC_REG_3)
a,b=build('boot.dol'),build('join.dol')
random.seed(64)
for mask in range(16):
 for k in range(256):
  keys=[random.randrange(65536) for _ in range(4)]
  results=[run(a,p) for p in range(4)]
  for p in range(4):
   assert run(b,p)==results[p]
   assert run(b,p,True)==(results[p][0],int(any(x[1] for x in results)))
   assert b.mem_read(box+4,20)==pack(0xa5040000|mask)+b''.join(x[0] for x in results)
print('Passed all 16384 pairs')
