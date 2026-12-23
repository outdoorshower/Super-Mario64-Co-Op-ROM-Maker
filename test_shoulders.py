"""Simulate pickup, rider inputs and safe release in the compiled MIPS code."""

from test_flight import (
    m,
    read,
    write,
    call,
    Path,
    P,
    ctrl,
    obj,
    ray,
    pool,
    hook,
    UC_HOOK_CODE,
)
from unicorn.mips_const import UC_MIPS_REG_V0
import test_flight as harness

m.mem_write(0x5E0000, Path("hoop.bin").read_bytes())
m.hook_add(UC_HOOK_CODE, hook, begin=0x802509B8, end=0x802509B8)
g = 0x805E4000
l = g + 0x900
who = 0x80580004
rider = ray + 0x260


def turn(slot, body, held=0, press=0):
    write(P + 136, body)
    write(ctrl + 16, held, "H")
    write(ctrl + 18, press, "H")
    call("shoulderTurn", slot, ctrl, body)
    return m.reg_read(UC_MIPS_REG_V0)


def setup(id):
    m.mem_write(g & 0x7FFFFF, bytes(4096))
    m.mem_write(P & 0x7FFFFF, bytes(256))
    write(P + 174, 0x880, "H")
    write(P + 12, 0x0C400201)
    write(P + 108, 1000, "f")
    write(who - 4, 0x08040201)
    write(who, (10 << 24) | (id << 16) | 0x0102)
    write(P + 136, rider)
    write(P + 60, 85, "f")
    call("playHoop", 1, ctrl, 0, 0)
    write(P + 60, 0, "f")
    write(g, 0)


for id in range(14):
    if id == 10:
        continue
    setup(id)
    assert turn(0, obj, 0x4000, 0x4000) == 0 and read(l) == 2, id
    assert turn(1, rider) == 1
    assert turn(1, rider, 0x4000, 0x4000) == 1
    assert read(l + 52) == 12
    for _ in range(16):
        assert turn(1, rider, 0x4000) == 1
    assert turn(1, rider) == 1
    assert read(g) > 0, (id, read(g))
    assert turn(1, rider, 0x8000, 0x8000) == 2
    assert read(l) == 0 and read(P + 76, "f") == 48
setup(2)
write(P + 108, 200, "f")
turn(0, obj, 0x4000, 0x4000)
assert read(l) == 0
write(P + 108, 1000, "f")
harness.barrier = 0
turn(0, obj, 0x4000, 0x4000)
assert read(l) == 0
harness.barrier = 900
turn(0, obj, 0x4000, 0x4000)
assert turn(1, rider) == 1
turn(0, obj, 0x4000, 0x4000)
assert turn(1, rider) == 1 and read(l)==2
assert turn(1,rider,0x8000,0x8000)==2 and not read(l)
print(
    "All 13 passengers punched, threw and jumped off. Low ceilings, walls and carrier punch protection passed."
)
# The nearest of two eligible teammates wins. A roster reset clears both seats.
setup(2)
write(P + 136, ray)
write(P + 60, 45, "f")
call("playHoop", 2, ctrl, 0, 0)
write(P + 60, 0, "f")
turn(0, obj, 0x4000, 0x4000)
assert read(l) == 3
call("resetHoops")
assert read(l) == 0
setup(2)
turn(0, obj, 0x4000, 0x4000)
turn(1, rider)
write(who, 1, "B")
assert turn(1, rider) == 0 and not read(l)
print("Nearest selection, reset and carrier character change passed.")

# Either adult can take the other as a rider. A pickup eats the punch,
# a missed pickup leaves the normal attack available.
for adult in (10, 11):
    for id in range(15):
        if id == adult:
            continue
        setup(id)
        write(who,adult,"B")
        seat=l+128*(adult-10)
        turn(0,obj,0x4000,0x4000)
        assert not read(ctrl+18,"H") and read(seat)==2
        assert turn(1,rider)==1
        assert turn(1,rider,0x4000,0x4000)==1
        assert read(seat+52)==12
        turn(0,obj,0x4000,0x4000)
        assert turn(1,rider)==1 and read(seat)==2
        assert turn(1,rider,0x8000,0x8000)==2 and not read(seat)
setup(2)
write(P+60,900,"f")
turn(0,obj,0x4000,0x4000)
assert read(ctrl+18,"H")==0x4000 and not read(l)
print("Both adults passed B pickup, rider jab, jump-off and missed punch.")

# Changing equipment while carrying must never select or drop the passenger.
for adult in (10, 11):
    setup(12)
    write(who,adult,"B")
    seat=l+128*(adult-10)
    gear=0x80763f00
    write(gear,0)
    write(gear+64,rider)
    write(gear+64+28,2,"B")
    turn(0,obj,0x4000,0x4000)
    assert read(seat)==2 and not read(gear+64)
    assert turn(1,rider)==1
    for mode in (1,2,4,0):
        write(P+12,0x0C400201)
        assert not turn(0,obj,0x800,0x800)
        call("rideInput",0,ctrl)
        assert read(gear+28,"B")==mode and read(seat)==2
        write(P+12,0x0100088c)
        assert turn(1,rider)==1
print("Passenger dismount and both adult carriers cycling bike, board and foot passed.")
