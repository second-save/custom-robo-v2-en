"""Custom Robo V2 text codec, token extractor, and pixel-width measurer."""
from __future__ import annotations

import re
import struct
from pathlib import Path

try:
    from tools.tbl import Table, TOKEN as TBL_TOKEN
except ImportError:
    from tbl import Table, TOKEN as TBL_TOKEN

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ROM = REPO_ROOT / "rom" / "crv2.z64"
JP_TBL_PATH = REPO_ROOT / "tbl" / "jp.tbl"
EN_TBL_PATH = REPO_ROOT / "tbl" / "en.tbl"

FONT_CHARSET_ROM = 0x03EE40
FONT_WIDTHS_ROM = 0x03FB50
FONT_GLYPH_COUNT = 1672
ASCII_PUNCT_CHARS_ROM = 0x04D8A0
ASCII_PUNCT_CODES_ROM = 0x04D8C4

# Story dialogue `$` control tags + inline `#X` icon codes.
STORY_CODE_RE = re.compile(r"\$(?:[ACFSBV][0-9A-Za-z]{2}|[PRWD])")
INLINE_ICON_RE = re.compile(r"#[$#A-Za-z0-9@]")
RICHTEXT_TAG_RE = re.compile(r"\{(?:br|col:[!-~]|esc:[0-9A-Fa-f]{2})\}")
TOKEN_RE = re.compile(r"\$(?:[ACFSBV][0-9A-Za-z]{2}|[PRWD])|#[$#A-Za-z0-9@]|\{(?:br|col:[!-~]|esc:[0-9A-Fa-f]{2})\}")

# Inline `#X` icon pixel widths from FUN_8002d5c4 / FUN_8002f420 & inline_icons_Az.png:
#   #A..#E: 16x16 slot/player badges
#   #F, #P..#U: 24x12 badges/plates (OK, Robo/Gun/Bomb/Pod/Legs, LIFE)
#   #V..#b: 8x8 cursor/arrows
#   others (#G..#O, #f..#z, #$, ##, #0..#9, #@): 12x12
ICON_WIDTHS: dict[str, int] = {
    **{f"#{c}": 16 for c in "ABCDE"},
    "#F": 24,
    **{f"#{c}": 24 for c in "PQRSTU"},
    **{f"#{c}": 8 for c in "VWXYZab"},
}


class CRV2FontMetrics:
    """Exact 12x12 VWF glyph width and ASCII->EUC-JP mapping table from ov0."""

    def __init__(
        self,
        codes: list[int],
        widths: list[int],
        punct_map: dict[int, int],
        space_width_override: int | None = None,
    ) -> None:
        self.code_to_width: dict[int, int] = dict(zip(codes, widths))
        self.punct_map = punct_map
        self.space_width_override = space_width_override
        self.char_to_code: dict[str, int] = {}
        for c in codes:
            if c == 0xA1B8:
                ch = "©"
            elif c == 0xA2AE:
                ch = "Ⅱ"
            else:
                ch = bytes([(c >> 8) & 0xFF, c & 0xFF]).decode("euc-jp")
            self.char_to_code[ch] = c

    @classmethod
    def from_rom(cls, rom_path: Path | str = DEFAULT_ROM) -> "CRV2FontMetrics":
        rom = Path(rom_path).read_bytes()
        codes = list(struct.unpack_from(f">{FONT_GLYPH_COUNT}H", rom, FONT_CHARSET_ROM))
        widths = list(rom[FONT_WIDTHS_ROM : FONT_WIDTHS_ROM + FONT_GLYPH_COUNT])
        raw_p = rom[ASCII_PUNCT_CHARS_ROM : ASCII_PUNCT_CHARS_ROM + 0x24]
        nul = raw_p.index(0)
        p_chars = raw_p[:nul]
        p_codes = struct.unpack_from(f">{len(p_chars)}H", rom, ASCII_PUNCT_CODES_ROM)
        punct_map = dict(zip(p_chars, p_codes))
        return cls(codes, widths, punct_map)

    @classmethod
    def tuned_from_rom(cls, rom_path: Path | str = DEFAULT_ROM) -> "CRV2FontMetrics":
        """Return metrics matching the Phase 5 VWF tuned English font & punctuation remaps."""
        m = cls.from_rom(rom_path)
        m.punct_map.update({
            0x27: 0xA1C7,
            0x2C: 0xA1A4,
            0x2D: 0xA1BE,
            0x60: 0xA1C6,
            0x7E: 0xA1C1,
        })
        m.code_to_width.update({
            0xA1A1: 4, 0xA1AA: 3, 0xA1A5: 3, 0xA1A7: 3,
            0xA3C9: 3, 0xA3E9: 3, 0xA3EC: 3, 0xA1C3: 3,
            0xA1C7: 3, 0xA1A4: 3, 0xA1C6: 3, 0xA1CA: 4,
            0xA1CB: 4, 0xA1A8: 4, 0xA1CE: 4, 0xA1CF: 4,
            0xA1B0: 4, 0xA1D0: 4, 0xA1D1: 4, 0xA3E6: 4,
            0xA3EA: 4, 0xA3F4: 4, 0xA1BE: 5, 0xA3B1: 5,
            0xA1D2: 5, 0xA1D3: 5, 0xA3F2: 5,
        })
        return m

    def ascii_to_euc_code(self, b: int) -> int | None:
        if (0x30 <= b <= 0x39) or (0x41 <= b <= 0x5A) or (0x61 <= b <= 0x7A):
            return b + 0xA380
        return self.punct_map.get(b)

    def char_width(self, ch: str) -> int:
        if ch == " " and self.space_width_override is not None:
            return self.space_width_override
        o = ord(ch)
        if 0x20 <= o <= 0x7E:
            code = self.ascii_to_euc_code(o)
            if code is not None and code in self.code_to_width:
                return self.code_to_width[code]
        if ch in self.char_to_code:
            return self.code_to_width[self.char_to_code[ch]]
        return 12

    def measure_line_px(self, line: str) -> int:
        total = 0
        i = 0
        n = len(line)
        while i < n:
            if line[i] == "{":
                m_rt = RICHTEXT_TAG_RE.match(line, i)
                if m_rt:
                    i = m_rt.end()
                    continue
            m = TBL_TOKEN.match(line, i)
            if m:
                i = m.end()
                continue
            if line[i] == "$":
                m_story = STORY_CODE_RE.match(line, i)
                if m_story:
                    tok = m_story.group(0)
                    # $Axx / $Bxx expand at runtime to player name (up to 6 glyphs).
                    if tok.startswith(("$A", "$B")):
                        total += 72
                    i = m_story.end()
                    continue
            if line[i] == "#" and i + 1 < n:
                tok = line[i : i + 2]
                if INLINE_ICON_RE.match(tok):
                    total += ICON_WIDTHS.get(tok, 12)
                    i += 2
                    continue
            total += self.char_width(line[i])
            i += 1
        return total

    def measure_lines_px(self, text: str) -> list[int]:
        # Split on story line/page breaks, FUN_80040e88 {br} breaks, and raw newlines.
        normalized = text.replace("{nl}", "\n").replace("{cr}", "").replace("{br}", "\n")
        parts = re.split(r"\$[PR]|\n", normalized)
        return [self.measure_line_px(p) for p in parts]

    def measure_px(self, text: str) -> int:
        widths = self.measure_lines_px(text)
        return max(widths) if widths else 0


