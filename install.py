import sys, struct, hashlib
from pathlib import Path
from build import checksum, EXPECTED

d = bytearray(Path(sys.argv[1]).read_bytes())
assert hashlib.sha256(d).hexdigest() == EXPECTED


def put(i, *words):
    struct.pack_into(">" + "I" * len(words), d, i, *words)


def jal(pc):
    return 0xC000000 | (pc >> 2 & 0x3FFFFFF)


fn = {
    k: int(v, 16)
    for k, v in (l.split() for l in Path("offsets.txt").read_text().splitlines())
}
code = Path("live.bin").read_bytes()
assert len(code) <= 0x2E00 and not any(d[0x974000:0x978000])
d[0x974000 : 0x974000 + len(code)] = code
# Tail call the DMA loader after the existing boot sequence.
put(0x3AD8, 0x080AB158, 0)
put(
    0x67560,
    0x8FBF0014,
    0x27BD0020,
    0x3C04807E,
    0x34844000,
    0x3C050097,
    0x34A54000,
    0x0809E141,
    0x24A64000,
)
put(0x67590, 0x01000000, 0)
assert not any(code[4096:4120])
put(0x975000, 0x4A324750, 0, 0, 0)
put(0x3674, jal(fn["poll"]))
put(0x57A7C, jal(fn["step"]))
# Hook the player collision pass and resolve the victim from its body pointer.
assert d[0x84798:0x8479C] == bytes.fromhex("0c0b252b")
put(0x84798, jal(fn["collidePlayers"]))
assert d[0x16130:0x16138] == bytes.fromhex("3c1080808e11f188")
put(0x16130, jal(fn["hitTarget"]), 0x00C08825)
put(0x16158, 0x8E94F208)  # Keep the global attack setting independent of s0.
# In solo the active state alternates between two buffers. Follow only the lead.
put(0x6D524, 0x081F9B80, 0)
put(
    0x976E00,
    0x3C08802B,
    0x9108C590,
    0x15000008,
    0x8E08B20C,
    0x2609AF90,
    0x11090002,
    0x260AB170,
    0x264AF100,
    0x080AC953,
    0x01405825,
    0,
    0x260AB170,
    0x080AC953,
    0x264BF100,
)
# Move the native star display above the left health counter.
# Keep numCoins and the animated HUD count in the primary state across the
# native two-player swap. Course entry still resets both fields normally.
assert d[0x676B8:0x676C0] == bytes.fromhex("8609b218864af1a8")
put(0x676B8, *([0] * 8))
put(0x6210, 0x10000016, 0)  # Skip partner coin animation and sound.
put(0x8BA4, 0)  # 100-coin star checks the shared balance once.
put(0x8D84, 0)  # Save the same balance at course completion.
put(0x67714, 0x24040036, 0x10000003, 0)  # Always draw the total on the left.
put(0x67734, 0x10000011, 0)  # Return before the second coin row.
# Redirect native floating progress numbers to the shared HUD.
for site in (0xA7344, 0xADFAC, 0xAE234, 0xB2C00):
    assert d[site:site+4] == bytes.fromhex("0c0b971b")
    put(site, jal(fn["redCount" if site == 0xADFAC else "puzzleCount"]))
put(0x9E86C, 0x24040016)
put(0x9E890, 0x24040026)
put(0x9E8B8, 0x24840026)
put(0x9E744, 0x03E00008, 0)
# Hide the right life count in solo.
put(0x9E69C, 0x3C08802B, 0x9108C590, 0x1100000C, 0x3C068034)
# Render right multiply sign and number via a trampoline.
put(0x9E6AC, 0x080AB166, 0x24C68384)
put(0x67598, 0x24040102, jal(0x802D6554), 0x240500D1, 0x080B8DAD, 0x3C068034)
put(0x9E6D8, 0x240500D1)  # Match the star row for the right life count.
# Right portrait

put(0x9EBC0, jal(fn["faces"]))
put(0x9E694, jal(fn["health"]))
put(0x9EC24, 0x3C08802B, 0x9108C590, 0x1100000D, 0x240400F2)
put(0x9EC34, jal(fn["right"]), 0x2405000F)
from build import unpack, INPUTS
import zipfile

kart = Path(sys.argv[3])
if zipfile.is_zipfile(kart):
    with zipfile.ZipFile(kart) as z:
        entries = [v for v in z.infolist() if 0x800000 <= v.file_size <= 0x1000000]
        assert len(entries) == 1
        k = z.read(entries[0])
else:
    k = kart.read_bytes()
assert hashlib.sha256(k).hexdigest() == INPUTS["kart"]
art = unpack(k[0x132B50:])
put(0x16504, 0x1000000C, 0)


def rd(buf, i):
    return int.from_bytes(buf[i : i + 4], "big")


def instrument(buf, base, i):
    voice = base + rd(buf, base + 4 + 4 * i)
    return voice, base + rd(buf, voice + 16)


# MK64 Yoshi uses layer instrument 0x16 with pitch contours.
src, source = instrument(k, 0x966320, 22)
for inst, index, note, duration in [
    (17, 49, 0x6A, 11),
    (19, 51, 0x64, 23),
    (20, 52, 0x6E, 10),
]:
    dest, sample = instrument(d, 0x57F360, inst)
    size = rd(k, source + 16)
    start = 0x979B50 + rd(k, source + 4)
    assert size < 0x8000
    d[0x9D0000 : 0x9D0000 + size] = k[start : start + size]
    put(sample + 4, 0x9D0000 - 0x5936A0)
    put(sample + 16, size)
    for delta, n in [(8, 16), (12, 72)]:
        a = 0x57F360 + rd(d, sample + delta)
        b = 0x966320 + rd(k, source + delta)
        d[a : a + n] = k[b : b + n]
    put(dest + 20, rd(k, src + 20))
    a = 0x7B1534 + index * 2
    ch = 0x7B0980 + int.from_bytes(d[a : a + 2], "big")
    assert d[ch : ch + 4] == bytes([0xC6, 8, 0xC1, inst])
    line = 0x7B0980 + int.from_bytes(d[ch + 5 : ch + 7], "big")
    d[line : line + 4] = bytes([note, duration, 120, 255])
for i in range(64):
    event = d[0x16400 + i]
    d[0x977480 + i] = (
        15 if event == 15 else 51 if event in (13, 6) else 52 if event == 5 else 49
    )
put(0x1648C, 0x081F9D00)
put(
    0x977400,
    0x240A0003,
    0x110A0009,
    0,
    0x11000005,
    0,
    0x240A0001,
    0x110A0002,
    0x2529FE80,
    0x2529FFC0,
    0x08096D29,
    0,
    0x3C09807E,
    0x08096D29,
    0x35297480,
)

from tongue import attack_bank

assert not any(d[0xA00000:0xA04000])
d[0xA00000:0xA04000] = attack_bank()
from bros import install
install(d, k, art, fn, sys.argv[4], sys.argv[5] if len(sys.argv)>5 else None)
d[16:24] = checksum(d)
with Path(sys.argv[2]).open("xb") as output:
    output.write(d)
print(hashlib.sha256(d).hexdigest())
