"""Check the supplied course script and its additional native patrols."""
from pathlib import Path
from struct import unpack_from
import sys
d=Path(sys.argv[1]).read_bytes()
start,end=unpack_from('>II',d,0x2ac0fc)
assert (start,end)==(0xd40000,0xd40740)
s=d[start:end]
assert s[:0x338]==d[0x405a60:0x405d98]
assert s[0x338:0x33c]==bytes.fromhex('0e000550')
assert s[0x33c:0x550]==d[0x405d9c:0x405fb0]
assert s[0x550:0x558]==bytes.fromhex('060800000e0001e8')
coords=set()
for k in range(20):
    op,size,acts,model,x,y,z,_,_,_,param,behavior=unpack_from('>BBBB6hII',s,0x558+24*k)
    assert (op,size,acts)==(36,24,31)
    assert (model,param,behavior)==((0,0,0x13004770) if k%2 else (0x68,65536,0x13004580))
    coords.add((x,z))
assert len(coords)==20 and s[-8:]==bytes.fromhex('0704000000000000')
print('Original encounters preserved plus ten native Goomba trios and ten ordinary Koopas')
