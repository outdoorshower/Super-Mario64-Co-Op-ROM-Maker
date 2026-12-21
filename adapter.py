"""Build the wired GameCube adapter locally from Not64 20200605."""
import hashlib,lzma,struct,sys,subprocess
from pathlib import Path
from elftools.elf.elffile import ELFFile
p=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(p).hexdigest()=='9ef56e126cdc1baa4d7f96e51942678a4e76912105651bd0a8089e8dfcf4bb60'
start,size=0x27c0,0x82398
d=bytearray(lzma.decompress(p[start:start+size]))
subprocess.run(['clang','-target','powerpc-unknown-linux-gnu','-c','pads.s'],check=True)
with open('pads.o','rb') as f:
    e=ELFFile(f)
    code=e.get_section_by_name('.text').data()
    def addr(s):
        return 0x10fc4+e.get_section_by_name('.symtab').get_symbol_by_name(s)[0]['st_value']
    scan,normal=addr('scan'),addr('normal')
old=d[0x10fc4:0x1101c]
assert len(code)<=0x220
d[0x10fc4:0x111e4]=code+bytes.fromhex('60000000')*((0x220-len(code))//4)
d[normal:normal+len(old)]=old
for pc,target in [(scan,0xc336c),(normal+28,0xc336c),(normal+84,0xc36b8)]:
    struct.pack_into('>I',d,pc,0x48000001|((target-pc)&0x3fffffc))
for n in [64,20,32,16,24,96,128,192,273,48]:
    x=lzma.compress(d,check=lzma.CHECK_CRC32,filters=[{'id':lzma.FILTER_POWERPC},{'id':lzma.FILTER_LZMA2,'dict_size':1572864,'preset':9,'nice_len':n}])
    print(n,len(x),size)
    if len(x)<=size:break
assert len(x)<=size
payload=x.ljust(size,b'\0')
assert lzma.LZMADecompressor().decompress(payload)==d
with Path(sys.argv[2]).open('xb') as output: output.write(p[:start]+payload+p[start+size:])
