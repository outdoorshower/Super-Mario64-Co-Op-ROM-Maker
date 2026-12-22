"""Fit the owner's local OBJ export to the shared player skeleton.
The model, UV atlas and generated bank are not part of this repository.
"""

import io, sys, zipfile
from pathlib import Path
from struct import pack, pack_into
import numpy as np
from PIL import Image, ImageDraw
from reef import bank, geo, words, store, node, close, group, oval, shape

with zipfile.ZipFile(sys.argv[1]) as z:
    lines = z.read("Link (Zora)/Zora Link.obj").decode().splitlines()
    atlas = Image.open(io.BytesIO(z.read("Link (Zora)/ZoraLink.png"))).convert("RGB")
p = np.array([list(map(float, l.split()[1:])) for l in lines if l.startswith("v ")])
uv = np.array([list(map(float, l.split()[1:3])) for l in lines if l.startswith("vt ")])
faces = [
    [(int(t.split("/")[0]) - 1, int(t.split("/")[1]) - 1) for t in l.split()[1:]]
    for l in lines
    if l.startswith("f ")
]
assert p.shape == (335, 3) and len(faces) == 631 and atlas.size == (256, 128)
# Reuse the wing lists from the standard generator.
geo[:] = words(0x1D000000, 0x4000, 0x04000000)


def texture(image):
    q = image.resize((64, 64), Image.Resampling.LANCZOS).quantize(16)
    pal = np.array(q.getpalette()).reshape(-1, 3)[:16].astype(np.uint16) >> 3
    r, g, b = pal.T
    ptr = store(((r << 11) | (g << 6) | (b << 1) | 1).astype(">u2").tobytes())
    x = np.array(q).ravel()
    pixels = store((x[::2] * 16 + x[1::2]).tobytes())
    return words(
        0xE7000000,
        0,
        0xB6000000,
        0x23000,
        0xBA000E02,
        0x8000,
        0xBB000001,
        0xFFFFFFFF,
        0xFC127E24,
        0xFFFFF9FC,
        0xFD100000,
        ptr,
        0xE8000000,
        0,
        0xF5000100,
        0x07000000,
        0xE6000000,
        0,
        0xF0000000,
        0x0703C000,
        0xE7000000,
        0,
        0xFD500000,
        pixels,
        0xF5500000,
        0x07000000,
        0xE6000000,
        0,
        0xF3000000,
        0x073FF200,
        0xE7000000,
        0,
        0xF5400800,
        0x98260,
        0xF2000000,
        (63 << 14) | (63 << 2),
    )


tex = texture(atlas)


def region(f):
    ids = [a for a, t in f]
    x, y, z = p[ids].mean(0)
    sign = 1 if x > 0 else -1
    if min(ids) >= 315:
        return "fore", sign
    if min(ids) >= 295:
        return "extended", sign
    if max(ids) < 20 or all(a < 20 or 67 <= a <= 72 or 84 <= a <= 89 for a in ids):
        return "hand", sign
    if any(20 <= a <= 54 or 137 <= a <= 159 or 273 <= a <= 274 for a in ids):
        return "head", 0
    if any(67 <= a <= 100 or 121 <= a <= 126 or 249 <= a <= 272 for a in ids):
        return ("upper" if y > 61 else "fore"), sign
    if y < 41:
        return ("foot" if y < 7.2 else "shin" if y < 23 else "thigh"), sign
    return "torso", 0


groups = {}
for f in faces:
    groups.setdefault(region(f), []).append(f)


