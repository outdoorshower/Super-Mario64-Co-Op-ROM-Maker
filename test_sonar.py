"""Regression cases for independent running punches and the folded knee."""

from test_motion import rig, write, read, m, P, a, obj, call
from test_flight import ctrl, Path, ray, pool

rig(0x0C400201, 1)
for act in (0x01000887, 0x010008A6, 0x010008AD):
    frames = rig(act, 25)
    assert all(r[5] == 0 for r in frames)
    assert len(set(r[3] for r in frames)) >= 13 and frames[-1][3] == 0
write(P + 64, 150, "f")
rig(0xC008221, 6)
assert read(a + 61, "B") == 150 and read(obj + 36, "f") == 112.5
import math

for j in range(16):
    write(0x80386000 + j * 1024, math.sin(j * math.pi / 8), "f")
frames = rig(0x04008448, 24)
assert len(set(r[18] for r in frames)) > 6
assert all(r[18] + r[21] == -10200 for r in frames)
rig(0x0C008222, 6)
assert not read(a + 61, "B")
write(P + 124, 0)
write(P + 132, 0)
write(P + 12, 0x04000440)
write(P + 84, 31, "f")
write(P + 32, 29, "f")
write(0x8033B44C, 0xB0000)
write(pool + 0x20C, 0x800B472C)
write(pool + 0x74, 1, "H")
write(pool + 2, 1, "H")
write(pool + 0x9C, 0)
write(pool + 0x134, 0)
for k in range(3):
    write(pool + 160 + 4 * k, read(P + 60 + 4 * k, "f"), "f")
for t in range(40):
    write(ctrl + 16, 0x4000, "H")
    write(ctrl + 18, 0x4000 if t in (0, 10, 20) else 0, "H")
    call("moves", 0, ctrl)
    call("extras", obj, 0)
    assert read(P + 12) == 0x04000440
    assert read(P + 84, "f") == 31 and read(P + 32, "f") == 29
    assert not read(ctrl + 18, "H") & 0x4000
assert read(pool + 0x134) == 0xC005
print("Vertical rolls, deep crouch, alternating crawl, moving jabs and laser passed.")
