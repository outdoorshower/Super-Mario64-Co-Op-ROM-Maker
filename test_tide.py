"""Simulate cap pickup and expiry, swimming, and the blue dress backflip."""

from test_flight import m, call, read, write, ctrl, obj, P, Path

m.mem_write(0x640000, Path("tide.bin").read_bytes())
who = 0x80580004
dst = 0x80488000
write(P + 136, obj)
write(P + 156, ctrl)
write(P + 124, 0)
write(P + 132, 0)
write(P + 46, 0, "H")
write(0x80386000, 0, "f")
write(0x80387000, 1, "f")
write(0x8032D5D4, 100)
for i in range(4):
    v = 0x8064E000 + i * 64
    for id in range(14):
        write(who + i, id, "B")
        write(P + 12, 0xC400201)
        call("prepare", i, ctrl)
        for mask in [4, 2, 8, 12, 0]:
            write(P + 4, 0x11 | mask)
            call("finishPose", i, obj)
            assert read(v + 4) == mask and read(v + 16) == id
    write(P + 12, 0x300024D2)
    write(P + 64, -1000, "f")
    write(P + 118, 0, "H")
    write(P + 108, 500, "f")
    write(ctrl + 16, 0x8000, "H")
    write(ctrl + 2, 0, "H")
    for _ in range(12):
        call("prepare", i, ctrl)
    call("swimStep", dst, P + 72)
    assert read(dst + 8, "f") == 54
    write(ctrl + 2, 72, "H")
    call("swimStep", dst, P + 72)
    assert read(dst + 4, "f") < -30
    write(ctrl + 2, (-72) & 65535, "H")
    call("swimStep", dst, P + 72)
    assert read(dst + 4, "f") > 30
    write(P + 64, -80, "f")
    call("prepare", i, ctrl)
    assert read(P + 12) == 0x01000889 and 40 < read(P + 76, "f") < 42
    # Keep ordinary movement while carrying an object or wearing Metal.
    for flag, held in [(4, 0), (0, obj)]:
        write(P + 4, flag)
        write(P + 124, held)
        write(P + 12, 0x300024D2)
        write(P + 80, 7, "f")
        for _ in range(12):
            call("prepare", i, ctrl)
        call("swimStep", dst, P + 72)
        assert read(dst + 8, "f") == 7
    write(P + 124, 0)
    write(who + i, 11, "B")
    write(ctrl + 16, 0xA000, "H")
    for act in (0x0C008221, 0x0C008220):
        write(P + 12, act)
        write(ctrl + 18, 0x8000, "H")
        call("prepare", i, ctrl)
        assert read(P + 12) == 0x01000883
print("Four slots passed cap state, dive, breach, normal movement and backflips.")

# Cast in every slot. A nearby player must move away without losing health.

from test_flight import ray

for i in range(4):
    m.mem_write(0x64E000, bytes(0x300))
    m.mem_write(P & 0x7FFFFF, bytes(0xC0))
    write(P + 136, obj)
    write(P + 156, ctrl)
    write(P + 174, 0x880, "H")
    write(who + i, 13, "B")
    write(P + 12, 0xC008220)
    write(ctrl + 16, 0x6000, "H")
    write(ctrl + 18, 0x4000, "H")
    write(ray + 116, 1, "H")
    write(ray + 2, 1, "H")
    write(ray + 20, 0x80401100)
    write(ray + 0x9C, 0)
    write(0x8033B44C, 0xB0000)
    write(ray + 0x20C, 0x800B472C)
    write(ray + 0x134, 0)
    for k in range(3):
        write(ray + 160 + 4 * k, 0)
    call("prepare", i, ctrl)
    assert read(0x64E030 + 64 * i) == 12 and not read(ctrl + 18, "H")
    assert read(ray + 0x134) == 0xC004
    j = (i + 1) % 4
    write(who + j, 1, "B")
    write(P + 136, obj + 0x260)
    write(P + 12, 0xC400201)
    write(P + 68, 100, "f")
    write(ctrl + 16, 0, "H")
    call("prepare", j, ctrl)
    assert read(P + 84, "f") == 30 and read(P + 174, "H") == 0x880
    write(P + 136, obj)
    write(P + 12, 0x380022C0)
    write(P + 64, -80, "f")
    write(ctrl + 16, 0x2000, "H")
    write(ctrl + 18, 0x2000, "H")
    call("prepare", i, ctrl)
    call("swimStep", dst, P + 72)
    assert read(dst + 4, "f") == -24
    # Start with a clear field to test R independently of the land burst.
    write(0x64E030 + i * 64, 0)
    write(ctrl + 16, 0x8010, "H")
    call("prepare", i, ctrl)
    assert read(0x64E030 + i * 64) == 2 and not read(0x64E03C + i * 64)
print(
    "All slots passed barrier, enemy damage, non-damaging push, sink and swim checks."
)
