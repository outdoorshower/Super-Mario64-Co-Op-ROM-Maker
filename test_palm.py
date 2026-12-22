"""Simulate the right-hand render callbacks and shot release in each slot."""

from test_flight import m, call, read, write, Path, P, ctrl, obj
from unicorn.mips_const import UC_MIPS_REG_V0

m.mem_write(0x5E0000, Path("hoop.bin").read_bytes())
m.mem_write(P & 0x7FFFFF, bytes(256))
node, matrix, state = 0x805E6000, 0x805E6100, 0x805E4000
write(P + 136, obj)
write(P + 174, 0x880, "H")
write(P + 12, 0x0C400201)
write(0x805E50F4, 0x805EE650)
write(0x80386000, 0, "f")
write(0x80387000, 1, "f")
write(obj + 28, 0, "H")
write(ctrl + 16, 0, "H")
write(ctrl + 18, 0, "H")


def render(expected):
    call("palmBall", 1, node, matrix)
    assert m.reg_read(UC_MIPS_REG_V0) == (0x805EE650 if expected else 0)


for i in range(4):
    m.mem_write(0x5E4000, bytes(1024))
    write(0x80580004, 7 << (24 - 8 * i))
    call("playHoop", i, ctrl, i % 2, 0)
    for k in range(3):
        write(matrix + 20*k, 0.25, "f")
        write(matrix + 48 + 4*k, 100, "f")
        write(obj + 32 + 4*k, 200, "f")
    call("palmRoot", 1, node, matrix)
    for offset in [(40, 100, 25), (-16, 170, 53)]:
        for k, x in enumerate(offset):
            write(matrix + 48 + 4*k, 100 + x, "f")
        render(True)
        assert [read(state+944+4*k, "f") for k in range(3)] == [200+x for x in offset]
    call("playHoop", i, ctrl, i % 2, 1)
    render(False)
    call("playHoop", i, ctrl, i % 2, 0)
    render(True)
    write(0x80580004, 0)
    render(False)
print("All four slots passed grip, release origin, occupied hands and roster switch checks.")
