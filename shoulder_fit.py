"""Repair opposite-side seam points on the fitted soldier upper arms."""
import struct

def fit(bank):
    def offset(at):
        return struct.unpack_from(">I", bank, at)[0] - 0x807c2000

    for variant in range(4):
        for joint, side in ((96, 1), (168, -1)):
            dl = offset(512 * variant + joint)
            assert 0x1000 <= dl < len(bank)
            for cmd in range(dl, len(bank), 8):
                if bank[cmd] == 0xb8:
                    break
                if bank[cmd] != 4:
                    continue
                start = offset(cmd + 4)
                size = struct.unpack_from(">H", bank, cmd + 2)[0]
                assert 0x1000 <= start < start + size <= dl and size % 16 == 0
                for v in range(start, start + size, 16):
                    y = struct.unpack_from(">h", bank, v + 2)[0]
                    # Both sleeves rotate about local origins 140 units apart.
                    # Return only seam points expressed in the opposite frame.
                    if side * y > 100:
                        y -= side * 140
                        struct.pack_into(">h", bank, v + 2, y)
                    assert abs(y) <= 60
            else:
                raise ValueError("Unterminated upper arm")
