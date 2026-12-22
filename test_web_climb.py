"""Automatic airborne attachment and wall-relative steering."""
from test_board import reset,step,write,read,ctrl,sim,P,math
from test_flight import call
web=0x807bf000
def crawl(x=0,y=0,tap=0):
    write(ctrl,x,'h')
    write(ctrl+2,y,'h')
    step(tap,min(64,math.hypot(x,y)))
    call('silkInput',0,ctrl)
    return read(web+12)
reset(15)
write(P+68,75,'f')
write(P+64,240,'f')
assert crawl(0,64)==0
write(P+12,0x03000880)
write(P+46,4096,'H')
assert crawl()==3 and read(web+20)==0
for x,y in [(0,0),(0,64),(64,0),(-64,0),(0,-64),(64,64),(-64,-64),(64,-64),(-64,64),(0,0)]:
    assert crawl(x,y)==3
    side=read(P+84,'f')
    vertical=read(P+76,'f')
    assert abs(math.hypot(side,vertical)-(14 if x or y else 0))<.01
    assert (not x and not side) or (side and read(P+46,'h')*x<0)
    assert (not y and not vertical) or vertical*y>0
assert crawl(tap=0x8000)==0 and read(P+76,'f')>0
write(P+46,0,'H')
assert crawl()==0
for _ in range(7):crawl()
assert crawl()==3
write(P+100,0x80300000)
write(P+108,418,'f')
assert crawl(0,64)==4
assert crawl(tap=0x8000)==0
print('Walking, automatic cling, neutral hold, eight directions, release, cooldown and ceiling passed')
