"""Build script for Custom Robo V2 fan translation.

Usage:
  /opt/homebrew/bin/python3.14 -X utf8 build.py --identity --out work/id.z64
  /opt/homebrew/bin/python3.14 -X utf8 build.py --recompress-test --out build/crv2_recomp.z64
  /opt/homebrew/bin/python3.14 -X utf8 build.py --lang en --out build/crv2_en.z64
"""
from __future__ import annotations

import argparse
import hashlib
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

import check_rom
import crv2_rom
import n64crc


def build_rom(
    orig_path: Path,
    out_path: Path,
    identity: bool = False,
    recompress_test: bool = False,
    lang: str = "en",
    writes_log: Path | None = None,
) -> tuple[bytes, str]:
    orig = orig_path.read_bytes()
    writer = crv2_rom.RomWriter(orig)
    overlays = crv2_rom.read_overlays(orig)

    if identity:
        # Strict byte-exact identity pass: unpack every mutable archive raw, repack, write back
        for name, spec in crv2_rom.ARCHIVES.items():
            blocks, orig_offs = crv2_rom.unpack_archive(orig, spec, overlays, decompress=False)
            payload, new_offs = crv2_rom.repack_archive(blocks, compress=False)
            assert new_offs == orig_offs, f"{name}: offset mismatch on identity repack"
            crv2_rom.write_archive(writer, spec, payload, new_offs, overlays)
        built = bytes(writer.buf)
        if built != orig:
            raise AssertionError("Identity build bytes differ from base ROM!")
    elif recompress_test:
        # Decompress every block across all 3 archives, recompress cleanly with crv2_lz, update offset tables
        overflow_cursor = crv2_rom.FREE_TAIL_START
        for name, spec in crv2_rom.ARCHIVES.items():
            blocks, _ = crv2_rom.unpack_archive(orig, spec, overlays, decompress=True)
            payload, new_offs = crv2_rom.repack_archive(blocks, compress=True)
            allow = None if len(payload) <= spec.orig_span else overflow_cursor
            d0, d1 = crv2_rom.write_archive(writer, spec, payload, new_offs, overlays, allow_overflow_at=allow)
            if allow is not None:
                overflow_cursor = (d1 + 15) & ~15
        writer.put(0x3C, b"EDJ\x20", "homebrew_hdr_eeprom16k")
        if len(writer.buf) > crv2_rom.BASE_ROM_SIZE:
            writer.ensure_size((len(writer.buf) + 0x3FFFFF) & ~0x3FFFFF)
        crc1, crc2 = n64crc.compute_crc_6102(writer.buf)
        writer.put(0x10, struct.pack(">II", crc1, crc2), "n64crc_6102")
    else:
        # Translation / patch build (populated in Phases 5-7; right now identical + valid CRC)
        writer.put(0x3C, b"EDJ\x20", "homebrew_hdr_eeprom16k")
        if len(writer.buf) > crv2_rom.BASE_ROM_SIZE:
            writer.ensure_size((len(writer.buf) + 0x3FFFFF) & ~0x3FFFFF)
        crc1, crc2 = n64crc.compute_crc_6102(writer.buf)
        writer.put(0x10, struct.pack(">II", crc1, crc2), f"n64crc_6102_{lang}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(writer.buf)
    if writes_log is not None:
        writer.write_log(writes_log)
    sha1 = hashlib.sha1(writer.buf).hexdigest()
    return bytes(writer.buf), sha1


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Custom Robo V2 ROM.")
    ap.add_argument("--lang", default="en", help="Target language code (default: en)")
    ap.add_argument("--out", default=str(ROOT / "build" / "crv2_en.z64"), help="Output .z64 path")
    ap.add_argument("--identity", action="store_true", help="Unpack and repack with zero edits (must match rom.sha1)")
    ap.add_argument("--recompress-test", action="store_true", help="Recompress all mutable LZSS archives + fix CRC")
    ap.add_argument("--writes", default=str(ROOT / "build" / "writes.txt"), help="Write log path for romdiff.py")
    args = ap.parse_args()

    check_rom.check(ROOT / "rom.sha1")
    orig_path = ROOT / "rom" / "crv2.z64"
    out_path = Path(args.out)
    writes_path = Path(args.writes) if args.writes else None
    buf, sha1 = build_rom(
        orig_path=orig_path,
        out_path=out_path,
        identity=args.identity,
        recompress_test=args.recompress_test,
        lang=args.lang,
        writes_log=writes_path,
    )
    print(f"Built {out_path} ({len(buf)} bytes, sha1={sha1})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
