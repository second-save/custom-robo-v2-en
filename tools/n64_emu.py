"""Headless N64 emulator wrapper for Custom Robo V2 QA (parallel_n64 Angrylion + CXD4).

Mirrors the ergonomics of $SKILL/scripts/emu.py: --out, --route, --route-str, --frames,
--shot-every, --shots, --state-in, --state-out, --state-every, --sav, --sav-out,
--mash, --mash-key, --ram-dump-at, --poke, --pin, --read-mem, --opt, --smoke, --sheet.
Exit codes: 0 ok, 2 runner/core failure, 3 smoke check failed (flat/missing final.png), 124 timeout.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS

BIN = ROOT / "tools" / "n64emu" / "n64_headless"
CORE = ROOT / "tools" / "n64emu" / "cores" / "parallel_n64_libretro.dylib"
SRC = ROOT / "tools" / "n64emu" / "n64_headless.c"


def ensure_binary() -> None:
    if BIN.is_file() and BIN.stat().st_mtime >= SRC.stat().st_mtime:
        return
    cmd = [
        "/usr/bin/clang", "-O2", "-Wall", "-Wextra",
        "-I/opt/homebrew/opt/libpng/include",
        "-L/opt/homebrew/opt/libpng/lib",
        "-lpng", "-ldl",
        "-o", str(BIN), str(SRC),
    ]
    subprocess.run(cmd, check=True)


def is_flat_image(path: Path) -> bool:
    if not path.is_file():
        return True
    im = Image.open(path).convert("RGB")
    extrema = im.getextrema()
    return all(lo == hi for lo, hi in extrema)


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Custom Robo V2 headlessly via parallel_n64 Angrylion.")
    ap.add_argument("rom", help="Path to .z64 ROM")
    ap.add_argument("--out", required=True, help="Output directory")
    ap.add_argument("--core", default=str(CORE), help="Path to parallel_n64_libretro.dylib")
    ap.add_argument("--route", help="Route file path")
    ap.add_argument("--route-str", help="Inline semicolon-separated route string")
    ap.add_argument("--frames", type=int, help="Total frames to execute")
    ap.add_argument("--shot-every", type=int, default=0)
    ap.add_argument("--shots", help="Comma-separated frame numbers for screenshots")
    ap.add_argument("--state-in", help="Input savestate path")
    ap.add_argument("--state-out", help="Output savestate path")
    ap.add_argument("--state-every", type=int, default=0)
    ap.add_argument("--sav", help="Input EEPROM save file path (copied into out; original untouched)")
    ap.add_argument("--sav-out", help="Output EEPROM save file path")
    ap.add_argument("--mash", type=int, default=0, help="Press --mash-key every N frames after route")
    ap.add_argument("--mash-key", default="a")
    ap.add_argument("--ram-dump-at", help="Comma-separated frame numbers to dump big-endian RDRAM")
    ap.add_argument("--poke", action="append", default=[], help="FRAME:ADDR:HEX")
    ap.add_argument("--pin", action="append", default=[], help="ADDR:HEX")
    ap.add_argument("--read-mem", action="append", default=[], help="FRAME:ADDR:LEN")
    ap.add_argument("--opt", action="append", default=[], help="KEY=VAL core option")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--smoke", action="store_true", help="Fail with exit 3 if final.png is flat/blank")
    ap.add_argument("--sheet", action="store_true", help="Generate sheet.png via $SKILL/scripts/sheet.py")
    ap.add_argument("--sheet-changed", type=float, default=0.01)
    ap.add_argument("--sheet-div", type=int, default=1)
    ap.add_argument("--audio", help="Write the sound here: raw 16-bit stereo, 22047 Hz")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    ensure_binary()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    cmd = [str(BIN), "--core", args.core, "--rom", args.rom, "--out", str(out_dir)]
    if args.route:
        cmd += ["--route", args.route]
    if args.route_str:
        cmd += ["--route-str", args.route_str]
    if args.frames is not None:
        cmd += ["--frames", str(args.frames)]
    if args.shot_every:
        cmd += ["--shot-every", str(args.shot_every)]
    if args.shots:
        cmd += ["--shots", args.shots]
    if args.state_in:
        cmd += ["--state-in", args.state_in]
    if args.state_out:
        Path(args.state_out).parent.mkdir(parents=True, exist_ok=True)
        cmd += ["--state-out", args.state_out]
    if args.state_every:
        cmd += ["--state-every", str(args.state_every)]
    if args.sav:
        sav_copy = out_dir / Path(args.sav).name
        if Path(args.sav).resolve() != sav_copy.resolve():
            shutil.copy2(args.sav, sav_copy)
        cmd += ["--sav-in", str(sav_copy)]
    if args.sav_out:
        Path(args.sav_out).parent.mkdir(parents=True, exist_ok=True)
        cmd += ["--sav-out", args.sav_out]
    if args.mash:
        cmd += ["--mash", str(args.mash), "--mash-key", args.mash_key]
    if args.ram_dump_at:
        cmd += ["--ram-dump-at", args.ram_dump_at]
    for p in args.poke:
        cmd += ["--poke", p]
    for p in args.pin:
        cmd += ["--pin", p]
    for r in args.read_mem:
        cmd += ["--read-mem", r]
    for o in args.opt:
        cmd += ["--opt", o]
    if args.audio:
        cmd += ["--audio", args.audio]
    if args.verbose:
        cmd.append("--verbose")

    try:
        res = subprocess.run(cmd, timeout=args.timeout)
    except subprocess.TimeoutExpired:
        print(f"n64_emu: timed out after {args.timeout}s", file=sys.stderr)
        return 124
    if res.returncode != 0:
        return 2

    if args.sheet:
        pngs = sorted(out_dir.glob("f[0-9]*.png"))
        if pngs:
            scmd = [
                sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"),
                str(out_dir), "--changed", str(args.sheet_changed), "--div", str(args.sheet_div),
            ]
            subprocess.run(scmd, check=True)

    if args.smoke:
        final_png = out_dir / "final.png"
        if is_flat_image(final_png):
            print(f"n64_emu: smoke failed ({final_png} is flat/missing)", file=sys.stderr)
            return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
