"""Jump to story chapters through the game's own debug menu, talk through them and sheet the result.

  python -X utf8 tools/debug/chapters.py 3 23 44 --rom build/crv2_en.z64 --out work/qa/chapters
  python -X utf8 tools/debug/chapters.py 2 --keys "60 -;6 start;60 -"      # own input after the jump

The volume list is indexed like text/story/ch_NN.json. One sheet per chapter: ch_NN.png.
"""
import argparse
import concurrent.futures
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import warp

DOWN, UP, OK = "8 ay=28000;14 -;", "8 ay=-28000;14 -;", "8 a;"  # shorter presses get lost
START_CHAPTER = 1  # volume the story_debug scene is in, so where the list cursor opens
MAIN_ROW = 7       # row of the volume entry in the debug menu


def frames_of(route: str) -> int:
    return sum(int(step.split()[0]) for step in route.split(";") if step)


def jump_route(chapter: int, base: dict) -> str:
    move = chapter - START_CHAPTER
    return (base["route"] + ";20 -;" + DOWN * MAIN_ROW + OK + "40 -;" + (DOWN if move > 0 else UP) * abs(move)
            + OK + "90 -;" + UP * MAIN_ROW + OK + "60 -;")


def run(chapter: int, rom: str, out: Path, keys: str | None, base: dict, shots: int) -> Path:
    jump = jump_route(chapter, base)
    route = jump + (keys or ";".join(["100 -;6 a"] * shots))
    route = route.rstrip(";")
    start, end = frames_of(jump), frames_of(route)
    step = max(1, (end - start) // shots)
    at = [start + step * (i + 1) - 8 for i in range(shots)]
    work = out / f"ch_{chapter:02d}"
    shutil.rmtree(work, ignore_errors=True)
    subprocess.run([sys.executable, "-X", "utf8", str(warp.EMU_PY), rom, "--out", str(work), "--frames", str(end),
                    "--shots", ",".join(map(str, at)), "--route-str", route, "--poke", base["pokes"]],
                   check=True, stdout=subprocess.DEVNULL)
    pics = [Image.open(work / f"f{n:06d}.png").convert("RGB").resize((320, 240)) for n in at]
    sheet = Image.new("RGB", (4 * 320, (len(pics) + 3) // 4 * 240))
    for i, pic in enumerate(pics):
        sheet.paste(pic, (i % 4 * 320, i // 4 * 240))
    path = out / f"ch_{chapter:02d}.png"
    sheet.save(path)
    return path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("chapters", type=int, nargs="+")
    ap.add_argument("--rom", default=str(warp.ROOT / "build" / "crv2_en.z64"))
    ap.add_argument("--out", type=Path, default=warp.ROOT / "work" / "qa" / "chapters")
    ap.add_argument("--keys", help="input after the jump (default: press A every 106 frames)")
    ap.add_argument("--shots", type=int, default=16)
    ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()
    base = next(s for s in warp.load_scenes() if s["scene"] == "story_debug")
    args.out.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        for path in pool.map(lambda c: run(c, args.rom, args.out, args.keys, base, args.shots), args.chapters):
            print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
