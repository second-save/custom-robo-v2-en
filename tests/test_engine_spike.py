"""Tests for Phase 5 engine spike, VWF font tuning, resident arena, and marker ROM."""
from __future__ import annotations

import json
import os
import re
import struct
import subprocess
import sys
import unittest
from pathlib import Path

from capstone import CS_ARCH_MIPS, CS_MODE_BIG_ENDIAN, CS_MODE_MIPS32, Cs
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import build
import check_rom
import crv2_patches
import crv2_rom
import crv2_text
import extract
import insert
import n64crc
import skill

ROM_PATH = ROOT / "rom" / "crv2.z64"
MARKER_ROM = ROOT / "work" / "qa" / "test_marker.z64"
MARKER_WRITES = ROOT / "work" / "qa" / "test_writes_marker.txt"
JP_RE = re.compile(r"[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF\u3005\uFF01-\uFF60]")

EXPECTED_BOX_KEYS = {
    "file_select_prompt",
    "story_dialogue_portrait",
    "story_dialogue_noportrait",
    "story_choice",
    "story_area_label",
    "credits_title",
    "credits_member",
    "part_name",
    "part_desc",
    "part_field",
    "stage_name",
    "stage_desc",
    "battle_opponent",
    "ov1_topic_title",
    "ov1_topic_body",
    "ov1_modal_short",
    "ov10_prompt_hint",
    "ov11_arena_name",
    "ov11_arena_desc",
    "options_label",
    "options_toggle",
    "file_tab_header",
    "menu_ui_short",
}


def _to_int(val: str | int) -> int:
    return int(val, 16) if isinstance(val, str) else int(val)


def _has_jp(text: str) -> bool:
    return bool(JP_RE.search(text))


class ResidentCodeUnitTests(unittest.TestCase):
    def test_resident_code_and_boot_stub(self) -> None:
        code, labels = crv2_patches.build_resident_code()
        self.assertEqual(len(code), crv2_patches.RESIDENT_CODE_SIZE)
        expected_labels = {
            "H_COPY_CHAR",
            "H_TYPE_STEP",
            "H_DRAW_DECODE",
            "H_STR_WIDTH_PLAIN",
            "H_DRAW_PLAIN_3D",
            "H_DRAW_PLAIN_CRED",
            "H_DRAW_PLAIN_COMMON",
        }
        self.assertTrue(expected_labels.issubset(labels.keys()))

        md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_BIG_ENDIAN)
        last_end = labels["H_DRAW_PLAIN_COMMON"] + 0x100
        span = last_end - crv2_patches.RESIDENT_ARENA_RAM
        active = code[:span].rstrip(b"\x00")
        pad = (-len(active)) & 3
        active_words = active + b"\x00" * pad
        decoded = list(md.disasm(active_words, crv2_patches.RESIDENT_ARENA_RAM))
        self.assertEqual(len(decoded) * 4, len(active_words))

        stub = crv2_patches.build_boot_stub(0x10000)
        self.assertEqual(len(stub), 40)
        stub_insns = list(md.disasm(stub, 0x80025C38))
        self.assertEqual(len(stub_insns) * 4, len(stub))

    def test_boxes_json_valid(self) -> None:
        data = json.loads((ROOT / "docs" / "re" / "boxes.json").read_text(encoding="utf-8"))
        self.assertIn("_meta", data)
        boxes = data["boxes"]
        self.assertEqual(set(boxes.keys()), EXPECTED_BOX_KEYS)
        for name, spec in boxes.items():
            self.assertIsInstance(spec["max_px"], int, name)
            self.assertGreater(spec["max_px"], 0, name)
            self.assertIsInstance(spec["max_lines"], int, name)
            self.assertGreater(spec["max_lines"], 0, name)
            mb = spec["max_bytes"]
            self.assertTrue(mb is None or (isinstance(mb, int) and mb > 0), name)
            self.assertTrue(spec["provenance"], name)


