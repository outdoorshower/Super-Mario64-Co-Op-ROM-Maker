"""20Bot sound bank. All effects synthesized at build time."""
from math import sin, pi, exp
from random import Random
from struct import pack, unpack_from


def clip(j):
    n = (9600, 10080, 5120, 8960, 14336, 10080)[j]
    rng = Random(20)
    p = q = noise = 0.
    pcm = []
    step = 2*pi / 32000
    for i in range(n):
        t = i/n
        noise += .24*(rng.uniform(-1, 1)-noise)
        if j < 2:
            # Syllabic pitch steps, paired oscillators and moving formants.
            u = (t*2) % 1
            hz = 315+115*u+145*(t >= .5) if not j else 540-330*t
            p += step*hz
            q += step*(hz*1.013 + 24)
            env = min(1, 18*u, 7*(1-u)) if not j else 1-.4*t
            x = env*(.45*sin(p)+.22*sin(q)+.21*sin(2*p+.9*sin(q))+.12*sin(4*p))
        elif j == 2:
            p += step*(660+480*sin(pi*t))
            x = (.46*sin(p)+.17*sin(3*p)+noise)*(.23+.65*exp(-5*((t*6)%1)))
        elif j == 3:
            p += step*(260+2360*exp(-4*t))
            x = (1-t)*(.66*sin(p)+.19*sin(2*p)+.14*sin(3*p))
        elif j == 4:
            p += step*(137+104*min(1,t*6)+17*sin(5*pi*t))
            x = .29*sin(p)+.19*sin(4*p)+1.55*noise
        else:
            p += step*(350+970*sin(pi*t)**2)
            x = (.48*sin(p)+.16*sin(2*p)+noise)*(.7+.24*sin(9*pi*t))
        pcm.append(round(24300*max(-1,min(1,x))*min(1,40*t,10*(1-t))))
    data = bytearray()
    for i in range(0,n,16):
        block = pcm[i:i+16]
        shift = max(0,(max(map(abs,block))//7).bit_length())
        data.append(shift)
        codes = [round(x/(1<<shift)) & 15 for x in block]
        data.extend(a*16+b for a,b in zip(codes[::2],codes[1::2]))
    return data,n


def install(d):
    used = set(d[0xADE000:0xADE280]+d[0x163C0:0x16440]+d[0x16580:0x165C0]+d[0x977480:0x9774C0])
    seq = 0x7B0980
    # Allocate instrument 3 inside the two shortened predictor tables.
    base = 0x580E50
    assert not any(d[base+16:base+20])
    d[0x580F10:0x580F30] = d[0x581D90:0x581DB0]
    d[0x580F30:0x580F50] = d[0x580EC0:0x580EE0]
    for off,target in [(base+16,0x580F10),(0x580F20,0x580F30),
                       (0x580F38,0x580F50),(0x580F3C,0x581050)]:
        d[off:off+4] = pack(">I",target-base)
    routes = [(25,10,21,103,114),(26,10,22,103,114),(30,10,3,103,87),
              (36,8,2,103,112),(61,10,23,103,127),(62,8,26,103,106),
              (63,10,23,101,96)]
    for j,(event,bank,inst,key,vol) in enumerate(routes):
        assert event not in used,event
        addr = seq+unpack_from(">H",d,seq+0xBB4+event*2)[0]
        assert d[addr:addr+3] == bytes([198,8 if event == 36 else 10,193]),event
        layer = addr+8-seq
        d[addr:addr+12] = bytes([198,bank,193,inst,144,layer>>8,layer&255,255,key,85,vol,255])
        if j == 6:
            continue
        base = 0x580E50 if bank == 10 else 0x57F360
        ptr = lambda off: base+unpack_from(">I",d,off)[0]
        voice = ptr(base+4+inst*4)
        wave = ptr(voice+16)
        loop,book = ptr(wave+8),ptr(wave+12)
        assert base < voice < 0x583000 and base < wave < 0x583000
        assert j == 2 or book+40 <= loop
        data,n = clip(j)
        dest = 0xB80000+8192*j
        assert len(data)<=8192 and not any(d[dest:dest+len(data)])
        d[dest:dest+len(data)] = data
        d[book:book+40] = pack(">II",2,1)+bytes(32)
        d[loop:loop+16] = pack(">4I",0,n,0,0)
        d[voice+20:voice+24] = pack(">f",1.)
        d[wave+4:wave+8] = pack(">I",dest-0x5936A0)
        d[wave+16:wave+20] = pack(">I",len(data))
    for k,event in enumerate(d[0x16400:0x16440]):
        d[0xADE140+k] = 15 if event == 15 else 26 if event in (5,13,14) else 25
