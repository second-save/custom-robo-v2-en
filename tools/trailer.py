"""Record the release media from build/crv2_en.z64 and cut the trailer, the README GIF and the screenshots.

  python -X utf8 tools/trailer.py record     play the scenes, pictures and sound go to work/trailer/
  python -X utf8 tools/trailer.py cut        -> dist/custom-robo-v2-en-trailer.mp4 (1920x1080, 30 fps), docs/screenshots/

The battles are played with plain button presses, no cheats. Needs ffmpeg and gifsicle.
"""
import array
import concurrent.futures
import gzip
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "trailer"
SHOTS = ROOT / "docs" / "screenshots"
OUT = ROOT / "dist" / "custom-robo-v2-en-trailer.mp4"
FONT = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
W, H, FPS = 1920, 1080, 30   # one picture every 2 game frames
RATE, PER_FRAME = 22047, 367.35  # sound: samples per second and per game frame
FADE = 6                     # pictures
NAME = "".join(f"a3{ord(c) + 0x80:02x}" for c in "Alex") + "0000"  # hero's name, in the game's full-width letters

START = "10 -;8 start;900 -;8 a;"
MOVES_A = ";".join(["30 b+ay=-28000;10 -;8 a;12 ax=28000;10 b;20 ay=-28000;8 cd;25 ax=-28000;8 r;20 -;12 b;10 a;6 a;"
                    "20 ax=28000;12 b;15 -"] * 4)
MOVES_B = ";".join(["20 ax=28000+ay=-20000;8 a;12 a;14 b;10 ax=-28000;8 cd;25 ay=-28000;8 r;16 -;20 b;8 a;"
                    "18 ax=-28000+ay=-15000;14 b;12 -"] * 5)
CLIPS = {  # name: (story chapter or None for a cold boot, start at its first READY! menu, route)
    "title": (None, False, "840 -;8 start;90 -;" + "8 ay=28000;35 -;" * 3 + "8 ay=28000;50 -"),
    "ch2": (2, False, "400 -;8 a;160 -;8 a;300 -"),
    "shin": (45, False, "60 -;" + "8 a;190 -;" * 4),
    "cust": (10, True, "30 -;8 a;300 -;8 ay=28000;40 -;8 a;60 -;8 ay=28000;30 -;8 ay=28000;30 -;60 cr;60 -;8 b;60 -"),
    "fight": (10, True, START + "300 -;" + MOVES_A + ";60 -"),
    "genta": (58, False, "60 -;" + "8 a;160 -;" * 15),
    "fight3": (58, True, START + "280 -;" + MOVES_B + ";60 -"),
}


def start_state(chapter: int) -> None:
    """Sessions c<NN> (chapter start, hero named) and c<NN>r (its first READY! menu)."""
    sys.path.insert(0, str(ROOT / "tools" / "debug"))
    import play
    import rounds
    sess, ready = WORK / f"c{chapter:02d}", WORK / f"c{chapter:02d}r.state"
    shutil.rmtree(sess, ignore_errors=True)
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/play.py"), str(sess), "--chapter", str(chapter),
                    "--wait", "1"], check=True, stdout=subprocess.DEVNULL)
    state = rounds.load(sess)
    play.emulate(sess, state, "2 -", "--poke", f"1:0x800F4080:{NAME}")
    shutil.copy(sess / "_run" / "out.state", WORK / f"c{chapter:02d}.state")
    if any(c == chapter and at_ready for c, at_ready, _ in CLIPS.values()):
        (sess / "0000.state.gz").write_bytes(gzip.compress((sess / "_run" / "out.state").read_bytes(), 1))
        while (end := rounds.read(sess, False)) == "choice":
            pass
        if end != "ready":
            raise SystemExit(f"chapter {chapter}: no READY! menu ({end})")
        last = sess / f"{play.steps_done(sess):04d}.state.gz"
        ready.write_bytes(gzip.decompress(last.read_bytes()))


def record_clip(name: str) -> None:
    chapter, at_ready, route = CLIPS[name]
    out = WORK / f"clip_{name}"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    state = ["--state-in", str(WORK / f"c{chapter:02d}{'r' * at_ready}.state")] if chapter else []
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/n64_emu.py"), str(ROOT / "build/crv2_en.z64"), "--out",
                    str(out), *state, "--route-str", route, "--shot-every", "2", "--audio", str(out / "a.raw")], check=True)


def record() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(start_state, sorted({c for c, _, _ in CLIPS.values() if c})))
        list(pool.map(record_clip, CLIPS))


