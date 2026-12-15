"""Cold-boot scene warp & verification harness for Custom Robo V2.

Usage:
  /opt/homebrew/bin/python3.14 -X utf8 tools/debug/warp.py list
  /opt/homebrew/bin/python3.14 -X utf8 tools/debug/warp.py run all --rom rom/crv2.z64 --out work/qa/warp --sheet
  /opt/homebrew/bin/python3.14 -X utf8 tools/debug/warp.py run story_dialogue --rom build/crv2_en.z64
  /opt/homebrew/bin/python3.14 -X utf8 tools/debug/warp.py verify --rom rom/crv2.z64 --out work/qa/warp
"""
import argparse
import concurrent.futures
import csv
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS

SCENES_TSV = Path(__file__).resolve().parent / "scenes.tsv"
EMU_PY = ROOT / "tools" / "n64_emu.py"
BASE_ROM = ROOT / "rom" / "crv2.z64"
# Mean colour difference of 16x12 thumbnails. Same scene in both languages: up to 38 (a live battle); wrong scene: 55.
# shortcut: one limit for all scenes, give a scene its own if a real one ever lands between those.
MAX_DIFF = 45


def scene_diff(a: Path, b: Path) -> float:
    thumbs = [Image.open(p).convert("RGB").resize((16, 12), Image.Resampling.BOX) for p in (a, b)]
    return sum(ImageStat.Stat(ImageChops.difference(*thumbs)).mean) / 3


def load_scenes(tsv_path: Path = SCENES_TSV) -> list[dict]:
    with tsv_path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def is_flat_image(path: Path) -> bool:
    if not path.is_file():
        return True
    im = Image.open(path).convert("RGB")
    extrema = im.getextrema()
    return all(lo == hi for lo, hi in extrema)


def run_scene(
    scene: dict,
    rom: Path,
    out_root: Path,
    states_dir: Path | None = None,
    save_states: bool = False,
) -> tuple[str, int, Path | None, str]:
    name = scene["scene"]
    out_dir = out_root / name
    # Clean per-scene output so old EEPROM/shots never taint a fresh cold-boot warp
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    shot_f = int(scene["shot_frame"])
    frames = int(scene["frames"])
    route = scene["route"]
    translated = rom.resolve() != BASE_ROM.resolve()
    if translated and scene.get("route_en"):  # longer dialogue needs other timing
        route = scene["route_en"]
        frames = sum(int(step.split()[0]) for step in route.split(";"))
        shot_f = frames - 5
    cmd = [
        sys.executable, "-X", "utf8", str(EMU_PY), str(rom),
        "--out", str(out_dir),
        "--frames", str(frames),
        "--shots", str(shot_f),
        "--route-str", route,
    ]
    for p in [x.strip() for x in scene.get("pokes", "").split(";") if x.strip()]:
        cmd += ["--poke", p]
    for p in [x.strip() for x in scene.get("pins", "").split(";") if x.strip()]:
        cmd += ["--pin", p]
    if save_states and states_dir is not None and scene.get("save_state") == "1":
        states_dir.mkdir(parents=True, exist_ok=True)
        cmd += ["--state-out", str(states_dir / f"{name}.state")]

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        return name, res.returncode, None, (res.stderr or res.stdout).strip()

    shot_png = out_dir / f"f{shot_f:06d}.png"
    if not shot_png.is_file():
        shot_png = out_dir / "final.png"
    if is_flat_image(shot_png):
        return name, 3, shot_png, f"flat/missing proof image {shot_png}"
    if translated:
        _, rc, base_png, msg = run_scene(scene, BASE_ROM, out_root / "base")
        if rc:
            return name, rc, shot_png, f"original ROM: {msg}"
        if (diff := scene_diff(shot_png, base_png)) > MAX_DIFF:
            return name, 4, shot_png, f"not the same scene as the original ROM (difference {diff:.0f})"

    proof_png = out_root / f"{name}.png"
    shutil.copy2(shot_png, proof_png)
    return name, 0, proof_png, ""


def build_combined_sheet(proof_pngs: list[Path], out_dir: Path) -> None:
    if not proof_pngs:
        return
    # Copy numbered symlinks/files into a staging folder or pass exact files to sheet.py
    cmd = [
        sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"),
        *[str(p) for p in proof_pngs],
        "--div", "1", "--cols", "4", "--max", "24",
        "--out", str(out_dir / "all_scenes_sheet.png"),
    ]
    subprocess.run(cmd, check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Custom Robo V2 cold-boot scene warp tool.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List all scenes in scenes.tsv")

    for cname in ("run", "verify"):
        p = sub.add_parser(cname, help=f"{cname.title()} scene warps from cold boot")
        if cname == "run":
            p.add_argument("target", help="Scene name or 'all'")
        p.add_argument("--rom", default=str(ROOT / "rom" / "crv2.z64"))
        p.add_argument("--out", default=str(ROOT / "work" / "qa" / "warp"))
        p.add_argument("--states", default=str(ROOT / "work" / "states"))
        p.add_argument("--save-states", action="store_true")
        p.add_argument("--jobs", type=int, default=4)
        p.add_argument("--sheet", action="store_true")

    args = ap.parse_args()
    scenes = load_scenes()

    if args.cmd == "list":
        for s in scenes:
            print(f"{s['scene']:20s}  f={s['frames']:>4s}  {s['desc']}")
        return 0

    rom = Path(args.rom)
    if not rom.is_file():
        print(f"error: ROM not found: {rom}", file=sys.stderr)
        return 2

    target = "all" if args.cmd == "verify" else args.target
    if target == "all":
        selected = scenes
    else:
        wanted = set(target.split(","))
        selected = [s for s in scenes if s["scene"] in wanted]
        missing = wanted - {s["scene"] for s in selected}
        if missing:
            print(f"error: unknown scene(s): {', '.join(sorted(missing))}", file=sys.stderr)
            return 2

    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    states_dir = Path(args.states)

    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        futs = {
            ex.submit(run_scene, s, rom, out_root, states_dir, args.save_states): s["scene"]
            for s in selected
        }
        for fut in concurrent.futures.as_completed(futs):
            name, rc, proof, msg = fut.result()
            results[name] = (rc, proof, msg)
            status = "OK" if rc == 0 else f"FAIL({rc}) {msg}"
            print(f"[{name:20s}] {status}")

    failed = [s["scene"] for s in selected if results[s["scene"]][0] != 0]
    proofs = [results[s["scene"]][1] for s in selected if results[s["scene"]][1] and results[s["scene"]][0] == 0]
    if (args.cmd == "verify" or args.sheet) and proofs:
        build_combined_sheet(proofs, out_root)

    if failed:
        print(f"FAILED scenes ({len(failed)}): {', '.join(failed)}", file=sys.stderr)
        return 1
    print(f"Verified {len(selected)}/{len(selected)} scenes -> {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
