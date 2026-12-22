"""Check the fitted C029 bank after the private build."""
from pathlib import Path
from aqua_hands import HANDS, THIGHS, TORSO, read_faces, repair

bank = Path("aqua.bin").read_bytes()
assert len(bank) <= 65536
for offset in (*HANDS.values(), *THIGHS, TORSO):
    parts = []
    for _, face in read_faces(bank, offset):
        pts = {v[:3] for v in face}
        for x,y,z in pts:
            assert abs(z) <= (110 if offset == TORSO else 80)
            if offset in HANDS.values():
                assert -40 <= x <= 80 and abs(y) <= 40 and abs(z) <= 48
        keep = []
        for prior in parts:
            if pts & prior:
                pts.update(prior)
            else:
                keep.append(prior)
        parts = keep + [pts]
    if offset != TORSO:
        assert len(parts) == 1, (offset,len(parts))
assert repair(bytearray(bank)) == bank
print('Both gloves and thighs connected, torso bounds and repeat conversion passed.')
