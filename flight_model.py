"""Offline geometry adapter for the supplied unrigged GLB."""

from pathlib import Path
import numpy as np
from PIL import Image
import struct, io, sys, hashlib
import fast_simplification as fs
from scipy.spatial import cKDTree


def source(path):
    d = Path(path).read_bytes()
    assert (
        hashlib.sha256(d).hexdigest()
        == "365c81c08df69eb20a1d141eecd2de0024d8bd4a9d13d3763a3a7c666f638d4b"
    )
    buf = d[28 + struct.unpack_from("<I", d, 12)[0] :]
    v = np.frombuffer(buf, "<f4", 55181 * 3, 1400332).reshape(-1, 3)
    uv = np.frombuffer(buf, "<f4", 55181 * 2, 958884).reshape(-1, 2)
    f = np.frombuffer(buf, "<u4", 239721).reshape(-1, 3)
    tex = Image.open(io.BytesIO(buf[2724676:])).convert("RGB")
    pixels = np.array(tex)
    x, y = (
        np.minimum(uv * [tex.width, tex.height], [tex.width - 1, tex.height - 1])
        .astype(int)
        .T
    )
    return v, f, pixels[y, x].astype(float)


def regions(v, c):
    x, y, z = v.T
    x = abs(x)
    cape = (
        (z < -0.102)
        | ((z < -0.065) & (y > -0.51) & (c[:, 0] > c[:, 2] * 1.2))
        | ((x > 0.298) & (y < -0.17) & (y > -0.78))
    )
    arm = (
        (
            x
            > np.interp(
                y, [-0.17, 0.1, 0.32, 0.5, 0.645], [0.32, 0.292, 0.242, 0.26, 0.34]
            )
        )
        & (y > -0.17)
        & ~cape
    )
    leg = (y < -0.045) & ~cape & ~arm & (x > 0.013) & (z > -0.139)
    return np.select(
        [
            y > 0.685,
            arm & (y > 0.284),
            arm & (y > 0.038),
            arm,
            leg & (y > -0.478),
            leg & (y > -0.865),
            leg,
            cape & (y < 0.59),
        ],
        ["head", "upper", "fore", "hand", "thigh", "shin", "boot", "cape"],
        "body",
    )


def words(*v):
    return struct.pack(">" + str(len(v)) + "I", *v)


