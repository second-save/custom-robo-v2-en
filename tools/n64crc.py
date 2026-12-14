"""N64 CIC-6102 header CRC calculator and updater for big-endian .z64 ROMs."""
import struct
import sys
from pathlib import Path

CIC6102_SEED = 0xF8CA4DDC


def compute_crc_6102(rom: bytes | bytearray) -> tuple[int, int]:
    """Compute (crc1, crc2) over ROM bytes 0x1000..0x101000 using CIC-6102."""
    if len(rom) < 0x101000:
        raise ValueError(f"ROM too short for N64 CRC: {len(rom)} bytes")
    t1 = t2 = t3 = t4 = t5 = t6 = CIC6102_SEED
    for off in range(0x1000, 0x101000, 4):
        d = struct.unpack_from(">I", rom, off)[0]
        if ((t6 + d) & 0xFFFFFFFF) < t6:
            t4 = (t4 + 1) & 0xFFFFFFFF
        t6 = (t6 + d) & 0xFFFFFFFF
        t3 ^= d
        r = ((d << (d & 0x1F)) | (d >> (32 - (d & 0x1F)))) & 0xFFFFFFFF if (d & 0x1F) else d
        t5 = (t5 + r) & 0xFFFFFFFF
        if t2 > d:
            t2 ^= r
        else:
            t2 ^= t6 ^ d
        t1 = (t1 + (t5 ^ d)) & 0xFFFFFFFF
    crc1 = (t6 ^ t4 ^ t3) & 0xFFFFFFFF
    crc2 = (t5 ^ t2 ^ t1) & 0xFFFFFFFF
    return crc1, crc2


def fix_crc(rom: bytearray) -> tuple[int, int]:
    """Update ROM header CRC1/CRC2 at 0x10..0x18 in place and return (crc1, crc2)."""
    crc1, crc2 = compute_crc_6102(rom)
    struct.pack_into(">II", rom, 0x10, crc1, crc2)
    return crc1, crc2


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python -X utf8 tools/n64crc.py <rom.z64> [--fix]")
    path = Path(sys.argv[1])
    data = bytearray(path.read_bytes())
    hc1, hc2 = struct.unpack_from(">II", data, 0x10)
    c1, c2 = compute_crc_6102(data)
    print(f"header=0x{hc1:08X},0x{hc2:08X} computed=0x{c1:08X},0x{c2:08X} match={(hc1, hc2) == (c1, c2)}")
    if "--fix" in sys.argv[2:] and (hc1, hc2) != (c1, c2):
        fix_crc(data)
        path.write_bytes(data)
        print("updated")
