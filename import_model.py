"""Install the local geometry pack into a nine-character SuperGuy build."""

import hashlib
from pathlib import Path
import sys


def replace_model(rom, pack):
    if not 1024 + 0x5400 <= len(pack) <= 0xAC00 + 1024 or pack[:4] != bytes.fromhex(
        "1d000000"
    ):
        raise ValueError("Invalid local flight model")
    base = 0xA10000
    bank = memoryview(rom)[base : base + 0x40000]
    assert 0x805DA400 <= int.from_bytes(bank[0x6814:0x6818], "big") < 0x805DA800
    # The taller rig uses a 146-unit eye line. Relinked literal deltas
    # for the verified base build only, before any graphics replacement.
    for idx, val in [
        (808, 67),
        (809, 18),
        (812, 68),
        (813, 72),
        (0xC100 + 10346, 3),
        (0xC100 + 10347, 40),
        (0xC100 + 10610, 3),
        (0xC100 + 10611, 40),
        (0xC100 + 10643, 44),
    ]:
        bank[idx] = val
    assert (
        hashlib.sha256(bank[:9933]).hexdigest()
        == "9bb3b9c3289862dd289b6a3856a12752aed3817e85766baf5003467edc8f9b6f"
    )
    assert (
        hashlib.sha256(bank[0xC100 : 0xC100 + 10868]).hexdigest()
        == "ab3e553f9f32854bdb69d8c5e22fdb71ff1a9534adb566e6d52abe4d38a75b91"
    )
    bank[0x6C00:0x6E00] = pack[:512]
    bank[0x6A00:0x6C00] = pack[512:1024]
    data = pack[1024:]
    bank[0x35400:0x3A400] = data[:0x5000]
    bank[0x3A800 : 0x35400 + len(data)] = data[0x5400:]


if __name__ == "__main__":
    rom = bytearray(Path(sys.argv[1]).read_bytes())
    assert (
        hashlib.sha256(rom).hexdigest()
        == "7913662390b6d1910837aae91fac90b6c6e45c7b78589db8222e1eb83c056430"
    )
    replace_model(rom, Path(sys.argv[2]).read_bytes())
    with Path(sys.argv[3]).open("xb") as f:
        f.write(rom)
    print(hashlib.sha256(rom).hexdigest())
