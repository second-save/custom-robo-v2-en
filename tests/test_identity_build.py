"""Tests for Phase 3 identity build and LZSS archive repacking."""
import hashlib
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import build
import crv2_rom
import n64crc

ROM_PATH = ROOT / "rom" / "crv2.z64"
EXPECTED_SHA1 = "f9515c2482af8df791339536f60260509c424f6a"


@unittest.skipUnless(ROM_PATH.is_file(), "rom/crv2.z64 not present")
class IdentityBuildTests(unittest.TestCase):
    def test_identity_byte_exact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "id.z64"
            log = Path(tmp) / "writes.txt"
            buf, sha1 = build.build_rom(ROM_PATH, out, identity=True, writes_log=log)
            self.assertEqual(sha1, EXPECTED_SHA1)
            self.assertEqual(buf, ROM_PATH.read_bytes())

    def test_recompress_roundtrip_and_crc(self) -> None:
        orig = ROM_PATH.read_bytes()
        orig_ovs = crv2_rom.read_overlays(orig)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "recomp.z64"
            log = Path(tmp) / "writes.txt"
            buf, _ = build.build_rom(ROM_PATH, out, recompress_test=True, writes_log=log)

            # Valid CIC-6102 CRC
            c1, c2 = n64crc.compute_crc_6102(buf)
            hc1, hc2 = struct.unpack_from(">II", buf, 0x10)
            self.assertEqual((hc1, hc2), (c1, c2))

            # Every block in every repacked archive must decompress identically to original
            new_ovs = crv2_rom.read_overlays(buf)
            for name, spec in crv2_rom.ARCHIVES.items():
                orig_blocks, _ = crv2_rom.unpack_archive(orig, spec, orig_ovs, decompress=True)
                new_blocks, _ = crv2_rom.unpack_archive(buf, spec, new_ovs, decompress=True)
                self.assertEqual(len(orig_blocks), len(new_blocks), name)
                for i, (ob, nb) in enumerate(zip(orig_blocks, new_blocks)):
                    self.assertEqual(ob, nb, f"{name}[{i}] decompressed mismatch")


if __name__ == "__main__":
    unittest.main()
