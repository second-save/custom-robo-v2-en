"""Shared ROM layout, overlay table, LZSS archive unpack/repack, and write-logging helpers."""
from __future__ import annotations

import struct
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import crv2_lz

BASE_ROM_SIZE = 0x1000000  # 16 MiB
OVERLAY_TABLE_ROM = 0x04A210
OVERLAY_COUNT = 13

FONT_BITMAPS_ROM = 0x14B420
FONT_CHARSET_ROM = 0x03EE40  # RAM 0x80063A40 in ov0
FONT_WIDTHS_ROM = 0x03FB50   # RAM 0x80064750 in ov0
FONT_GLYPH_COUNT = 1672

FREE_TAIL_START = 0xFAD5F0
FREE_TAIL_END = 0x1000000

CREDITS_PTR_TABLE_RAM = 0x80178880  # in ov4
CREDITS_PTR_COUNT = 17  # 16 slides + 1 empty sentinel
CREDITS_STRINGS_ROM_START = 0x0B1060
CREDITS_STRINGS_ROM_END = 0x0B143D

BATTLE_CONFIGS_ROM = 0x980340
BATTLE_CONFIG_STRIDE = 0x238
BATTLE_CONFIG_COUNT = 385

DEMO_BATTLES_ROM = 0x9B5980
DEMO_BATTLES_STRIDE = 0x280
DEMO_BATTLES_COUNT = 5

PARTS_TABLES = (
    ("robo", 0x3FAE70, 0x10C, 66),
    ("gun",  0x414E10, 0x13E, 47),
    ("bomb", 0x418880, 0x10C, 45),
    ("pod",  0x41B7A0, 0x118, 49),
    ("legs", 0x41ED40, 0x06E, 24),
)
ROBO_ANIM_KEYS_ROM = 0x3FF390
ROBO_ANIM_KEYS_STRIDE = 0x540
ROBO_ANIM_KEYS_COUNT = 66


@dataclass(frozen=True)
class OverlayInfo:
    index: int
    rom_start: int
    rom_end: int
    text_start: int
    data_start: int
    bss_start: int
    bss_end: int

    @property
    def text_end(self) -> int:
        return self.data_start

    @property
    def data_end(self) -> int:
        return self.bss_start

    @property
    def data_rom_start(self) -> int:
        return self.rom_start + (self.data_start - self.text_start)

    def ram_to_rom(self, ram_addr: int) -> int:
        ram_addr &= 0xFFFFFFFF
        rom_off = self.rom_start + (ram_addr - self.text_start)
        if not (self.rom_start <= rom_off < self.rom_end):
            raise ValueError(f"RAM 0x{ram_addr:08X} outside ov{self.index} ROM bounds")
        return rom_off

    def rom_to_ram(self, rom_off: int) -> int:
        if not (self.rom_start <= rom_off < self.rom_end):
            raise ValueError(f"ROM 0x{rom_off:06X} outside ov{self.index}")
        return self.text_start + (rom_off - self.rom_start)


@dataclass(frozen=True)
class ArchiveSpec:
    name: str
    data_base_rom: int
    orig_end_rom: int
    table_overlay: int
    table_ram: int
    count: int
    has_count_word: bool

    @property
    def orig_span(self) -> int:
        return self.orig_end_rom - self.data_base_rom


ARCHIVES: dict[str, ArchiveSpec] = {
    "ov4_story_scripts": ArchiveSpec(
        name="ov4_story_scripts",
        data_base_rom=0x44B8B0,
        orig_end_rom=0x55FFBC,
        table_overlay=4,
        table_ram=0x80156DC0,  # [count=80, off0..off79]
        count=80,
        has_count_word=True,
    ),
    "ov0_ui_gfx": ArchiveSpec(
        name="ov0_ui_gfx",
        data_base_rom=0x8D7300,
        orig_end_rom=0x92CF3C,
        table_overlay=0,
        table_ram=0x8006EC90,  # [off0..off92]
        count=93,
        has_count_word=False,
    ),
    "ov4_field_tex": ArchiveSpec(
        name="ov4_field_tex",
        data_base_rom=0x62EAA0,
        orig_end_rom=0x673CA0,
        table_overlay=4,
        table_ram=0x8015A8BC,  # [off0..off289] (count word 0x122 precedes at 0x8015A8B8)
        count=290,
        has_count_word=False,
    ),
}


def read_overlays(rom: bytes | bytearray | memoryview) -> list[OverlayInfo]:
    out = []
    for i in range(OVERLAY_COUNT):
        v = struct.unpack_from(">9I", rom, OVERLAY_TABLE_ROM + i * 36)
        out.append(OverlayInfo(
            index=i,
            rom_start=v[0],
            rom_end=v[1],
            text_start=v[2],
            data_start=v[4],
            bss_start=v[6],
            bss_end=v[8],
        ))
    return out


