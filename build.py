"""Build a local two-player N64 image from four exact user-provided inputs."""

import argparse
import hashlib
from pathlib import Path
import struct
import sys

INPUTS = {
    "sm64": "17ce077343c6133f8c9f2d6d6d9a4ab62c8cd2aa57c40aea1f490b4c8bb21d91",
    "multiplayer": "78c679a081375dc6c9f11bffa1809ffb7dad77ef9d6199516421cfd443ff6ac9",
    "world": "c8740d0b89d67cc2cc448fe05955a79992200543f4a33c13877b4b00f8c5e037",
    "kart": "d6b8538dd63f0132ecb2856e7d32816ed3c30e3e479aecd23cf83fb6ba17a5da",
}
EXPECTED = "ec81a10afbb34c592bd466894d126a10dc7924a23b2009a16b922256a9aeba88"


def checksum(d):
    mask = 0xFFFFFFFF
    a = b = c = e = f = g = 0xF8CA4DDC
    for (x,) in struct.iter_unpack(">I", d[0x1000:0x101000]):
        a += int(g + x > mask)
        g = (g + x) & mask
        e ^= x
        y = x & 31
        rot = ((x << y) | (x >> (32 - y))) & mask
        f = (f + rot) & mask
        b ^= rot if b > x else g ^ x
        c = (c + (f ^ x)) & mask
    return struct.pack(">II", (g ^ a ^ e) & mask, (f ^ b ^ c) & mask)


