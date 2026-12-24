"""Simulate both selectors, including simultaneous Down and release of locks."""
from test_flight import m,read,write,call
from test_darkvoice import router
import sys
from pathlib import Path
rom=Path(sys.argv[1]).read_bytes()
m.mem_write(0x540000,rom[0xd28000:0xd40000])
def look(n):return read(0x8071f480+n,'B')
for i,j in [(12,26),(26,12)]:
    cycle=[5,2,3,4,1,0] if i==12 else [5,2,3,4,0]
    for blocked in (5,2,3,4,0):
        write(0x8071f480+j,blocked,'B')
        write(0x8071f480+i,0,'B')
        for k in cycle:
            if k and k==blocked:continue
            call('changeLook',i)
            assert look(j)==blocked and look(i)==k
        write(0x8071f480+j,0,'B')
        for k in cycle:
            call('changeLook',i)
            assert look(i)==k
for i in (12,26):write(0x8071f480+i,0,'B')
for t in range(60):
    call('changeLook',12);call('changeLook',26)
    assert not look(12) or look(12)!=look(26)
for id in (12,26):
    graph=0x80501000
    write(graph,0x010c0001);write(graph+16,graph+64)
    write(0x80580004,id,'B')
    for k in range(id+1):
        p=graph+64*(k+1)
        write(p,0x001c0001);write(p+8,p+64)
    for k in (5,2,3,4,1,0):
        write(0x8071f480+id,k,'B')
        call('select1',1,graph)
        if id==26 and k==1:k=0
        root=0x80557a00 if k==5 else 0x80540000+1024*(k-1)
        assert read(p+16)==(root if k else p+28)
        if k:assert read(root+12)==p
        assert read(graph+30,'H')==id
r=router(rom)
for slot in (0,1):
    for id in (12,26):
        for k in range(6):
            events={r(id,slot,e,0,k)>>16&255 for e in range(64)}
            if k in (3,4):assert events=={15,70+2*k,71+2*k},events
            else:assert max(events)<=75
print('Shared lock, release, rig changes and independent toddler voice banks passed')
