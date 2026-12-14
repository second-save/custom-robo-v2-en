"""Sanity tests for the base ROM dump and CIC-6102 CRC calculator."""
import hashlib
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import n64crc

ROM_PATH = ROOT / "rom" / "crv2.z64"
EXPECTED_SHA1 = "f9515c2482af8df791339536f60260509c424f6a"


class TestRomAndCrc(unittest.TestCase):
    @unittest.skipUnless(ROM_PATH.is_file(), "base ROM rom/crv2.z64 not present")
    def test_rom_sha1_and_header(self):
        data = ROM_PATH.read_bytes()
        self.assertEqual(len(data), 0x1000000)
        self.assertEqual(hashlib.sha1(data).hexdigest(), EXPECTED_SHA1)
        self.assertEqual(data[0x3B:0x3F], b"NCZJ")
        hc1, hc2 = struct.unpack_from(">II", data, 0x10)
        c1, c2 = n64crc.compute_crc_6102(data)
        self.assertEqual((c1, c2), (hc1, hc2))


if __name__ == "__main__":
    unittest.main()
