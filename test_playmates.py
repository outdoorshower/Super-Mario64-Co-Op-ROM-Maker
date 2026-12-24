"""All four former shared skins can be selected at once."""
from test_winter import *
from test_darkvoice import router
import sys
rom=Path(sys.argv[1]).read_bytes()
m.mem_write(0x540000,rom[0xd28000:0xd40000])
write(slot-4,0x08040201)
write(slot,0x1a1a1a1a)
looks=0x80580814
write(looks,0)
for i,k in enumerate([5,2,3,4]):
    call('choose',i,256)
    assert read(slot+i,'B')==12 and read(looks+i,'B')==k
    call('choose',i,1024)
    assert read(looks+i,'B')==k
call('choose',3,256)
assert read(slot+3,'B')==15
call('choose',0,256)
assert read(looks,'B')==4
write(looks,0)
for id in (12,26):
    graph=0x80501000
    write(graph,0x010c0001);write(graph+16,graph+64)
    write(0x80580004,id,'B')
    for k in range(id+1):
        p=graph+64*(k+1)
        write(p,0x001c0001);write(p+8,p+64)
    for k in (5,2,3,4,1,0):
        write(looks,k if k>=2 and id==12 else 0,'B')
        write(0x8071f480+id,int(k==1),'B')
        call('select1',1,graph)
        if id==26:k=0
        root=0x80557a00 if k==5 else 0x80540000+1024*(k-1)
        assert read(p+16)==(root if k else p+28)
        if k:assert read(root+12)==p
        assert read(graph+30,'H')==id
r=router(rom)
for slot in (0,1):
    for id in (12,26):
        for k in range(6):
            events={r(id,slot,e,0,k)>>16&255 for e in range(64)}
            if id==12 and k in (3,4):assert events=={15,70+2*k,71+2*k},events
            else:assert max(events)<=75
print('Shared lock, release, rig changes and independent toddler voice banks passed')
