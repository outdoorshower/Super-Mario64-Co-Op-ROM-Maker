"""Append extra patrols to the supplied level without shifting its geo layout."""
from struct import pack,pack_into
def install(d):
    start=0xd40000
    assert d[0x2ac0fc:0x2ac104]==pack('>II',0x405a60,0x405fb0)
    data=d[0x405a60:0x405fb0]
    assert data[0x334:0x33c]==pack('>II',0x06080000,0x0e0001e8)
    pack_into('>I',data,0x338,0x0e000550)
    data+=pack('>II',0x06080000,0x0e0001e8)
    # Ground heights sampled from the collision mesh. Keep the start and summit clear.
    for x,z,ys in [
        (-6000,-2200,[1024]*4),(-3900,5700,[0,0,23,0]),
        (4750,6500,[768,768,784,768]),(-1800,3250,[0]*4),
        (1000,1950,[768]*4),(3000,6150,[768]*4),
        (5250,3300,[964,912,962,1006]),(-5000,1800,[768]*4),
        (-5050,-1500,[1024]*4),(-3900,-600,[1024,1024,1018,1024])]:
        for j,(dx,dz) in enumerate([(0,0),(-350,-280)]):
            model,arg,behavior=(0,0,0x13004770) if j else (0x68,0x10000,0x13004580)
            data+=pack('>BBBB6hII',36,24,31,model,x+dx,ys[j]+18,z+dz,0,90*j,0,arg,behavior)
    data+=bytes.fromhex('07040000')+bytes(4)
    assert len(data)==0x740 and not any(d[start:start+len(data)])
    d[start:start+len(data)]=data
    pack_into('>II',d,0x2ac0fc,start,start+len(data))