def part(name, pivot, s=0):
    faces = groups[name, s].copy()
    dl = bytearray(tex)
    while faces:
        cache = {}
        tri = bytearray()
        while faces:
            j = max(range(len(faces)), key=lambda j: sum(k in cache for k in faces[j]))
            f = faces[j]
            if len(set(f).union(cache)) > 16:
                break
            faces.pop(j)
            a, b, c = (10 * cache.setdefault(k, len(cache)) for k in f)
            tri += words(0xBF000000, a << 16 | b << 8 | c)
        verts = bytearray()
        for a, t in cache:
            x, y, z = p[a] - pivot
            if name in ("fore", "hand", "upper"):
                x += s * y * 0.16
                z += y * (0.32 if name == "fore" else 0)
                v = (-y, -x, -z)
            elif name in ("thigh", "shin"):
                v = (-y, -z, x + s * y * 0.11)
            elif name == "foot":
                v = (z, -y, x)
            else:
                v = (y, z, x)
            v = np.array(v) * (7.45 if name == "head" else 5.85)
            if name == "torso":
                v[2] *= 1.12
            u, w = uv[t]
            light = int(np.clip(220 + 1.6 * z - 1.6 * x, 150, 255))
            verts += pack(
                ">hhhHhhBBBB",
                *np.rint(v).astype(int),
                0,
                round(u * 2048 - 16),
                round((1 - w) * 2048 - 16),
                light,
                light,
                light,
                255
            )
        dl += (
            words(0x04000000 | (len(cache) - 1) << 20 | len(verts), store(verts)) + tri
        )
    dl += words(
        0xE7000000,
        0,
        0xBA000E02,
        0,
        0xBB000000,
        0xFFFFFFFF,
        0xFCFFFFFF,
        0xFFFE793C,
        0xB7000000,
        0x22000,
        0xB8000000,
        0,
    )
    mesh = store(dl)
    # Cap exposed joint rings so bending a limb doesn't open a hole.
    radii = {
        "torso": 36,
        "upper": 26,
        "fore": 22,
        "hand": 20,
        "shin": 25,
        "thigh": 31,
        "foot": 21,
        "head": 25,
    }
    r = radii[name]
    return store(
        words(
            0x06000000,
            group(oval((0, 0, 0), (r, r, r), (157, 221, 227))),
            0x06000000,
            mesh,
            0xB8000000,
            0,
        )
    )


node()
node(0, 61)
node(dl=part("torso", (0, 43, 3)))
node(230, 0, 0, part("head", (0, 83, 2)), False)
for s in (1, -1):
    node(185, -12, 68 * s)
    node(dl=part("upper", (12 * s, 75, 0), s))
    fore = part("fore", (15 * s, 61, 0), s)
    if s == 1:
        right_arm = fore
    node(83, 0, 0, fore)
    node(86, 0, 0, part("hand", (18 * s, 46, 4), s), False)
    close(3)
close(1)
for s in (1, -1):
    node(0, 0, s * 36)
    node(dl=part("thigh", (6 * s, 43, 3), s))
    node(116, 0, 0, part("shin", (9 * s, 23, 1), s))
    node(92, 0, 0, part("foot", (10 * s, 7, 0), s), False)
    close(3)
close(3)
geo += words(0x03000000)
assert len(geo) < 512
bank[: len(geo)] = geo
# Alternate bare forearm while the blade is in flight.
arm = right_arm
groups["fore", 1] = [f for f in groups["fore", 1] if min(a for a, _ in f) < 315]
bare = part("fore", (15, 61, 0), 1)
pack_into(">II", bank, 0x440, arm, bare)
# Small transparent portrait with the uploaded eye texture.
icon = Image.new("RGBA", (64, 64))
d = ImageDraw.Draw(icon)
d.polygon([(9, 28), (31, 0), (55, 23), (59, 42), (32, 62), (6, 44)], fill="#76baca")
d.ellipse((9, 9, 54, 60), fill="#b5e5ea")
icon.paste(
    atlas.crop((126, 57, 195, 94))
    .resize((43, 22))
    .transpose(Image.Transpose.FLIP_TOP_BOTTOM),
    (10, 22),
)
d.line((24, 49, 32, 51, 39, 49), fill="#294955", width=3)
for j, (r, g, b, a) in enumerate(
    np.array(icon.resize((16, 16))).reshape(-1, 4).tolist()
):
    pack_into(
        ">H",
        bank,
        512 + j * 2,
        (r >> 3) << 11 | (g >> 3) << 6 | (b >> 3) << 1 | 1 if a > 112 else 0,
    )
print("Mesh", len(bank))
assert len(bank) <= 65536
Path("reef.bin").write_bytes(bank)
