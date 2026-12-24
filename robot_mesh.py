"""Convert the owner's miniature two-material chest20 print into Fast3D."""

import sys, struct, math
from pathlib import Path
import numpy as np
import fast_simplification as fs
from flight_model import words
from PIL import Image, ImageDraw

BASE = 0x80571000
bank = bytearray(0x3000)


def store(b):
    addr = BASE + len(bank)
    bank.extend(b)
    assert len(bank) % 8 == 0
    return addr


def mesh(pos, tri, col, tags=None):
    dl = bytearray(words(0xE7000000, 0, 0xB6000000, 0x23000, 0xFCFFFFFF, 0xFFFE793C))
    uv = np.zeros((len(pos), 2))

    def emit(pos, tri, col, uv):
        # Greedily group adjacent triangles within the Fast3D vertex cache.
        out = bytearray()
        remaining = {j: tuple(map(int, t)) for j, t in enumerate(tri)}
        while remaining:
            ids = {}
            ops = bytearray()
            while remaining:
                j = max(remaining, key=lambda n: sum(k in ids for k in remaining[n]))
                face = remaining[j]
                if len(set(face).union(ids)) > 16:
                    break
                del remaining[j]
                a, b, e = [ids.setdefault(k, len(ids)) * 10 for k in face]
                ops.extend(words(0xBF000000, a << 16 | b << 8 | e))
            verts = bytearray()
            for k in ids:
                verts.extend(
                    struct.pack(
                        ">hhhHhhBBBB",
                        *np.rint(pos[k]).astype(int),
                        0 if tags is None else tags[k],
                        *np.rint(uv[k] * [992, 2016]).astype(int),
                        *col[k].astype(int),
                        255
                    )
                )
            out.extend(
                words(0x04000000 | ((len(ids) - 1) << 20) | len(verts), store(verts))
            )
            out.extend(ops)
        return out

    dl += emit(np.array(pos), tri, np.array(col), uv)
    return store(dl + words(0xB7000000, 0x22000, 0xB8000000, 0))


def group(*parts):
    return store(b"".join(words(0x06000000, p) for p in parts) + words(0xB8000000, 0))


def quad(pts, col):
    return mesh(pts, [(0, 1, 2), (2, 3, 0)], [col] * 4)


