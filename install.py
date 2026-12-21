import sys,struct,hashlib
from pathlib import Path
from build import checksum, EXPECTED
d=bytearray(Path(sys.argv[1]).read_bytes())
assert hashlib.sha256(d).hexdigest()==EXPECTED
def put(i,*words):
    struct.pack_into('>'+'I'*len(words),d,i,*words)
def jal(pc):
    return 0xc000000 | (pc>>2 & 0x3ffffff)
fn={k:int(v,16) for k,v in (l.split() for l in Path('offsets.txt').read_text().splitlines())}
code=Path('live.bin').read_bytes()
assert len(code)<=0xe00 and not any(d[0x974000:0x976000])
d[0x974000:0x974000+len(code)]=code
# Tail call the DMA loader after the existing boot sequence.
put(0x3ad8,0x080ab158,0)
put(0x67560,0x8fbf0014,0x27bd0020,0x3c04807e,0x34844000,0x3c050097,0x34a54000,0x0809e141,0x24a62000)
put(0x67590,0x01000000,0)
put(0x975000,0x4a324750,0,0,0)
put(0x3674,jal(fn['poll']))
put(0x57a7c,jal(fn['step']))
# In solo the active state alternates between two buffers. Follow only the lead.
put(0x6d524,0x081f9380,0)
put(0x974e00,0x3c08802b,0x9108c590,0x15000008,0x8e08b20c,
    0x2609af90,0x11090002,0x260ab170,0x264af100,
    0x080ac953,0x01405825,0,0x260ab170,0x080ac953,0x264bf100)
# Move the native star display above the left health counter.
put(0x9e86c,0x24040016)
put(0x9e890,0x24040026)
put(0x9e8b8,0x24840026)
put(0x9e744,0x03e00008,0)
# Hide the right life count in solo.
put(0x9e69c,0x3c08802b,0x9108c590,0x1100000c,0x3c068034)
# Render right multiply sign and number via a trampoline.
put(0x9e6ac,0x080ab166,0x24c68384)
put(0x67598,0x24040102,jal(0x802d6554),0x240500bf,0x080b8dad,0x3c068034)
# Right portrait
put(0x9ec24,0x3c08802b,0x9108c590,0x1100000d,0x240400f2)

d[16:24]=checksum(d)
with Path(sys.argv[2]).open('xb') as output: output.write(d)
print(hashlib.sha256(d).hexdigest())
