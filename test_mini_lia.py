"""Lia's alternate shape uses the same slot and restores her ordinary root."""
from test_flight import call,read,write,m
graph=0x80521000
first=graph+64
write(graph,0x010c0001)
write(graph+16,first)
for k in range(13):
    p=first+64*k
    write(p,0x001c0001)
    write(p+8,p+64)
    write(p+24,.25,'f')
for i in range(4):
    graph=0x80521000 if i==3 else 0x80501000
    write(graph,0x010c0001)
    write(graph+16,first)
    write(0x80580004+i,12,'B')
    write(0x8071f48c,0,'B')
    for expected in (.17,.25,.25,.25,.165,.25):
        call('changeLook',12)
        call('select'+str(min(3,i+1)),1,graph)
        assert read(graph+30,'H')==12
        assert abs(read(p+24,'f')-expected)<1e-5
        assert all(read(first+64*k+24,'f')==.25 for k in range(12))
print('Lia toggles shape and restores scale without affecting other branches')
