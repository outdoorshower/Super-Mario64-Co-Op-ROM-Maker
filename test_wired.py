"""Feed actual wired profile masks through the compiled PowerPC input block."""
from unicorn import Uc,UC_ARCH_PPC,UC_MODE_PPC32,UC_MODE_BIG_ENDIAN
from unicorn.ppc_const import *
from elftools.elf.elffile import ELFFile
from struct import pack,unpack
import subprocess,tempfile
with tempfile.NamedTemporaryFile() as f:
    subprocess.run(['clang','-target','powerpc-unknown-linux-gnu','-c','pads.s','-o',f.name],check=True)
    obj=ELFFile(f)
    code=obj.get_section_by_name('.text').data()
    normal=obj.get_section_by_name('.symtab').get_symbol_by_name('normal')[0]['st_value']
assert len(code)<=0x220
m=Uc(UC_ARCH_PPC,UC_MODE_PPC32|UC_MODE_BIG_ENDIAN)
m.mem_map(0x10000,0x10000)
m.mem_map(0x80a4c000,0x1000)
m.mem_write(0x10000,code)
buttons=[0xffffffff,8,1,2,4,16,64,32,256,512,1024,2048,4096,0x800000,0x100000,0x200000,0x400000]
profile=[2,3,1,4,8,9,12,5,7,6,11,15,10,16]
for j,b in enumerate(buttons):m.mem_write(0x12000+12*j,pack('>III',j,b,0))
for j,x in enumerate(profile):m.mem_write(0x11000+4*j,pack('>I',0x12000+12*x))
for dst in [0x13000]+[0x80a4c608+i*4 for i in range(4)]:
    for raw,expected in [(11,2),(10,8),(13,8),(14,2),(15,1),(16,4),(1,2048),(4,1024),(8,32768),(9,16384),(-1,0x2402)]:
        m.reg_write(UC_PPC_REG_3,buttons[raw] if raw>=0 else 0x844)
        m.reg_write(UC_PPC_REG_29,0x11000)
        m.reg_write(UC_PPC_REG_30,dst)
        m.emu_start(0x10000+normal+88,0x10000+len(code),count=300)
        value=unpack('>I',m.mem_read(dst,4))[0]>>16
        assert value==(0 if dst==0x13000 and raw in (13,14) else expected),(dst,raw,value)
print('PowerPC button masks, C-stick aliases, X/Y, regroup and normal profile passed.')
