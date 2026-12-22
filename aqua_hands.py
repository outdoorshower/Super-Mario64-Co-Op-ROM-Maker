"""Repair C029 finger geometry after fitting the rigid animation skeleton."""
import struct
import numpy as np
import robot_mesh as gfx

BASE = 0x8062D000
TORSO = 52
THIGHS = {244: 1, 316: -1}
HANDS = {1: 128, -1: 200}


def read_faces(bank, offset):
    pc = struct.unpack_from(">I", bank, offset)[0] - BASE
    while pc + 8 <= len(bank):
        cmd, arg = struct.unpack_from(">II", bank, pc)
        if cmd >> 24 == 4:
            start = arg - BASE
            count = (cmd & 0xffff) // 16
            assert 0 <= start and 0 < count <= 16
        elif cmd >> 24 == 0xbf:
            face = []
            for index in arg.to_bytes(4, "big")[1:]:
                assert index % 10 == 0 and index // 10 < count
                face.append(struct.unpack_from(">hhh6xBBB", bank, start + 16 * (index // 10)))
            yield pc, face
        elif cmd >> 24 == 0xb8:
            return
        pc += 8
    raise ValueError("Unterminated limb geometry")


def wrist(v, offset, side):
    # Undo the source bone's local transform, then use the same wrist
    # pivot and basis as part("hand") in aqua.py. All values are scaled by 150.
    a, b, c = v[:3]
    if offset == TORSO:
        x, y, z = b + 6, a, c
    else:
        x, y, z = 21 - b, -a, c + (31.5 + .085 * a) * side
    x += 21
    y -= 16.5
    z -= 205.5 * side
    return (round(-.74*y + .67*z*side), round(-.74*z - .67*y*side), round(-x), *v[3:])


def repair(bank):
    fingers = {1: [], -1: []}
    for offset in (TORSO, *THIGHS):
        remove = set()
        for pc, face in read_faces(bank, offset):
            # Isolated sliver outside the right hip at the belt line.
            if offset == TORSO and all(-8 <= a <= 12 and 63 <= c <= 73 for a,b,c,*_ in face):
                remove.add(pc)
                continue
            # The entire anatomical limb ends well before the detached pieces.
            if max(abs(v[2]) for v in face) <= (110 if offset == TORSO else 80):
                continue
            assert min(abs(v[2]) for v in face) > 140
            side = THIGHS.get(offset, 1 if face[0][2] > 0 else -1)
            fingers[side].append([wrist(v, offset, side) for v in face])
            remove.add(pc)
        if remove:
            pc = start = struct.unpack_from(">I", bank, offset)[0] - BASE
            keep = bytearray()
            while True:
                if pc not in remove:
                    keep.extend(bank[pc:pc+8])
                if bank[pc] == 0xb8:
                    break
                pc += 8
            bank[start:pc+8] = keep.ljust(pc+8-start, b'\0')
    gfx.BASE, gfx.bank = BASE, bank
    for side, faces in fingers.items():
        if not faces:
            continue
        off = HANDS[side]
        palm = [face for _, face in read_faces(bank, off)]
        anchors = np.unique([v[:3] for face in palm for v in face], axis=0)
        # Rejoin the simplified finger seams to the palm. Keep the glove
        # compact so the fingertips cannot extend past a closed fist.
        def fit(v):
            pos = np.rint(np.array(v[:3]) * (.76,.84,.83)).astype(int)
            if pos[0] <= 33:
                d = np.linalg.norm(anchors-pos,axis=1)
                if d.min() <= 13:
                    pos = anchors[d.argmin()]
            return (*pos, *v[3:])

        verts, tri = {}, []
        for face in palm + [[fit(v) for v in face] for face in faces]:
            if len({v[:3] for v in face}) == 3:
                tri.append([verts.setdefault(v,len(verts)) for v in face])
        points = np.array(list(verts))
        # A separate wrist cuff can survive simplification. Weld its
        # closest seam to the glove, but never bridge a large gap.
        groups = []
        for face in tri:
            group = {tuple(points[i,:3]) for i in face}
            keep = []
            for other in groups:
                if group & other:
                    group |= other
                else:
                    keep.append(other)
            groups = keep+[group]
        while len(groups)>1:
            groups.sort(key=len)
            small = groups.pop(0)
            d,a,b,j = min((np.linalg.norm(np.subtract(a,b)),a,b,j)
                          for a in small for j,g in enumerate(groups) for b in g)
            assert d <= 15, "Detached wrist fragment"
            points[(points[:,:3]==a).all(axis=1),:3] = b
            groups[j].update(small-{a})
        mesh = gfx.mesh(points[:,:3],tri,points[:,3:])
        struct.pack_into(">I", bank, off, mesh)
    assert len(bank) <= 0x10000
    return bank
