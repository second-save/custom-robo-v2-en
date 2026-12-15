"""Play whole battles in a play.py session: read every page, answer Yes, fight, read on. One picture sheet per part.

  python -X utf8 tools/debug/rounds.py SESSION [COUNT]      stops early when the story hands control back to the player
"""
import gzip
import sys
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
import play


def small(p) -> Image.Image:
    return Image.open(p).convert("RGB").resize((320, 240))


def load(sess: Path) -> Path:
    (sess / "_run").mkdir(exist_ok=True)
    s = sess / "_run" / "in.state"
    s.write_bytes(gzip.decompress((sess / f"{play.steps_done(sess):04d}.state.gz").read_bytes()))
    return s


def save(sess: Path, pages: list, label: str) -> None:
    n = play.steps_done(sess) + 1
    (sess / f"{n:04d}.state.gz").write_bytes(gzip.compress((sess / "_run" / "in.state").read_bytes(), 1))
    (sess / f"{n - play.KEEP:04d}.state.gz").unlink(missing_ok=True)
    out = Image.new("RGB", (1280, (len(pages) + 3) // 4 * 240))
    for i, im in enumerate(pages):
        out.paste(im, (i % 4 * 320, i // 4 * 240))
    out.save(sess / f"{n:04d}.png")
    with (sess / "log.tsv").open("a") as f:
        f.write(f"{n:04d}\trounds: {label}\t-\n")
    print(f"{label}: {len(pages)} pages\n{sess / f'{n:04d}.png'}", flush=True)


def go(sess: Path, state: Path, route: str) -> Image.Image:
    im = small(play.emulate(sess, state, route))
    (sess / "_run" / "out.state").replace(state)
    return im


def choice(im) -> bool:
    lit = play.filled(im, (110, 165, 230, 210), 44, 78, 145)
    return play.filled(im, (110, 165, 230, 210), 22, 50, 88) or lit and play.filled(im, (262, 114, 288, 150), 44, 78, 140)


def ready(im) -> bool:
    """The green READY! title."""
    px = im.crop((70, 20, 245, 60))
    return sum(k for k, p in px.getcolors(99999) if p[1] > 150 and p[0] < 140 and p[2] < 120) > 750


def read(sess: Path, stop_at_choice: bool) -> str:
    """A, page by page, until a choice list, the READY menu, or three presses change nothing."""
    s, pages, same = load(sess), [], 0
    im, end = go(sess, s, "60 -"), "44 pages"
    while len(pages) < 44:
        if pages and not ImageChops.difference(im, pages[-1]).getbbox():
            same += 1
            if same == 3:
                end = "no change"
                break
        else:
            same = 0
            pages.append(im)
        if choice(im) and stop_at_choice:
            end = "choice"
            break
        if ready(im):
            end = "ready"
            break
        stop_at_choice = True
        im = go(sess, s, "8 a;140 -")
    save(sess, pages, end)
    return end


def battle(sess: Path) -> None:
    s = load(sess)
    pages = [go(sess, s, "8 start;900 -"), go(sess, s, "8 a;400 -")]
    for _ in range(7):
        try:
            play.fight(sess, s)
        except SystemExit as e:  # no battle any more: it is won
            print(e)
            break
        (sess / "_run" / "out.state").replace(s)
        pages.append(small(sess / "_run" / "final.png"))
    pages.append(go(sess, s, "500 -"))
    save(sess, pages, "battle")


def main() -> None:
    sess = Path(sys.argv[1])
    stop = False  # a choice already on screen is the "are you ready?" one: answer Yes
    for _ in range(int(sys.argv[2]) if len(sys.argv) > 2 else 1):
        end = read(sess, stop)
        if end == "choice":
            end = read(sess, False)
        if end != "ready":
            return
        battle(sess)
        stop = True
    read(sess, True)


if __name__ == "__main__":
    main()
