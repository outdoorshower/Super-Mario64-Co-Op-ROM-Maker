from unicorn import *
from unicorn.ppc_const import *
import struct,lzma,random
def pack(x):return struct.pack('>I',x)
box=0x804c2b70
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
  m.reg_write(UC_PPC_REG_3,{0xc336c:mask<<30,0xc36b8:keys[i%2],0xc375c:15+i,0xc3794:45-i}[addr])
  m.reg_write(UC_PPC_REG_PC,m.reg_read(UC_PPC_REG_LR))
 for pc in (0xc336c,0xc36b8,0xc375c,0xc3794):m.hook_add(UC_HOOK_CODE,hook,begin=pc,end=pc)
 return m
def run(m,port,live=False):
 m.mem_write(box,pack(0x4a324750 if live else 0)+bytes(12))
 for i,x in [(1,0x180000),(3,port),(4,0x188000),(5,0x190000)]:m.reg_write(UC_PPC_REG_0+i,x)
 m.reg_write(UC_PPC_REG_LR,0x1a0000)
 m.emu_start(0x10fc4,0x1a0000,count=1000)
 assert m.reg_read(UC_PPC_REG_PC)==0x1a0000
 return m.mem_read(0x188000,4),m.reg_read(UC_PPC_REG_3)
a,b=build('boot.dol'),build('join.dol')
random.seed(64)
for mask in range(4):
 for k in range(256):
  keys=[random.randrange(65536),random.randrange(65536)]
  results=[run(a,p) for p in (0,1)]
  for p in (0,1):
   assert run(b,p)==results[p]
   assert run(b,p,True)==(results[p][0],results[0][1]|results[1][1])
   assert b.mem_read(box+4,12)==pack(0xa5010000|mask)+results[0][0]+results[1][0]
print('Passed all 2048 pairs')
