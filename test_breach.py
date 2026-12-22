"""Check the launch vector, stroke, water return and ordinary jump isolation."""

from test_tide import m, call, read, write, ctrl, obj, P, who, dst
from test_flight import UC_HOOK_CODE
from unicorn.mips_const import UC_MIPS_REG_A1, UC_MIPS_REG_RA, UC_MIPS_REG_PC

animations = []


def capture(m, addr, size, data):
    animations.append(m.reg_read(UC_MIPS_REG_A1))
    m.reg_write(UC_MIPS_REG_PC, m.reg_read(UC_MIPS_REG_RA))


m.hook_add(UC_HOOK_CODE, capture, begin=0x802509B8, end=0x802509B8)
for i in range(4):
    v = 0x8064E000 + i * 64
    a = 0x8064E500 + i * 32
    for release in (False, True):
        m.mem_write(P & 0x7FFFFF, bytes(192))
        m.mem_write(0x64E000, bytes(0x700))
        write(who + i, 13, "B")
        write(P + 136, obj)
        write(P + 156, ctrl)
        write(P + 174, 0x880, "H")
        write(P + 12, 0x300024D2)
        write(P + 112, -2000, "f")
        write(P + 108, 500, "f")
        write(P + 64, -80, "f")
        write(obj + 56, 172, "H")
        write(ctrl + 16, 0x8000, "H")
        write(ctrl + 18, 0, "H")
        write(ctrl + 2, (-72) & 65535, "H")
        write(0x8032D5D4, 100)
        call("prepare", i, ctrl)
        call("breachAnim", P, 77)
        assert animations[-1] == 77 and not read(a)
        write(P + 64, -300, "f")
        for t in range(12):
            call("prepare", i, ctrl)
        call("swimStep", dst, P + 72)
        speed = [read(dst + j, "f") for j in (0, 4, 8)]
        write(P + 64, -80, "f")
        write(P + 108, 100, "f")
        call("prepare", i, ctrl)
        assert not read(a)
        write(P + 108, 500, "f")
        call("prepare", i, ctrl)
        call("breachAnim", P, 77)
        assert animations[-1] == 172 and read(a) == 1
        assert [read(P + j, "f") for j in (72, 76, 80)] == speed
        assert read(P + 80, "f") > 36
        write(P + 64, -94, "f")
        write(P + 76, -42, "f")
        write(ctrl + 16, 0 if release else 0x8000, "H")
        call("prepare", i, ctrl)
        assert not read(a)
        if release:
            assert read(P + 12) == 0x01000889 and not read(v + 20)
        else:
            assert read(P + 12) == 0x300024D2 and read(v + 20) > 12
            call("swimStep", dst, P + 72)
            assert read(dst + 4, "f") == -42 and read(dst + 8, "f") > 36
            for t in range(9):
                call("finishPose", i, obj)
            assert not read(a + 4)
print(
    "All slots preserved fast swim velocity, stroke, reentry and slow jump isolation."
)
