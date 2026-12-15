"""Redraw every Japanese graphic in English: gfx/orig/*.png -> gfx/en/*.png (build.py inserts whatever is in gfx/en).

    /opt/homebrew/bin/python3.14 -X utf8 tools/gen_gfx.py

Pixels are matched to each image's existing palette, so untouched pixels stay byte-identical.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ORIG, EN = ROOT / "gfx" / "orig", ROOT / "gfx" / "en"
BOLD = str(ROOT / "fonts" / "LiberationSans-Bold.ttf")
SS = 8  # supersampling

# Blocky logo letters on a unit square: (outlines, holes)
_A, _B, _C = 0.34, 0.24, 0.12
LETTERS = {
    "C": ([[(_C, 0), (1, 0), (1, _B), (_A, _B), (_A, 1 - _B), (1, 1 - _B), (1, 1), (_C, 1), (0, 1 - _C), (0, _C)]], []),
    "U": ([[(0, 0), (_A, 0), (_A, 1 - _B), (1 - _A, 1 - _B), (1 - _A, 0), (1, 0), (1, 1 - _C), (1 - _C, 1), (_C, 1), (0, 1 - _C)]], []),
    "S": ([[(_C, 0), (1, 0), (1, _B), (_A, _B), (_A, .38), (1 - _C, .38), (1, .38 + _C), (1, 1 - _C), (1 - _C, 1), (0, 1),
            (0, 1 - _B), (1 - _A, 1 - _B), (1 - _A, .62), (_C, .62), (0, .62 - _C), (0, _C)]], []),
    "T": ([[(0, 0), (1, 0), (1, _B), (.5 + _A / 2, _B), (.5 + _A / 2, 1), (.5 - _A / 2, 1), (.5 - _A / 2, _B), (0, _B)]], []),
    "O": ([[(_C, 0), (1 - _C, 0), (1, _C), (1, 1 - _C), (1 - _C, 1), (_C, 1), (0, 1 - _C), (0, _C)]],
          [[(_A, _B), (1 - _A, _B), (1 - _A, 1 - _B), (_A, 1 - _B)]]),
    "M": ([[(0, 0), (.28, 0), (.5, .3), (.72, 0), (1, 0), (1, 1), (.74, 1), (.74, .42), (.5, .72), (.26, .42), (.26, 1), (0, 1)]], []),
    "R": ([[(0, 0), (1 - _C, 0), (1, _C), (1, .5), (.86, .6), (1, 1), (1 - _A, 1), (.52, .66), (_A, .66), (_A, 1), (0, 1)]],
          [[(_A, .2), (1 - _A, .2), (1 - _A, .44), (_A, .44)]]),
    "B": ([[(0, 0), (1 - _C, 0), (1, _C), (1, .4), (.88, .5), (1, .6), (1, 1 - _C), (1 - _C, 1), (0, 1)]],
          [[(_A, .2), (1 - _A, .2), (1 - _A, .4), (_A, .4)], [(_A, .6), (1 - _A, .6), (1 - _A, .8), (_A, .8)]]),
}
# Logo geometry in title-screen pixels. Each letter: four corners TL, TR, BR, BL.
BANNER = [("C", 65, 84), ("U", 86, 105), ("S", 107, 126), ("T", 128, 146), ("O", 148, 167), ("M", 169, 190)]
BANNER_Y = (52, 82)
FACE_L = ((193, 53), (221, 63), (221, 101), (193, 82))
FACE_R = ((225, 64), (253, 53), (253, 84), (225, 101))


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def in_quad(quad, u, v):
    tl, tr, br, bl = quad
    return lerp(lerp(tl, tr, u), lerp(bl, br, u), v)


def sub_quad(face, u0, u1):
    return tuple(in_quad(face, u, v) for u, v in ((u0, 0), (u1, 0), (u1, 1), (u0, 1)))


def logo_letters():
    y0, y1 = BANNER_Y
    out = [(ch, ((x0, y0), (x1, y0), (x1, y1), (x0, y1))) for ch, x0, x1 in BANNER]
    for face, text in ((FACE_L, "RO"), (FACE_R, "BO")):
        out += [(text[0], sub_quad(face, 0, .47)), (text[1], sub_quad(face, .53, 1))]
    return out


def letters_mask(size, letters, ox=0.0, oy=0.0, scale=1.0) -> Image.Image:
    m = Image.new("L", (size[0] * SS, size[1] * SS), 0)
    d = ImageDraw.Draw(m)
    for ch, quad in letters:
        for polys, ink in zip(LETTERS[ch], (255, 0)):
            for poly in polys:
                pts = [in_quad(quad, u, v) for u, v in poly]
                d.polygon([((x * scale - ox) * SS, (y * scale - oy) * SS) for x, y in pts], fill=ink)
    return m.resize(size, Image.Resampling.BOX)


def grow(mask: Image.Image) -> Image.Image:
    return mask.filter(ImageFilter.MaxFilter(3))


def save(name: str, orig: Image.Image, new: Image.Image, raw_size=None) -> None:
    """Map changed pixels onto orig's palette; keep unchanged indices."""
    old = orig.convert("RGBA")
    if orig.mode != "P":
        out = new.copy()
    else:
        pal, alpha = orig.getpalette(), orig.info.get("transparency", b"")
        if isinstance(alpha, int):  # PNG stores a single clear index as an int
            alpha = bytes(255 * (i != alpha) for i in range(256))
        alpha = alpha.ljust(256, b"\xff")
        opaque = [(i, pal[3 * i:3 * i + 3]) for i in range(256) if alpha[i]]
        clear = next((i for i in range(256) if not alpha[i]), None)
        cache: dict[tuple, int] = {}

        def index(p):
            if p[3] < 128:
                return clear
            if p not in cache:
                cache[p] = min(opaque, key=lambda e: sum((a - b) ** 2 for a, b in zip(e[1], p)))[0]
            return cache[p]

        data = bytes(
            i if o == n else index(n)
            for i, o, n in zip(orig.tobytes(), old.get_flattened_data(), new.get_flattened_data())
        )
        out = Image.frombytes("P", raw_size or orig.size, data)
        out.putpalette(pal)
        out.info["transparency"] = alpha
    EN.mkdir(exist_ok=True)
    out.save(EN / f"{name}.png")


