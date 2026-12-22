"""Fit a local C029 GLB to the co-op rig."""

import json, sys, struct, io
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw
import fast_simplification as fs
from scipy.spatial import cKDTree
import robot_mesh as gfx
from flight_model import words

f = open(sys.argv[1], "rb")
f.seek(12)
doc = json.loads(f.read(struct.unpack("<II", f.read(8))[0]))
f.read(8)
base = f.tell()


def view(k):
    v = doc["bufferViews"][k]
    f.seek(base + v.get("byteOffset", 0))
    return f.read(v["byteLength"])


def data(k):
    a = doc["accessors"][k]
    return np.frombuffer(
        view(a["bufferView"]),
        {5126: "<f4", 5121: "u1", 5123: "<u2", 5125: "<u4"}[a["componentType"]],
    ).reshape(a["count"], -1)


p = data(0).astype(float)
skin = doc["skins"][0]
bones = [doc["nodes"][j]["name"] for j in skin["joints"]]
assert p.shape == (21250, 3) and doc["meshes"][0]["name"] == "c029_Body_SkelMesh"
gfx.BASE = 0x8062D000
gfx.bank = bytearray(1024)
tex = np.array(
    Image.open(io.BytesIO(view(doc["images"][2]["bufferView"]))).convert("RGB")
)
uv = data(2)
rgb = tex[(uv[:, 1] * tex.shape[0]).astype(int), (uv[:, 0] * tex.shape[1]).astype(int)]
tri = data(5).reshape(-1, 3)
names = np.array([bones[j][7:] for j in data(3)[np.arange(len(p)), data(4).argmax(1)]])
groups = {}
for face in tri:
    x, y, z = p[face].mean(0)
    s = 1 if z > 0 else -1
    arm = (
        sum(any(k in name for k in ("arm", "hand", "wrist")) for name in names[face])
        >= 2
    )
    if arm:
        key = ("upper" if abs(z) < 0.96 else "lower" if abs(z) < 1.36 else "hand", s)
    elif y > 3.47:
        key = ("head", 0)
    elif y < 2.22:
        key = ("foot" if y < 0.33 else "shin" if y < 1.26 else "leg", s)
    else:
        key = ("body", 0)
    groups.setdefault(key, []).append(face)


def part(name, pivot, budget, s=0):
    faces = np.array(groups[name, s])
    src = faces.flatten()
    xyz, ids, ix = np.unique(
        p[src].round(5), axis=0, return_index=True, return_inverse=True
    )
    colors = rgb[src[ids]]
    vs, fsx = fs.simplify(xyz, ix.reshape(-1, 3).astype(np.int32), target_count=budget)
    col = colors[cKDTree(xyz).query(vs)[1]].astype(float)
    cols = np.clip(col * 1.25 + 9, 0, 255)
    x, y, z = (vs - pivot).T
    if name in ("upper", "lower", "hand"):
        v = (-0.74 * y + 0.67 * z * s, -0.74 * z - 0.67 * y * s, -x)
    elif name in ("leg", "shin"):
        v = (-y, -x, z + y * 0.085 * s)
    elif name == "foot":
        v = (x, -y, z)
    else:
        v = (y, x, z)
    pts = np.stack(v, 1) * (174 if name == "head" else 150)
    return gfx.mesh(pts, fsx, cols)


geo = bytearray(words(0x1D000000, 0x4000, 0x04000000))


def node(x=0, y=0, z=0, dl=0, child=True):
    geo.extend(struct.pack(">BBhhhI", 19, 1, x, y, z, dl))
    if child:
        geo.extend(words(0x04000000))


def close(n):
    geo.extend(words(*([0x05000000] * n)))


node()
node(0, 128)
node(dl=part("body", (0.04, 2.22, 0), 360))
node(188, 0, 0, part("head", (0, 3.47, 0), 370), False)
for s in (1, -1):
    node(153, -21, 81 * s)
    node(dl=part("upper", (-0.1, 3.24, 0.54 * s), 85, s))
    node(95, 0, 0, part("lower", (-0.21, 2.77, 0.97 * s), 80, s))
    node(89, 0, 0, part("hand", (-0.14, 2.33, 1.37 * s), 74, s), False)
    close(3)
close(1)
for s in (1, -1):
    node(0, 15, 32 * s)
    node(dl=part("leg", (0.14, 2.22, 0.21 * s), 86, s))
    node(143, 0, 0, part("shin", (0.03, 1.27, 0.29 * s), 88, s))
    node(139, 0, 0, part("foot", (-0.12, 0.33, 0.37 * s), 66, s), False)
    close(3)
close(3)
geo += words(0x03000000)
gfx.bank[: len(geo)] = geo
icon = Image.new("RGBA", (128, 128))
pen = ImageDraw.Draw(icon)
for face in sorted(groups["head", 0], key=lambda t: p[t, 0].mean()):
    pen.polygon(
        [(64 + z * 154, 2 + (4.19 - y) * 168) for x, y, z in p[face]],
        fill=tuple(np.clip(rgb[face].mean(0) * 1.32, 0, 255).astype(int)),
    )
for j, (r, g, b, a) in enumerate(np.array(icon.resize((16, 16))).reshape(-1,4).tolist()):
    struct.pack_into(
        ">H",
        gfx.bank,
        512 + 2 * j,
        (r >> 3) << 11 | (g >> 3) << 6 | (b >> 3) << 1 | 1 if a > 98 else 0,
    )
from aqua_hands import repair
repair(gfx.bank)
print(len(gfx.bank))
Path("aqua.bin").write_bytes(gfx.bank)
gfx.BASE = 0x8063D000
gfx.bank = bytearray(32)
blue = (21, 115, 255)
cyan = (74, 255, 255)
white = (238, 255, 255)
gfx.node(
    0,
    gfx.group(
        gfx.crystal(0, 0, 0, 19, 24, 21, white, cyan),
        *(gfx.crystal(20 * s, 6 * s, 0, 9, 16, 10, cyan, blue) for s in (-1, 1)),
        gfx.crystal(0, 0, 0, 6, 42, 6, white, cyan)
    ),
)
Path("bolts.bin").write_bytes(gfx.bank)
