"""Optional headless emulator QA smoke test (run with CRV2_EMU_TESTS=1)."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM_PATH = ROOT / "rom" / "crv2.z64"
CORE_PATH = ROOT / "tools" / "n64emu" / "cores" / "parallel_n64_libretro.dylib"


@unittest.skipUnless(
    os.environ.get("CRV2_EMU_TESTS") == "1" and ROM_PATH.is_file() and CORE_PATH.is_file(),
    "set CRV2_EMU_TESTS=1 (and provide rom/crv2.z64 + libretro core) to run emulator tests",
)
class TestEmulatorSmoke(unittest.TestCase):
    def test_smoke_input_state_and_rdram(self):
        with tempfile.TemporaryDirectory() as td:
            out1 = Path(td) / "boot"
            st_path = Path(td) / "title.state"
            cmd1 = [
                sys.executable, "-X", "utf8", str(ROOT / "tools" / "n64_emu.py"),
                str(ROM_PATH), "--out", str(out1),
                "--route", str(ROOT / "tools" / "routes" / "title_to_menu.txt"),
                "--shot-every", "120", "--smoke", "--state-out", str(st_path),
                "--read-mem", "500:80063A40:8",
            ]
            r1 = subprocess.run(cmd1, capture_output=True, text=True)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertTrue((out1 / "final.png").is_file())
            self.assertTrue(st_path.is_file())
            log_txt = (out1 / "log.txt").read_text(encoding="utf-8")
            self.assertIn("MEM 500 80063A40 A1A1A1A2A1A3A1A4", log_txt)

            out2 = Path(td) / "resume"
            cmd2 = [
                sys.executable, "-X", "utf8", str(ROOT / "tools" / "n64_emu.py"),
                str(ROM_PATH), "--out", str(out2),
                "--state-in", str(st_path),
                "--route-str", "10 -;8 a;45 -",
                "--smoke",
            ]
            r2 = subprocess.run(cmd2, capture_output=True, text=True)
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertTrue((out2 / "final.png").is_file())


if __name__ == "__main__":
    unittest.main()
