"""One cosmetic edge per port, even if a pad is held or slots move."""
from test_rally import banks,call,read,write

slots=0x80580000
box=0x807e5008
write(0x80570ffc,0x594f5348)
write(0x805a45ff,1,'B')
for i in range(4):
    write(box+4*i,0)
    write(banks[i]+12,0x300024d2)
    write(banks[i]+64,-1260.,'f')
    write(banks[i]+76,-14.,'f')
    write(banks[i]+84,18.,'f')
write(slots,0x08040201)
write(slots+4,0x0a0b0c09)
call('gather')
for i,id in enumerate((10,11,12,9)):
    ptr=0x8071f480+id
    write(ptr,0,'B')
    for shade in ((5,2,3,4,1,0) if id==12 else (1,2,3,0)):
        for keys in (0x84002040,0x84002040,0x80002040):
            write(box+4*i,keys)
            call('gather')
            for j in range(4):
                call('choose',j,0)
            assert read(ptr,'B')==shade
            assert read(banks[i]+64,'f')==-1260
            assert read(banks[i]+76,'f')==-14
            assert read(banks[i]+84,'f')==18
    write(box+4*i,0)
write(box,0x04000000)
call('gather')
call('choose',0,0)
write(slots,0x04080201)
call('gather')
call('choose',1,0)
assert read(0x8071f48a,'B')==1 and read(0x8071f48b,'B')==0
print('Underwater colors cycle once per press on all ports and survive reordering.')
