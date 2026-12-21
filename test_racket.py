"""Compiled MIPS racket and enemy checks using the flight simulation harness."""

from test_flight import m, read, write, call, Path, P, ctrl, pool, obj, ray

m.mem_write(0x5E0000, Path("hoop.bin").read_bytes())
m.mem_write(P & 0x7FFFFF, bytes(256))
m.mem_write(0x5AC080, bytes(64))
R = 0x805E4800
A = 0x80594000
shot = A + 56
write(P + 136, obj)
write(P + 174, 0x880, "H")
write(P + 12, 0x0C400201)
write(0x80580004, 5, "B")
write(0x80387000, 1, "f")
write(pool + 0x74, 1, "H")
write(pool + 0x134, 0)
write(pool + 168, 145, "f")
write(0x8032D5D4, 300)
write(ctrl + 18, 0x4000, "H")
call("playHoop", 0, ctrl, 0, 0)
assert read(R + 12) == 12 and not read(pool + 0x134)
write(ctrl + 18, 0, "H")
call("playHoop", 0, ctrl, 0, 0)
assert read(R + 28) == 1 and read(pool + 0x134) == 0xC001
assert read(pool + 168, "f") == 241 and read(pool + 184, "f") == 62
call("playHoop", 0, ctrl, 0, 0)
assert read(R + 28) == 1
write(A, 0x59534849)
write(ray + 0x74, 1, "H")
write(ray + 0x20C, 0x80002A48)
write(ray + 0x110, 0x59534849)
write(shot, ray)
write(shot + 8, 95, "f")
write(shot + 12, 150, "f")
write(shot + 20, -1, "f")
write(shot + 24, 12)
write(pool + 0x74, 0, "H")
# Unicorn MIPS32 lacks the N64 SDL/SDR pair used for the wall-query struct.
# Lower this immediate store to the equivalent pair of aligned stores.
from unicorn import UC_HOOK_CODE
from unicorn.mips_const import UC_MIPS_REG_V0, UC_MIPS_REG_PC, UC_MIPS_REG_RA


def empty_world(cpu, pc, size, user):
    cpu.reg_write(UC_MIPS_REG_V0, 0)
    cpu.reg_write(UC_MIPS_REG_PC, cpu.reg_read(UC_MIPS_REG_RA))


m.hook_add(UC_HOOK_CODE, empty_world, begin=0x80380E8C, end=0x80380E8C)
code = Path("attack.bin").read_bytes()
off = code.index(bytes.fromhex("3c014210b3c1007c")) + 4
assert code[off + 16 : off + 20] == bytes.fromhex("b7c10083")
m.mem_write(0x590000 + off, bytes.fromhex("afc0007c"))
m.mem_write(0x590000 + off + 16, bytes.fromhex("afc10080"))
call("tickShots")
assert read(R + 24) == 1 and read(shot + 20, "f") > 1.2
call("tickShots")
assert read(R + 24) == 1
print(
    "Waluigi hit once for +96 displacement and 62 speed, returned incoming fire once at 1.24x."
)

# Behind the player, outside the contact frames, or after a slot switch.
for timer, z, avatar in [(9, -120, 5), (12, 90, 5), (3, 150, 5), (9, 100, 2)]:
    write(R + 12, timer)
    write(0x80580004, avatar, "B")
    write(shot + 12, z, "f")
    write(shot + 20, -1, "f")
    call("tickShots")
    assert read(R + 24) == 1 and read(shot + 20, "f") == -1
print("Rear, wind-up, recovery and switched-character shots passed through.")

# A reflected or direct fireball must thaw instead of converting to a coin.
write(pool + 0x74, 1, "H")
write(pool + 0x134, 0)
write(pool + 0x1CC, 0x80300000)
write(pool + 168, 180, "f")
call("freeze", pool)
assert read(pool + 0x1CC) == 0x805710A0
projectile = ray + 0x260
write(projectile + 0x74, 1, "H")
write(projectile + 0x20C, 0x80002A48)
write(projectile + 0x110, 0x59534849)
write(shot, projectile)
write(shot + 12, 120, "f")
write(shot + 20, 1, "f")
write(shot + 24, 10)
call("tickShots")
assert read(pool + 0x1CC) == 0x80300000 and read(pool + 0x74, "H") == 1
assert not read(shot) and not read(pool + 0x134)
call("freeze", pool)
write(P + 12, 0x00800380)
write(P + 68, 30, "f")
write(P + 84, 0, "f")
call("shove")
assert read(0x80573010 + 52, "f") == 36
print("Fireball thawed an enemy alive. Punch initiated sliding.")
