"""Build the two extra characters locally from the player's own data."""

import hashlib
import struct
from pathlib import Path


def word(buf, offset):
    return struct.unpack_from(">I", buf, offset)[0]


def put(buf, offset, *values):
    struct.pack_into(">" + "I" * len(values), buf, offset, *values)


def party_data(path):
    data = bytearray(Path(path).read_bytes())
    if data[:2] == b"\x37\x80":
        data[::2], data[1::2] = data[1::2], data[::2]
    assert (
        hashlib.sha256(data).hexdigest()
        == "a08cbd6a4f40d15cbd8bcdee644f80cdfb843e06d569d1334bcd49f23262855a"
    )
    return data


def sound(d, bank, k, mp):
    # MK64 character 5, followed by MP3's raw Waluigi taunt and hurt cry.
    for slot, (instrument, index, clip) in enumerate(
        [(3, 17, 0), (21, 53, 2), (22, 54, 0x12F), (23, 55, 0x10C)]
    ):
        if slot < 2:
            seq = 0xBC6060
            entry = seq + 0x1199 + 2 * (5 * 16 + clip)
            track = seq + int.from_bytes(k[entry : entry + 2], "big")
            src = 0x966320
            voice = src + word(k, src + 4 + 4 * k[track + 1])
            wave = src + word(k, voice + 16)
            start = 0x979B50 + word(k, wave + 4)
            sample = k[start : start + word(k, wave + 16)]
            book = k[src + word(k, wave + 12) :][:72]
            tune = word(k, voice + 20)
        else:
            base = 0x1A56870
            ctl = base + 0x74
            entry = ctl + clip * 16
            wave = ctl + word(mp, entry + 8)
            start = base + word(mp, base + 0x54) + word(mp, wave)
            sample = mp[start : start + word(mp, wave + 4)]
            book = mp[ctl + word(mp, wave + 16) :][:136]
            tune = int.from_bytes(struct.pack(">f", word(mp, entry + 4) / 32000), "big")
        assert len(sample) < 0x8000 and len(book) == 8 + 16 * word(book, 0) * word(
            book, 4
        )
        dst = 0xA50000 + 0x8000 * slot
        d[dst : dst + len(sample)] = sample
        base = 0x57F360
        voice = base + word(d, base + 4 + 4 * instrument)
        wave = base + word(d, voice + 16)
        loop = base + word(d, wave + 8)
        code = base + word(d, wave + 12)
        assert code + len(book) <= loop
        d[code : code + len(book)] = book
        put(d, loop, 0, len(sample) // 9 * 16, 0, 0)
        put(d, voice + 20, tune)
        put(d, wave + 4, dst - 0x5936A0)
        put(d, wave + 16, len(sample))
        seq = 0x7B0980
        addr = seq + int.from_bytes(
            d[0x7B1534 + 2 * index : 0x7B1536 + 2 * index], "big"
        )
        layer = addr + 8 - seq
        d[addr : addr + 12] = bytes(
            [
                198,
                8,
                193,
                instrument,
                144,
                layer >> 8,
                layer & 255,
                255,
                103,
                112,
                119,
                255,
            ]
        )
    for n in range(64):
        event = d[0x16400 + n]
        for j in range(2):
            bank[0x4400 + 64 * j + n] = (
                15
                if event == 15
                else ((53, 55) if event in (5, 13, 14) else (17, 54))[j]
            )
    # Fork the original voice router before it translates event numbers.
    put(d, 0x1648C, 0x081F9D40)
    put(
        d,
        0x977500,
        0x2D0A0004,
        0x1540FFBE,
        0,
        0x2508FFFC,
        0x00084180,
        0x3C09805A,
        0x35294400,
        0x08096D29,
        0x01284821,
    )


def model(bank, d, tall):
    dest = 0x10000 + 0x14000 * tall
    base = 0x805A0000 + dest
    m = d[0x960000:0x973000]
    for i in range(0xC000, len(m) - 7, 8):
        p = word(m, i + 4)
        if m[i] in (3, 4, 6, 0xFD) and 0x807D0000 <= p < 0x807E3000:
            put(m, i + 4, p - 0x807D0000 + base)
    for off, rgb in [
        (0, (31, 20, 52) if tall else (109, 36, 172)),
        (24, (130, 47, 218) if tall else (255, 214, 4)),
        (72, (255, 100, 16) if tall else (25, 166, 43)),
        (120, (32, 16, 16)),
    ]:
        for j in (0, 4, 8, 12):
            m[off + j : off + j + 3] = bytes(c // 2 if j < 8 else c for c in rgb)
    # Alter the supplied cap, brow, cheeks and nose in model space.
    for i in range(0x10410, 0x112B0, 16):
        x, y, z = struct.unpack_from(">hhh", m, i)
        if y > 110 and x < 118:
            y += int((y - 110) * (0.65 if tall else 0.32))
            if tall:
                z = int(z * 0.78)
        if x < 55:
            z = int(z * (0.78 if tall else 1.12))
            x -= 8 if tall else 0
        struct.pack_into(">hhh", m, i, x, y, z)
    for i in range(0x10480, 0x10540, 16):
        x, y, z = struct.unpack_from(">hhh", m, i)
        if x > 100:
            struct.pack_into(">h", m, i, x + int((abs(z) - 40) * 0.20))
    for y in range(32):
        for x in range(32):
            a = 0x1890 + 2 * (y * 32 + x)
            if int.from_bytes(m[a : a + 2], "big") & 1:
                if tall:
                    ink = (7 <= y <= 11 and 8 <= x <= 22) or (
                        8 <= y <= 24 and 18 <= x <= 22
                    )
                else:
                    ink = (
                        abs(y - (23 - abs(abs(x - 15.5) - 5) * 2)) < 3.6
                        and 4 <= x <= 27
                    )
                struct.pack_into(
                    ">H", m, a, (0xFEC1 if tall else 0x215F) if ink else 0xFFFF
                )
            # Angular black moustache, mirrored by the face mesh.
            a = 0x2890 + 2 * (y * 32 + x)
            strip = abs(y - (14 + min(x, 14) * 0.6 - max(0, x - 14) * 0.88)) < max(
                1, 7 - x * 0.18
            )
            struct.pack_into(">H", m, a, 1 if strip else 0)
    bank[dest : dest + len(m)] = m
    geo = 0x1279B0
    start = 0x5000 + tall * 0x500
    layout = d[geo + 0x20E0 : geo + 0x24F8]
    for i in range(0, len(layout), 4):
        p = word(layout, i)
        if 0x807D0000 <= p < 0x807E3000:
            put(layout, i, base + p - 0x807D0000)
        if 0x170020E0 <= p < 0x170024F4:
            put(layout, i, 0x5A0000 + start + p - 0x170020E0)
    bank[start : start + len(layout)] = layout
    put(
        bank,
        start + 0x440,
        0x1D000000,
        0x4000,
        0x04000000,
        0x02010000,
        0x5A0000 + start + 0x25C,
        0x05000000,
        0x03000000,
    )


def install(d, k, art, fn, party):
    assert not any(d[0xA10000:0xA70000])
    bank = bytearray(0x40000)
    code = Path("bros.bin").read_bytes()
    assert len(code) < 0x4000
    bank[: len(code)] = code
    sound(d, bank, k, party_data(party))
    for j in range(2):
        model(bank, d, j)
        geo = 0x1279B0 + 0x2000 + 108 * j
        if j:
            d[geo : geo + 84] = d[geo + 20 : geo + 104]
            put(d, 0x1279B0 + 0x2E1C, 0x1700206C)
        put(d, geo, 0x0E000005, fn["select" + str(j + 1)])
        put(
            d,
            geo + 84,
            0x02010000,
            0x005A5440,
            0x02010000,
            0x005A5940,
            0x05000000,
            0x03000000,
        )
        pal, tex = [(0x1B0D8, 0x1CED8), (0x1A6D8, 0x1BAD8)][j]
        for i in range(256):
            p = pal + 2 * art[tex + 64 * (i // 16) + 2 * (i % 16)]
            c = int.from_bytes(art[p : p + 2], "big")
            if j and ((c >> 6) & 31) > max(c >> 11, (c >> 1) & 31):
                green = (c >> 6) & 31
                c = (green * 3 // 5 << 11) | (green // 4 << 6) | (green << 1) | (c & 1)
            if c in (0x5019, 0x38D9):
                c = 0
            struct.pack_into(">H", bank, 0x4000 + 512 * j + 2 * i, c)
    d[0xA10000:0xA50000] = bank
