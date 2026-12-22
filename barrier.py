"""Generate a transparent blue shell with scrolling lightning and bright rims."""

from math import sin, cos, tau
from struct import pack, pack_into
from pathlib import Path

base = 0x80648000
buf = bytearray(32)


def store(data):
    addr = base + len(buf)
    buf.extend(data)
    return addr


def words(*v):
    return pack(">" + str(len(v)) + "I", *v)


for frame in range(4):
    dl = bytearray(words(0xE7000000, 0, 0xB6000000, 0x23000, 0xFCFFFFFF, 0xFFFE793C))

    def ribbon(points):
        for i in range(0, len(points) - 1, 7):
            verts = bytearray()
            for pair in points[i : i + 8]:
                for a, y, r, col in pair:
                    verts += pack(
                        ">hhhHhhBBBB",
                        round(sin(a) * r),
                        round(y),
                        round(cos(a) * r),
                        0,
                        0,
                        0,
                        *col
                    )
            n = len(verts) // 16
            dl.extend(words(0x04000000 | (n - 1) << 20 | len(verts), store(verts)))
            for k in range(0, n - 2, 2):
                dl.extend(
                    words(
                        0xBF000000,
                        (k << 16 | (k + 1) << 8 | k + 2) * 10,
                        0xBF000000,
                        ((k + 1) << 16 | (k + 3) << 8 | k + 2) * 10,
                    )
                )

    n = 14
    r = [149, 158, 166, 158][frame]
    for y, h, ra, rb, a, b in [
        (0, 44, 0.68, 1, 112, 35),
        (44, 130, 1, 1, 35, 27),
        (130, 188, 1, 0.48, 27, 73),
    ]:
        ribbon(
            [
                [
                    (tau * j / n, y, r * ra, (20, 132, 255, a)),
                    (tau * j / n, h, r * rb, (51, 209, 255, b)),
                ]
                for j in range(n + 1)
            ]
        )
    for h in [42, 127]:
        ribbon(
            [
                [
                    (tau * j / n, h - 4, r, (22, 143, 255, 140)),
                    (tau * j / n, h + 4, r, (158, 255, 255, 219)),
                ]
                for j in range(n + 1)
            ]
        )
    for j in range(6):
        a = tau * (j + frame / 4) / 6
        ribbon(
            [
                [
                    (a + shift, y, r * size, (94, 245, 255, 254)),
                    (a + shift + 0.064, y, r * size, (50, 125, 255, 165)),
                ]
                for y, shift, size in [
                    (10, 0.22, 0.78),
                    (57, 0, 1.03),
                    (65, 0.14, 1.04),
                    (104, -0.03, 1.04),
                    (114, 0.11, 1.04),
                    (166, -0.05, 0.72),
                ]
            ]
        )
    dl += words(0xB7000000, 0x22000, 0xB8000000, 0)
    pack_into(">I", buf, frame * 4, store(dl))
print(len(buf))
assert len(buf) <= 0x6000
Path("barrier.bin").write_bytes(buf)
