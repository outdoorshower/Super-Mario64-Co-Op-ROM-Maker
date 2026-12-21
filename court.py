"""Original 20-joint player and world-space projectiles. No extra ROM input."""

from pathlib import Path
import math
import struct
from glide import words, primitives


def install_court(d, bank, genesis):
    start = 0xA80000
    assert not any(d[start : start + 0x20000])
    buf = bytearray(0x20000)
    code = Path("hoop.bin").read_bytes()
    assert len(code) < 0x4000
    buf[: len(code)] = code
    cursor = 0x6000

    def store(data):
        nonlocal cursor
        off = cursor
        cursor += len(data)
        assert cursor <= len(buf) and cursor % 8 == 0
        buf[off:cursor] = data
        return 0x805E0000 + off

    begin, end, lathe, oval = primitives(store)
    red, black, white = (225, 22, 44), (25, 18, 26), (255, 252, 239)
    skin, brown = (142, 76, 45), (88, 39, 26)
    orange, green = (250, 105, 24), (58, 196, 62)

    def band(color, y1, y2, r, depth, axis="body", r2=None):
        lathe(
            color,
            [
                (0, y1, 0, r, depth, 1.1),
                (0, y2, 0, r if r2 is None else r2, depth * 0.94, 0.88),
            ],
            8,
            axis,
        )

    begin()
    oval(skin, 0, 180, 0, 45, 65, 41)
    lathe(
        red,
        [
            (0, 190, 0, 50, 45, 1.16),
            (0, 161, 0, 110, 66, 1.1),
            (0, 101, 0, 100, 66, 1),
            (0, 10, 0, 82, 59, 0.9),
            (0, -18, 0, 85, 58, 0.81),
        ],
        8,
    )
    band(white, 190, 181, 54, 52)
    band(black, 12, -9, 88, 64)
    band(white, 2, -5, 89, 65)
    # Front and back horned crest with a white blaze.
    for sign in (-1, 1):
        for side in (-1, 1):
            lathe(
                white,
                [
                    (side * 60, 142, sign * 68, 1, 1, 1),
                    (side * 43, 118, sign * 68, 10, 6, 1),
                    (side * 18, 110, sign * 68, 12, 6, 1),
                ],
            )
        lathe(
            black,
            [
                (0, 134, sign * 68, 0, 0, 1),
                (0, 116, sign * 68, 40, 9, 1),
                (0, 65, sign * 68, 19, 7, 1),
                (0, 60, sign * 68, 0, 0, 1),
            ],
        )
        oval(white, 0, 79, sign * 77, 17, 9, 4, 5)
    body = end()
    begin()
    lathe(
        skin,
        [
            (0, 144, 0, 0, 0, 1.18),
            (0, 134, 0, 48, 44, 1.16),
            (0, 99, 0, 66, 64, 1.1),
            (0, 47, 0, 64, 61, 0.96),
            (0, 5, 11, 45, 48, 0.85),
            (0, -6, 15, 0, 0, 0.8),
        ],
        8,
    )
    for sign in (-1, 1):
        oval(skin, sign * 64, 56, 0, 13, 22, 13, 5)
        oval(white, sign * 23, 73, 55, 16, 14, 9, 6)
        oval(black, sign * 20, 73, 63, 8, 11, 5, 5)
        oval(brown, sign * 25, 91, 55, 21, 5, 6, 5)
    oval(skin, 0, 51, 63, 16, 13, 13, 6)
    oval(brown, 0, 26, 57, 23, 7, 5, 6)
    oval(white, 0, 28, 62, 16, 3, 3, 5)
    head = end()
    begin()
    oval(skin, 0, -49, 0, 42, 78, 40, 7, "arm")
    band(black, -63, -84, 40, 42, "arm")
    arm = end()
    begin()
    oval(skin, 0, -52, 0, 34, 72, 33, 7, "arm")
    band(white, -69, -93, 34, 34, "arm")
    band(red, -78, -86, 35, 35, "arm")
    fore = end()
    begin()
    oval(skin, 0, -17, 0, 36, 47, 37, 7, "arm")
    oval(skin, 22, -17, 15, 21, 26, 25, 5, "arm")
    fist = end()
    begin()
    oval(red, 0, -45, 0, 58, 98, 63, 8, "limb")
    band(red, -50, -118, 55, 61, "limb", 52)
    band(black, -106, -123, 56, 60, "limb")
    band(white, -109, -115, 57, 61, "limb")
    oval(skin, 0, -130, 0, 41, 49, 42, 7, "limb")
    thigh = end()
    begin()
    oval(skin, 0, -52, 0, 38, 86, 35, 7, "limb")
    band(white, -75, -172, 35, 37, "limb", 31)
    band(red, -92, -102, 36, 38, "limb")
    calf = end()
    begin()
    oval(red, 0, 0, 31, 49, 44, 86, 8, "foot")
    oval(white, 0, -25, 33, 51, 22, 90, 8, "foot")
    oval(black, 0, 12, 44, 40, 29, 39, 6, "foot")
    shoe = end()
    geo = bytearray(words(0x1D000000, 0x4000, 0x04000000))

    def node(x=0, y=0, z=0, dl=0, child=True):
        geo.extend(struct.pack(">BBhhhI", 19, 1, x, y, z, dl))
        if child:
            geo.extend(words(0x04000000))

    def close(n):
        geo.extend(words(*([0x05000000] * n)))

    node()
    node(0, 164, 0, body)
    node()
    node(202, 6, 0, head, False)
    for side in (1, -1):
        node(151, 6, side * 103)
        node(dl=arm)
        node(111, 0, 0, fore)
        node(106, 0, 0, fist, False)
        close(3)
    close(1)
    for side in (1, -1):
        node(-5, 0, side * 44)
        node(dl=thigh)
        node(149, 0, 0, calf)
        node(176, 0, 0, shoe, False)
        close(3)
    close(3)
    geo.extend(words(0x03000000))
    if genesis:
        assert len(geo) < 512 and not any(bank[0x6600:0x6800])
        bank[0x6600 : 0x6600 + len(geo)] = geo
        bank[0x6020:0x6038] = words(0x02010000, 0x5A6600, 0x02010000, 0x5A6C00, 0x05000000, 0x03000000)
        for i in range(2):
            struct.pack_into(">I", d, 0x1299B0 + 108 * i, 0x0E000009)
        bank[0x44C0:0x4500] = bank[0x4400:0x4440]
        # A small hand-drawn HUD portrait.
        pix = [
            "     aaaaaa     ",
            "   aassssssaa   ",
            "  assssssssssa  ",
            "  assssssssssa  ",
            "  assssssssssa  ",
            "  akkkaaaakkka  ",
            " saswwksskwwsas ",
            " saswwksskwwsas ",
            " sassssaassssas ",
            "  assssaassssa  ",
            "   assaaaaassa  ",
            "   aaswwwssaa   ",
            "    aassssaa    ",
            "  rrraaaaaarrr  ",
            " rwwrrrrrrrrwwr ",
            "rrkrrrrrrrrrrkrr",
        ]
        pal = {" ": 0, "a": 0x5189, "s": 0x924B, "k": 0x1085, "r": 0xD885, "w": 65535}
        assert all(len(row) == 16 for row in pix)
        bank[0x4800:0x4A00] = struct.pack(
            ">256H", *(pal[ch] for row in pix for ch in row)
        )

    def graph(index):
        ptr = end()
        off = 0x5000 + 32 * index
        addr = 0x805E0000 + off
        buf[off : off + 24] = words(0x001B0101, addr, addr, 0, 0, ptr)

    begin()
    oval(orange, 0, 0, 0, 34, 34, 34, 8, "ball")
    for axis in ("body", "ball", "limb"):
        band(black, 2, -2, 35, 35, axis)
    graph(7)
    begin()
    oval(white, 0, 0, 0, 34, 31, 34, 8, "ball")
    for side in (-1, 1):
        oval(black, side * 11, 2, 30, 4, 8, 4, 5, "ball")
        lathe(
            green,
            [
                (0, 22, 0, 3, 3, 1),
                (side * 14, 46, 0, 14, 11, 1),
                (side * 28, 62, 0, 0, 0, 1.14),
            ],
            6,
            "ball",
        )
    oval(green, 0, 46, 0, 10, 22, 10, 5, "ball")
    graph(0)
    for i, c in [
        (1, (30, 241, 65)),
        (2, (255, 42, 16)),
        (4, (255, 211, 0)),
        (5, (167, 44, 255)),
    ]:
        begin()
        lathe(
            c,
            [
                (0, 60, -18, 0, 0, 1),
                (0, 16, 0, 26, 26, 1.1),
                (0, -6, 0, 34, 34, 1),
                (0, -28, 0, 20, 20, 0.84),
                (0, -33, 0, 0, 0, 0.8),
            ],
            8,
            "ball",
        )
        for side in (-1, 1):
            oval((255, 242, 155), 0, -9, side * 24, 16, 20, 11, 6, "ball")
        graph(i)
    d[start : start + len(buf)] = buf
