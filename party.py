"""Read the US Mario Party 3 FORM meshes. Layout reference: PartyPlanner64."""

import struct, math
from collections import defaultdict


def read(fmt, data, at=0):
    return struct.unpack_from(">" + fmt, data, at)


def short(d, a=0):
    return read("H", d, a)[0]


def word(d, a=0):
    return read("I", d, a)[0]


def expand(d):
    size, kind, duplicate = read("III", d)
    assert kind in (2, 4) and size == duplicate
    out = bytearray()
    p = 12
    while len(out) < size:
        bits = word(d, p)
        p += 4
        for i in range(31, -1, -1):
            if len(out) == size:
                break
            if bits >> i & 1:
                out.append(d[p])
                p += 1
            else:
                cmd = short(d, p)
                p += 2
                distance = (cmd & 4095) + 1
                n = (cmd >> 12) + 2
                if n == 2:
                    n = d[p] + 18
                    p += 1
                for _ in range(n):
                    out.append(out[-distance] if distance <= len(out) else 0)
    assert out[:4] == b"FORM"
    chunks = defaultdict(list)
    p = 8
    while p < len(out):
        name = out[p : p + 4].decode()
        p += 4
        if name == "HBIN":
            p += 4
        n = word(out, p)
        p += 4
        chunks[name].append(out[p : p + n])
        p += n + n % 2
    return chunks


def objects(c):
    d = c["OBJ1"][0]
    p = 4
    strings = c["STRG"][0]
    at = 2 + short(strings)
    names = []
    for n in strings[2:at]:
        names.append(strings[at : at + n].decode("ascii", "replace"))
        at += n
    nodes = {}
    for _ in range(short(d)):
        length, typ, key = read("HBH", d, p)
        o = p + 5
        children = []
        faces = []
        if typ == 0x3D:
            n = short(d, o)
            children = read(f"{n}H", d, o + 2)
            o += 2 + 2 * n
        elif typ == 0x3A:
            a, b = read("HH", d, o + 1)
            faces = range(a, a + b)
            o += 5
        elif typ != 97:
            raise ValueError(typ)
        nodes[key] = (names[key], children, faces, read("9f", d, o))
        p += 2 + length
    return nodes


def parts(c):
    v = c["VTX1"][0]
    scale = read("f", v, 4)[0]
    d = c["FAC1"][0]
    p = 8
    faces = []
    for _ in range(short(d)):
        n = {0x35: 4, 0x16: 3}[d[p]]
        p += 1
        points = []
        for j in range(n):
            i, mat, u, w = read("Hhff", d, p)
            p += 12
            x, y, z = read("hhh", v, 8 + i * 9)
            nx, ny, nz = read("bbb", v, 14 + i * 9)
            light = min(255, round(215 + 0.30 * ny + 0.17 * nz - 0.10 * nx))
            points.append((x * scale, y * scale, z * scale, u, w, light))
        m, t, flag = read("hhB", d, p)
        p += 5
        faces.append((t, points))
    for i, (name, child, f, m) in objects(c).items():
        if f:
            yield i, [faces[j] for j in f]


def model(bank, mp, tall):
    fs = 0x557E20
    directory = fs + word(mp, fs + 4 + 4 * (8 if tall else 5))
    at = directory + word(mp, directory + 4 + 4 * 160)
    convert(bank, expand(mp[at : at + 0x8000]), tall)


