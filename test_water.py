"""Run multiplayer water moves through the compiled MIPS hooks."""

from test_flight import UC_HOOK_CODE, hook
from test_trio import m, read, write, call, Path, P, ctrl, obj, who, g, ray, pool

m.hook_add(UC_HOOK_CODE, hook, begin=0x8031EB08, end=0x8031EB08)
m.mem_write(0x640000, Path("tide.bin").read_bytes())
dst = 0x80488000
state = 0x8064E600


def turn(i, id, t, z=0, tap=0, held=0):
    write(0x8032D5D4, t)
    write(who + i, id, "B")
    write(P + 136, obj + 0x260 * (i * 2))
    write(P + 156, ctrl)
    write(P + 174, 0x880, "H")
    write(P + 12, 0x380022C0)
    write(P + 68, z, "f")
    write(ctrl + 16, tap | held, "H")
    write(ctrl + 18, tap, "H")
    call("prepare", i, ctrl)
    call("playHoop", i, ctrl, 0, 0)
    call("swimStep", dst, P + 72)


def clear():
    m.mem_write(0x64E000, bytes(0x800))
    m.mem_write(0x5E4000, bytes(4096))
    m.mem_write(P & 0x7FFFFF, bytes(192))
    m.mem_write(ctrl & 0x7FFFFF, bytes(24))
    write(0x80387000, 1, "f")


for i, id in enumerate([8, 9, 10, 11]):
    clear()
    j = (i + 1) % 4
    turn(j, 12, 100, 88)
    turn(i, id, 101, tap=0x4000)
    assert read(state + i * 64 + 16) == j + 1
    turn(j, 12, 101, 88, 0x4000)
    assert read(dst + 8, "f") == (-101 if id>=10 else 20) and read(g) == 1
    turn(j, 12, 102, 108, 0x8000)
    assert not read(state + i * 64 + 16) and not read(state + j * 64 + 20)
for id in (13, 14):
    clear()
    write(ctrl + 12, 48, "f")
    turn(0, id, 111, tap=0x4000)
    assert read(g) == 1 and read(ray + 20) == 0x8063D000
    assert read(0x8064E030) == (12 if id == 13 else 0)
    if id == 14:
        assert read(dst + 8, "f") == 59
    write(pool + 0x134, 0)
    write(pool + 168, 100, "f")
    write(ray + 0x20C, 0x80002A48)
    turn(1, 1, 111, 100)
    call("tickHoops")
    assert read(pool + 0x134) == 0xC001
    turn(1, 1, 112, 100)
    assert read(0x8064E074) == 112
clear()
write(pool + 0x134, 0)
turn(0, 6, 130, tap=0x4000)
assert read(pool + 0x134) == 0xC004 and not read(ctrl + 18, "H")
print(
    "Passed all four carriers, flower shots, release, bolts, knockback, auto swim and punches"
)
