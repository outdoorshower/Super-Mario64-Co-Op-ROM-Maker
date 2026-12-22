from test_rally import banks,write,read,call
for i in range(4):
    for action in (0x1320,0x1321,0x1322,0x132e,0x132f,0x1331):
        for j,p in enumerate(banks):
            write(p+60,100*j,'f')
            write(p+12,action if j==i else 0xc400201)
            write(p+124,0)
            write(0x80763f1c+64*j,1,'B')
        call('doors')
        for j,p in enumerate(banks):
            assert read(p+60,'f')==100*i
            if i!=j:assert read(0x80763f1c+64*j,'B')==0
        src=banks[i]
        assert read(src+12)==action
        write(src+60,800,'f')
        write(src+12,0xc400201)
        call('doors')
        assert all(read(p+60,'f')==800 for p in banks)
        write(src+60,-456,'f')
        call('doors')
        assert read(banks[(i+1)%4]+60,'f')==800
print('All six door actions, four openers and release passed')
# Talking to a locked door should not trigger a recall.
write(banks[0]+12,0x20001306)
write(banks[1]+60,123,'f')
call('doors')
assert read(banks[1]+60,'f')==123