def frame(name: str, n: int) -> Image.Image:
    """Game picture at 4:3 on black. The outermost columns are the console's overscan."""
    im = Image.open(WORK / f"clip_{name}" / f"f{n:06d}.png").convert("RGB").crop((2, 0, 318, 237))
    im = im.resize((im.width * 4, im.height * 4), Image.Resampling.NEAREST).resize((1440, 1080), Image.Resampling.LANCZOS)
    out = Image.new("RGB", (W, H))
    out.paste(im, ((W - 1440) // 2, 0))
    return out


def sound(name: str, first: int, frames: int) -> array.array:
    """Sound of `frames` game frames, faded at both ends. Counted from the end: a cold boot starts with no samples."""
    raw = array.array("h", (WORK / f"clip_{name}" / "a.raw").read_bytes())
    last = max(int(p.stem[1:]) for p in (WORK / f"clip_{name}").glob("f[0-9]*.png"))
    start = len(raw) // 2 - round((last - first) * PER_FRAME)
    count, edge = round(frames * PER_FRAME), RATE // 6
    part = raw[max(0, start) * 2:(start + count) * 2]
    part = array.array("h", bytes(max(0, -start) * 4)) + part
    part.extend([0] * (count * 2 - len(part)))
    for i in range(edge):
        for k in (i * 2, i * 2 + 1):
            part[k] = part[k] * i // edge
            part[-1 - k] = part[-1 - k] * i // edge
    return part


def card(seconds: float, *lines, music=None):
    """Title card: (text, size, colour) lines on black, over the sound of a clip."""
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    fonts = [ImageFont.truetype(FONT, size) for _, size, _ in lines]
    y = (H - sum(size * 3 // 2 for _, size, _ in lines)) // 2
    for (text, size, colour), font in zip(lines, fonts):
        d.text((W // 2, y), text, font=font, fill=colour, anchor="mt")
        y += size * 3 // 2
    n = round(seconds * FPS)
    return [im] * n, sound(*music, n * 2) if music else array.array("h", bytes(round(n * 2 * PER_FRAME) * 4))


def clip(name: str, first: int, last: int):
    return [frame(name, n) for n in range(first, last, 2)], sound(name, first, last - first)


def shots():
    white, grey, yellow = (255, 255, 255), (170, 170, 170), (255, 214, 64)
    yield card(3, ("Nintendo 64, 2000", 45, grey), ("Custom Robo V2", 160, yellow), ("Now in English", 72, white))
    yield clip("title", 480, 1040)
    yield card(2, ("Two full story campaigns", 72, white), music=("ch2", 500))
    yield clip("ch2", 180, 460)
    yield clip("shin", 70, 480)
    yield card(2, ("Every Robo, every part, every menu", 72, white), music=("cust", 10))
    yield clip("cust", 130, 620)
    yield clip("genta", 1980, 2560)
    yield clip("fight3", 20, 190)
    yield clip("fight3", 800, 2190)
    yield clip("fight", 1500, 1960)
    yield card(6, ("Custom Robo V2: English patch v0.9 beta", 64, yellow), ("github.com/second-save/custom-robo-v2-en", 48, white),
               ("", 30, grey), ("Fan translation by Second Save", 42, grey),
               ("Patch only: bring your own copy of the game", 36, grey), music=("title", 700))


def cut() -> None:
    OUT.parent.mkdir(exist_ok=True)
    audio, track = WORK / "track.raw", array.array("h")
    video = WORK / "video.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt",
                           "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                           "-vf", "scale=out_color_matrix=bt709", str(video)], stdin=subprocess.PIPE)
    black = Image.new("RGB", (W, H))
    for pictures, samples in shots():
        for i, im in enumerate(pictures):
            a = min(1, (i + 1) / FADE, (len(pictures) - i) / FADE)
            ff.stdin.write((im if a == 1 else Image.blend(black, im, a)).tobytes())
        track += samples
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    audio.write_bytes(track.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i",
                    str(audio), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-af", "loudnorm=I=-16:TP=-1.5",
                    "-movflags", "+faststart", str(OUT)], check=True)
    print(OUT)

    SHOTS.mkdir(exist_ok=True)
    for file, name, n in (("1_title", "title", 800), ("2_story", "genta", 2190), ("3_battle", "fight", 1650),
                          ("4_customize", "cust", 300)):
        frame(name, n).crop((240, 0, 1680, 1080)).resize((640, 480), Image.Resampling.LANCZOS).save(SHOTS / f"{file}.png")
    gif = WORK / "gif"
    shutil.rmtree(gif, ignore_errors=True)
    gif.mkdir()
    parts = [("title", range(720, 800, 10)), ("genta", range(1990, 2440, 10)), ("fight", range(1520, 1800, 10))]
    for i, (name, n) in enumerate((c, n) for c, r in parts for n in r):
        frame(name, n).crop((240, 0, 1680, 1080)).resize((320, 240), Image.Resampling.LANCZOS).save(gif / f"{i:04d}.png")
    path = SHOTS / "custom-robo-v2-en.gif"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "6", "-i", str(gif / "%04d.png"), "-vf",
                    "split[a][b];[a]palettegen=max_colors=48[p];[b][p]paletteuse=dither=none", str(path)], check=True)
    subprocess.run(["gifsicle", "-O3", "--lossy=80", "-b", str(path)], check=True)
    if path.stat().st_size >= 1_000_000:
        raise SystemExit(f"{path} is {path.stat().st_size} bytes, over 1 MB: use fewer pictures")
    print(path, path.stat().st_size)


if __name__ == "__main__":
    {"record": record, "cut": cut}[sys.argv[1]]()