def unpack_archive(
    rom: bytes | bytearray | memoryview,
    spec: ArchiveSpec,
    overlays: list[OverlayInfo] | None = None,
    decompress: bool = False,
) -> tuple[list[bytes], list[int]]:
    """Return (blocks, rel_offsets). If decompress=False, returns exact raw compressed blocks."""
    if overlays is None:
        overlays = read_overlays(rom)
    ov = overlays[spec.table_overlay]
    tbl_rom = ov.ram_to_rom(spec.table_ram)
    if spec.has_count_word:
        cnt = struct.unpack_from(">I", rom, tbl_rom)[0]
        if cnt != spec.count:
            raise ValueError(f"{spec.name}: expected count {spec.count}, got {cnt}")
        off_rom = tbl_rom + 4
    else:
        off_rom = tbl_rom
    rel_offs = list(struct.unpack_from(f">{spec.count}I", rom, off_rom))
    blocks: list[bytes] = []
    for i, rel in enumerate(rel_offs):
        pos = spec.data_base_rom + rel
        w0 = struct.unpack_from(">I", rom, pos)[0]
        span = w0
        if i + 1 < spec.count and rel_offs[i + 1] > rel:
            next_span = rel_offs[i + 1] - rel
            if next_span >= w0:
                span = next_span
        if decompress:
            blocks.append(crv2_lz.decompress(rom[pos : pos + span]))
        else:
            blocks.append(bytes(rom[pos : pos + span]))
    return blocks, rel_offs


STAGE_TEX_ROM = (0x1A6230, 0x1E8C88)  # "ov6_stage_tex": chained blocks; the compressed stage models hold their offsets


def unpack_stage_tex(rom: bytes) -> tuple[list[bytes], list[tuple[int, int]]]:
    """Return (decompressed blocks, [(ROM offset, size)])."""
    blocks, spans = [], []
    pos, end = STAGE_TEX_ROM
    while pos < end:
        size = struct.unpack_from(">I", rom, pos)[0]
        blocks.append(crv2_lz.decompress(rom[pos : pos + size]))
        spans.append((pos, size))
        pos += size
    return blocks, spans


class RomWriter:
    """Tracks every ROM modification against clean original bytes for romdiff.py auditing."""

    def __init__(self, orig_rom: bytes) -> None:
        self.orig = orig_rom
        self.buf = bytearray(orig_rom)
        self.writes: list[str] = []

    def assert_orig(self, off: int, expected: bytes) -> None:
        got = self.orig[off : off + len(expected)]
        if got != expected:
            raise AssertionError(
                f"ROM base mismatch at 0x{off:X}: expected {expected.hex()}, got {got.hex()}"
            )

    def ensure_size(self, min_size: int) -> None:
        if len(self.buf) < min_size:
            self.buf.extend(b"\xFF" * (min_size - len(self.buf)))

    def put(self, off: int, data: bytes, reason: str) -> None:
        if off < 0:
            raise ValueError(f"Negative write offset {off}")
        self.ensure_size(off + len(data))
        orig_slice = self.orig[off : off + len(data)]
        if len(orig_slice) < len(data):
            orig_slice = orig_slice + b"\xFF" * (len(data) - len(orig_slice))
        self.writes.append(f"{off:X} {orig_slice.hex()} {data.hex()} {reason}")
        self.buf[off : off + len(data)] = data

    def write_log(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(self.writes) + ("\n" if self.writes else ""), encoding="utf-8", newline="\n")


def repack_archive(
    blocks: list[bytes],
    compress: bool = False,
) -> tuple[bytes, list[int]]:
    """Pack blocks cleanly back-to-back, returning (payload_bytes, relative_offsets).

    If compress=True, each uncompressed block is LZSS-compressed via crv2_lz.compress().
    """
    payload = bytearray()
    rel_offs: list[int] = []
    for blk in blocks:
        packed = crv2_lz.compress(blk) if compress else blk
        if len(packed) % 4 != 0:
            raise ValueError(f"Archive block length {len(packed)} is not 4-byte aligned")
        rel_offs.append(len(payload))
        payload.extend(packed)
    return bytes(payload), rel_offs


def write_archive(
    writer: RomWriter,
    spec: ArchiveSpec,
    payload: bytes,
    rel_offs: list[int],
    overlays: list[OverlayInfo],
    allow_overflow_at: int | None = None,
) -> tuple[int, int]:
    """Write repacked archive payload and update its overlay offset table.

    Returns (data_rom_start, data_rom_end).
    """
    if len(rel_offs) != spec.count:
        raise ValueError(f"{spec.name}: expected {spec.count} offsets, got {len(rel_offs)}")
    ov = overlays[spec.table_overlay]
    tbl_rom = ov.ram_to_rom(spec.table_ram)
    off_rom = tbl_rom + (4 if spec.has_count_word else 0)

    if len(payload) <= spec.orig_span:
        writer.put(spec.data_base_rom, payload, f"{spec.name}_data")
        if len(payload) < spec.orig_span:
            pad_len = spec.orig_span - len(payload)
            writer.put(spec.data_base_rom + len(payload), b"\xFF" * pad_len, f"{spec.name}_pad")
        tbl_bytes = struct.pack(f">{spec.count}I", *rel_offs)
        writer.put(off_rom, tbl_bytes, f"{spec.name}_table")
        return spec.data_base_rom, spec.data_base_rom + len(payload)

    if allow_overflow_at is None:
        raise ValueError(
            f"{spec.name} overflowed vanilla span ({len(payload)} > {spec.orig_span}) with no overflow target"
        )
    # All 3 loaders add offset to spec.data_base_rom (32-bit unsigned) -> store shifted offsets
    if allow_overflow_at < spec.data_base_rom:
        raise ValueError(f"Overflow target 0x{allow_overflow_at:X} < base 0x{spec.data_base_rom:X}")
    delta = allow_overflow_at - spec.data_base_rom
    shifted = [r + delta for r in rel_offs]
    writer.put(allow_overflow_at, payload, f"{spec.name}_overflow_data")
    writer.put(off_rom, struct.pack(f">{spec.count}I", *shifted), f"{spec.name}_overflow_table")
    return allow_overflow_at, allow_overflow_at + len(payload)