def unpack(x):
    assert x[:4] == b"MIO0"
    length, ci, li = struct.unpack_from(">III", x, 4)
    out = bytearray()
    p = 0
    while len(out) < length:
        if x[16 + p // 8] & (128 >> (p % 8)):
            out.append(x[li])
            li += 1
        else:
            v = int.from_bytes(x[ci : ci + 2], "big")
            ci += 2
            for _ in range((v >> 12) + 3):
                out.append(out[-1 - (v & 4095)])
        p += 1
    assert len(out) == length
    return out


def prepare_layout(d, orig, s, k):
    # Keep the multiplayer face display lists while importing the Peach geometry.
    g = 0x1279B0
    d[0x823B64:0x858EDC] = s[0x890000:0x8C5378]
    d[g : g + 0x9D4] = s[0x8C6000:0x8C69D4]
    d[g + 0xB10 : g + 0x1048] = s[0x8C6B10:0x8C7048]
    struct.pack_into(">I", d, g + 0x2DE0, 0x1700053C)
    struct.pack_into(">I", d, g + 0x2DC8, 0x5800)
    for i in range(0x1000, 0x114750, 4):
        if (
            d[i] == 0x3C
            and d[i + 2 : i + 4] in [b"\x80\x3e", b"\x80\x3f", b"\x80\x40"]
            and d[i : i + 4] != orig[i : i + 4]
        ):
            d[i + 3] += 0x40
    for i in range(0x114750, 0x12A7E0, 4):
        if 0x803EC000 <= int.from_bytes(d[i : i + 4], "big") < 0x803FF000:
            d[i + 1] += 0x40
    d[16:24] = checksum(d)
    d[0xF00C0:0xF00C4] = orig[0xF00C0:0xF00C4]
    # refill health and shared lives on player switch
    assert d[0x67698:0x676A8].hex() == "8609b21e864af1aea649f1aea60ab21e"
    struct.pack_into(">4I", d, 0x67698, 0x24090880, 0xA649F1AE, 0xA609B21E, 0x240A0064)
    # store lives in place of stack work in leaf routine
    assert (
        d[0x67690:0x67698].hex() == "27bdffe8afbf0014"
        and d[0x676D8:0x676E4].hex() == "8fbf001403e0000827bd0018"
    )
    struct.pack_into(">2I", d, 0x67690, 0x240A0064, 0xA20AB21D)
    struct.pack_into(">I", d, 0x676A4, 0)
    struct.pack_into(">3I", d, 0x676D8, 0, 0x03E00008, 0)
    d[16:24] = checksum(d)


def add_hover_and_hud(d, orig, s, k):
    def u(i, x):
        struct.pack_into(">I", d, i, x)

    # Reserve both input pointers even when the second N64 pad has not appeared.
    assert d[0x3894:0x3898].hex() == "9108b078"
    u(0x3894, 0x24080003)
    # On swap from Peach to Luigi, run the solo Peach routine on the outgoing state.
    assert not any(d[0x162A0:0x165E0])
    assert not any(d[0x6D61C:0x6D634])
    u(0x6D61C, 0x8E08B20C)
    u(0x6D620, 0x2609AFAC)
    u(0x6D624, 0x15090003)
    u(0x6D62C, 0x0C096CA8)
    pos = 0x162A0
    fn = bytearray(s[0x80F364:0x80F478])
    for i in range(0, len(fn), 4):
        op = fn[i : i + 4]
        if op.hex() in ["3c088037", "3c018037"]:
            fn[i + 2 : i + 4] = bytes.fromhex("8026")
        if op[2:4].hex() == "fffd":
            fn[i + 2 : i + 4] = bytes.fromhex("b440")
    # Apply the hover pose to Peach's own object while the multiplayer code swaps states.
    assert fn[0xC0:0xC8].hex() == "3c0880368d081158"
    fn[0xC0:0xC8] = bytes.fromhex("3c0880348d08b1f8")
    d[pos : pos + len(fn)] = fn
    u(pos + len(fn), 0x03E00008)
    h = unpack(d[0x800000:0x81BB64])
    h[0x4600:0x4800] = s[0x805A00:0x805C00]
    mask = b"\xff" * (((len(h) + 127) // 128) * 16)
    block = (
        b"MIO0" + struct.pack(">III", len(h), 16 + len(mask), 16 + len(mask)) + mask + h
    )
    assert unpack(block) == h
    off = 0x900000
    assert not any(d[off : off + len(block)])
    d[off : off + len(block)] = block
    end = off + ((len(block) + 15) & ~15)
    u(0x3AC0, 0x3C050090)
    u(0x3AC4, 0x3C060000 | (end >> 16))
    u(0x3AC8, 0x34C60000 | (end & 65535))
    d[16:24] = checksum(d)


def voice_tables(d, orig, s, k):
    assert (
        hashlib.sha256(d).hexdigest()
        == "383b88c75db53fa4b7b77f30824564adba4590583331ad6302aa471e7a455f6e"
    )
    # Lower-left character glyph and upper-left counter
    h = 0x900000 + int.from_bytes(d[0x90000C:0x900010], "big")
    d[h + 0x7000 : h + 0x7200] = s[0x805A00:0x805C00]
    assert d[0xF3380] == 0x2C
    d[0xF3380] = 0x2D
    # Sound bank specific to solo mod
    assert d[0x57B720:0x7AF280] == orig[0x57B720:0x7AF280]
    d[0x57B720:0x7AF280] = s[0x57B720:0x7AF280]

    def jump(a):
        return 0x08000000 | ((a >> 2) & 0x3FFFFFF)

    struct.pack_into(">II", d, 0xD9B00, jump(0x8025B460), 0)
    table = bytearray(range(64))
    for i in reversed(range(0x88B300, 0x88B400, 4)):
        table[s[i + 1]] = s[i + 3]
    d[0x16580:0x165C0] = table
    base = 0x164E0
    assert not any(d[base:0x16580])
    assert d[0x411CC:0x411D4].hex() == "27bdffe8afbf0014"
    struct.pack_into(">II", d, 0x411CC, jump(0x80245000 + base), 0)
    assert not any(d[0x163C0:0x16460])
    for i, addr in [(0, 0x163C0), (1, 0x16400), (3, 0x16580)]:
        tab = bytearray(range(64))
        for j in reversed(range(0x88B000 + i * 256, 0x88B100 + i * 256, 4)):
            tab[s[j + 1]] = s[j + 3]
        if i == 3:
            assert tab == d[addr : addr + 64]
        d[addr : addr + 64] = tab
    # t0 controller, t1 table, t2 pointer, t3 player2 costume
    words = [
        0x00044602,
        0x24090024,
        0x15090017,
        0x3C0A8034,
        0x8D48B20C,
        0x254BAF90,
        0x110B0009,
        0x3C098026,
        0x254BAFAC,
        0x150B0010,
        0x3C0A807F,
        0x8D4BC000,
        0x240A2800,
        0x116A0002,
        0x2529B400,
        0x2529FFC0,
        0x00044402,
        0x310800FF,
        0x2D0A0040,
        0x11400006,
        0x01284821,
        0x91280000,
        0x35082400,
        0x00084400,
        0x3084FFFF,
        0x00882025,
        0x3C068033,
        0x080C7AC2,
        0x24C62F44,
    ]
    # Peach takes the branch with the third table loaded in the delay slot
    words[7] = 0x3C098026
    words[6] = 0x110B0009
    words.insert(8, 0x2529B580)
    words[6], words[7], words[8] = words[7], words[6], words[8]
    words[2] += 1
    words[15] = 0x2529FE80
    struct.pack_into(">30I", d, 0x16460, *words)
    d[16:24] = checksum(d)


def prepare_models(d, orig, s, k):
    g = 0x1279B0
    l = d[0x114750:0x127750]
    m = unpack(orig[0x114750:0x1279B0])

    def put(i, *words):
        struct.pack_into(">" + str(len(words)) + "I", d, i, *words)

    # original body, including every limb
    ext = m[:]
    m = m[:0x13000]
    for i in range(0xC000, len(m), 8):
        if m[i] in [3, 4, 6, 0xFD] and m[i + 4] == 4:
            addr = int.from_bytes(m[i + 4 : i + 8], "big") & 0xFFFFFF
            if addr >= len(m):
                continue
            struct.pack_into(">I", m, i + 4, 0x807EC000 + addr)
    d[0x940000:0x953000] = m
    assert d[g + 0x2E1C : g + 0x2E20].hex() == "17001ac4"
    put(g + 0x2E1C, 0x17002000)
    put(
        g + 0x2000,
        0x0E000002,
        0x8025B5C0,
        0x04000000,
        0x0B000000,
        0x04000000,
        0x02010000,
        0x17001AC4,
        0x05000000,
        0x1D000000,
        0xB217,
        0x04000000,
        0x02010000,
        0x1700233C,
        0x05000000,
        0x05000000,
        0x03000000,
    )
    for k in range(0x2E0, 0x700, 4):
        x = int.from_bytes(orig[g + k : g + k + 4], "big")
        if 0x170002E0 <= x < 0x170006CC:
            x += 0x1E00
        if 0x04000000 < x < 0x04013000:
            x += 0x807EC000 - 0x04000000
        put(g + k + 0x1E00, x)
    # Restore alternate poses, hatless faces, wing and open-hand display lists.
    p = 0x823B64

    def addr(a):
        if a < 0x13000:
            return 0x807EC000 + a
        if a < 0x14100:
            return 0x04001000 + a
        assert 0x19538 <= a < 0x1CAB8, hex(a)
        return 0x04000000 + a - 0x2000

    seen = set()

    def dl(a):
        if a in seen:
            return
        seen.add(a)
        while True:
            cmd, b = struct.unpack_from(">II", ext, a)
            op = cmd >> 24
            if op in (3, 4, 6, 0xFD):
                assert b >> 24 == 4
                b &= 0xFFFFFF
                if op == 6:
                    dl(b)
                if a >= 0x13000:
                    struct.pack_into(">I", ext, a + 4, addr(b))
            if op == 0xB8 or cmd == 0x06010000:
                break
            a += 8

    for k in range(0x2E0, 0x6F8, 4):
        x = int.from_bytes(orig[g + k : g + k + 4], "big")
        if 0x04013000 <= x < 0x04020000:
            dl(x & 0xFFFFFF)
            put(g + k + 0x1E00, addr(x & 0xFFFFFF))
    for a, b in [(0x13000, 0x14100), (0x19538, 0x1CAB8)]:
        z = p + (addr(a) & 0xFFFFFF)
        assert not any(d[z : z + b - a])
        d[z : z + b - a] = ext[a:b]
    d[16:24] = checksum(d)


def prepare_counters(d, orig, s, k):
    h = unpack(d[0x900000:0x91BB70])

    def put(i, *words):
        struct.pack_into(">" + str(len(words)) + "I", d, i, *words)

    oh = unpack(orig[0x108A40:0x114750])
    prior = bytes(h)
    h.extend(bytes((-len(h)) % 16))
    face = len(h)
    h.extend(oh[0x4600:0x4800])
    mask = b"\xff" * (((len(h) + 127) // 128) * 16)
    block = (
        b"MIO0" + struct.pack(">III", len(h), 16 + len(mask), 16 + len(mask)) + mask + h
    )
    assert unpack(block) == h and h[: len(prior)] == prior and face == 0x18A10
    end = 0x900000 + len(block)
    assert end % 16 == 0 and not any(d[0x91BB70:end])
    d[0x900000:end] = block
    put(0x3AC4, 0x3C060000 | (end >> 16), 0x34C60000 | (end & 65535))

    def j(i):
        return 0x08000000 | ((0x80245000 + i) >> 2 & 0x3FFFFFF)

    # Preserve the fixed binary layout of the tested revision.
    put(0x1654C, 0x0C09E141)
    put(
        0x9E7BC + 36,
        0x15280005,
        0x3C08807F,
        0x8D08C000,
        0x24092800,
        0x51090001,
        0x3C014068,
        j(0x119B8),
        0,
    )
    put(0x165D4, 0x03E00008, 0x00001025)


def install_switching(d, orig, s, k):
    def rd(s, i):
        return int.from_bytes(s[i : i + 4], "big")

    def put(i, *w):
        struct.pack_into(">" + str(len(w)) + "I", d, i, *w)

    def jump(pc):
        return 0x08000000 | ((pc >> 2) & 0x3FFFFFF)

    def call(pc):
        return jump(pc) | 0x4000000

    def pc(o):
        return 0x80245000 + o

    # MK64 US channel 2 dyn table, character ID 1 (Luigi)
    def sample(x, bank, inst):
        b = bank + rd(x, bank + 4 + inst * 4)
        return b, bank + rd(x, b + 16)

    kseq = 0xBC6060
    seq = 0x7B0980
    for slot, (event, index, ins) in enumerate(
        [(0, 2, 0), (2, 5, 5), (3, 6, 6), (5, 13, 13), (1, 14, 14), (7, 7, 7)]
    ):
        a = kseq + 0x1199 + 2 * (16 + event)
        p = kseq + int.from_bytes(k[a : a + 2], "big")
        assert k[p] == 0xC1
        inst = k[p + 1]
        sb, sc = sample(k, 0x966320, inst)
        tb, tc = sample(d, 0x57F360, ins)
        dst = 0x9A0000 + slot * 0x8000
        src = 0x979B50 + rd(k, sc + 4)
        sz = rd(k, sc + 16)
        assert not any(d[dst : dst + 0x8000]) and sz < 0x8000
        d[dst : dst + sz] = k[src : src + sz]
        put(tc + 4, dst - 0x5936A0)
        put(tc + 16, sz)
        for offset, length in [(8, 16), (12, 72)]:
            dst2 = 0x57F360 + rd(d, tc + offset)
            src2 = 0x966320 + rd(k, sc + offset)
            d[dst2 : dst2 + length] = k[src2 : src2 + length]
        put(tb + 20, rd(k, sb + 20))
        # constant original MK note and no Mario portamento
        addr = seq + int.from_bytes(
            d[seq + 0xBB4 + index * 2 : seq + 0xBB6 + index * 2], "big"
        )
        assert d[addr : addr + 4] == bytes([0xC6, 8, 0xC1, ins])
        layer = seq + int.from_bytes(d[addr + 5 : addr + 7], "big")
        assert k[p + 6] == 0x67
        d[layer : layer + 4] = bytes([0x67, 115, 127, 255])
    # all Luigi reactions use exclusive voice slots. Keep silent entries silent
    for i in range(64):
        if d[0x16400 + i] != 15:
            d[0x16400 + i] = 2
    for i in (0x03, 0x06, 0x13, 0x1E, 0x1F, 0x22, 0x24):
        d[0x16400 + i] = 5
    for i in (0x0A, 0x10, 0x14, 0x15, 0x23, 0x30):
        d[0x16400 + i] = 13
    for i in (0x05, 0x09, 0x0B, 0x20):
        d[0x16400 + i] = 6
    for i in (4, 0xC, 0x11, 0x2B, 0x2C, 0x2D):
        d[0x16400 + i] = 14
    d[0x16400 + 0x36] = 7
    # Always-resident Mario alongside Luigi in expansion memory
    g = 0x1279B0
    assert not any(d[0x960000:0x98F000])
    d[0x960000:0x973000] = d[0x940000:0x953000]
    d[0x97C000:0x98F000] = d[0x114750:0x127750]
    for lo, hi in [
        (0x960000, 0x973000),
        (g + 0x20E0, g + 0x2500),
        (0x823B64 + 0x14000, 0x823B64 + 0x1B000),
    ]:
        for i in range(lo, hi, 4):
            x = rd(d, i)
            if 0x807EC000 <= x < 0x807FF000:
                put(i, x - 0x1C000)
    put(0x6AD0, 0x3C050096, 0, 0x3C060098, 0x34C6F000, 0x3C04807D, 0x0C09E141, 0)
    # 0 Peach 1 Luigi 2 Mario. Resident selections at 8025b5dc/d
    put(0x165DC, 0x00010000)
    # each edge claims the only character not in use, even on same tick
    put(
        0x164E0,
        0x27BDFFE8,
        0xAFBF0014,
        0x3C088034,
        0x8D09B20C,
        0x250AAFAC,
        0x952B0012,
        0x316B0300,
        0x1160000E,
        0,
        0x012A5026,
        0x2D4A0001,
        0x3C088026,
        0x9109B5DC,
        0x910BB5DD,
        0x012B4821,
        0x240B0003,
        0x01695823,
        0x010A4021,
        0xA10BB5DC,
        0x3C088026,
        0xA100B440,
        0,
        0x8FBF0014,
        0x03E00008,
        0x27BD0018,
        jump(0x802861D4),
        0,
    )
    put(0x164E0 + 7 * 4, 0x11600011)
    # geo switch callbacks
    for j in range(2):
        code = 0x16550 + 20 * j if not j else 0x165C0
        put(code, 0x3C088026, 0x9108B5DC + j, 0xA4A8001E, 0x03E00008, 0x00001025)
        layout = 0x2000 + 0x80 * j
        put(g + [0x2DE0, 0x2E1C][j], 0x17000000 + layout)
        put(g + [0x2DC8, 0x2E04][j], 0x00010000)
        w = [0x0E000003, pc(code), 0x04000000]
        for sc, geo in [(0x5800, 0x53C), (0x5C00, 0x1AC4), (0x4000, 0x233C)]:
            w.extend(
                [0x1D000000, sc, 0x04000000, 0x02010000, 0x17000000 + geo, 0x05000000]
            )
        put(g + layout, *w, 0x05000000, 0x03000000)
    # per-controller voice slot
    put(
        0x16460,
        0x00044602,
        0x24090024,
        0x15090018,
        0x3C0A8034,
        0x8D48B20C,
        0x254BAFAC,
        0x010B4026,
        0x2D080001,
        0x3C098026,
        0x01284021,
        0x9108B5DC,
        0x11000005,
        0x2529B580,
        0x240A0001,
        0x110A0002,
        0x2529FE80,
        0x2529FFC0,
    )
    # normal gravity except Luigi
    put(
        0x1199C,
        0x3C098034,
        0x8529B20E,
        0x2408AFAC,
        0x01284826,
        0x2D290001,
        0x3C088026,
        jump(pc(0x9E7BC)),
        0x01094021,
    )
    put(
        0x9E7BC,
        0x9108B5DC,
        0x24090001,
        0x15090002,
        0x3C014080,
        0x3C014068,
        0x44813000,
        jump(pc(0x119BC)),
        0,
    )
    # HUD per player. use direct texture pointer in same segment
    for i, o in enumerate([0x9EBC0, 0x9EC34]):
        put(o, call(pc(0xE6B40 + i * 12)), 0x3C088026)
        put(0xE6B40 + i * 12, 0x9108B5DC + i, jump(pc(0xE6B58)), 0x3C060200)
    put(
        0xE6B58,
        0x11000006,
        0x34C67000,
        0x24090001,
        0x11090003,
        0x34C60200,
        0x3C060201,
        0x34C68A10,
        0x080B8B3C,
        0,
    )
    # previous controller before state swap points at opposite player
    put(0x6D61C, 0x8E08B20C, 0x2609AFAC, call(pc(0xE6B80)), 0x01094026, 0, 0)
    put(
        0xE6B80,
        0x2D080001,
        0x39080001,
        0x3C098026,
        0x01284821,
        0x9129B5DC,
        0x15200003,
        0,
        jump(pc(0x162A0)),
        0,
        0x03E00008,
        0,
    )

    # choose held A of the outgoing player
    assert rd(d, 0x16314) == 0x8501AFA0
    put(0x16314, jump(pc(0xE6BB0)), 0)
    put(
        0xE6BB0,
        0x8D01B20C,
        0x2509AFAC,
        0x10290002,
        0x8501AFA0,
        0x8501AFBC,
        jump(pc(0x1631C)),
        0x30218000,
    )
    # Either vertical D-pad edge toggles pink/blue on Peach only. Swap R/B of RGBA5551.
    put(0x164FC, 0x1160001A, 0x952B0012)
    put(0x16568, jump(pc(0xE6BD0)), 0)
    put(
        0xE6BD0,
        0x316B0C00,
        0x11600018,
        0x012A5026,
        0x2D4A0001,
        0x3C088026,
        0x010A4021,
        0x9108B5DC,
        0x15000012,
        0x3C040400,
        0x0C09DFD4,
        0x34848090,
        0x24490800,
        0x94480000,
        0x310A07C1,
        0x00085A82,
        0x316B003E,
        0x00086280,
        0x318CF800,
        0x014B5025,
        0x014C5025,
        0xA44A0000,
        0x24420002,
        0x1449FFF5,
        0,
        jump(pc(0x16538)),
        0,
        jump(pc(0x16544)),
        0,
    )
    d[16:24] = checksum(d)


def luigi_eyes(d, orig, s, k):
    m = unpack(orig[0x114750:0x1279B0])
    l = d[0x97C000:0x98F000]
    g = 0x1279B0
    assert (
        hashlib.sha256(d).hexdigest()
        == "9797bb6e09890cdd8f161888e4799d611b4f2b1a152c84f83236e401d58ac3ac"
    )
    for j, a in enumerate(
        (0x3090, 0x3890, 0x4090, 0x5890, 0x6090, 0x6890, 0x7090, 0x7890)
    ):
        o = 0x119A0 + j * 240
        assert struct.unpack_from(">I", d, g + 0xA04 + j * 8)[0] == 0x807EC000 + o
        assert l[a : a + 2048] == m[a : a + 2048]
        assert struct.unpack_from(">II", l, o + 0x58) == (
            0xFD100000,
            (0x4000000 if j else 0x807EC000) + a,
        )
        struct.pack_into(">I", d, 0x97C000 + o + 0x5C, 0x807EC000 + a)
    assert checksum(d) == d[16:24]


def checked(path, role):
    data = path.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if actual != INPUTS[role]:
        raise ValueError(
            f"{role} has SHA-256 {actual}. Expected {INPUTS[role]}. Check revision and byte order."
        )
    return data


def main():
    if not __debug__:
        sys.exit("Run without -O so layout checks remain enabled.")
    parser = argparse.ArgumentParser(description=__doc__)
    for name in INPUTS:
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        sys.exit("Output exists. Choose a new filename.")
    try:
        orig, base, s, k = [checked(getattr(args, name), name) for name in INPUTS]
        d = bytearray(base)
        for stage in (
            prepare_layout,
            add_hover_and_hud,
            voice_tables,
            prepare_models,
            prepare_counters,
            install_switching,
            luigi_eyes,
        ):
            stage(d, orig, s, k)
        if hashlib.sha256(d).hexdigest() != EXPECTED:
            sys.exit("Unexpected build digest. Nothing written.")
        with args.out.open("xb") as f:
            f.write(d)
        print(f"{EXPECTED}  {args.out}")
    except (OSError, ValueError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
