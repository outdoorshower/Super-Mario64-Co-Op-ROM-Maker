"""Recall an invisible cannon occupant from each bank using the real input path."""
from test_rally import banks,write,read,call

for n,p in enumerate(banks):
    caller=(n+1)%4
    src=banks[caller]
    pad=0x807e5008+4*caller
    obj=read(p+136)
    view=0x80450000+64*n
    barrel=0x80460000+608*n
    for stage in range(3):
        for wet in (False,True):
            write(p+12,0x1371)
            write(p+24,stage,'H')
            write(obj+2,0x14,'H')
            write(p+120,barrel);write(p+128,barrel)
            write(p+148,view);write(view+32,barrel)
            write(barrel+0x14c,1)
            write(src+12,0x380022c0 if wet else 0xc400201)
            write(src+60,320,'f');write(p+60,-500,'f')
            write(pad,0x24020000);call('gather')
            assert read(obj+2,'H')==0x15
            assert read(obj+32,'f')==read(p+60,'f')==320
            assert read(p+12)==(0x380022c0 if wet else 0x0100088c)
            assert read(barrel+0x14c)==2
            assert not any(read(p+j) for j in (120,128,24,76))
            assert read(view+32)==0
            write(pad,0);call('gather')
    write(obj+2,0x14,'H')
    write(view+32,barrel);write(barrel+0x14c,1)
    write(p+12,0xc400201)
    write(pad,0x24020000);call('gather')
    assert read(obj+2,'H')==0x14 and read(view+32)==barrel and read(barrel+0x14c)==1
    write(pad,0);call('gather')
print('Cannon recall passed in all slots, entry/aim states, land and water')
