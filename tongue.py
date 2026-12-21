"""Generate a shaded tongue with a rounded tip in N64 Fast3D format."""

import math
import struct
from pathlib import Path


def attack_bank():
    base = 0x80590000
    bank = bytearray(0x4000)
    code = Path("attack.bin").read_bytes()
    assert len(code) < 0x3000
    bank[: len(code)] = code
    node = base + 0x3000
    struct.pack_into(">6I", bank, 0x3000, 0x001B0101, node, node, 0, 0, node + 32)
    dl = [(0xE7000000, 0), (0xB6000000, 0x22000), (0xFCFFFFFF, 0xFFFE793C)]
    # Sixteen vertices per batch, two rings and eight sides.
    at = 0x3800
    rings = [(0, 10), (150, 12), (370, 13), (395, 22), (418, 26), (440, 18), (448, 0)]
    for left, right in zip(rings, rings[1:]):
        dl.append((0x04F00100, base + at))
        for z, r in [left, right]:
            for i in range(8):
                a = i * math.pi / 4
                shade = (1 + math.sin(a)) * 0.5
                struct.pack_into(
                    ">hhhHhhBBBB",
                    bank,
                    at,
                    round(r * math.cos(a)),
                    round(r * math.sin(a)),
                    z,
                    0,
                    0,
                    0,
                    int(185 + 70 * shade),
                    int(12 + 72 * shade),
                    int(52 + 75 * shade),
                    255,
                )
                at += 16
        for i in range(8):
            j = (i + 1) % 8
            for a, b, c in [(i, j, i + 8), (j, j + 8, i + 8)]:
                dl.append((0xBF000000, (a * 10 << 16) | (b * 10 << 8) | (c * 10)))
    dl.extend([(0xB7000000, 0x22000), (0xB8000000, 0)])
    for index, words in enumerate(dl):
        struct.pack_into(">II", bank, 0x3020 + 8 * index, *words)
    assert at <= len(bank) and 0x3020 + 8 * len(dl) <= 0x3800
    return bank
