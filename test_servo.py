"""Check 20Bot sound dispatch, cooldowns and character isolation on MIPS."""
from test_flight import m, call, read, write, ctrl, obj, P, Path, UC_HOOK_CODE
from unicorn.mips_const import UC_MIPS_REG_A0, UC_MIPS_REG_A1, UC_MIPS_REG_PC, UC_MIPS_REG_RA

m.mem_write(0x640000, Path("tide.bin").read_bytes())
heard = []


def queue(m, address, size, data):
    assert m.reg_read(UC_MIPS_REG_A1) == obj + 84
    heard.append((m.reg_read(UC_MIPS_REG_A0) >> 16) & 63)
    m.reg_write(UC_MIPS_REG_PC, m.reg_read(UC_MIPS_REG_RA))


m.hook_add(UC_HOOK_CODE, queue, begin=0x8031EB08, end=0x8031EB08)
write(P + 136, obj)
write(P + 156, ctrl)
write(P + 124, 0)
write(P + 132, 0)
for i in range(4):
    a = 0x805A8000 + 4096 * i
    for char in (8, 9):
        heard.clear()
        write(0x80580004 + i, char, "B")
        for t in range(70):
            write(0x8032D5D4, 500 + t + char * 100)
            act = 0x00800380 if t < 14 else 0x0100088C if t < 65 else 0x008008A9
            write(P + 12, act)
            call("prepare", i, ctrl)
            write(a + 46, int(14 <= t < 65), "B")
            write(a + 47, int(t == 14), "B")
            write(a + 49, t if t < 14 else 0, "B")
            write(P + 76, 0, "f")
            write(P + 84, 0, "f")
            call("finishPose", i, obj)
        assert heard == ([37, 36, 61, 63, 63, 62] if char == 9 else []), heard
print("Four slots passed robot sound scheduling and isolation.")
