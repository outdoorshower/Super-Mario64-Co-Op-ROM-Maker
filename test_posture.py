"""Private-frame pose checks with the compiled big-endian hooks."""
from test_flight import m, Path, read, write, call, P, obj
from math import sin, pi
from struct import pack

m.mem_write(0x640000,Path('tide.bin').read_bytes())
m.mem_write(0x386000,b''.join(pack('>f',sin(i*pi/2048)) for i in range(5120)))
m.mem_write(P&0x7fffff,bytes(192))
write(P+64,600,'f')
write(P+136,obj)
for i in range(4):
    a=0x805a8000+4096*i
    v=0x8064e000+64*i
    write(obj+60,a+256)
    def pose(act,t):
        m.mem_write((a+768)&0x7fffff,bytes(160))
        write(P+12,act)
        write(obj+64,t,'H')
        write(0x80580610+64*i,t,'H')
        write(a+36,t,'H')
        call('finishPose',i,obj)
        assert read(P+64,'f')==600 and read(P+12)==act
        return read(obj+36,'f'),read(a+774,'h')
    for count,id in [(20,9),(24,17)]:
        write(v+16,id)
        write(a+266,count,'H')
        assert pose(0x0800034b,0)[0]<=470
        for act,n in [(0x54f,7),(0x54c,26),(0x54d,26)]:
            assert pose(act,0)[0]<pose(act,n//2)[0]<pose(act,n)[0]+1
            assert pose(act,n)[0]==600
        assert pose(0x54e,0)[0]>pose(0x54e,10)[0]
        write(P+84,0,'f')
        pose(0x380022c0,0)
        slow=read(obj+26,'h')
        write(P+84,15,'f')
        poses=set()
        for t in range(24):
            pose(0x300024d2,t)
            poses.add(read(obj+30,'h'))
            assert read(obj+26,'h')>slow
        assert len(poses)>12
    write(v+16,9)
    write(a+266,20,'H')
    frames=[pose(0x20467,f) for f in range(80)]
    assert frames[20]==(557,-16384) and frames[46]==frames[20]
    assert frames[64][0]>600 and frames[68]==(600,0)
    assert abs(frames[79][1])<256
print("Four slots passed hang, climb, descent, swim, knockdown and recovery.")
