"""Play the game one step at a time, for agent playtesters. Every call resumes the last step and prints one PNG to read.

  python -X utf8 tools/debug/play.py SESSION --chapter 12          new session at the start of story chapter 12
  python -X utf8 tools/debug/play.py SESSION --state FILE          new session from a savestate
  python -X utf8 tools/debug/play.py SESSION a "up*40" start --wait 60     press, then wait
  python -X utf8 tools/debug/play.py SESSION talk                  read dialogue until it ends, a choice opens or 24 pages
  python -X utf8 tools/debug/play.py SESSION fight                 in a battle only: weaken the enemy, refill you, attack
  python -X utf8 tools/debug/play.py SESSION --back 2             undo the last 2 steps
  python -X utf8 tools/debug/play.py SESSION debug                 open the developer menu (field only)

Buttons: a b z l r start, cu cd cl cr, up down left right (the stick, combine as up+left), each with *FRAMES (default 8).
SESSION holds NNNN.png, the last 10 NNNN.state.gz and log.tsv.
"""
import argparse
import gzip
import struct
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chapters
import warp

STICK = {"up": "ay=-28000", "down": "ay=28000", "left": "ax=-28000", "right": "ax=28000"}
HP = [0x802022FC + 0x3D2B8 * i for i in range(4)]  # float health of 1P..4P (1.0 = 1000), only meaningful in a battle
DEBUG_FLAG = "0x801352A0"
KEEP = 10  # savestates kept per session (17 MB each before gzip), so --back reaches 9 steps


def press(token: str) -> str:
    buttons, _, n = token.partition("*")
    return f"{int(n or 8)} " + " ".join(STICK.get(b, b) for b in buttons.split("+"))


def steps_done(sess: Path) -> int:
    return max((int(p.stem) for p in sess.glob("[0-9][0-9][0-9][0-9].png")), default=-1)