def convert(bank, c, tall):
    start = 0x10000 + 0x14000 * tall
    data = bytearray()

    def store(raw):
        ptr = 0x805A0000 + start + len(data)
        data.extend(raw)
        data.extend(bytes(-len(data) % 8))
        return ptr

    # Retain the original indexed images, converting palette colors to RGBA5551.
    textures = []
    d = c["ATR1"][0]
    p = 2
    for i in range(short(d)):
        b = next(x for x in c["BMP1"] if short(x) == short(d, p + 10))
        p += short(d, p) + 2
        w, h, key = read("HHH", b, 5)
        pal = next(x for x in c["PAL1"] if short(x) == key)
        assert len(b) == 17 + w * h // 2 and w in (32, 64) and h == 64
        colors = bytearray(32)
        for j in range(short(pal, 2)):
            r, g, blue, _ = read("4B", pal, 4 + j * 4)
            struct.pack_into(
                ">H",
                colors,
                j * 2,
                (r >> 3) << 11 | (g >> 3) << 6 | (blue >> 3) << 1 | 1,
            )
        textures.append((w, h, store(colors), store(b[17:])))
    # Palette addresses for reversible mounted charge flashes.
    assert len(textures)<63
    for i,(_,_,addr,_) in enumerate(textures):
        struct.pack_into(">I",bank,0x4a00+tall*256+4*i,addr)
    scale = 4.5 if tall else 3.55
    meshes = dict(parts(c))

    def render(mesh, axis):
        commands = bytearray()

        def emit(*values):
            commands.extend(struct.pack(">" + str(len(values)) + "I", *values))

        emit(0xE7000000, 0, 0xB6000000, 0x23000)
        for t in sorted(set(t for t, v in meshes[mesh])):
            if t < 0:
                w = h = 1
                color = (241, 117, 22) if tall else (20, 162, 53)
                emit(0xFCFFFFFF, 0xFFFE793C)
            else:
                w, h, palette, tex = textures[t]
                color = (255, 255, 255)
                # Fast3D CI4, palette 0 in upper TMEM and texture in lower TMEM.
                emit(
                    0xE7000000,
                    0,
                    0xBA000E02,
                    0x8000,
                    0xBB000001,
                    0xFFFFFFFF,
                    0xFC127E24,
                    0xFFFFF9FC,
                    0xFD100000,
                    palette,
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
                    tex,
                    0xF5500000,
                    0x07000000,
                    0xE6000000,
                    0,
                    0xF3000000,
                    0x07000000 | ((w * h // 4 - 1) << 12) | (32768 // w),
                    0xE7000000,
                    0,
                    0xF5400000 | (w // 16 << 9),
                    0x98200 | (int(math.log2(w)) << 4),
                    0xF2000000,
                    ((w - 1) << 14) | ((h - 1) << 2),
                )
            faces = [v for idx, v in meshes[mesh] if idx == t]
            while faces:
                vertices = bytearray()
                triangles = []
                n = 0
                while faces and n + len(faces[0]) <= 16:
                    face = faces.pop(0)
                    for x, y, z, u, v, light in face:
                        coords = {
                            "body": (y, z, x),
                            "leg": (-y, -z, x),
                            "foot": (z, -y, x),
                            "arm": (-y, -x, -z),
                        }[axis]
                        vertices.extend(
                            struct.pack(
                                ">hhhHhhBBBB",
                                *(round(k * scale) for k in coords),
                                0,
                                round(u * w * 32) - 16,
                                round(v * h * 32) - 16,
                                *(channel * light // 255 for channel in color),
                                255,
                            )
                        )
                    triangles.append((n, n + 1, n + 2))
                    if len(face) == 4:
                        triangles.append((n, n + 2, n + 3))
                    n += len(face)
                emit(0x04000000 | ((n - 1) << 20) | len(vertices), store(vertices))
                for a, b, e in triangles:
                    emit(0xBF000000, (a * 10 << 16) | (b * 10 << 8) | e * 10)
        emit(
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
        return store(commands)

    # Match the twenty animation channels. Party gloves are part of the forearm.
    geo = bytearray()

    def cmd(v):
        geo.extend(struct.pack(">I", v))

    def joint(offset=(0, 0, 0), mesh=None, axis="body", children=False):
        geo.extend(
            struct.pack(
                ">BBhhhI",
                19,
                1,
                *(round(x * scale) for x in offset),
                render(mesh, axis) if mesh else 0,
            )
        )
        if children:
            cmd(0x04000000)

    def end():
        cmd(0x05000000)

    joint(children=True)
    joint((0, (75 if tall else 60) - 168 / scale, 0), 6, children=True)
    joint(children=True)
    joint((43, 7, 0) if tall else (55, -2, 0), 25)
    for sign in [1, -1]:
        upper, lower = ([(8, 9), (11, 13)] if tall else [(13, 14), (8, 10)])[sign < 0]
        joint(
            (34.6, 1.55, sign * 22.57) if tall else (42, -3, sign * 31), children=True
        )
        joint(mesh=upper, axis="arm", children=True)
        joint((19 if tall else 29, 0, 0), lower, "arm", True)
        joint((22, 0, 0))
        if tall and sign < 0:
            # The glove is baked into the forearm, independent of wrist rotation.
            cmd(0x15010000)
            cmd(0x805F8000)
        end()
        end()
        end()
    end()
    for sign in [1, -1]:
        thigh = 16 if (sign > 0) == bool(tall) else 21
        joint((-1, 0, sign * 9.51) if tall else (-10, -5, sign * 22), children=True)
        joint(mesh=thigh, axis="leg", children=True)
        joint((32 if tall else 20, 0, 0), thigh + 2, "leg", True)
        joint((42 if tall else 14, 0, 0), thigh + 3, "foot")
        end()
        end()
        end()
    end()
    end()
    cmd(0x03000000)
    assert len(data) <= 0x14000 and len(geo) <= 0x440
    bank[start : start + len(data)] = data
    at = 0x5000 + 0x500 * tall
    bank[at : at + len(geo)] = geo
    struct.pack_into(
        ">7I",
        bank,
        at + 0x440,
        0x1D000000,
        0x4000,
        0x04000000,
        0x02010000,
        0x5A0000 + at,
        0x05000000,
        0x03000000,
    )


# MainFS type 1 uses a 1 KiB sliding window (PartyPlanner64 compression.ts).
def unpack_sprite(mp, b):
    size, kind = read("II", mp, b)
    assert kind == 1
    data = bytearray(1024)
    pos = b + 8
    while len(data) - 1024 < size:
        bits = mp[pos]
        pos += 1
        for i in range(8):
            if len(data) - 1024 >= size:
                break
            if bits & (1 << i):
                data.append(mp[pos])
                pos += 1
            else:
                lo, hi = mp[pos : pos + 2]
                pos += 2
                distance = (len(data) + 0x3BE - lo - ((hi & 192) << 2) - 1) % 1024 + 1
                for _ in range((hi & 63) + 3):
                    data.append(data[-distance])
    return data[1024:]


def waluigi_face(mp):
    # US Party 3 portrait set, directory 19, entry 60.
    fs = 0x557E20
    directory = fs + word(mp, fs + 4 + 4 * 19)
    d = unpack_sprite(mp, directory + word(mp, directory + 4 + 4 * 60))
    start, w, h = read("IHH", d, word(d))
    assert (w, h, d[25]) == (32, 32, 8)
    palette = word(d, 12)
    pixels = {}
    # Keep black pixels inside the face, including the upturned mustache.
    # Trace the jaw past the collar down to the chin in the final row.
    left = [
        16,
        14,
        13,
        12,
        11,
        10,
        10,
        9,
        8,
        8,
        4,
        4,
        5,
        5,
        5,
        6,
        7,
        7,
        7,
        8,
        9,
        10,
        11,
        12,
        12,
        15,
        16,
        17,
        18,
        18,
    ]
    right = [
        20,
        21,
        22,
        23,
        23,
        23,
        23,
        23,
        24,
        23,
        23,
        25,
        25,
        25,
        23,
        23,
        24,
        24,
        24,
        24,
        23,
        22,
        22,
        22,
        22,
        22,
        22,
        21,
        21,
        21,
    ]
    for y, (lo, hi) in enumerate(zip(left, right)):
        for x in range(lo, hi + 1):
            if y == 10 and 6 <= x <= 7:
                continue
            c = short(d, palette + 2 * d[start + y * w + x])
            pixels[x - 3, y] = (c >> 11, (c >> 6) & 31, (c >> 1) & 31)
    return pixels
