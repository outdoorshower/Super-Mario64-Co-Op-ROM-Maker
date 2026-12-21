"""Generate the optional glider from a local Sonic & Knuckles cartridge."""

import hashlib
import math
from pathlib import Path
import struct


def tiles(data):
    # Nemesis prefix table and inline runs, one nibble per pixel.
    assert data[:2] == bytes((0, 12))
    p = 2
    table = {}
    while data[p] != 255:
        if data[p] & 128:
            color = data[p] & 15
            p += 1
        spec, key = data[p : p + 2]
        p += 2
        table[(spec & 15, key)] = (1 + (spec >> 4), color)
    stream = iter(int(v) for byte in data[p + 1 :] for v in f"{byte:08b}")

    def take(n):
        k = 0
        for _ in range(n):
            k = 2 * k + next(stream)
        return k

    pix = []
    while len(pix) < 12 * 64:
        key = 0
        for bits in range(1, 9):
            key = key * 2 + take(1)
            if bits == 6 and key == 63:
                run, color = take(3) + 1, take(4)
                break
            if (bits, key) in table:
                run, color = table[bits, key]
                break
        else:
            raise ValueError("Invalid life tile")
        pix.extend([color] * run)
    return pix


def cartridge(path):
    d = Path(path).read_bytes()
    if (
        hashlib.sha256(d).hexdigest()
        != "e5b22f27b66526b51dcd8a07e41dd715f3156d95f83d49ab625be51f364ae0f2"
    ):
        raise ValueError("Expected the standalone US Genesis Sonic & Knuckles image")
    raw = tiles(d[0x190E4C:0x190F4A])
    pal = [
        tuple(((c >> s) & 14) * 255 // 14 for s in (0, 4, 8))
        for c in struct.unpack_from(">16H", d, 0xA8AFC)
    ]
    # Only the first four tiles are the face. Keep the white eye and mouth.
    face = {}
    for y in range(2, 15):
        for x in range(16):
            c = raw[64 * (2 * (x // 8) + y // 8) + 8 * (y % 8) + x % 8]
            if c == 1 and not (7 <= x <= 10 and 6 <= y <= 10):
                continue
            if y == 14:
                continue
            if y >= 13 and x >= 12:
                continue
            face[x, y - 2] = tuple(round(v * 31 / 255) for v in pal[c])
    return pal, face


def words(*v):
    return struct.pack(">" + str(len(v)) + "I", *v)


def generate(bank, pal, icon):
    # Short rings let Fast3D draw each band from its 16-vertex cache.
    start = 0x2C000
    assert not any(bank[start:])
    data = bytearray()

    def store(buf):
        at = start + len(data)
        data.extend(buf)
        assert len(data) % 8 == 0 and at + len(buf) <= len(bank), len(data)
        return 0x805A0000 + at

    red = (pal[3][0] + 24, 24, 44)
    dark = (139, 10, 35)
    tan = pal[10]
    black = (26, 16, 30)
    white = (255, 253, 250)
    gold = (255, 203, 21)
    green = (16, 171, 80)
    gray = (156, 176, 194)
    begin, end, lathe, oval = primitives(store)

    begin()
    oval(red, 0, 64, 0, 85, 124, 71)
    lathe(
        white,
        [
            (0, 146, 42, 66, 21, 1.1),
            (0, 128, 62, 59, 25, 1.05),
            (0, 92, 68, 32, 14, 1),
            (0, 88, 64, 0, 4, 0.95),
        ],
    )
    lathe(
        red,
        [
            (0, 12, -30, 29, 25, 1),
            (0, 8, -106, 19, 21, 0.9),
            (0, 51, -149, 6, 6, 0.86),
            (0, 60, -157, 0, 0, 0.87),
        ],
        5,
    )
    body = end()
    begin()
    oval(red, 0, 57, -12, 142, 134, 128, 8)
    # Swept locks framing the face, tipped behind the shoulders.
    for sign in (-1, 1):
        for x, z, drop in [(110, 32, 143), (86, -69, 165), (32, -112, 141)]:
            lathe(
                red,
                [
                    (sign * x * 0.53, 155, z * 0.5, 19, 25, 1.05),
                    (sign * x, 83, z, 52, 55, 1.1),
                    (sign * x * 1.28, -8, z - 26, 48, 53, 0.96),
                    (sign * x * 1.45, -95, z - 58, 30, 39, 0.8),
                    (sign * x * 1.6, -drop, z - 98, 0, 0, 0.64),
                ],
                6,
            )
        oval(white, sign * 45, 64, 97, 51, 70, 30)
        oval((67, 34, 93), sign * 40, 54, 125, 15, 37, 11, 6)
        oval(black, sign * 40, 56, 132, 10, 29, 8, 5)
        oval(white, sign * 37, 73, 140, 5, 10, 5, 5)
        lathe(
            red,
            [
                (sign * 90, 156, 76, 15, 12, 1.08),
                (sign * 67, 132, 94, 50, 36, 1.1),
                (sign * 29, 99, 117, 43, 23, 0.91),
                (0, 72, 129, 4, 5, 0.75),
            ],
            6,
        )
    oval(tan, 0, -12, 87, 108, 58, 77, 8)
    oval(black, 0, 15, 163, 22, 17, 25, 6)
    oval(black, 47, -25, 146, 26, 4, 6, 6)
    head = end()
    begin()
    lathe(
        red,
        [
            (0, 24, 0, 0, 0, 1),
            (0, 4, 0, 30, 30, 1),
            (0, -86, 0, 25, 26, 0.88),
            (0, -100, 0, 0, 0, 0.8),
        ],
        6,
        "arm",
    )
    arm = end()
    begin()
    lathe(
        red,
        [(0, 20, 0, 0, 0, 1), (0, 0, 0, 26, 26, 1), (0, -68, 0, 32, 32, 0.91)],
        6,
        "arm",
    )
    oval(white, 0, -66, 0, 53, 26, 51, 6, "arm")
    glove = end()
    begin()
    oval(white, 0, -36, 0, 67, 72, 69, 7, "arm")
    for sgn in [-1, 1]:
        lathe(
            white,
            [(sgn * 32, -72, 13, 28, 31, 1.12), (sgn * 41, -159, 28, 0, 0, 0.81)],
            6,
            "arm",
        )
    fist = end()
    begin()
    lathe(
        red,
        [
            (0, 18, 0, 0, 0, 1),
            (0, 0, 0, 37, 37, 1),
            (0, -76, 0, 32, 32, 0.95),
            (0, -105, 0, 0, 0, 0.9),
        ],
        6,
        "limb",
    )
    leg = end()
    begin()
    lathe(
        red,
        [(0, 19, 0, 0, 0, 1), (0, 0, 0, 33, 33, 1), (0, -62, 0, 42, 42, 0.95)],
        6,
        "limb",
    )
    oval(green, 0, -42, 0, 63, 38, 61, 7, "limb")
    shin = end()
    begin()
    oval(red, 0, -6, 36, 64, 52, 107, 8, "foot")
    lathe(
        gold,
        [
            (0, -21, 36, 65, 108, 1.08),
            (0, -42, 36, 66, 111, 0.95),
            (0, -47, 36, 0, 0, 0.78),
        ],
        8,
        "foot",
    )
    oval(gray, 0, 19, 81, 56, 19, 45, 6, "foot")
    for sign in [-1, 1]:
        oval(black, 28 * sign, 35, 87, 9, 5, 9, 5, "foot")
    shoe = end()
    begin()
    oval(red, 0, 0, 0, 201, 202, 201, 8, "ball")
    for k in range(6):
        a = k * math.tau / 6
        lathe(
            dark if k % 2 else red,
            [
                (0, 184 * math.cos(a), 184 * math.sin(a), 80, 60, 1.12),
                (0, 210 * math.cos(a + 0.46), 210 * math.sin(a + 0.46), 0, 0, 0.86),
            ],
            6,
            "ball",
        )
    for sign in [-1, 1]:
        oval(white, 142 * sign, 38, 42, 59, 73, 90, 6, "ball")
        oval(gold, 105 * sign, -96, 81, 42, 42, 80, 6, "ball")
    ball = end()

    geo = bytearray(words(0x1D000000, 0x4000, 0x04000000))

    def node(x=0, y=0, z=0, dl=0, child=True):
        geo.extend(struct.pack(">BBhhhI", 19, 1, x, y, z, dl))
        if child:
            geo.extend(words(0x04000000))

    def close(n):
        geo.extend(words(*([0x05000000] * n)))

    node()
    node(0, 20, 0, body)
    node(70)
    node(110, 6, 0, head, False)
    for sign in (1, -1):
        node(58, 0, sign * 76)
        node(0, 0, 0, arm)
        node(85, 0, 0, glove)
        node(75, 0, 0, fist, False)
        close(3)
    close(1)
    for sign in (1, -1):
        node(2, 0, sign * 41)
        node(0, 0, 0, leg)
        node(83, 0, 0, shin)
        node(64, 0, 0, shoe, False)
        close(3)
    close(3)
    geo.extend(words(0x03000000))
    bank[0x6200 : 0x6200 + len(geo)] = geo
    spin = words(
        0x1D000000, 0x4000, 0x04000000, 0x15010000, ball, 0x05000000, 0x03000000
    )
    bank[0x6400 : 0x6400 + len(spin)] = spin
    # SuperGuy. Build the short fade, angular face and split cape as
    # colored Fast3D facets, using the existing flight skeleton.
    assert start + len(data) <= 0x36000
    navy, blue, black = (15, 44, 131), (28, 102, 248), (12, 12, 16)
    gold, scarlet, ruby = (255, 195, 43), (243, 43, 57), (154, 19, 53)
    skin, cheek, shade = (198, 110, 69), (235, 148, 90), (143, 66, 45)
    ink, hair, edge = (15, 14, 25), (27, 27, 42), (57, 64, 86)
    white, light = (255, 249, 230), (132, 255, 248)

    def facets(panels):
        # Batch small triangle fans within the sixteen-vertex cache.
        raw = bytearray()
        tris = []
        dl = bytearray(
            words(0xE7000000, 0, 0xB6000000, 0x23000, 0xFCFFFFFF, 0xFFFE793C)
        )

        def flush():
            if raw:
                dl.extend(
                    words(
                        0x04000000 | ((len(raw) // 16 - 1) << 20) | len(raw), store(raw)
                    )
                )
                for a, b, c in tris:
                    dl.extend(words(0xBF000000, 10 * a << 16 | 10 * b << 8 | 10 * c))
                raw.clear()
                tris.clear()

        for color, points in panels:
            if len(raw) + 16 * len(points) > 256:
                flush()
            i = len(raw) // 16
            for x, y, z in points:
                raw.extend(struct.pack(">hhhHhhBBBB", y, z, x, 0, 0, 0, *color, 255))
            for j in range(1, len(points) - 1):
                tris.append((i, i + j, i + j + 1))
        flush()
        dl.extend(words(0xB7000000, 0x22000, 0xB8000000, 0))
        return store(dl)

    def combine(*lists):
        return store(
            b"".join(words(0x06000000, addr) for addr in lists) + words(0xB8000000, 0)
        )

    begin()
    lathe(
        scarlet,
        [
            (0, 163, 0, 0, 0, 1.1),
            (0, 139, 0, 98, 57, 1.16),
            (0, 101, 2, 94, 66, 1),
            (0, 32, 0, 61, 44, 0.92),
            (0, -17, 0, 62, 47, 0.78),
            (0, -33, 0, 0, 0, 0.7),
        ],
        8,
    )
    lathe(black, [(0, 40, 0, 70, 53, 1.1), (0, 13, 0, 67, 51, 0.92)], 8)
    oval(ruby, 0, 152, 0, 56, 28, 48, 8)
    oval(skin, 0, 171, 0, 36, 37, 35, 7)
    panels = [
        (gold, [(-15, 144, 72), (34, 144, 72), (1, 105, 73), (-38, 99, 72)]),
        (gold, [(-38, 99, 72), (32, 111, 72), (-22, 53, 71), (-6, 96, 72)]),
    ]
    for s in (-1, 1):
        panels.extend(
            [
                (
                    ruby,
                    [
                        (s * 96, 142, 24),
                        (s * 81, 110, 45),
                        (s * 16, 71, 55),
                        (s * 41, 104, 64),
                    ],
                ),
                (
                    blue,
                    [
                        (s * 85, 144, -51),
                        (0, 148, -72),
                        (s * 9, 32, -96),
                        (s * 81, 48, -92),
                    ],
                ),
                (
                    navy,
                    [
                        (s * 85, 144, -51),
                        (s * 81, 48, -92),
                        (s * 114, -73, -113),
                        (s * 110, 9, -77),
                    ],
                ),
                (
                    blue,
                    [
                        (s * 81, 48, -92),
                        (s * 9, 32, -96),
                        (s * 35, -102, -138),
                        (s * 114, -73, -113),
                    ],
                ),
                (navy, [(s * 9, 32, -96), (s * 35, -102, -138), (s * 17, -49, -101)]),
                (
                    gold,
                    [
                        (s * 114, -73, -113),
                        (s * 35, -102, -138),
                        (s * 33, -90, -135),
                        (s * 112, -62, -110),
                    ],
                ),
            ]
        )
    panels.extend(
        [
            (navy, [(-85, 144, -51), (0, 148, -72), (0, 153, -25), (-78, 147, -19)]),
            (navy, [(85, 144, -51), (0, 148, -72), (0, 153, -25), (78, 147, -19)]),
            (blue, [(0, 148, -72), (-9, 32, -96), (0, -4, -111), (9, 32, -96)]),
        ]
    )
    hull = combine(end(), facets(panels))
    begin()
    # Broad lower cheeks with a flat, projecting chin.
    lathe(
        skin,
        [
            (0, 144, 0, 0, 0, 1),
            (0, 114, 0, 80, 74, 1.08),
            (0, 55, 1, 86, 76, 1),
            (0, 6, 9, 77, 69, 0.96),
            (0, -16, 26, 52, 54, 0.88),
            (0, -19, 25, 0, 0, 0.7),
        ],
        8,
    )
    for s in (-1, 1):
        oval(skin, s * 79, 49, 1, 16, 24, 16, 5)
    lathe(
        edge,
        [
            (0, 125, -6, 86, 79, 1),
            (0, 78, -14, 86, 68, 0.79),
            (0, 55, -32, 68, 46, 0.7),
        ],
        8,
    )
    lathe(
        ink,
        [
            (-15, 161, -6, 0, 0, 1),
            (-9, 146, -9, 71, 71, 1),
            (0, 119, -6, 91, 84, 1),
            (0, 98, -8, 87, 79, 0.94),
        ],
        8,
    )
    panels = [
        (cheek, [(-50, 25, 59), (-35, -11, 75), (35, -11, 75), (50, 25, 59)]),
        (shade, [(-34, -11, 75), (34, -11, 75), (23, -19, 70), (-23, -19, 70)]),
        (cheek, [(0, 68, 79), (-12, 39, 80), (1, 36, 94)]),
        (shade, [(0, 68, 79), (1, 36, 94), (13, 39, 80)]),
        (shade, [(-12, 39, 80), (1, 36, 94), (13, 39, 80), (0, 32, 82)]),
        (ink, [(-24, 20, 81), (29, 25, 81), (17, 16, 82), (-17, 15, 82)]),
        (white, [(-16, 20, 83), (22, 23, 83), (12, 19, 83)]),
    ]
    for s in (-1, 1):

        def side(c, *points):
            panels.append((c, [(s * x, y, z) for x, y, z in points]))

        side(skin, (34, -11, 75), (67, 9, 47), (72, 45, 38), (46, 33, 62))
        side(white, (12, 65, 77), (59, 73, 55), (50, 48, 59), (16, 47, 76))
        side(ink, (23, 67, 75), (42, 70, 66), (41, 47, 66), (23, 47, 75))
        side(white, (25, 64, 76), (32, 65, 74), (32, 59, 74), (25, 59, 76))
        side(ink, (8, 73, 81), (54, 95, 61), (67, 83, 50), (11, 61, 80))
        side(hair, (53, 113, 68), (85, 126, 18), (83, 71, 17), (72, 95, 43))
    # Three swept ridges above close-cut sides, with an off-center part.
    for j in range(3):
        x = -75 + j * 45
        panels.extend(
            [
                (
                    hair,
                    [
                        (x, 103, 63),
                        (x + 40, 103, 79),
                        (x + 58, 158 - j * 8, 39),
                        (x + 12, 143 - j * 6, 67),
                    ],
                ),
                (
                    edge,
                    [
                        (x + 12, 143 - j * 6, 67),
                        (x + 58, 158 - j * 8, 39),
                        (x + 34, 168 - j * 8, 10),
                    ],
                ),
                (ink, [(x, 103, 63), (x + 12, 143 - j * 6, 67), (x - 7, 124, 39)]),
            ]
        )
    helm = combine(end(), facets(panels))
    begin()
    oval(scarlet, 0, -38, 0, 38, 64, 39, 6, "arm")
    oval(scarlet, 0, -6, 0, 47, 36, 45, 6, "arm")
    upper = end()
    begin()
    oval(scarlet, 0, -37, 0, 38, 57, 40, 6, "arm")
    lathe(gold, [(0, -47, 0, 42, 42, 1.12), (0, -65, 0, 37, 37, 0.9)], 6, "arm")
    fore = end()
    begin()
    oval(skin, 0, -22, 0, 40, 45, 39, 6, "arm")
    oval(cheek, 0, -17, 28, 21, 24, 17, 5, "arm")
    hand = end()
    begin()
    oval(scarlet, 0, -43, 0, 36, 67, 33, 6, "limb")
    thigh = end()
    begin()
    # Taper the boot from the calf into the ankle. Keep the sole at
    # the original ground height and thin it out under the toe.
    lathe(
        scarlet,
        [
            (0, 16, 0, 0, 0, 1),
            (0, 3, 0, 32, 31, 1.08),
            (0, -22, -3, 36, 35, 1.0),
            (0, -52, 0, 27, 26, 0.94),
            (0, -73, 0, 24, 24, 0.82),
        ],
        8,
        "limb",
    )
    calf = end()
    begin()
    lathe(
        scarlet,
        [
            (0, 28, 0, 0, 0, 1),
            (0, 16, 0, 26, 26, 1.08),
            (0, -7, 4, 29, 34, 1),
            (0, -22, 24, 35, 58, 0.99),
            (0, -34, 29, 38, 66, 0.96),
            (0, -47, 29, 38, 66, 0.84),
        ],
        8,
        "foot",
    )
    lathe(
        ruby,
        [(0, -47, 29, 38, 66, 1), (0, -55, 29, 36, 64, 0.78), (0, -56, 29, 0, 0, 0.7)],
        8,
        "foot",
    )
    boot = end()
    geo = bytearray(words(0x1D000000, 0x4000, 0x04000000))
    node()
    node(0, 20, 0, hull)
    node(70)
    node(110, 6, 0, helm, False)
    for sign in (1, -1):
        node(58, 0, sign * 89)
        node(0, 0, 0, upper)
        node(85, 0, 0, fore)
        node(75, 0, 0, hand, False)
        close(3)
    close(1)
    for sign in (1, -1):
        node(2, 0, sign * 41)
        node(0, 0, 0, thigh)
        node(83, 0, 0, calf)
        node(64, 0, 0, boot, False)
        close(3)
    close(3)
    geo.extend(words(0x03000000))
    assert len(geo) <= 512
    bank[0x6C00 : 0x6C00 + len(geo)] = geo
    # Twin beam tubes share one object and one collision range.
    begin()
    for side in (-1, 1):
        lathe(
            light, [(side * 9, 8, 0, 4, 4, 1), (side * 9, 800, 0, 3, 3, 0.86)], 6, "ray"
        )
    beam = end()
    addr = 0x805A6800
    bank[0x6800:0x6818] = words(0x001B0101, addr, addr, 0, 0, beam)
    # Transparent 16x16 HUD tile, with no matte or outer frame.
    colors = {
        "h": ink,
        "g": edge,
        "s": skin,
        "c": cheek,
        "d": shade,
        "w": white,
        "b": blue,
        "r": scarlet,
    }
    art = [
        "      gghhhg    ",
        "    hhghhhghhh  ",
        "   hhhhhhghhhh  ",
        "  ghhhhhhhhhhgg ",
        "  ghccccccccshg ",
        "  ghhhhccchhhhg ",
        "  ggwwhhchhwwgg ",
        "  sswwhhchhwwss ",
        "  dscscsccscssd ",
        "   scccsddcccs  ",
        "   scccccchhcs  ",
        "   dschhhhccsd  ",
        "   dsscccccssd  ",
        "   bbdsssssdbb  ",
        "  bbrrdddddrrbb ",
        "  rrrrrrrrrrrrr ",
    ]
    face = {
        (x, y): tuple(v >> 3 for v in colors[c])
        for y, row in enumerate(art)
        for x, c in enumerate(row)
        if c in colors
    }
    bank[0x6A00:0x6C00] = icon(face, 16, 16)
    bank[0x4500:0x4540] = bytes(15 if e == 15 else 58 for e in bank[0x4480:0x44C0])
    tail = words(
        0x02010000,
        0x5A5440,
        0x02010000,
        0x5A5940,
        0x02010000,
        0x5A6200,
        0x02010000,
        0x5A6400,
        0x05000000,
        0x03000000,
    )
    bank[0x6000 : 0x6000 + len(tail)] = tail
    bank[start : start + len(data)] = data


def jump_sound(d, bank):
    # Synthesize a short rising FM chirp. Encode N64 ADPCM with a zero predictor.
    read = lambda off: struct.unpack_from(">I", d, off)[0]
    base = 0x57F360
    voice = base + read(base + 4 + 18 * 4)
    wave = base + read(voice + 16)
    loop = base + read(wave + 8)
    book = base + read(wave + 12)
    assert book + 40 <= loop
    d[book : book + 40] = words(2, 1) + bytes(32)
    count = 6144
    sample = bytearray()
    for i in range(0, count, 16):
        pcm = []
        for j in range(16):
            t = (i + j) / count
            phase = math.tau * (44 * t + 102 * t * t)
            pcm.append(
                15000
                * min(t * 50, 1)
                * (1 - t * t)
                * math.sin(phase + 0.62 * math.sin(2 * phase))
            )
        shift = max(0, math.ceil(math.log2(max(1, max(map(abs, pcm)) / 7))))
        sample.append(shift << 4)
        vals = [round(x / (1 << shift)) & 15 for x in pcm]
        sample.extend(a * 16 + b for a, b in zip(vals[::2], vals[1::2]))
    pos = 0xA70000
    assert not any(d[pos : pos + len(sample)])
    d[pos : pos + len(sample)] = sample
    d[loop : loop + 16] = words(0, count, 0, 0)
    d[voice + 20 : voice + 24] = struct.pack(">f", 1.0)
    d[wave + 4 : wave + 8] = words(pos - 0x5936A0)
    d[wave + 16 : wave + 20] = words(len(sample))
    for event, note in [(50, 103), (58, 93)]:
        seq = 0x7B0980
        addr = seq + struct.unpack_from(">H", d, seq + 0xBB4 + event * 2)[0]
        assert d[addr + 3] == 18
        d[addr : addr + 12] = bytes(
            [
                198,
                8,
                193,
                18,
                144,
                (addr + 8 - seq) >> 8,
                (addr + 8 - seq) & 255,
                255,
                note,
                32,
                115,
                255,
            ]
        )
    for n, event in enumerate(d[0x16400:0x16440]):
        bank[0x4480 + n] = 15 if event == 15 else 58 if event in (5, 13, 14) else 50


def add_glider(d, bank, genesis, icon):
    pal, face = cartridge(genesis)
    bank[0x4600:0x4800] = icon(face, 16, 13)
    jump_sound(d, bank)
    generate(bank, pal, icon)
    for i in range(2):
        geo = 0x1299B0 + 108 * i
        d[geo : geo + 4] = words(0x0E000007)
        d[geo + 84 : geo + 92] = words(0x02000000, 0x005A6000)
    bank[0x45FF] = 1


def primitives(store):
    cmd = bytearray()

    def begin():
        cmd.clear()
        cmd.extend(words(0xE7000000, 0, 0xB6000000, 0x23000, 0xFCFFFFFF, 0xFFFE793C))

    def end():
        cmd.extend(words(0xB7000000, 0x22000, 0xB8000000, 0))
        return store(cmd)

    def lathe(color, sections, n=7, axis="body"):
        rings = []
        for x, y, z, rx, rz, light in sections:
            ring = bytearray()
            for j in range(n):
                t = math.tau * j / n
                a, b = math.cos(t), math.sin(t)
                u, v, w = x + a * rx, y, z + b * rz
                coords = {
                    "body": (v, w, u),
                    "limb": (-v, -w, u),
                    "arm": (-v, -u, -w),
                    "foot": (w, -v, u),
                    "ball": (u, v, w),
                    "ray": (u, w, v),
                }[axis]
                shade = light * (0.92 + 0.10 * b - 0.08 * a)
                ring.extend(
                    struct.pack(
                        ">hhhHhhBBBB",
                        *(round(k) for k in coords),
                        0,
                        0,
                        0,
                        *(min(255, round(k * shade)) for k in color),
                        255,
                    )
                )
            rings.append(ring)
        ptr = store(b"".join(rings))
        for i in range(len(rings) - 1):
            cmd.extend(
                words(0x04000000 | ((2 * n - 1) << 20) | 32 * n, ptr + 16 * n * i)
            )
            for j in range(n):
                k = (j + 1) % n
                for a, b, c in [(j, k, k + n), (j, k + n, j + n)]:
                    cmd.extend(words(0xBF000000, 10 * a << 16 | 10 * b << 8 | 10 * c))

    def oval(c, x, y, z, w, h, d, n=7, axis="body"):
        lathe(
            c,
            [
                (x, y + h * dy, z, w * r, d * r, l)
                for dy, r, l in [
                    (1, 0, 1.15),
                    (0.55, 0.86, 1.1),
                    (-0.28, 1, 0.97),
                    (-0.8, 0.65, 0.76),
                    (-1, 0, 0.68),
                ]
            ],
            n,
            axis,
        )

    return begin, end, lathe, oval
