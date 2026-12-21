"""Run compiled input and impact code against a small simulated engine."""

import struct, subprocess
from pathlib import Path
from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE
from unicorn.mips_const import *

m = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_BIG_ENDIAN)
m.mem_map(0, 0x800000)


def write(a, v, fmt="I"):
    m.mem_write(a & 0x7FFFFF, struct.pack(">" + fmt, v))


def read(a, fmt="I"):
    return struct.unpack(">" + fmt, m.mem_read(a & 0x7FFFFF, struct.calcsize(fmt)))[0]


for name, addr in [("attack", 0x590000), ("bros", 0x5A0000), ("flight", 0x5AC100)]:
    m.mem_write(addr, Path(name + ".bin").read_bytes())
symbols = {
    s[2]: int(s[0], 16)
    for line in subprocess.check_output(
        ["mips-linux-gnu-nm", "live.elf"], text=True
    ).splitlines()
    if len(s := line.split()) == 3
}
P = 0x8033B170
a = 0x805A8000
ctrl = 0x8033AF90
pool = 0x8033D488
obj = pool + 0x260
ray = obj + 0x260
barrier = 900


def hook(m, addr, size, user):
    key = m.reg_read(UC_MIPS_REG_A0)
    result = 0
    if addr == 0x80252CF4:
        write(P + 12, m.reg_read(UC_MIPS_REG_A1))
    if addr == 0x8029EDCC:
        result = ray
        write(ray + 0x74, 1, "H")
    if addr == symbols["wall"]:
        result = int(
            struct.unpack(">f", struct.pack(">I", m.reg_read(UC_MIPS_REG_A2)))[0]
            >= barrier
        )
    m.reg_write(UC_MIPS_REG_V0, result)
    m.reg_write(UC_MIPS_REG_PC, m.reg_read(UC_MIPS_REG_RA))


for addr in (
    0x80252CF4,
    0x8031EB00,
    0x8029EDCC,
    0x8037A9A8,
    symbols["wall"],
    symbols["burst"],
    symbols["frame"],
):
    m.hook_add(UC_HOOK_CODE, hook, begin=addr, end=addr)


def call(name, *args):
    for i, x in enumerate(args):
        m.reg_write(UC_MIPS_REG_A0 + i, x)
    m.reg_write(UC_MIPS_REG_SP, 0x80700000)
    m.reg_write(UC_MIPS_REG_RA, 0x80100000)
    m.emu_start(symbols[name], 0x80100000, count=300000)
    assert m.reg_read(UC_MIPS_REG_PC) == 0x80100000


def step(held=0, pressed=0, stick=0):
    write(ctrl + 16, held, "H")
    write(ctrl + 18, pressed, "H")
    write(ctrl + 2, stick, "h")
    write(0x8032D5D4, read(0x8032D5D4) + 1)
    call("flightInput", a, ctrl, 8)


write(P + 136, obj)
write(a + 26, 8, "B")
write(a + 36, 1, "H")
write(0x80387000, 1, "f")
write(P + 12, 0x03000880)
write(0x8032D5D4, 100)
step(0x4000, 0x4000)
assert read(P + 12) == 0x0100088C and read(P + 84, "f") == 44
for _ in range(120):
    step()
assert read(P + 76, "f") == read(P + 84, "f") == 0
write(P + 32, 24, "f")
step(stick=65)
assert read(P + 76, "f") == 0 and read(P + 84, "f") == 24
step(0x4000, 0x4000, 70)
assert read(P + 76, "f") == 16
step(0x4000, 0, -70)
assert read(P + 76, "f") == -11
step(0x2000, 0x2000)
assert read(P + 12) == 0x008008A9
write(a + 32, read(P + 12))
write(P + 12, 0x0080023C)
write(pool + 168, 300, "f")
write(pool + 0x74, 1, "H")
write(pool + 2, 1, "H")
write(pool + 0x20C, 0x8000472C)
write(P + 0x94, 0x8033C000)
call("flightPose", a, obj)
assert read(pool + 0x134) == 0xC004
call("flightTick")
assert read(0x8033C008, "f") == 16 and read(P + 64, "f") == 0
write(P + 136, obj + 8)
write(P + 68, 100, "f")
call("flightInput", a + 4096, ctrl, 1)
assert read(P + 76, "f") == 32
write(P + 136, obj)
write(P + 68, 0, "f")
write(P + 12, 0x0C400201)
write(pool + 0x134, 0)
for _ in range(11):
    step(0x4000)
assert read(pool + 0x134) == 0
barrier = 192
step(0x4000)
assert read(0x805AC080 + 44, "f") == 176
assert read(pool + 0x134) == 0
barrier = 900
step(0x4000)
assert read(pool + 0x134) == 0xC005
write(P + 136, obj + 8)
write(P + 68, 150, "f")
call("flightInput", a + 8192, ctrl, 1)
assert read(P + 76, "f") == 13
step()
step()
call("flightTick")
assert not read(ray + 0x74, "H")
print(
    "Flight, hover, climb, descent, slam, beam, knockback, clipping and cleanup passed."
)
