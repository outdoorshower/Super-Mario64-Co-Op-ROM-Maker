import numpy as np
from pathlib import Path
import sys

src = Path(sys.argv[1])
specs = [
    ("person-four-color/sketchfab-v12", ["White", "Black", "Blue", "Yellow"]),
    ("girl-avatar-50mm", ["Black", "Hair-black", "Blue", "Red"]),
    ("bloom-statue-35mm", ["White", "Orange", "Red", "Blue"]),
]


def read(p):
    return np.fromfile(p, dtype="3f4,(3,3)f4,u2", offset=84)["f1"].astype(float)


import robot_mesh as gfx
import struct, math
from scipy.spatial import ConvexHull
import fast_simplification as fs
from PIL import Image, ImageDraw
from flight_model import words

gfx.BASE = 0x80610000
gfx.bank = bytearray(0x1000)
black = (25, 18, 24)
red = (229, 31, 54)
white = (255, 250, 231)
gold = (250, 187, 49)
blue = (30, 98, 227)


def emit(p, f, rgb, axis="body"):

    # Source points are right, depth, height. Joint X follows each bone.
    x, y, z = p.T
    normal = np.zeros_like(p)
    a, b, c = p[f].transpose(1, 0, 2)
    for j in range(3):
        np.add.at(normal, f[:, j], np.cross(b - a, c - a))
    light = (
        normal @ [-0.3, -0.56, 0.74] / np.maximum(0.001, np.linalg.norm(normal, axis=1))
    )
    col = np.clip((0.87 + 0.28 * light[:, None]) * rgb, 2, 255)
    pts = {
        "body": (z, -y, x),
        "leg": (-z, y, x),
        "arm": (-z, -x, y),
        "foot": (-y, -z, x),
        "world": (x, z, -y),
    }[axis]
    return gfx.mesh(np.stack(pts, 1), f, col)


def hull(p, n):
    h = ConvexHull(p)
    if len(h.simplices) > n * 2:
        # Keep extreme points in evenly spaced directions before reduction.
        p = p[h.vertices]
        u = (p - p.mean(0)) / np.maximum(np.ptp(p, axis=0), 0.01)
        j = np.arange(n + 8)
        z = 1 - (2 * j + 1) / len(j)
        r = np.sqrt(1 - z * z)
        dirs = np.array([r * np.cos(2.4 * j), r * np.sin(2.4 * j), z])
        p = p[np.unique((u @ dirs).argmax(0))]
        h = ConvexHull(p)
    f = h.simplices.copy()
    a, b, c = p[f].transpose(1, 0, 2)
    flip = (np.cross(b - a, c - a) * h.equations[:, :3]).sum(1) < 0
    f[flip] = f[flip, ::-1]
    return fs.simplify(p, f.astype(np.int32), target_count=min(n, len(f)), agg=15)


def roundpart(center, radius, col, axis="body", n=6):
    pts = [(0, 0, 1), (0, 0, -1)]
    for z in [-0.48, 0.48]:
        pts.extend(
            (0.9 * math.cos(j * math.tau / n), 0.9 * math.sin(j * math.tau / n), z)
            for j in range(n)
        )
    p, f = hull(np.array(pts) * radius + center, 4 * n)
    return emit(p, f, col, axis)


