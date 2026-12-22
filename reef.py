"""Reef, an original finned tide runner, and shared feather geometry."""

from math import cos, sin, tau
from struct import pack, pack_into
from pathlib import Path

BASE = 0x80650000
bank = bytearray(0x500)


def words(*v):
    return pack(">" + str(len(v)) + "I", *v)


def store(data):
    addr = BASE + len(bank)
    bank.extend(data)
    return addr


def shape(points, faces, color):
    assert len(points) <= 16
    data = bytearray()
    for x, y, z in points:
        shine = 0.76 + 0.28 * (x + y * 0.3 - z * 0.2) / max(1, abs(x) + abs(y) + abs(z))
        data.extend(
            pack(
                ">hhhHhhBBBB",
                round(x),
                round(y),
                round(z),
                0,
                0,
                0,
                *[min(255, round(c * shine)) for c in color],
                255
            )
        )
    return words(
        0x04000000 | (len(points) - 1) << 20 | len(data), store(data)
    ) + b"".join(words(0xBF000000, (a << 16 | b << 8 | c) * 10) for a, b, c in faces)


def group(*parts):
    return store(
        words(0xE7000000, 0, 0xB6000000, 0x23000, 0xFCFFFFFF, 0xFFFE793C)
        + b"".join(parts)
        + words(0xB7000000, 0x22000, 0xB8000000, 0)
    )


def oval(center, radius, col):
    p = [(1, 0, 0), (-1, 0, 0)]
    f = []
    for row in (0, 1):
        for j in range(7):
            a = tau * j / 7
            p.append((0.48 - row * 0.96, 0.91 * cos(a), 0.91 * sin(a)))
            u = 2 + j
            v = 2 + (j + 1) % 7
            if row:
                f.extend(
                    [(0, u, v), (1, v + 7, u + 7), (u, u + 7, v), (v, u + 7, v + 7)]
                )
    return shape(
        [tuple(a + b * c for a, b, c in zip(center, radius, k)) for k in p], f, col
    )


def fin(a, b, c, col):
    return shape(
        [a, b, c, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 12, (a[2] + b[2]) / 2 + 9)],
        [(0, 1, 2), (0, 3, 2), (3, 1, 2), (0, 3, 1)],
        col,
    )


navy = (16, 46, 99)
aqua = (11, 205, 202)
ice = (190, 255, 242)
sun = (255, 151, 35)
black = (12, 15, 49)
geo = bytearray(words(0x1D000000, 0x4000, 0x04000000))


def node(x=0, y=0, z=0, dl=0, child=True):
    geo.extend(pack(">BBhhhI", 19, 1, x, y, z, dl))
    if child:
        geo.extend(words(0x04000000))


def close(n):
    geo.extend(words(*([0x05000000] * n)))


node()
node(0, 68, 0, group(oval((0, 0, 0), (60, 58, 66), navy)))
node(
    dl=group(
        oval((86, 0, 0), (123, 62, 83), aqua),
        oval((86, 42, 0), (98, 28, 58), ice),
        fin((45, -40, 0), (157, -38, 0), (57, -134, 0), navy),
        oval((23, 0, 0), (21, 65, 84), sun),
    )
)
head = [
    oval((73, 0, 0), (92, 84, 93), aqua),
    oval((52, 48, 0), (49, 66, 74), ice),
    oval((91, 64, 0), (39, 34, 91), sun),
    oval((91, 73, 0), (31, 39, 86), navy),
    fin((133, 24, 0), (127, -51, 0), (203, -80, 0), sun),
]
for s in (-1, 1):
    head.extend(
        [
            oval((97, 102, 34 * s), (16, 12, 10), ice),
            fin((92, 0, 65 * s), (36, -9, 59 * s), (106, -55, 142 * s), aqua),
        ]
    )
node(190, 0, 0, group(*head), False)
for s in (1, -1):
    node(149, 0, s * 78)
    node(dl=group(oval((35, 0, 0), (67, 38, 38), navy)))
    node(
        78,
        0,
        0,
        group(
            oval((40, 0, 0), (65, 42, 39), aqua),
            fin((12, 0, 19), (76, 0, 22), (12, -4, 88), sun),
        ),
    )
    node(85, 0, 0, group(oval((12, 0, 0), (51, 42, 45), ice)), False)
    close(3)
close(1)
for s in (1, -1):
    node(0, 0, s * 35)
    node(dl=group(oval((50, 0, 0), (78, 41, 38), navy)))
    node(108, 0, 0, group(oval((47, 0, 0), (77, 36, 39), aqua)))
    node(
        108,
        0,
        0,
        group(
            oval((26, 8, 0), (84, 37, 48), navy), oval((99, 11, 0), (60, 19, 64), sun)
        ),
        False,
    )
    close(3)
close(3)
geo += words(0x03000000)
assert len(geo) < 512
bank[: len(geo)] = geo
for y in range(16):
    for x in range(16):
        c = None
        if (x - 7.5) ** 2 + (y - 8.5) ** 2 < 45:
            c = ice if y > 10 else aqua
        if 2 <= y < 6 and abs(x - 8) <= (y - 2):
            c = sun
        if 5 <= y <= 10 and 1 < x < 14:
            c = sun if y in (5, 10) or x in (2, 13) else navy
        if x in (5, 10) and y in (7, 8):
            c = ice
        if y in (7, 8) and x in (0, 1, 14, 15):
            c = aqua
        if c:
            pack_into(
                ">H",
                bank,
                512 + (16 * y + x) * 2,
                (c[0] >> 3) << 11 | (c[1] >> 3) << 6 | (c[2] >> 3) << 1 | 1,
            )
for i, h in enumerate(
    [140, 150, 132, 142, 130, 165, 128, 165, 145, 116, 142, 134, 91, 135]
):
    feathers = []
    for s in (-1, 1):
        for j in range(3):
            y = h - j * 8
            feathers.append(
                shape(
                    [
                        (s * 17, y, -9),
                        (s * (47 - j * 3), y + 9, -21),
                        (s * (75 - j * 8), y + 47 - j * 10, -43),
                        (s * 30, y + 14, -18),
                    ],
                    [(0, 1, 2), (0, 2, 3)],
                    [(255, 255, 255), (197, 232, 255), (124, 176, 249)][j],
                )
            )
    pack_into(">I", bank, 0x400 + 4 * i, group(*feathers))
assert len(bank) <= 65536
Path("reef.bin").write_bytes(bank)
