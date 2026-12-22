"""Exercise the compiled player step up to the start of pose processing."""

from pathlib import Path
from struct import pack, unpack
from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS32, UC_MODE_BIG_ENDIAN
from unicorn.mips_const import UC_MIPS_REG_SP, UC_MIPS_REG_PC

vm = Uc(UC_ARCH_MIPS, UC_MODE_MIPS32 | UC_MODE_BIG_ENDIAN)
vm.mem_map(0, 0x800000)
vm.mem_write(0x7E4000, Path("live.bin").read_bytes())
fn = {name: int(addr, 16) for name, addr in
      (line.split() for line in Path("offsets.txt").read_text().splitlines())}


def put(addr, v):
    vm.mem_write(addr & 0x7FFFFF, pack(">I", v))


put(0x80570FFC, 0x594F5348)
put(0x80361160, 0x80346568)
put(0x8033B17C, 0x1928)
put(0x8033B20C, 0x8033AF90)
for buffer, values, index, expect in [
    (0x807E8000, 0, 0, 0),
    (0x807E8000, 0x7E812C, 0, 0),
    (0x807E8000, 0, 0x7E8030, 0),
    (0x807E8000, 0x7E812C, 0x7E8030, 0x52E078),
    (0, 0, 0, 0x52E078),
    (0x807FFFF0, 0, 0, 0x52E078),
    (0x807E8001, 0, 0, 0x52E078),
]:
    put(0x8033B084, 0x52E078)
    put(0x8033B088, buffer)
    put(0x807E800C, values)
    put(0x807E8010, index)
    vm.reg_write(UC_MIPS_REG_SP, 0x804FFF00)
    vm.emu_start(fn["step"], fn["unpose"], count=2000)
    assert vm.reg_read(UC_MIPS_REG_PC) == fn["unpose"]
    assert unpack(">I", vm.mem_read(0x33B084, 4))[0] == expect
print("Exit cache checks passed.")