def model():
    body = []
    arms = []
    helmet, base = [], []
    for color, budgets in [
        ("white", [200, 140, 170, 75]),
        ("black", [125, 145, 120, 70]),
    ]:
        data = np.fromfile(
            Path(sys.argv[1]) / ("chest20_" + color + ".stl"),
            dtype="3f4,(3,3)f4,u2",
            offset=84,
        )["f1"].astype(float) - [130, 130, 0]
        x, y, z = data.mean(1).T
        parts = np.where(
            z > 62, 0, np.where(z < 17, 1, np.where((abs(x) > 8.4) & (z > 26), 3, 2))
        )
        for k, budget in enumerate(budgets):
            t = data[parts == k]
            if k == 3:
                t = t[t[:, :, 0].mean(1) > 0]
            p, f = np.unique(t.reshape(-1, 3), axis=0, return_inverse=True)
            from scipy.sparse import coo_matrix
            from scipy.sparse.csgraph import connected_components

            f = f.reshape(-1, 3)
            g = coo_matrix(
                (np.ones(f.size), (f.ravel(), np.roll(f, 1, axis=1).ravel())),
                shape=(len(p), len(p)),
            )
            _, labels = connected_components(g, directed=False)
            size = np.bincount(labels)
            f = f[np.isin(labels[f[:, 0]], size.argsort()[-5:])]
            if k == 2:
                from scipy.spatial import ConvexHull

                vs = []
                ts = []
                offset = 0
                for lo, hi in [(16, 32), (31, 46), (45, 50), (49, 58), (57, 63)]:
                    q = p[(p[:, 2] >= lo) & (p[:, 2] < hi)]
                    if len(q) < 12:
                        continue
                    h = ConvexHull(q)
                    tri = h.simplices.copy()
                    A, B, C = q[tri].transpose(1, 0, 2)
                    flip = (np.cross(B - A, C - A) * h.equations[:, :3]).sum(1) < 0
                    tri[flip] = tri[flip, ::-1]
                    u, t = fs.simplify(
                        q, tri.astype(np.int32), target_count=budget // 5, agg=12
                    )
                    vs.append(u)
                    ts.append(t + offset)
                    offset += len(u)
                p, f = np.vstack(vs), np.vstack(ts)
            else:
                p, f = fs.simplify(
                    p, f.reshape(-1, 3).astype(np.int32), target_count=budget, agg=14
                )
            print(color, k, len(f), flush=True)
            normal = np.zeros_like(p)
            a, b, c = p[f].transpose(1, 0, 2)
            n = np.cross(b - a, c - a)
            for j in range(3):
                np.add.at(normal, f[:, j], n)
            normal /= np.maximum(
                np.linalg.norm(normal, axis=1, keepdims=True), 0.000001
            )
            shade = np.clip(normal @ [-0.35, -0.65, 0.65], -0.75, 1)
            col = (
                np.array([194, 206, 222]) + shade[:, None] * 56
                if color == "white"
                else np.array([24, 31, 43]) + shade[:, None] * 23
            ).clip(1, 255)
            x, y, z = p.T

            # Enlarge the helmet and shoulders slightly for the 320px framebuffer.
            if k == 0:
                x = x * 1.52
                y = y * 1.4
                z = 62 + (z - 62) * 1.24
            if k == 3:
                x = 8 + (x - 8) * 1.22
            if k == 2 and color == "black":
                x = np.where(z > 48, x * 0.88, x)
                y = np.where(z > 48, y * 0.88, y)

            if k == 2:
                # Trim the old raised lettering under the inset face.
                y = np.where((z >= 48) & (z <= 62), np.maximum(y, -6.8), y)

            def display(X, Y, Z):
                return mesh(7.5 * np.stack([X, Z, -Y], axis=1), f, col)

            if k == 3:
                # The two arms rotate around their respective shoulder pins.
                arms.extend([display(x - 11, y, z - 56), display(11 - x, y, z - 56)])
            elif k == 0:
                helmet.append(display(x, y, z - 62))
            elif k == 1:
                base.append(display(x, y, z))
            else:
                body.append(display(x, y, z))
    # One tiled front surface, with a tapered rim sunk into the chassis.
    white, ink = (245, 249, 255), (5, 9, 16)
    rows = ["1110111", "0010101", "1110101", "1000101", "1110111"]
    for row, line in enumerate(["000000000"] + ["0"+r+"0" for r in rows] + ["000000000"]):
        y0, y1 = [453, 446, 432, 418, 404, 390, 376, 369][row:row+2]
        for i, t in enumerate(line):
            x0, x1 = [-56, -49, -35, -21, -7, 7, 21, 35, 49, 56][i:i+2]
            body.append(quad([(x0,y0,54),(x1,y0,54),(x1,y1,54),(x0,y1,54)],
                             ink if t == "1" else white))
    edge = [(-56,369,54),(56,369,54),(56,453,54),(-56,453,54)]
    inset = [(-42,361,18),(42,361,18),(58,460,18),(-58,460,18)]
    for i in range(4):
        body.append(quad([edge[i-1],edge[i],inset[i],inset[i-1]],(163,180,201)))
    # Pivot the flip about the center. The body sways above a level wheelbase.
    geo = bytearray(words(0x1D000000, 0x4000, 0x04000000))

    def joint(x, y, dl=0, child=True):
        geo.extend(struct.pack(">BBhhhI", 19, 1, x, y, 0, dl))
        if child:
            geo.extend(words(0x04000000))

    joint(0, 288)  # 0 flip
    joint(0, -288, group(*base))  # 1 wheels
    joint(0, 157)  # 2 waist
    joint(0, -157, group(*body))  # 3 chassis
    joint(0, 465, group(*helmet), False)
    joint(83, 420, group(*arms[::2]), False)
    joint(-83, 420, group(*arms[1::2]), False)
    geo += words(*([0x05000000] * 5), 0x03000000)
    assert len(geo) <= 256
    bank[256 : 256 + len(geo)] = geo
    icon = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(icon)
    draw.ellipse((4, 0, 59, 61), fill="#bfcfe1", outline="#39465c", width=3)
    draw.ellipse((10, 2, 52, 48), fill="white")
    draw.rounded_rectangle((5, 14, 48, 53), 16, fill="#121b29")
    draw.arc((8, 17, 44, 49), 185, 292, fill="#829ab9", width=3)
    draw.rounded_rectangle((49, 24, 61, 40), 4, fill="#647588")
    pix = np.array(icon.resize((16, 16), Image.Resampling.LANCZOS)).astype("uint16")
    r, g, b, a = pix.transpose(2, 0, 1)
    bank[512:1024] = (
        np.where(a > 125, (r >> 3) << 11 | (g >> 3) << 6 | (b >> 3) << 1 | 1, 0)
        .astype(">u2")
        .tobytes()
    )
    print("body", hex(len(bank)))


def crystal(x, y, z, rx, ry, rz, c1, c2):
    pts = [(x, y + ry, z), (x, y - ry, z)] + [
        (x + rx * math.cos(i * math.pi / 3), y, z + rz * math.sin(i * math.pi / 3))
        for i in range(6)
    ]
    return mesh(
        pts,
        [(i, 2 + j, 2 + (j + 1) % 6) for i in range(2) for j in range(6)],
        [c1, c2] + [c1 if j % 2 else c2 for j in range(6)],
    )


def node(off, dl):
    a = BASE + off
    struct.pack_into(">6I", bank, off, 0x001B0101, a, a, 0, 0, dl)


def effects():
    blue = (20, 98, 255)
    cyan = (85, 220, 255)
    snow = (245, 255, 255)
    node(
        64,
        group(
            *(crystal(x, -21, 0, 17, 33, 16, snow, blue) for x in [-19, 19]),
            crystal(0, -29, 0, 18, 42, 18, cyan, blue)
        ),
    )
    node(
        96,
        group(
            *(
                crystal(
                    (i % 3 - 1) * i * 3,
                    (-1) ** i * i * 2,
                    35 + i * 42,
                    6 + 2 * i,
                    6 + i * 2,
                    27,
                    snow,
                    cyan,
                )
                for i in range(11)
            )
        ),
    )
    node(
        128,
        group(
            *(
                crystal(x, 42, z, 15, 66, 15, snow, cyan)
                for x in [-42, 42]
                for z in [-42, 42]
            ),
            crystal(0, 89, 0, 58, 18, 56, cyan, snow),
            crystal(0, 4, 0, 60, 14, 60, cyan, snow)
        ),
    )


if __name__ == "__main__":
    model()
    effects()
    print(hex(len(bank)))
    assert len(bank) <= 0xF000
    Path("robot.bin").write_bytes(bank)