def prepare(path, scale=375, offset=146):
    v, f, c = source(path)
    region = regions(v[f].mean(1), c[f].mean(1))
    # Repair white gaps in the rear boot scan using its front leather color.
    c[(v[:, 1] < -0.53) & (c[:, 0] > 112) & (c[:, 1] > 88)] = [141, 27, 47]
    c = np.clip(c * 1.14, 0, 255)
    tree = cKDTree(v)

    def sample(points):
        return c[tree.query(points, k=4)[1]].mean(1)

    data = bytearray()

    def store(b):
        if len(data) <= 0x5000 and len(data) + len(b) > 0x5000:
            data.extend(bytes(0x5400 - len(data)))
        addr = 0x805D5400 + len(data)
        data.extend(b)
        assert len(data) % 8 == 0
        return addr

    from PIL import ImageDraw

    def surface(part, box):
        x0, y0, x1, y1 = box

        def uv(p):
            return (p[:, :2] - [x0, y1]) / [x1 - x0, y0 - y1]

        faces = f[region == part]
        faces = faces[v[faces, 2].mean(1).argsort()]
        im = Image.new(
            "RGB", (256, 256), (211, 140, 111) if part == "head" else (24, 120, 190)
        )
        draw = ImageDraw.Draw(im)
        pts = uv(v) * 255
        for tri in faces:
            draw.polygon(pts[tri].ravel().tolist(), tuple(c[tri].mean(0).astype(int)))
        return im, uv

    face, face_uv = surface("head", (-0.132, 0.67, 0.132, 1.005))
    chest, chest_uv = surface("body", (-0.253, 0.04, 0.253, 0.674))

    def rgba(rgb):
        r, g, b = rgb.astype(np.uint16).T >> 3
        return (r << 11 | g << 6 | b << 1 | 1).astype(">u2")

    def texture(im):
        p = im.resize((32, 64), Image.Resampling.LANCZOS).quantize(16)
        pal = store(rgba(np.array(p.getpalette()).reshape(-1, 3)[:16]).tobytes())
        tex = np.array(p).ravel()
        ptr = store((tex[::2] * 16 + tex[1::2]).tobytes())
        return words(
            0xE7000000,
            0,
            0xBA000E02,
            0x8000,
            0xBB000001,
            0xFFFFFFFF,
            0xFC127E24,
            0xFFFFF9FC,
            0xFD100000,
            pal,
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
            ptr,
            0xF5500000,
            0x07000000,
            0xE6000000,
            0,
            0xF3000000,
            0x071FF400,
            0xE7000000,
            0,
            0xF5400400,
            0x98250,
            0xF2000000,
            (31 << 14) | (63 << 2),
        )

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
                        0,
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

    def part(name, budget, pivot, axis="body"):
        tris = f[region == name]
        if axis != "body":
            tris = tris[v[tris, 0].mean(1) > 0]
        _, idx, rev = np.unique(
            np.round(v[tris.reshape(-1)], 4),
            axis=0,
            return_index=True,
            return_inverse=True,
        )
        # Do not let a fragment of a boot or wrist ride on the cape.
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components

        u = tris.reshape(-1)[idx]
        rev = rev.reshape(-1, 3)
        adjacency = coo_matrix(
            (np.ones(rev.size), (rev.ravel(), np.roll(rev, 1, axis=1).ravel())),
            shape=(len(u), len(u)),
        )
        _, label = connected_components(adjacency, directed=False)
        keep = label == np.bincount(label).argmax()
        rev = np.cumsum(keep)[rev[keep[rev[:, 0]]]] - 1
        u = u[keep]
        if name in ("fore", "upper", "hand", "thigh", "shin", "boot"):
            # Close both rigid cuts with a convex skin before reduction.
            from scipy.spatial import ConvexHull

            rev = ConvexHull(v[u]).simplices.copy()

        points, faces = fs.simplify(
            v[u].astype(float),
            rev.reshape(-1, 3).astype(np.int32),
            target_count=budget,
            agg=11,
        )
        colors = sample(points)
        if name == "cape":
            colors[:] = [148, 28, 54]
            # Keep the cloth clear of the legs while preserving the upper attachment.
            points[:, 2] -= np.clip((0.42 - points[:, 1]) * 0.16, 0, 0.115)
        if name == "body":
            points[:, 1] = np.maximum(points[:, 1], -0.105)
        if name in ("upper", "fore", "thigh", "shin"):
            bad = (colors[:, 0] > colors[:, 2]) | (colors[:, 2] < 70)
            colors[bad] = [40, 107, 176]
        if name == "boot":
            colors[:] = [145, 28, 49]
        if name == "hand":
            colors[:] = [220, 156, 121]
        xyz = (points - pivot) * scale
        x, y, z = xyz.T
        if axis == "arm":
            x += y * (0.34 if name == "upper" else 0.21)
            z += y * (-0.09 if name == "upper" else 0.45)
        if axis == "leg":
            x += y * 0.12
            z -= y * 0.105
        coords = {
            "body": (y, z, x),
            "leg": (-y, -z, x),
            "arm": (-y, -x, -z),
            "foot": (z, -y, x),
        }[axis]
        pos = np.stack(coords, axis=1)
        if axis != "body":
            # Small overlap to keep the shoulders and knees closed when bent.
            pos[:, 0 if axis != "foot" else 1] *= 1.055
        dl = bytearray(
            words(0xE7000000, 0, 0xB6000000, 0x23000, 0xFCFFFFFF, 0xFFFE793C)
        )
        uv = np.zeros((len(points), 2))
        textured = np.zeros(len(faces), bool)
        if name in ("head", "body"):
            im, uv_fn = (face, face_uv) if name == "head" else (chest, chest_uv)
            uv = np.clip(uv_fn(points), 0, 1)
            mid = points[faces].mean(1)
            textured = mid[:, 2] > (0.104 if name == "head" else 0.15)
        dl += emit(pos, faces[~textured], colors, uv)
        # Fill rigid cuts so bent elbows, wrists, knees and ankles stay closed.
        caps = {
            "head": (0.083, (200, 125, 94)),
            "fore": (0.076, (38, 125, 190)),
            "shin": (0.078, (29, 111, 170)),
            "upper": (0.093, (41, 130, 200)),
            "boot": (0.068, (140, 26, 52)),
            "hand": (0.05, (217, 143, 112)),
            "thigh": (0.107, (40, 100, 177)),
        }
        if name in caps:
            r, tint = caps[name]
            phi = np.arange(6) * np.pi / 3
            cap = (
                np.array(
                    [(0, 0, r), (0, 0, -r)]
                    + [(r * np.cos(t), r * np.sin(t), 0) for t in phi]
                )
                * scale
            )
            idx = np.array(
                [[i, 2 + j, 2 + (j + 1) % 6] for i in [0, 1] for j in range(6)]
            )
            dl += emit(cap, idx, np.tile(tint, (8, 1)), np.zeros((8, 2)))

        if textured.any():
            dl += texture(im)
            dl += emit(pos, faces[textured], np.full_like(colors, 255), uv)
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
        return store(dl)

    hip = (0, -0.045, 0.074)
    torso = part("body", 310, hip)
    cape = part("cape", 160, hip)
    trunk = store(words(0x06000000, torso, 0x06000000, cape, 0xB8000000, 0))
    head = part("head", 210, (0, 0.685, 0.064))
    upper = part("upper", 82, (0.285, 0.525, 0.023), "arm")
    fore = part("fore", 70, (0.373, 0.284, 0.0), "arm")
    fist = part("hand", 90, (0.429, 0.038, 0.113), "arm")
    thigh = part("thigh", 85, (0.104, -0.045, 0.086), "leg")
    shin = part("shin", 76, (0.16, -0.478, 0.04), "leg")
    foot = part("boot", 78, (0.205, -0.865, 0.003), "foot")
    geo = bytearray(words(0x1D000000, 0x4000, 0x04000000))

    def joint(x=0, y=0, z=0, mesh=0, child=True):
        geo.extend(struct.pack(">BBhhhI", 19, 1, round(x), round(y), round(z), mesh))
        if child:
            geo.extend(words(0x04000000))

    def close(n):
        geo.extend(words(*([0x05000000] * n)))

    joint()
    joint(0, offset, 0)
    joint(mesh=trunk)
    joint(0.73 * scale, -4, 0, head, False)
    for sign in (1, -1):
        joint(0.57 * scale, -0.04 * scale, sign * 0.285 * scale)
        joint(mesh=upper)
        joint(0.258 * scale, 0, 0, fore)
        joint(0.266 * scale, 0, 0, fist, False)
        close(3)
    close(1)
    for sign in (1, -1):
        joint(0, 0, sign * 0.104 * scale)
        joint(mesh=thigh)
        joint(0.446 * scale, 0, 0, shin)
        joint(0.402 * scale, 0, 0, foot, False)
        close(3)
    close(3)
    geo += words(0x03000000)
    icon = rgba(
        np.asarray(face.resize((16, 16), Image.Resampling.LANCZOS)).reshape(-1, 3)
    ).reshape(16, 16)
    for j, w in enumerate([4, 6, 7, 7, 7, 7, 8, 8, 7, 7, 7, 6, 6, 5, 4, 0]):
        icon[j, : 8 - w] = icon[j, 8 + w :] = 0
    assert len(geo) <= 512 and 0x5400 <= len(data) <= 0xAC00
    print(len(geo), len(data), hex(0x35400 + len(data)))
    return bytes(geo), icon.tobytes(), bytes(data)


if __name__ == "__main__":
    geo, icon, data = prepare(sys.argv[1], *map(int, sys.argv[3:]))
    Path(sys.argv[2]).write_bytes(geo.ljust(512, b"\0") + icon + data)