def load(name: str, stride: int | None = None) -> Image.Image:
    im = Image.open(ORIG / f"{name}.png")
    im.load()
    if stride:
        raw = im.tobytes()
        re = Image.frombytes("P", (stride, len(raw) // stride), raw)
        re.putpalette(im.getpalette())
        re.info["transparency"] = im.info["transparency"]
        return re
    return im


# --- Buttons and banners -------------------------------------------------------------------------------------------

def text_mask(text: str, w: int, h: int, crisp: bool = True) -> Image.Image:
    """Text mask exactly h px tall (cap height), squeezed to at most w px wide; crisp: no soft edges (palette images)."""
    font = ImageFont.truetype(BOLD, 160)
    x0, _, x1, _ = font.getbbox(text)
    _, top, _, base = font.getbbox("H")
    desc = max(0, font.getbbox(text)[3] - base)
    big = Image.new("L", (x1 - x0, base - top + desc), 0)
    ImageDraw.Draw(big).text((-x0, -top), text, font=font, fill=255)
    k = h / (base - top)
    size = (min(w, round(big.width * k)), round(big.height * k))
    small = big.resize(size, Image.Resampling.LANCZOS)
    return small.point(lambda v: 255 if v > 118 else 0) if crisp else small


def bevel(img: Image.Image, text: str, box, h: int, main, light, shadow: int = 2) -> None:
    """Draw text centred in box (x0, y0, x1, y1) with the buttons' top-left highlight and black drop shadow."""
    x0, y0, x1, y1 = box
    m = text_mask(text, x1 - x0, h)
    layer = Image.new("L", img.size, 0)
    layer.paste(m, (x0 + (x1 - x0 - m.width) // 2, y0 + (y1 - y0 - h) // 2))
    for d in range(shadow, 0, -1):
        img.paste((0, 0, 0, 255), (0, 0), ImageChops.offset(layer, d, d))
    img.paste(light + (255,), (0, 0), layer)
    img.paste(main + (255,), (0, 0), ImageChops.multiply(layer, ImageChops.offset(layer, 1, 1)))


def wipe_rows(img: Image.Image, box, sample_x: int) -> None:
    """Plates are a vertical gradient: refill box rows from a clean column."""
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        img.paste(img.getpixel((sample_x, y)), (x0, y, x1, y + 1))


PLATES = {
    # name: (wipe box, [(text, text box, cap height, main, light)])
    "ui_013_mode_story": ((3, 3, 124, 28), [("Story", (6, 3, 121, 27), 15, (189, 165, 0), (255, 247, 123))]),
    "ui_014_mode_vs": ((3, 3, 124, 28), [("VS Battle", (6, 3, 121, 27), 15, (189, 0, 90), (255, 123, 198))]),
    "ui_015_mode_2on2": ((3, 3, 124, 28), [("2-on-2 Battle", (6, 3, 121, 27), 15, (115, 24, 206), (198, 148, 255))]),
    "ui_016_mode_free": ((3, 3, 124, 28), [("Free Battle", (6, 3, 121, 27), 15, (0, 140, 189), (123, 231, 255))]),
    "ui_017_mode_options": ((3, 3, 124, 28), [("Options", (6, 3, 121, 27), 15, (0, 189, 132), (123, 255, 222))]),
    "ui_018_camp_new_journey": ((3, 3, 124, 44), [("A New", (6, 4, 121, 21), 13, (57, 107, 189), (132, 181, 255)),
                                                   ("Journey", (6, 22, 121, 39), 13, (57, 107, 189), (132, 181, 255))]),
    "ui_019_camp_grand_unlocked": ((3, 3, 124, 44), [("The Grand", (6, 4, 121, 21), 13, (189, 41, 8), (255, 107, 57)),
                                                      ("Battle", (6, 22, 121, 39), 13, (189, 41, 8), (255, 107, 57))]),
    "ui_020_camp_grand_locked": ((3, 3, 124, 44), [("The Grand", (6, 4, 121, 21), 13, (74, 74, 74), (123, 123, 123)),
                                                    ("Battle", (6, 22, 121, 39), 13, (74, 74, 74), (123, 123, 123))]),
    "ui_024_btn_rules": ((5, 3, 187, 27), [("Rules", (6, 3, 185, 27), 15, (66, 189, 0), (148, 255, 82))]),
    "ui_025_btn_point_match": ((40, 3, 123, 28), [("Point Match", (41, 3, 120, 27), 13, (66, 222, 57), (156, 255, 148))]),
    "ui_026_btn_endless": ((3, 3, 124, 28), [("Endless Battle", (6, 3, 121, 27), 15, (189, 0, 189), (255, 123, 255))]),
}


def gen_plates() -> None:
    for name, (wipe, texts) in PLATES.items():
        orig = load(name)
        im = orig.convert("RGBA")
        wipe_rows(im, wipe, wipe[0] - 1 if wipe[0] < 10 else 123)
        for text, box, h, main, light in texts:
            bevel(im, text, box, h, main, light)
        save(name, orig, im)
    green = ((16, 140, 74), (132, 255, 189))
    orig = load("ui_065_customize_done")
    im = Image.new("RGBA", orig.size, (0, 0, 0, 0))
    bevel(im, "Customize Complete", (1, 4, 156, 26), 16, *green, shadow=3)
    save("ui_065_customize_done", orig, im)
    orig = load("ui_066_done", stride=48)  # drawn as 48x32; the manifest's 96x16 is the same bytes
    im = Image.new("RGBA", orig.size, (0, 0, 0, 0))
    bevel(im, "Done", (1, 4, 44, 26), 14, *green, shadow=3)
    save("ui_066_done", orig, im, raw_size=(96, 16))


# --- Controls diagram ------------------------------------------------------------------------------------------------

LABELS = [  # (x0, y0, x1, y1) interior of each blue label, English
    ((5, 10, 121, 24), "Change (2-on-2 only)"), ((152, 10, 204, 24), "Jump"), ((170, 40, 218, 54), "Attack"),
    ((179, 83, 211, 97), "Gun"), ((180, 108, 212, 122), "Bomb"), ((135, 135, 176, 149), "Pod"),
    ((50, 129, 83, 143), "Move"), ((11, 101, 53, 115), "Pause"),
]


def gen_controls() -> None:
    orig = load("ui_078_controls_diagram")
    im = orig.convert("RGBA")
    d = ImageDraw.Draw(im)
    for (x0, y0, x1, y1), text in LABELS:
        d.rectangle((x0, y0, x1, y1), fill=(0, 57, 156, 255))
        m = text_mask(text, x1 - x0 - 2, 9)
        at = (x0 + (x1 - x0 + 1 - m.width) // 2, y0 + 3)
        im.paste((0, 0, 0, 255), (at[0] + 1, at[1] + 1), m)
        im.paste((255, 255, 255, 255), at, m)
    save("ui_078_controls_diagram", orig, im)


# --- Signs in the abandoned hall (stored upside down) -----------------------------------------------------------------

def gen_signs() -> None:
    orig = load("ftex_187_drk_warning")
    im = orig.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for y in range(3, im.height - 3):
        a, b = im.getpixel((3, y)), im.getpixel((im.width - 4, y))
        for x in range(3, im.width - 3):
            im.putpixel((x, y), tuple(round(v) for v in lerp(a, b, x / im.width)))
    for text, y, h in (("KEEP", 5, 9), ("OUT", 17, 9)):
        m = text_mask(text, 50, h)
        im.paste((255, 255, 255, 255), ((im.width - m.width) // 2, y), m)
    save("ftex_187_drk_warning", orig, im.transpose(Image.Transpose.FLIP_TOP_BOTTOM))
    orig = load("ftex_191_drk_siyou")
    im = orig.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    im.paste(orig.convert("RGBA").getpixel((4, 0)), (3, 0, 13, 32))
    for i, word in enumerate(("DO", "NOT", "USE")):
        m = text_mask(word, 10, 7)
        im.paste((255, 255, 255, 255), (3 + (10 - m.width) // 2, 3 + i * 9), m)
    save("ftex_191_drk_siyou", orig, im.transpose(Image.Transpose.FLIP_TOP_BOTTOM))
    orig = load("ftex_212_mrn_banner")
    im = orig.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for y in range(im.height):  # wipe the lettering (its red is never 0) with the last clean pixel of the row
        clean = im.getpixel((0, y))
        for x in range(im.width):
            if im.getpixel((x, y))[0] < 8:
                clean = im.getpixel((x, y))
            im.putpixel((x, y), clean)
    m = text_mask("MARINE  PARK  FESTIVAL", 122, 9, crisp=False)
    im.paste((255, 255, 255, 255), ((im.width - m.width) // 2, 4), m)
    save("ftex_212_mrn_banner", orig, im.transpose(Image.Transpose.FLIP_TOP_BOTTOM))


TEA = """
................
................
................
................
.####.####..##..
..##..##...#..#.
..##..##...#..#.
..##..###..#..#.
..##..##...####.
..##..##...#..#.
..##..##...#..#.
..##..####.#..#.
................
................
................
................"""
# plain shapes on purpose: the slot holds 72 compressed bytes
SUSHI = """
................
................
...###..#.#.....
...#....#.#.....
...###..#.#.....
.....#..#.#.....
...###..###.....
................
................
...###..#.#..#..
...#....#.#..#..
...###..###..#..
.....#..#.#..#..
...###..#.#..#..
................
................"""


def gen_sushi_stage() -> None:
    for name, art in (("stex_086_tea", TEA), ("stex_099_sushi", SUSHI)):
        orig = load(name)
        im = Image.new("RGBA", orig.size, (255, 255, 255, 255))
        for y, row in enumerate(art.split()):
            for x, c in enumerate(row):
                if c == "#":
                    im.putpixel((x, y), (0, 0, 0, 255))
        save(name, orig, im.transpose(Image.Transpose.FLIP_TOP_BOTTOM))
    orig = load("stex_091_menu")
    im = orig.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    im.paste(im.crop((34, 31, 50, 64)), (10, 31))  # clean wood over the lower lettering, then over the top half
    im.paste(im.crop((0, 32, 64, 64)), (0, 0))
    for i, word in enumerate(("TUNA", "URCHIN", "EGG", "CUCUMBER", "SHRIMP")):
        m = text_mask(word, 58, 8)
        at = ((64 - m.width) // 2, 3 + i * 12)
        im.paste((239, 189, 115, 255), (at[0] + 1, at[1] + 1), m)
        im.paste((16, 16, 8, 255), at, m)
    save("stex_091_menu", orig, im.transpose(Image.Transpose.FLIP_TOP_BOTTOM))


# --- Logo ------------------------------------------------------------------------------------------------------------

def gold(size, x0, y0, x1, y1) -> Image.Image:
    """The logo's yellow-to-orange diagonal."""
    stops = [(0, (255, 239, 123)), (.2, (255, 214, 16)), (.6, (255, 173, 24)), (1, (255, 90, 16))]
    im = Image.new("RGBA", size)
    for y in range(size[1]):
        for x in range(size[0]):
            t = min(1, max(0, ((x - x0) / (x1 - x0) + (y - y0) / (y1 - y0)) / 2))
            for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
                if t <= t1:
                    im.putpixel((x, y), tuple(round(v) for v in lerp(c0, c1, (t - t0) / (t1 - t0))) + (255,))
                    break
    return im


def paint_logo(im: Image.Image) -> None:
    """Redraw banner and cube lettering at title-screen coordinates."""
    d = ImageDraw.Draw(im)
    for y in range(49, 86):
        im.paste(im.getpixel((62, y)), (62, y, 191, y + 1))
    for y in range(50, 108):  # cube faces: grey ramp inside the outline
        g = round(60 + (y - 50) * 1.7)
        for face in (FACE_L, FACE_R):
            (ax, ay), (bx, by), (cx, cy), (ex, ey) = face
            for x in range(min(ax, bx), max(ax, bx) + 1):
                t = (x - ax) / (bx - ax)
                if ay + (by - ay) * t - 1 <= y <= ey + (cy - ey) * t + 1:
                    d.point((x, y), fill=(g, g, g, 255))
    for ch, quad in logo_letters():
        m = letters_mask(im.size, [(ch, quad)])
        xs, ys = [p[0] for p in quad], [p[1] for p in quad]
        im.paste((0, 0, 0, 255), (0, 0), grow(m).point(lambda v: 255 if v > 90 else 0))
        im.paste(gold(im.size, min(xs), min(ys), max(xs), max(ys)), (0, 0), m)


def gen_logo() -> None:
    orig = load("ui_008_title_bg")
    im = orig.convert("RGBA")
    paint_logo(im)
    save("ui_008_title_bg", orig, im)

    # Ending corner logos: the same artwork at half size
    for name in ("ui_084_ending_a", "ui_085_ending_b"):
        orig = load(name)
        small = orig.convert("RGBA")
        src = im.crop((60, 34, 260, 110)).resize((100, 38), Image.Resampling.LANCZOS)
        mask = Image.new("L", im.size, 0)
        d = ImageDraw.Draw(mask)
        d.rectangle((61, 48, 192, 86), fill=255)
        d.polygon(FACE_L, fill=255)
        d.polygon(FACE_R, fill=255)
        small.paste(src, ENDING_AT, mask.crop((60, 34, 260, 110)).resize((100, 38), Image.Resampling.LANCZOS))
        save(name, orig, small)


ENDING_AT = (26, 153)


def metal(size, letters, ox, oy, sharp: bool) -> Image.Image:
    """Grey embossed lettering for the title animation; transparent elsewhere."""
    m = letters_mask(size, letters, ox, oy).point(lambda v: 255 if v > 127 else 0)
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    hi = ImageChops.subtract(m, ImageChops.offset(m, 1, 1))
    lo = ImageChops.subtract(m, ImageChops.offset(m, -1, -1))
    tone = Image.new("L", size)
    for y in range(size[1]):
        tone.paste(round(66 + 70 * y / size[1]), (0, y, size[0], y + 1))
    tone.paste(255 if sharp else 150, (0, 0), hi)
    tone.paste(0 if sharp else 50, (0, 0), lo)
    if not sharp:
        tone = tone.filter(ImageFilter.GaussianBlur(1))
    im.paste(Image.merge("RGBA", (tone, tone, tone, Image.new("L", size, 255))), (0, 0), m)
    return im


def gen_title_animation() -> None:
    """Four 48x48 letter tiles (soft, then sharp) and two 64x80 cubes, at the same screen positions as the logo."""
    letters = logo_letters()
    orig = load("ui_010_title_customrobo", stride=48)
    im = Image.new("RGBA", orig.size, (0, 0, 0, 0))
    for slot, group in enumerate((letters[0:2], letters[2:3], letters[3:5], letters[5:6])):
        for sharp in (False, True):
            im.paste(metal((48, 48), group, SLOT_X + 32 * slot, SLOT_Y, sharp), (0, 48 * (slot + 4 * sharp)))
    save("ui_010_title_customrobo", orig, im, raw_size=(192, 96))

    orig = load("ui_011_title_bevels", stride=64)
    old = orig.convert("RGBA")
    im = old.copy()
    for k, sharp in enumerate((False, True)):
        top = 80 * k
        for face in (FACE_L, FACE_R):  # clear both faces, keep the lid
            pts = [(x - CUBE_X, y - CUBE_Y) for x, y in face]
            for y in range(80):
                for x in range(64):
                    if (x < 31) == (face is FACE_L):
                        t = (x - pts[0][0]) / (pts[1][0] - pts[0][0])
                        if y >= pts[0][1] + (pts[1][1] - pts[0][1]) * t - 2:
                            im.putpixel((x, y + top), (0, 0, 0, 0))
        cell = metal((64, 80), letters[6:], CUBE_X, CUBE_Y, sharp)
        im.alpha_composite(cell, (0, top))
    save("ui_011_title_bevels", orig, im, raw_size=(160, 64))


SLOT_X, SLOT_Y = 56, 43  # screen position of the first 48x48 letter tile
CUBE_X, CUBE_Y = 192, 35


def main() -> None:
    gen_plates()
    gen_controls()
    gen_signs()
    gen_sushi_stage()
    gen_logo()
    gen_title_animation()
    print(f"wrote {len(list(EN.glob('*.png')))} images to {EN}")


if __name__ == "__main__":
    main()
