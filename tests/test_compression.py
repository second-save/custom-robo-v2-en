"""Compression/decompression tests for tools/crv2_lz.py against all 15 ROM LZSS archives."""
import random
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import crv2_lz
ROM_PATH = ROOT / "rom" / "crv2.z64"
OV_TABLE_OFF = 0x04A210


def load_rom_and_overlays() -> tuple[bytes, dict[int, tuple[int, ...]]]:
    data = ROM_PATH.read_bytes()
    ovs = {
        idx: struct.unpack_from(">9I", data, OV_TABLE_OFF + idx * 0x24)
        for idx in range(13)
    }
    return data, ovs


def ram_to_rom(ovs: dict[int, tuple[int, ...]], ov_idx: int, ram_addr: int) -> int:
    rs, _re, rd = ovs[ov_idx][0], ovs[ov_idx][1], ovs[ov_idx][2]
    return rs + (ram_addr - rd)


class TestCrv2Lz(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rom, cls.ovs = load_rom_and_overlays()

    def _iter_table_blocks(self, ov_idx: int, off_table_ram: int, count: int, base_rom: int):
        tbl_rom = ram_to_rom(self.ovs, ov_idx, off_table_ram)
        for i in range(count):
            rel = struct.unpack_from(">I", self.rom, tbl_rom + i * 4)[0]
            yield i, base_rom + rel

    def test_decompress_all_15_rom_archives(self) -> None:
        table_specs = [
            ("ov6_stage_3d", 6, 0x8015C374, 45, 0x1529B0),
            ("ov10_menu_3d", 10, 0x801B3E9C, 46, 0x1E8C90),
            ("ov7_tex", 7, 0x801CC094, 51, 0x3E7F40),
            ("ov7_stage_bg", 7, 0x801C33A4, 6, 0x41F7D0),
            ("ov7_sky", 7, 0x801C3488, 9, 0x435FC0),
            ("ov4_story_scripts", 4, 0x80156DC4, 80, 0x44B8B0),
            ("ov4_field_maps", 4, 0x8015A354, 115, 0x55FFC0),
            ("ov4_field_tex", 4, 0x8015A8BC, 290, 0x62EAA0),
            ("ov4_portraits", 4, 0x801571AC, 37, 0x84F930),
            ("ov0_ui_gfx", 0, 0x8006EC90, 93, 0x8D7300),
            ("ov9_effects", 9, 0x802856E0, 5, 0x979CE0),
            ("ov7_missile_fx", 7, 0x801CC3D0, 68, 0x92CF40),
            ("ov7_bomb_fx", 7, 0x801CC5F0, 21, 0x94DAF0),
            ("ov7_leg_fx", 7, 0x801CC2E0, 24, 0x96BE10),
        ]
        total = 0
        for name, ov_idx, tbl_ram, cnt, base_rom in table_specs:
            for idx, off in self._iter_table_blocks(ov_idx, tbl_ram, cnt, base_rom):
                raw, w0, w1, ds = crv2_lz.decompress_with_header(memoryview(self.rom)[off:])
                self.assertEqual(len(raw), ds, f"{name}[{idx}] @ 0x{off:X}")
                self.assertEqual(w0 & 3, 0, f"{name}[{idx}] w0 unaligned")
                total += 1

        # Verify chained ov6_stage_tex (0x1A6230..0x1E8C88, 208 blocks)
        pos = 0x1A6230
        chained = 0
        while pos < 0x1E8C88:
            raw, w0, _w1, ds = crv2_lz.decompress_with_header(memoryview(self.rom)[pos:])
            self.assertEqual(len(raw), ds, f"ov6_stage_tex[{chained}] @ 0x{pos:X}")
            pos += w0
            chained += 1
        self.assertEqual(pos, 0x1E8C88)
        self.assertEqual(chained, 208)
        self.assertEqual(total + chained, 1098)

    def test_compress_edge_cases_roundtrip(self) -> None:
        rng = random.Random(1999)
        cases = [
            b"",
            b"\x00",
            b"A",
            b"AB",
            b"ABC",
            b"\x00" * 18,
            b"\x00" * 5000,
            b"\xff" * 4100,
            b"AB" * 200,
            b"ABCDEFG" * 700,
            bytes(rng.getrandbits(8) for _ in range(1024)),
            bytes((i * 17) & 0xFF for i in range(4105)) + bytes((i * 17) & 0xFF for i in range(200)),
        ]
        for idx, raw in enumerate(cases):
            comp = crv2_lz.compress(raw)
            self.assertEqual(len(comp) % 4, 0, f"edge[{idx}] not 4B-aligned")
            w0, w1, ds = struct.unpack_from(">III", comp, 0)
            self.assertEqual(w0, len(comp))
            self.assertEqual(ds, len(raw))
            self.assertGreaterEqual(w1, 4)
            self.assertEqual(crv2_lz.decompress(comp), raw, f"edge[{idx}] mismatch")

    def test_compress_rom_samples_roundtrip_and_ratio(self) -> None:
        sample_offsets = [
            *(off for _i, off in self._iter_table_blocks(4, 0x80156DC4, 10, 0x44B8B0)),
            next(off for i, off in self._iter_table_blocks(4, 0x80156DC4, 80, 0x44B8B0) if i == 32),
            next(off for i, off in self._iter_table_blocks(4, 0x80156DC4, 80, 0x44B8B0) if i == 42),
            next(off for i, off in self._iter_table_blocks(4, 0x80156DC4, 80, 0x44B8B0) if i == 79),
            *(off for i, off in self._iter_table_blocks(0, 0x8006EC90, 93, 0x8D7300) if i in (0, 1, 5, 8, 9, 10, 11, 12, 42, 82, 92)),
            *(off for i, off in self._iter_table_blocks(4, 0x8015A8BC, 290, 0x62EAA0) if i % 60 == 0),
        ]
        orig_total = 0
        recomp_total = 0
        for off in sample_offsets:
            raw, orig_w0, _w1, _ds = crv2_lz.decompress_with_header(memoryview(self.rom)[off:])
            comp = crv2_lz.compress(raw)
            self.assertEqual(crv2_lz.decompress(comp), raw, f"ROM block @ 0x{off:X} failed roundtrip")
            orig_total += orig_w0
            recomp_total += len(comp)
        self.assertLessEqual(
            recomp_total,
            int(orig_total * 1.05),
            f"Recompressed size too large: {recomp_total} vs original {orig_total}",
        )


if __name__ == "__main__":
    unittest.main()