def emulate(sess: Path, state: Path | None, route: str, *extra: str) -> Path:
    """Run a route; leaves _run/out.state and returns the final screenshot."""
    run = sess / "_run"
    cmd = [sys.executable, "-X", "utf8", str(warp.EMU_PY), (sess / "rom.txt").read_text(), "--out", str(run),
           "--route-str", route, "--state-out", str(run / "out.state"), *extra]
    if state:
        cmd += ["--state-in", str(state)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode:
        raise SystemExit(f"{res.stdout}{res.stderr}\nemulator exit {res.returncode}; session unchanged")
    return run / "final.png"


def filled(im: Image.Image, spot: tuple[int, int, int, int], r: int, g: int, b: int) -> bool:
    """A third of the spot (320x240 pixels) is close to the window colour r, g, b."""
    px = im.crop(spot)
    near = sum(n for n, c in px.getcolors(px.width * px.height)
               if abs(c[0] - r) < 13 and abs(c[1] - g) < 13 and abs(c[2] - b) < 17)
    return near * 3 > px.width * px.height


def talk(sess: Path, state: Path) -> list[Image.Image]:
    text, side = (110, 165, 230, 210), (262, 114, 288, 150)  # dialogue box; where Yes/No lists open above it
    pages, quiet, lit = [], 0, True
    for _ in range(32):
        route = "8 a;122 -" if lit and pages else "100 -"
        im = Image.open(emulate(sess, state, route)).convert("RGB").resize((320, 240))
        state = (sess / "_run" / "out.state").replace(sess / "_run" / "page.state")
        lit = filled(im, text, 44, 78, 145)
        if filled(im, text, 22, 50, 88) or lit and filled(im, side, 44, 78, 140):  # a list is open: A would answer it
            pages.append(im)
            break
        quiet = 0 if lit else quiet + 1
        if not pages or ImageChops.difference(im, pages[-1]).getbbox():
            pages.append(im)
        if quiet == 3 or len(pages) == 24:
            break
    state.replace(sess / "_run" / "out.state")
    return pages


def fight(sess: Path, state: Path) -> Path:
    emulate(sess, state, "1 -", *(x for a in HP for x in ("--read-mem", f"1:{a:#x}:4")))
    rows = [l.split() for l in (sess / "_run" / "log.txt").read_text().splitlines() if "MEM 1 " in l]
    hp = [struct.unpack(">f", bytes.fromhex(r[-1]))[0] for r in rows]
    print("health 1P..4P:", [round(v * 1000) if 0.0005 < v <= 5 else 0 for v in hp])
    if not (0.0005 < hp[0] <= 5 and 0.0005 < hp[1] <= 5):
        raise SystemExit("no battle running; session unchanged")
    # shortcut: assumes 1P is alone against the rest; in 2-on-2 the partner is weakened too
    pokes = ["--poke", f"1:{HP[0]:#x}:{struct.pack('>f', max(1.0, hp[0])).hex()}"]
    for addr, v in zip(HP[1:], hp[1:]):
        if 0.01 < v <= 5:
            pokes += ["--poke", f"1:{addr:#x}:{struct.pack('>f', 0.01).hex()}"]
    return emulate(sess, state, ";".join(["20 ay=-28000;6 b;24 -;6 a;10 b;30 -;4 cd;20 -"] * 4), *pokes)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("session", type=Path)
    ap.add_argument("presses", nargs="*")
    ap.add_argument("--rom", type=Path, default=warp.ROOT / "build" / "crv2_en.z64")
    ap.add_argument("--chapter", type=int)
    ap.add_argument("--state", type=Path)
    ap.add_argument("--wait", type=int, default=60)
    ap.add_argument("--gap", type=int, default=15)
    ap.add_argument("--back", type=int, default=0)
    a = ap.parse_args()
    sess = a.session
    n = steps_done(sess)

    if a.back:
        for k in range(max(n - a.back + 1, 1), n + 1):
            for p in sess.glob(f"{k:04d}.*"):
                p.unlink()
        print(sess / f"{steps_done(sess):04d}.png")
        return 0

    new, sheet = n + 1, None
    if a.chapter is not None or a.state:
        if n >= 0:
            raise SystemExit(f"{sess} already has a session; use another folder")
        sess.mkdir(parents=True, exist_ok=True)
        (sess / "rom.txt").write_text(str(a.rom.resolve()))
        if a.state:
            shot = emulate(sess, a.state, f"{a.wait} -")
        else:
            base = next(s for s in warp.load_scenes() if s["scene"] == "story_debug")
            shot = emulate(sess, None, chapters.jump_route(a.chapter, base) + f"{a.wait} -", "--poke", base["pokes"])
    elif n < 0:
        raise SystemExit("start the session with --chapter N or --state FILE")
    else:
        (sess / "_run").mkdir(exist_ok=True)
        last = sess / "_run" / "in.state"
        last.write_bytes(gzip.decompress((sess / f"{n:04d}.state.gz").read_bytes()))
        if a.presses == ["talk"]:
            sheet = talk(sess, last)
            shot = sess / "_run" / "final.png"
        elif a.presses == ["fight"]:
            shot = fight(sess, last)
        elif a.presses == ["debug"]:
            shot = emulate(sess, last, "2 -;8 cd;50 -", "--poke", f"1:{DEBUG_FLAG}:00000001")
        else:
            route = f";{a.gap} -;".join(press(p) for p in a.presses)
            shot = emulate(sess, last, f"{route};{a.wait} -" if route else f"{a.wait} -")

    (sess / f"{new:04d}.state.gz").write_bytes(gzip.compress((sess / "_run" / "out.state").read_bytes(), 1))
    (sess / f"{new - KEEP:04d}.state.gz").unlink(missing_ok=True)
    for p in (sess / "_run").glob("*.state"):
        p.unlink()
    png = sess / f"{new:04d}.png"
    if sheet:
        out = Image.new("RGB", (4 * 320, (len(sheet) + 3) // 4 * 240))
        for i, im in enumerate(sheet):
            out.paste(im, (i % 4 * 320, i // 4 * 240))
        out.save(png)
        print("24 pages: run talk again" if len(sheet) == 24 else "dialogue ended or a choice is open")
    else:
        Image.open(shot).convert("RGB").resize((640, 480)).save(png)
    with (sess / "log.tsv").open("a", encoding="utf-8") as f:
        f.write(f"{new:04d}\t{' '.join(a.presses) or 'wait'}\t{a.wait}\n")
    print(png)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
