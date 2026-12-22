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
    assert read(P + 12) == 0x01000889 and read(P + 76, "f") == 64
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