_CACHED_TABLES: dict[Path, Table] = {}
_CACHED_METRICS: CRV2FontMetrics | None = None
_CACHED_TUNED_METRICS: CRV2FontMetrics | None = None


def load_table(path: Path | str = JP_TBL_PATH) -> Table:
    p = Path(path).resolve()
    if p not in _CACHED_TABLES:
        _CACHED_TABLES[p] = Table.load(p)
    return _CACHED_TABLES[p]


def get_metrics(rom_path: Path | str = DEFAULT_ROM) -> CRV2FontMetrics:
    global _CACHED_METRICS
    if _CACHED_METRICS is None:
        _CACHED_METRICS = CRV2FontMetrics.from_rom(rom_path)
    return _CACHED_METRICS


def get_tuned_metrics(rom_path: Path | str = DEFAULT_ROM) -> CRV2FontMetrics:
    global _CACHED_TUNED_METRICS
    if _CACHED_TUNED_METRICS is None:
        _CACHED_TUNED_METRICS = CRV2FontMetrics.tuned_from_rom(rom_path)
    return _CACHED_TUNED_METRICS


def decode_crv2(
    raw: bytes,
    table: Table | None = None,
    *,
    allow_eucjp_fallback: bool = True,
) -> str:
    """Losslessly decode raw ROM string bytes (without trailing NUL) into UTF-8 str."""
    if table is None:
        table = load_table(JP_TBL_PATH)
    out: list[str] = []
    pos = 0
    stop = len(raw)
    while pos < stop:
        matched = False
        for k in range(min(table.keylen, stop - pos), 0, -1):
            code = bytes(raw[pos : pos + k])
            if code in table.ctrl:
                name, argc = table.ctrl[code]
                args = bytes(raw[pos + k : pos + k + argc])
                pos += k + argc
                out.append(f"{{{name}:{args.hex().upper()}}}" if argc else f"{{{name}}}")
                matched = True
                break
            val = table.dec.get(code)
            if val is not None and table.enc.get(val) == code:
                out.append(val)
                pos += k
                matched = True
                break
        if matched:
            continue
        if allow_eucjp_fallback and pos + 1 < stop:
            b0, b1 = raw[pos], raw[pos + 1]
            if 0xA1 <= b0 <= 0xFE and 0xA1 <= b1 <= 0xFE:
                pair = bytes((b0, b1))
                try:
                    ch = pair.decode("euc-jp")
                    if (
                        len(ch) == 1
                        and ord(ch) >= 0x80
                        and ch not in table.enc
                        and ch.encode("euc-jp") == pair
                    ):
                        out.append(ch)
                        pos += 2
                        continue
                except UnicodeError:
                    pass
        out.append(f"[{raw[pos]:02X}]")
        pos += 1
    return "".join(out)


