"""One-command verification gate run by the pre-commit hook."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import check_rom


def main() -> int:
    if (ROOT / "rom" / "crv2.z64").is_file():
        check_rom.check(ROOT / "rom.sha1")
    else:
        print("note: rom/crv2.z64 absent; ROM-dependent tests will skip")
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_*.py")
    res = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if res.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
