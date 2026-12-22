"""Simulate the complete punch envelope on both sides of the seated rig."""

from test_flight import m, call, read, write
import struct

v = 0x805A8300
native = struct.pack(">63h", *[100 + i * 280 for i in range(63)])
for t in range(1, 25):
    for racket in (0, 1):
        m.mem_write(v & 0x7FFFFF, native)
        call("mountedStrike", v, t, racket)
        out = m.mem_read(v & 0x7FFFFF, 126)
        assert out[:18] == native[:18] and out[78:] == native[78:]
        assert out[18:24] != native[18:24] and out[24:30] != native[24:30]
        if not racket:
            for arm in (5, 9):
                offset = (3 + arm * 3) * 2
                assert out[offset : offset + 18] != native[offset : offset + 18]
print(
    "Both arms, head, torso and preserved seated lower body passed for all punch frames."
)
import test_flight as harness
from test_flight import P, a, obj

harness.pose_buffer = v
write(0x80580004, 9, "B")
write(a + 26, 9, "B")


def rig(action, count):
    write(P + 12, action)
    out = []
    for _ in range(count):
        call("extras", obj, 0)
        out.append(struct.unpack(">24h", m.mem_read(v & 0x7FFFFF, 48)))
    return out


idle = rig(0xC400201, 32)
assert len({r[16] for r in idle}) == 5
assert all(not any(r[:9]) for r in idle)
punch = rig(0x800380, 12)
assert punch[4][15] and punch[4][16] and min(punch[4][18], punch[4][21]) < -15000
for act, n in [(0x01000883, 17), (0x008008A9, 9)] * 2:
    angles = [r[3] for r in rig(act, n + 3)]
    assert len(set(angles)) == n and angles[n - 1 :] == [0] * 4, angles
print("R2c idle, head-led punch, backflip and repeat ground-pound rotation passed.")

roll = [r[5] for r in rig(0x01000887, 24)]
assert len(set(roll)) == 20 and roll[19:] == [0] * 5
print("20Bot completed a full side flip and settled upright.")