def encode_crv2(
    text: str,
    table: Table | None = None,
    *,
    allow_eucjp_fallback: bool = True,
) -> bytes:
    """Encode string back into exact ROM bytes."""
    if table is None:
        table = load_table(JP_TBL_PATH)
    out = bytearray()
    i = 0
    n = len(text)
    while i < n:
        m = TBL_TOKEN.match(text, i)
        if m:
            if m[3]:
                out.append(int(m[3], 16))
            else:
                if m[1] not in table.ctrl_enc:
                    raise ValueError(f"unknown control {{{m[1]}}} at {i} in {text!r}")
                code, argc = table.ctrl_enc[m[1]]
                args = bytes.fromhex(m[2] or "")
                if len(args) != argc:
                    raise ValueError(f"{{{m[1]}}} needs {argc} arg bytes at {i} in {text!r}")
                out += code + args
            i = m.end()
            continue
        matched = False
        for k in range(min(table.vallen, n - i), 0, -1):
            sub = text[i : i + k]
            if sub in table.enc:
                out += table.enc[sub]
                i += k
                matched = True
                break
        if matched:
            continue
        if allow_eucjp_fallback and ord(text[i]) >= 0x80:
            try:
                pair = text[i].encode("euc-jp")
                if len(pair) == 2 and 0xA1 <= pair[0] <= 0xFE and 0xA1 <= pair[1] <= 0xFE:
                    out += pair
                    i += 1
                    continue
            except UnicodeError:
                pass
        raise ValueError(f"unencodable {text[i]!r} at {i} in {text!r}")
    return bytes(out)


def read_richtext_bytes(buf: bytes, off: int) -> bytes:
    """Read FUN_80040e88 rich-text bytes starting at off (excluding trailing \\x00\\x00)."""
    pos = off
    stop = len(buf)
    while pos < stop:
        nul = buf.index(0, pos)
        if nul + 1 >= stop or buf[nul + 1] == 0:
            return bytes(buf[off:nul])
        pos = nul + 2
    raise ValueError(f"unterminated rich-text block at {off:#x}")


def decode_richtext(
    raw: bytes,
    table: Table | None = None,
    *,
    allow_eucjp_fallback: bool = True,
) -> str:
    """Losslessly decode FUN_80040e88 rich-text bytes (without trailing \\x00\\x00)."""
    if table is None:
        table = load_table(JP_TBL_PATH)
    out: list[str] = []
    pos = 0
    stop = len(raw)
    while pos <= stop:
        nul = raw.find(0, pos)
        if nul < 0:
            out.append(decode_crv2(raw[pos:], table, allow_eucjp_fallback=allow_eucjp_fallback))
            break
        if nul > pos:
            out.append(decode_crv2(raw[pos:nul], table, allow_eucjp_fallback=allow_eucjp_fallback))
        if nul + 1 >= stop:
            out.append("[00]")
            break
        code = raw[nul + 1]
        if code == 0x5A:
            out.append("{br}")
        elif 0x47 <= code <= 0x7E:
            out.append(f"{{col:{chr(code)}}}")
        else:
            out.append(f"{{esc:{code:02X}}}")
        pos = nul + 2
    return "".join(out)


def encode_richtext(
    text: str,
    table: Table | None = None,
    *,
    allow_eucjp_fallback: bool = True,
) -> bytes:
    """Encode FUN_80040e88 rich-text string back to exact bytes (without trailing \\x00\\x00)."""
    if table is None:
        table = load_table(JP_TBL_PATH)
    out = bytearray()
    pos = 0
    for m in RICHTEXT_TAG_RE.finditer(text):
        if m.start() > pos:
            out += encode_crv2(text[pos : m.start()], table, allow_eucjp_fallback=allow_eucjp_fallback)
        tag = m.group(0)
        if tag == "{br}":
            out += b"\x00\x5a"
        elif tag.startswith("{col:"):
            out += bytes((0, ord(tag[5])))
        else:
            out += bytes((0, int(tag[5:7], 16)))
        pos = m.end()
    if pos < len(text):
        out += encode_crv2(text[pos:], table, allow_eucjp_fallback=allow_eucjp_fallback)
    return bytes(out)


def extract_tokens(text: str) -> list[str]:
    """Return ordered list of `$...`, `#X`, and `{br}/{col:X}` tokens in text."""
    return TOKEN_RE.findall(text)


def measure_px(text: str, rom_path: Path | str = DEFAULT_ROM) -> int:
    return get_metrics(rom_path).measure_px(text)