@unittest.skipUnless(ROM_PATH.is_file(), "rom/crv2.z64 not present")
class MarkerBuildTests(unittest.TestCase):
    marker_buf: bytes = b""
    overlays: list[crv2_rom.OverlayInfo] = []

    @classmethod
    def setUpClass(cls) -> None:
        if not ROM_PATH.is_file():
            return
        cls.marker_buf, _ = build.build_rom(
            ROM_PATH,
            MARKER_ROM,
            marker=True,
            writes_log=MARKER_WRITES,
        )
        cls.overlays = crv2_rom.read_overlays(cls.marker_buf)

    def test_marker_header_crc_and_base_sha1(self) -> None:
        check_rom.check(ROOT / "rom.sha1")
        buf = self.marker_buf
        self.assertEqual(len(buf), 20971520)
        self.assertEqual(buf[0x3C:0x40], b"EDJ\x20")
        c1, c2 = n64crc.compute_crc_6102(buf)
        self.assertEqual(struct.unpack_from(">II", buf, 0x10), (c1, c2))

    def test_romdiff_writes_log_clean(self) -> None:
        res = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                str(Path(skill.SCRIPTS) / "romdiff.py"),
                str(ROM_PATH),
                str(MARKER_ROM),
                "--writes",
                str(MARKER_WRITES),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertIn("identical", res.stdout)

    def test_tuned_font_rom_bytes_match_metrics(self) -> None:
        buf = self.marker_buf
        tm = crv2_text.CRV2FontMetrics.tuned_from_rom(ROM_PATH)
        codes = list(
            struct.unpack_from(f">{crv2_rom.FONT_GLYPH_COUNT}H", buf, crv2_rom.FONT_CHARSET_ROM)
        )
        code_to_idx = {c: i for i, c in enumerate(codes)}

        raw_p = buf[crv2_patches.ASCII_PUNCT_CHARS_ROM : crv2_patches.ASCII_PUNCT_CHARS_ROM + 0x24]
        p_chars = raw_p[: raw_p.index(0)]
        for ch_byte, expected_code in crv2_patches.PUNCT_REMAPS.items():
            idx = p_chars.index(ch_byte)
            actual = struct.unpack_from(">H", buf, crv2_patches.ASCII_PUNCT_CODES_ROM + idx * 2)[0]
            self.assertEqual(actual, expected_code)
            self.assertEqual(tm.ascii_to_euc_code(ch_byte), expected_code)

        for code, expected_w in crv2_patches.FONT_WIDTH_OVERRIDES.items():
            gidx = code_to_idx[code]
            actual_w = buf[crv2_rom.FONT_WIDTHS_ROM + gidx]
            self.assertEqual(actual_w, expected_w)
            self.assertEqual(tm.code_to_width[code], expected_w)

    def test_credits_arena_bounds_and_nul_padding(self) -> None:
        buf = self.marker_buf
        ptr_off = self.overlays[4].ram_to_rom(crv2_rom.CREDITS_PTR_TABLE_RAM)
        for idx in range(16):
            va = struct.unpack_from(">I", buf, ptr_off + idx * 4)[0]
            self.assertGreaterEqual(va, crv2_patches.RESIDENT_STR_RAM_START, idx)
            self.assertLess(va, crv2_patches.RESIDENT_STR_RAM_END, idx)
            pos = 0x1000000 + (va - crv2_patches.RESIDENT_ARENA_RAM)
            title_end = buf.index(0, pos)
            pos = title_end + 1
            while buf[pos] != 0:
                pos = buf.index(0, pos) + 1
            self.assertEqual(buf[pos : pos + 3], b"\x00\x00\x00", f"slide {idx} missing NUL pad")

    def test_marker_zero_unintended_jp(self) -> None:
        buf = self.marker_buf
        en_tbl = crv2_text.load_table(crv2_text.EN_TBL_PATH)
        jp_tbl = crv2_text.load_table(crv2_text.JP_TBL_PATH)

        def read_zstr_at_va(va: int, richtext: bool) -> str:
            off = 0x1000000 + (va - crv2_patches.RESIDENT_ARENA_RAM)
            end = buf.index(b"\x00\x00" if richtext else b"\x00", off)
            raw = buf[off:end]
            return (
                crv2_text.decode_richtext(raw, en_tbl)
                if richtext
                else crv2_text.decode_crv2(raw, en_tbl)
            )

        def read_site_str(
            off: int,
            cap: int,
            ptr_sites: list,
            text_refs: list,
            richtext: bool = False,
        ) -> str:
            va = None
            if ptr_sites:
                ps = ptr_sites[0]
                poff = _to_int(ps["rom_off"] if isinstance(ps, dict) else ps)
                va = struct.unpack_from(">I", buf, poff)[0]
            elif text_refs:
                tref = text_refs[0]
                hi = struct.unpack_from(">H", buf, _to_int(tref["hi_rom"]) + 2)[0]
                lo = struct.unpack_from(">h", buf, _to_int(tref["lo_rom"]) + 2)[0]
                va = (hi << 16) + lo
            if va is not None and va >= crv2_patches.RESIDENT_ARENA_RAM:
                return read_zstr_at_va(va, richtext)
            raw = buf[off : off + cap]
            term = b"\x00\x00" if richtext else b"\x00"
            end = raw.find(term)
            if end != -1:
                raw = raw[:end]
            return (
                crv2_text.decode_richtext(raw, en_tbl)
                if richtext
                else crv2_text.decode_crv2(raw, en_tbl)
            )

        misses: list[tuple[object, ...]] = []

        for ov_idx in range(13):
            rows = json.loads((ROOT / "text" / "overlays" / f"ov{ov_idx:02d}.json").read_text(encoding="utf-8"))
            for r in rows:
                if r.get("dev_only") or r["id"] in insert.NAME_ENTRY_GRID_IDS:
                    continue
                s = read_site_str(
                    _to_int(r["rom_off"]),
                    r["slot_cap"],
                    r["ptr_sites"],
                    r["text_refs"],
                    r["format"] == "richtext",
                )
                if _has_jp(s):
                    misses.append(("overlay", r["id"], s))

        for p in json.loads((ROOT / "text" / "parts.json").read_text(encoding="utf-8")):
            for site in p["sync_sites"]:
                s = read_site_str(
                    _to_int(site["rom_off"]),
                    site["slot_cap"],
                    site.get("ptr_sites", []),
                    site.get("text_refs", []),
                )
                if _has_jp(s):
                    misses.append(("part", p["id"], site["source"], s))
            for fld in p["fields"]:
                s = read_site_str(_to_int(fld["rom_off"]), fld["slot_cap"], [fld["ptr_site"]], [], True)
                if _has_jp(s):
                    misses.append(("part_field", p["id"], fld["field"], s))

        for st in json.loads((ROOT / "text" / "stages.json").read_text(encoding="utf-8")):
            for site in st["sync_sites"]:
                s = read_site_str(
                    _to_int(site["rom_off"]),
                    site["slot_cap"],
                    site.get("ptr_sites", []),
                    site.get("text_refs", []),
                )
                if _has_jp(s):
                    misses.append(("stage", st["id"], site["source"], s))
            if st.get("desc"):
                d = st["desc"]
                s = read_site_str(_to_int(d["rom_off"]), d["slot_cap"], [d["ptr_site"]], [], True)
                if _has_jp(s):
                    misses.append(("stage_desc", st["id"], s))

        for bt in json.loads((ROOT / "text" / "battles.json").read_text(encoding="utf-8")):
            off = _to_int(bt["rom_off"])
            raw = buf[off : off + bt["slot_cap"]].split(b"\x00", 1)[0]
            s = crv2_text.decode_crv2(raw, en_tbl)
            if _has_jp(s):
                misses.append(("battle", bt["id"], s))

        ptr_off = self.overlays[4].ram_to_rom(crv2_rom.CREDITS_PTR_TABLE_RAM)
        for idx in range(16):
            va = struct.unpack_from(">I", buf, ptr_off + idx * 4)[0]
            pos = 0x1000000 + (va - crv2_patches.RESIDENT_ARENA_RAM)
            title_end = buf.index(0, pos)
            if _has_jp(crv2_text.decode_crv2(buf[pos:title_end], en_tbl)):
                misses.append(("credits", idx, "title"))
            pos = title_end + 1
            while buf[pos] != 0:
                end = buf.index(0, pos)
                if _has_jp(crv2_text.decode_crv2(buf[pos:end], en_tbl)):
                    misses.append(("credits", idx, "member"))
                pos = end + 1

        orig_bytes = ROM_PATH.read_bytes()
        orig_ovs = crv2_rom.read_overlays(orig_bytes)
        arena_names = {
            r["jp"]
            for r in json.loads((ROOT / "text" / "overlays" / "ov11.json").read_text(encoding="utf-8"))
            if r["sync_group"] == "ov11_arenas"
        }
        story_blks, _ = crv2_rom.unpack_archive(buf, crv2_rom.ARCHIVES["ov4_story_scripts"], self.overlays, decompress=True)
        orig_blks, _ = crv2_rom.unpack_archive(orig_bytes, crv2_rom.ARCHIVES["ov4_story_scripts"], orig_ovs, decompress=True)
        for bi, (blk, oblk) in enumerate(zip(story_blks, orig_blks)):
            total_sz, _, _, sp_off, _ = struct.unpack_from(">IHHII", blk, 0)
            pool = blk[sp_off:total_sz]
            osz, _, _, osp_off, _ = struct.unpack_from(">IHHII", oblk, 0)
            opool = oblk[osp_off:osz]
            sites = insert._collect_story_ref_sites(blk)
            osites = insert._collect_story_ref_sites(oblk)
            for (foff, new_off, tag), (_, old_off, _) in zip(sites, osites):
                raw = pool[new_off:].split(b"\x00", 1)[0]
                oraw = opool[old_off:].split(b"\x00", 1)[0]
                s = crv2_text.decode_crv2(raw, en_tbl)
                orig_jp = crv2_text.decode_crv2(oraw, jp_tbl)
                if not s:
                    continue
                if tag in extract.STORY_DISPLAY_OPS or tag in extract.STORY_TOPIC_OPS or (
                    tag in extract.STORY_ARENA_OPS and orig_jp in arena_names
                ):
                    if _has_jp(s):
                        misses.append((f"story_{tag}", bi, hex(foff), s))

        self.assertEqual(misses, [])

    def test_no_portrait_key_untouched(self) -> None:
        """The game compares the speaker's portrait name with these; a translated copy leaves the wrong face up."""
        orig, built = ROM_PATH.read_bytes(), MARKER_ROM.read_bytes()
        ov4 = crv2_rom.read_overlays(orig)[4]
        for va in (0x80178E2C, 0x80179748, 0x80179750):
            off = ov4.ram_to_rom(va)
            self.assertEqual(built[off : off + 5], orig[off : off + 5], hex(va))
            self.assertEqual(orig[off : off + 5], "なし".encode("euc_jp") + b"\0", hex(va))
        # 0x8013F5E8 loads the first key: the instruction must still point at it
        ref = ov4.ram_to_rom(0x8013F5E8)
        self.assertEqual(built[ref : ref + 8], orig[ref : ref + 8])

    def test_part_info_finds_every_part(self) -> None:
        """Part Info looks a part up by name, and adds ratings to a two-byte "０": a miss shows ???, a "0" freezes the game."""
        parts = json.loads((ROOT / "text" / "parts.json").read_text(encoding="utf-8"))
        own = [int(p["sync_sites"][0]["rom_off"], 16) for p in parts]
        names, keys = [], []
        for rom in (ROM_PATH.read_bytes(), MARKER_ROM.read_bytes()):
            ov10 = crv2_rom.read_overlays(rom)[10]
            cstr = lambda o: rom[o : rom.index(0, o)]
            names.append([cstr(o) for o in own])
            keys.append([cstr(ov10.ram_to_rom(struct.unpack_from(">I", rom, ov10.ram_to_rom(0x801B4F90) + i * 36)[0]))
                         if struct.unpack_from(">I", rom, ov10.ram_to_rom(0x801B4F90) + i * 36)[0] < ov10.bss_start else None
                         for i in range(226)])
            self.assertEqual(cstr(ov10.ram_to_rom(0x801C4FE0)), "０".encode("euc_jp"))
        for i, (jp, en) in enumerate(zip(*keys)):
            if en is not None:  # None: moved to the resident arena, checked by the insert tests
                self.assertIn(en, {names[1][k] for k, n in enumerate(names[0]) if n == jp}, f"row {i}")

    @unittest.skipIf(os.environ.get("CRV2_SKIP_EMU") == "1", "CRV2_SKIP_EMU=1 set")
    def test_cold_boot_marker_warp_scenes(self) -> None:
        emu_out = ROOT / "work" / "qa" / "test_marker_emu"
        scenes = ["boot_title", "story_dialogue", "credits_slide0", "vs_stage_select"]
        res = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                str(ROOT / "tools" / "debug" / "warp.py"),
                "run",
                ",".join(scenes),
                "--rom",
                str(MARKER_ROM),
                "--out",
                str(emu_out),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        for sc in scenes:
            png = emu_out / f"{sc}.png"
            self.assertTrue(png.is_file(), f"Missing screenshot {png}")
            with Image.open(png) as img:
                cols = img.convert("RGB").getcolors(maxcolors=64)
                n_cols = 65 if cols is None else len(cols)
                self.assertGreaterEqual(n_cols, 16, f"Flat screenshot {png}")


if __name__ == "__main__":
    unittest.main()
