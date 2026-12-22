"""Simulate returning fins, barrier priority and the apex transition on MIPS."""

from test_flight import UC_HOOK_CODE, hook

mips_queue = 0x8031EB08
from test_tide import m, write, read, call, obj, ctrl, P, who, ray

m.hook_add(UC_HOOK_CODE, hook, begin=mips_queue, end=mips_queue)

for i in range(4):
    f = 0x8064E400 + i * 64
    m.mem_write(P & 0x7FFFFF, bytes(192))
    m.mem_write(f & 0x7FFFFF, bytes(64))
    write(P + 136, obj)
    write(P + 156, ctrl)
    write(P + 174, 0x880, "H")
    write(who + i, 13, "B")
    write(ray + 0x134, 0)
    write(ray + 168, 220, "f")
    write(ray + 160, 44, "f")
    write(ctrl + 16, 0, "H")
    write(ctrl + 18, 0, "H")

    def tick(t, act):
        write(0x8032D5D4, t)
        write(P + 12, act)
        call("prepare", i, ctrl)
        call("finishPose", i, obj)

    for t in range(36):
        if t == 17:
            write(P + 60, 180, "f")
        if t == 0:
            tick(199, 0xC400201)
            write(P + 12, 0x800380)
            call("finishPose", i, obj)
        tick(t + 200, 0x800380 if t < 10 else 0xC400201)
        if t == 10:
            assert read(f + 4) > 0 and read(ray + 0x134) == 0xC004
        if t == 27:
            assert read(f + 20, "f") > 160
    assert not read(f + 4)
    write(ctrl + 16, 0x6000, "H")
    write(ctrl + 18, 0x4000, "H")
    tick(236, 0xC008220)
    assert not read(f + 4) and read(0x8064E030 + i * 64)
    write(ctrl + 16, 0xA000, "H")
    write(ctrl + 18, 0x8000, "H")
    write(P + 76, 30, "f")
    tick(237, 0xC008220)
    assert read(P + 12) == 0x1000883
    write(P + 76, -1, "f")
    tick(238, 0x1000883)
    assert read(P + 12) == 0x18008AC and read(P + 80, "f") == 47
    tick(239, 0xC400201)
    assert not read(f + 8)
print("All slots passed fin, moving catch, barrier and apex kick.")
