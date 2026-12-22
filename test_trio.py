"""Compiled family abilities, with engine calls simulated by test_flight."""

from test_flight import m, read, write, call, Path, P, ctrl, obj, a, ray

m.mem_write(0x5E0000, Path("hoop.bin").read_bytes())
m.mem_write(P & 0x7FFFFF, bytes(256))
m.mem_write(0x5AC080, bytes(64))
m.mem_write(a & 0x7FFFFF, bytes(256))
write(P + 136, obj)
write(P + 174, 0x880, "H")
write(P + 12, 0x0C400201)
write(a, obj)
who = 0x80580004
g = 0x805E4000
write(who, 10, "B")
write(ctrl + 16, 0x4000, "H")
write(ctrl + 18, 0, "H")
for i in range(11):
    call("playHoop", 0, ctrl, 0, 0)
assert read(g) == 0
call("playHoop", 0, ctrl, 0, 0)
assert read(g) == 1 and read(ray + 20) == 0x80610E00
write(P + 12, 0x03000880)
write(ctrl + 16, 0x8000, "H")
write(ctrl + 18, 0x8000, "H")
call("moves", 0, ctrl)
assert read(P + 76, "f") == 44
write(P + 76, -8, "f")
write(ctrl + 18, 0x8000, "H")
call("moves", 0, ctrl)
assert read(P + 76, "f") == -8
write(who, 11, "B")
write(P + 76, -25, "f")
call("moves", 0, ctrl)
assert read(P + 76, "f") == -5
write(ctrl + 16, 0, "H")
write(P + 76, -31, "f")
call("moves", 0, ctrl)
assert read(P + 76, "f") == -31
write(who, 12, "B")
write(P + 12, 0x04000440)
write(P + 84, 32, "f")
write(P + 32, 32, "f")
for i in range(10):
    call("extras", obj, 0)
assert read(P + 84, "f") == 57
write(P + 12, 0x00800380)
write(ctrl + 18, 0x4000, "H")
call("playHoop", 0, ctrl, 0, 0)
assert read(g) == 2 and read(ray + 20) == 0x80610E20
write(ctrl + 18, 0, "H")
write(P + 12, 0x008008A9)
call("playHoop", 0, ctrl, 0, 0)
write(P + 12, 0x0080023C)
call("playHoop", 0, ctrl, 0, 0)
assert read(g) == 8 and read(g + 4) == 1
print(
    "Disc charge, extra jump limit, float release, sprint, flower punch and six-way slam passed."
)
from test_flight import hook, UC_HOOK_CODE, pool

# Unicorn MIPS32 lacks the N64 SDL/SDR zero and radius store pair.
code = Path("hoop.bin").read_bytes()
off = code.index(bytes.fromhex("b3c10094"))
assert code[off + 8 : off + 12] == bytes.fromhex("b7c1009b")
m.mem_write(0x5E0000 + off, bytes.fromhex("afc00094"))
m.mem_write(0x5E0000 + off + 8, bytes.fromhex("afc10098"))
for pc in [0x80380E8C, 0x80381900]:
    m.hook_add(UC_HOOK_CODE, hook, begin=pc, end=pc)
for id in (10, 12):
    m.mem_write(g & 0x7FFFFF, bytes(0x1000))
    write(P + 12, 0x0C400201)
    write(who, id, "B")
    write(ctrl + 16, 0x4000, "H")
    write(ctrl + 18, 0x4000, "H")
    write(P + 46, 0, "H")
    for j in range(12 if id == 10 else 1):
        call("playHoop", 0, ctrl, 0, 0)
    write(ray + 0x20C, 0x80002A48)
    write(pool + 0x74, 1, "H")
    write(pool + 2, 1, "H")
    write(pool + 0x20C, 0x8000472C)
    write(pool + 0x134, 0)
    write(pool + 0x9C, 0)
    write(pool + 168, 81, "f")
    other = g + 32 + 60
    write(who + 1, 2, "B")
    write(other, obj + 8)
    write(other + 8, 2)
    write(other + 24, 1)
    write(other + 56, 81, "f")
    call("tickHoops")
    assert read(pool + 0x134) == 0xC001
    assert read(other + 40) and not read(g + 32 + 40)
print(
    "Both projectiles hit an enemy and pushed a teammate without hitting the thrower."
)