def model(i, folder, colors):
    skin = [(253, 194, 151), (164, 94, 60), (255, 202, 162)][i]
    hair = [gold, (22, 16, 23), (224, 135, 57)][i]
    top = [(27, 30, 40), blue, red][i]
    cloth = [(49, 87, 145), skin, skin][i]
    base, hip, knee, ankle, neck, shoulder, elbow, wrist, ax, lx, scale, headscale = [
        (1.38, 24, 13.8, 4, 42, 38.5, 33.5, 28, 5.7, 2.52, 13.0, 1.62),
        (2.06, 24, 14, 4.6, 42, 39, 32.5, 27, 5.2, 3.3, 12.8, 1.42),
        (2, 14, 9, 4.4, 26.4, 24.5, 21.8, 19.5, 3.3, 1.25, 12.7, 1.23),
    ][i]
    raw = [read(src / folder / (c + ".stl")) for c in colors]

    def points(k):
        return raw[k].reshape(-1, 3)

    def part(
        k,
        lo,
        hi,
        pivot,
        rgb,
        n,
        axis="body",
        side=0,
        width=0,
        shift=0,
        stretch=(1, 1, 1),
    ):
        p = points(k)
        x, y, z = p.T
        mask = (z >= lo) & (z <= hi)
        if side:
            mask &= x * side > width
        if axis == "leg" and i == 1:
            mask &= abs(x) < 5.2
        elif axis == "leg" and i == 2:
            # The white print includes separate decorations at thigh height.
            # Only the leg below the skirt is safe to use for skin geometry.
            mask &= z < 11
        elif not side and width:
            mask &= abs(x) < width
        p = p[mask].copy()
        if len(p) < 10:
            raise ValueError((i, k, lo, hi, len(p)))
        if i == 2 and axis == "leg" and hi > 11:
            # Extend the last clean cross-section to the hip inside the dress.
            ring = p[p[:, 2] > 10.6].copy()
            ring[:, 2] = hip + 0.3
            p = np.vstack((p, ring))
        if shift:
            p[:, 0] += shift
        p -= pivot
        p *= scale * np.array(stretch)
        vertices, triangles = hull(p, n)
        if i == 2 and axis == "leg":
            # Catch outliers from the print or from mesh simplification.
            assert np.max(np.abs(vertices[:, :2])) < 26
        return emit(vertices, triangles, rgb, axis)

    head = []
    # Fit the face and hair separately. Preserve the silhouette of the buns.
    center = [(0, -0.25), (0.28, 0.5), (-0.38, 0.05)][i]
    origin = (*center, neck)
    size = scale * headscale
    face = points(0)
    face = face[(face[:, 2] >= neck - 0.55) & (abs(face[:, 0]) < 4)]
    face = (face - origin) * size
    head.append(emit(*hull(face, 112), skin))
    t = raw[3 if i == 0 else 1]
    t = t[t[:, :, 2].mean(1) > neck - (4.8 if i == 1 else 0)]
    p, j = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
    p, f = fs.simplify(
        (p - origin) * size, j.reshape(-1, 3).astype(np.int32), target_count=384 if i == 1 else 196, agg=15
    )
    if i == 0:
        p, f = hull((np.unique(t.reshape(-1, 3), axis=0) - origin) * size, 140)
    if i == 1:
        # Keep a continuous cap under the sculpted locks. The convex face
        # otherwise protrudes through the simplified strands, especially
        # around the crown and behind the ears.
        x, y, z = (face / size).T
        # Separate the crown and back so a convex surface cannot
        # bridge the forehead and side locks across the eyes.
        cover = face[(z > 5.6) | (y > -0.15)]
        pivot = np.array([0.06, 0.48, 4.9]) * size
        cap = (cover - pivot) * [1.14, 1.11, 1.105] + pivot
        for region in (cap[cap[:, 2] > 5.65 * size], cap[cap[:, 1] > -0.3 * size]):
            head.append(emit(*hull(region, 64), hair))
    head.append(emit(p, f, hair))
    if i == 0:
        head.append(roundpart((-23, -40, 112), (27, 17, 19), (233, 151, 35)))
        head.append(roundpart((6, -43, 122), (32, 13, 16), gold))
    facewidth = (np.ptp(face[:, 0])) * 0.5

    def mark(side, h, w, l, color):
        x = facewidth * side
        z = h * size
        subset = face[
            (abs(face[:, 0] - x) < size * 0.56) & (abs(face[:, 2] - z) < size * 0.51)
        ]
        y = np.min(subset[:, 1]) if len(subset) else np.min(face[:, 1])
        head.append(roundpart((x, y - 1, z), (w * size, 9, l * size), color))

    eye = [4.45, 4.1, 3.7][i]
    for side in (-1, 1):
        mark(side * 0.39, eye, 0.39, 0.58, black)
        mark(side * 0.4, eye + 0.83, 0.57, 0.16, hair)
    mark(0, eye - 1.42, 0.86, 0.32, red if i == 1 else (138, 47, 37))
    head.append(roundpart((0, 0, -4), (22, 24, 32), skin))
    # Draw a matching transparent life portrait.
    icon = Image.new("RGBA", (96, 96))
    draw = ImageDraw.Draw(icon)
    draw.ellipse((14, 17, 82, 91), fill=skin)
    if i == 1:
        for x in (4, 70):
            draw.ellipse((x, 14, x + 22, 92), fill=hair)
    draw.pieslice((8, 2, 88, 68), 180, 360, fill=hair)
    for x in (26, 62):
        if i == 2:
            draw.ellipse((x - 22, 0, x + 6, 28), fill=hair)
        draw.ellipse((x, 43, x + 9, 57), fill=black)
        draw.line((x - 4, 38, x + 13, 38), fill=hair, width=5)
    draw.arc((34, 54, 62, 76), 20, 160, fill=red if i == 1 else (126, 38, 34), width=6)
    if i == 0:
        draw.polygon([(17, 20), (70, 10), (84, 42), (54, 26), (30, 33)], fill=hair)
    v = np.array(icon.resize((16, 16), Image.Resampling.LANCZOS)).astype("uint16")
    r, g, b, a = v.transpose(2, 0, 1)
    gfx.bank[512 * i : 512 * i + 512] = (
        np.where(a > 125, (r >> 3) << 11 | (g >> 3) << 6 | (b >> 3) << 1 | 1, 0)
        .astype(">u2")
        .tobytes()
    )
    shirt = 1 if i == 0 else 2
    waist = [25, 21.2, 10.2][i]
    torso = []
    for lo, hi, w in [
        [waist, hip + 5, 12 if i == 2 else 5.5],
        [hip + 3, shoulder + 1, 4.8 if i != 2 else 3.2],
        [shoulder - 1.5, neck + 1, 5],
    ]:
        torso.append(
            part(shirt, lo, hi, (0, 0, hip), top, 84, width=w, stretch=(1.16, 1, 1))
        )
    if i == 2:
        # Keep a closed skirt even after removing thousands of petal faces.
        # Fit each ring to the printable dress at the same height.
        srcpoints = points(2)
        pts, faces = [], []
        count = 16
        for row, z in enumerate([9.8, 11.4, 14, 17, 19.5, 20.5]):
            q = srcpoints[abs(srcpoints[:, 2] - z) < 0.55, :2] - [-0.4, 0.4]
            theta = np.arctan2(q[:, 1], q[:, 0])
            for j in range(count):
                angle = math.tau * j / count
                sector = q[np.cos(theta - angle) > 0.965]
                radius = np.percentile(
                    np.linalg.norm(sector if len(sector) else q, axis=1), 85
                )
                r = radius * scale * 0.92
                pts.append(
                    (
                        r * math.cos(angle),
                        r * math.sin(angle),
                        (z - hip) * scale + (j % 2) * 5,
                    )
                )
                if row:
                    u = (row - 1) * count + j
                    v = (row - 1) * count + (j + 1) % count
                    faces.extend([(u, v, v + count), (u, v + count, u + count)])
        for k in range(1, count - 1):
            faces.extend([(0, k + 1, k), (80, 80 + k, 81 + k)])
        torso[0] = emit(np.array(pts), np.array(faces), red)
        for j in [10, 12, 14]:
            x, y, z = pts[2 * count + j]
            torso.append(roundpart((x, y, z), (11, 11, 11), (60, 12, 100)))
            for k in range(5):
                ang = math.tau * k / 5
                dx = math.cos(ang) * 15
                torso.append(
                    roundpart(
                        (x - dx * y / 100, y + dx * x / 100, z + 15 * math.sin(ang)),
                        (10, 9, 10),
                        (106, 34, 178),
                        n=4,
                    )
                )
    geo = bytearray(words(0x1D000000, 0x4000, 0x04000000))

    def node(x=0, y=0, z=0, dl=0, child=True):
        geo.extend(struct.pack(">BBhhhI", 19, 1, round(x), round(y), round(z), dl))
        if child:
            geo.extend(words(0x04000000))

    def close(n):
        geo.extend(words(*([0x05000000] * n)))

    node()
    node(0, (hip - base) * scale - [195, 202, 183][i])
    node(dl=gfx.group(*torso))
    node((neck - hip) * scale, 0, 0, gfx.group(*head), False)
    for sign in [1, -1]:
        # Mirror the relaxed arm to replace the fixed wave and hand clasp.
        def arm(k, lo, hi, z, color, width, center):
            return part(
                k,
                lo,
                hi,
                (center, 0, z),
                color,
                56,
                "arm",
                -1,
                width,
                stretch=(-sign * 1.28, 1.35, 1.14),
            )

        sleeve = arm(
            shirt,
            elbow - 0.9 if i != 2 else 22.5,
            shoulder + 2,
            shoulder,
            top,
            [4.7, 4.8, 2.4][i],
            [-5.9, -5.3, -3][i],
        )
        lower = arm(
            2 if i == 1 else 0,
            wrist - 0.4,
            elbow + 0.95,
            elbow,
            top if i == 1 else skin,
            [5, 5, 3.1][i],
            [-7, -6, -4][i],
        )
        fist = roundpart((0, 0, -14), (26, 27, 37), skin, "arm")
        node((shoulder - hip) * scale, -6, sign * ax * scale * 1.13)
        node(dl=sleeve)
        node((shoulder - elbow) * scale, 0, 0, lower)
        node((elbow - wrist) * scale, 0, 0, fist, False)
        close(3)
    close(1)
    for sign in [1, -1]:
        # Hips turn independently of the chest.
        def leg(lo, hi, z):
            return part(
                2 if not i else 0,
                lo,
                hi,
                (sign * lx, 0, z),
                cloth,
                54,
                "leg",
                sign,
                0,
                stretch=(1.15, 1.1, 1.08),
            )

        upper = leg(knee - 1, hip + 1.5, hip)
        lower = leg(ankle - 0.7, knee + 1, knee)
        foot = part(
            3 if i else 1,
            base,
            ankle + 1,
            (sign * lx, 0, ankle),
            [black, red, blue][i],
            52,
            "foot",
            sign,
            0,
            stretch=(1.25, 1.27, 1),
        )
        node(0, 0, sign * lx * scale)
        node(dl=upper)
        node((hip - knee) * scale, 0, 0, lower)
        node((knee - ankle) * scale, 0, 0, foot, False)
        close(3)
    close(3)
    geo += words(0x03000000)
    off = 0x800 + 512 * i
    gfx.bank[off : off + len(geo)] = geo
    print(i, len(gfx.bank))


for i, (folder, colors) in enumerate(specs):
    model(i, folder, colors)
disc = gfx.group(
    roundpart((0, 0, 0), (44, 44, 7), gold, "world", 12),
    roundpart((0, 0, 4), (30, 30, 6), blue, "world", 9),
)
flower = gfx.group(
    roundpart((0, 0, 0), (13, 13, 13), gold, "world"),
    *[
        roundpart(
            (20 * math.cos(j * math.tau / 5), 0, 20 * math.sin(j * math.tau / 5)),
            (13, 9, 13),
            (255, 100 + 25 * (j % 2), 166),
            "world",
        )
        for j in range(5)
    ]
)
gfx.node(0xE00, disc)
gfx.node(0xE20, flower)
assert len(gfx.bank) <= 0x2E000
Path("trio.bin").write_bytes(gfx.bank)
