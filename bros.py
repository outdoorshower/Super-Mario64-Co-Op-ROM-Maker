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


from party import model, waluigi_face


def portrait(art, slot):
    """Convert a framed Kart tile to a 16x16 RGBA5551 life counter."""
    pal, tile, left, side = {
        "yoshi": (0x1ACD8, 0x1C6D8, 4, 23),
        "wario": (0x1B0D8, 0x1CED8, 3, 25),
    }[slot]
    colors = struct.unpack_from(">256H", art, pal)
    # The outer three pixels are a frame. Some of its colors also occur
    # inside the cap, so keying them out globally would punch holes in it.
    pixels = {}
    for y in range(side):
        for x in range(side):
            c = colors[art[tile + (y + 3) * 32 + left + x]]
            r, g, b = c >> 11, (c >> 6) & 31, (c >> 1) & 31
            pixels[x, y] = (r, g, b)

    # Strip the connected black matte while keeping dark facial details.
    pending = [(x, y) for x, y in pixels if x in (0, side - 1) or y in (0, side - 1)]
    while pending:
        x, y = pending.pop()
        if (x, y) in pixels and max(pixels[x, y]) <= 3:
            del pixels[x, y]
            pending.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
    # Trim shoulders below the jaw.
    if slot == "wario":
        for y, (lo, hi) in enumerate(
            [(4, 21), (4, 21), (5, 21), (5, 21), (7, 21), (9, 20), (11, 19)], 18
        ):
            for x in range(side):
                if not lo <= x <= hi:
                    pixels.pop((x, y), None)
    if slot == "yoshi":
        for y in range(21, side):
            for x in range(y - 17):
                pixels.pop((x, y), None)
    return life_icon(pixels, side, side)


def life_icon(pixels, width, height):
    # Area filter in sixteenths of a source pixel. Transparent pixels count
    # toward coverage only, so the outer edge never blends with black.
    out = []
    for y in range(16):
        for x in range(16):
            samples = [
                pixels.get(((x * width + i) // 16, (y * height + j) // 16))
                for i in range(width)
                for j in range(height)
            ]
            rgb = [s for s in samples if s is not None]
            if len(rgb) * 2 < width * height:
                out.append(0)
            else:
                r, g, b = (round(sum(ch) / len(rgb)) for ch in zip(*rgb))
                out.append((r << 11) | (g << 6) | (b << 1) | 1)
    assert all(out[i] == 0 for i in (0, 15, 240, 255))
    return struct.pack(">256H", *out)


def install(d, k, art, fn, party, genesis=None):
    assert not any(d[0xA10000:0xA70000])
    bank = bytearray(0x40000)
    code = Path("bros.bin").read_bytes()
    assert len(code) < 0x4000
    bank[: len(code)] = code
    extra = Path("flight.bin").read_bytes()
    assert 0 < len(extra) <= 0x3F00
    bank[0xC100 : 0xC100 + len(extra)] = extra
    mp = party_data(party)
    sound(d, bank, k, mp)
    for j in range(2):
        model(bank, mp, j)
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
        off = 0x4000 + 512 * j
        bank[off : off + 512] = (
            life_icon(waluigi_face(mp), 24, 30) if j else portrait(art, "wario")
        )
    d[0x977200:0x977400] = portrait(art, "yoshi")
    if genesis:
        from glide import add_glider

        add_glider(d, bank, genesis, life_icon)
    from court import install_court
    install_court(d,bank,genesis)
    d[0xA10000:0xA50000] = bank
