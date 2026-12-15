"""Lossless round-trip verification tests for Phase 4 text and graphics extraction."""
from __future__ import annotations

import hashlib
import json
import struct
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import crv2_gfx
import crv2_rom
import crv2_text
import tbl

ROM_PATH = ROOT / "rom" / "crv2.z64"
TEXT_DIR = ROOT / "text"
GFX_DIR = ROOT / "gfx"


class TestRoundtrip(unittest.TestCase):
    rom: bytes
    overlays: list[crv2_rom.OverlayInfo]
    summary: dict

    @classmethod
    def setUpClass(cls) -> None:
        cls.rom = ROM_PATH.read_bytes()
        cls.overlays = crv2_rom.read_overlays(cls.rom)
        cls.summary = json.loads((TEXT_DIR / "summary.json").read_text(encoding="utf-8"))

    def _assert_cstr_at(self, rom_off: int, slot_cap: int, expected: bytes, label: str) -> None:
        n = len(expected)
        self.assertLessEqual(n + 1, slot_cap, f"{label}: encoded len {n}+1 > slot_cap {slot_cap}")
        self.assertEqual(
            self.rom[rom_off : rom_off + n + 1],
            expected + b"\x00",
            f"{label}: raw ROM mismatch at 0x{rom_off:06X}",
        )

    def _assert_richtext_at(self, rom_off: int, slot_cap: int, expected: bytes, label: str) -> None:
        n = len(expected)
        self.assertLessEqual(n + 2, slot_cap, f"{label}: richtext len {n}+2 > slot_cap {slot_cap}")
        self.assertEqual(
            self.rom[rom_off : rom_off + n + 2],
            expected + b"\x00\x00",
            f"{label}: raw ROM richtext mismatch at 0x{rom_off:06X}",
        )

    def _assert_refs(self, ram_addr: int, ptr_sites: list[str], text_refs: list[dict], label: str) -> None:
        for phex in ptr_sites:
            poff = int(phex, 16)
            got = struct.unpack_from(">I", self.rom, poff)[0]
            self.assertEqual(got, ram_addr, f"{label}: ptr_site 0x{poff:06X} -> 0x{got:08X} != 0x{ram_addr:08X}")
        for r in text_refs:
            hi_w = struct.unpack_from(">I", self.rom, r["hi_rom"])[0]
            lo_w = struct.unpack_from(">I", self.rom, r["lo_rom"])[0]
            self.assertEqual(hi_w >> 26, 0x0F, f"{label}: hi_rom 0x{r['hi_rom']:X} is not LUI")
            hi = (hi_w & 0xFFFF) << 16
            lo = lo_w & 0xFFFF
            if r["mode"] == "ADDIU":
                simm = lo - 0x10000 if (lo & 0x8000) else lo
                got = (hi + simm) & 0xFFFFFFFF
            elif r["mode"] == "ORI":
                got = (hi | lo) & 0xFFFFFFFF
            else:
                self.fail(f"{label}: unknown text_ref mode {r['mode']}")
            self.assertEqual(got, ram_addr, f"{label}: lui/lo pair at 0x{r['lo_rom']:X} -> 0x{got:08X} != 0x{ram_addr:08X}")

    def test_01_font_table_bijection(self) -> None:
        jp_tbl = tbl.Table.load(crv2_text.JP_TBL_PATH)
        en_tbl = tbl.Table.load(crv2_text.EN_TBL_PATH)
        self.assertEqual(jp_tbl.dec.get(b"\xA1\xB8"), "©")
        self.assertEqual(jp_tbl.dec.get(b"\xA2\xAE"), "Ⅱ")
        self.assertGreaterEqual(len(en_tbl.dec), 100)

        codes = struct.unpack_from(f">{crv2_rom.FONT_GLYPH_COUNT}H", self.rom, crv2_rom.FONT_CHARSET_ROM)
        seen_chars: set[str] = set()
        for idx, code in enumerate(codes):
            raw = struct.pack(">H", code)
            self.assertIn(raw, jp_tbl.dec, f"Font glyph[{idx}] 0x{code:04X} missing from tbl/jp.tbl")
            ch = jp_tbl.dec[raw]
            self.assertFalse(ch.startswith("["), f"Font glyph[{idx}] 0x{code:04X} mapped to placeholder {ch}")
            self.assertNotIn(ch, seen_chars, f"Duplicate character {ch!r} in tbl/jp.tbl at glyph[{idx}]")
            seen_chars.add(ch)
        self.assertEqual(len(seen_chars), crv2_rom.FONT_GLYPH_COUNT)

    def test_02_story_scripts_roundtrip(self) -> None:
        blocks, _ = crv2_rom.unpack_archive(
            self.rom, crv2_rom.ARCHIVES["ov4_story_scripts"], self.overlays, decompress=True
        )
        self.assertEqual(len(blocks), 80)

        internal_doc = json.loads((TEXT_DIR / "internal_keys.json").read_text(encoding="utf-8"))
        internal_story = internal_doc["entries"]["story_pool"]
        internal_by_ch: dict[int, set[int]] = {i: set() for i in range(80)}
        for item in internal_story:
            cid = item["id"]  # chXX_YYYYY
            ch_idx = int(cid[2:4])
            pos = int(cid.split("_")[1], 16)
            internal_by_ch[ch_idx].add(pos)

        total_seen = 0
        for bi, blk in enumerate(blocks):
            total_sz, _, _, sp_off, _ = struct.unpack_from(">IHHII", blk, 0)
            pool = blk[sp_off:total_sz]
            ch_rows = json.loads((TEXT_DIR / "story" / f"ch_{bi:02d}.json").read_text(encoding="utf-8"))
            ch_by_pos = {int(r["pool_off"]): r for r in ch_rows}
            int_offs = internal_by_ch[bi]

            self.assertTrue(
                set(ch_by_pos).isdisjoint(int_offs),
                f"ch_{bi:02d}: overlap between display and internal_keys",
            )

            expected_offs: set[int] = set()
            pos = 0
            while pos < len(pool):
                nul = pool.index(0, pos)
                expected_offs.add(pos)
                if pos in ch_by_pos:
                    row = ch_by_pos[pos]
                    enc = crv2_text.encode_crv2(row["jp"])
                    self.assertEqual(enc, pool[pos:nul], f"{row['id']}: re-encoded bytes differ")
                    self.assertEqual(len(enc), row["raw_len"])
                pos = nul + 1

            total_seen += len(expected_offs)
            self.assertEqual(
                set(ch_by_pos) | int_offs,
                expected_offs,
                f"ch_{bi:02d}: offset coverage mismatch",
            )

        self.assertEqual(total_seen, 18168)
        self.assertEqual(self.summary["story"]["total_pool_strings"], 18168)

    def test_03_credits_roundtrip(self) -> None:
        credits_rows = json.loads((TEXT_DIR / "credits.json").read_text(encoding="utf-8"))
        self.assertEqual(len(credits_rows), 84)
        self.assertEqual(self.summary["credits"]["lines"], 84)
        for row in credits_rows:
            rom_off = int(row["rom_off"], 16)
            self.assertGreaterEqual(rom_off, crv2_rom.CREDITS_STRINGS_ROM_START)
            self.assertLess(rom_off, crv2_rom.CREDITS_STRINGS_ROM_END)
            enc = crv2_text.encode_crv2(row["jp"])
            self._assert_cstr_at(rom_off, row["slot_cap"] + 1, enc, row["id"])

    def test_04_parts_stages_battles_roundtrip(self) -> None:
        parts = json.loads((TEXT_DIR / "parts.json").read_text(encoding="utf-8"))
        self.assertEqual(len(parts), 231)
        for p in parts:
            name_enc = crv2_text.encode_crv2(p["jp"])
            for site in p["sync_sites"]:
                self._assert_cstr_at(int(site["rom_off"], 16), site["slot_cap"], name_enc, f"{p['id']}@{site['source']}")
                if "ram_addr" in site:
                    self._assert_refs(
                        int(site["ram_addr"], 16),
                        site.get("ptr_sites", []),
                        site.get("text_refs", []),
                        f"{p['id']}@{site['source']}",
                    )
            for fld in p["fields"]:
                rt_enc = crv2_text.encode_richtext(fld["jp"])
                self._assert_richtext_at(int(fld["rom_off"], 16), fld["slot_cap"], rt_enc, f"{p['id']}.{fld['field']}")
                self._assert_refs(int(fld["ram_addr"], 16), [fld["ptr_site"]], [], f"{p['id']}.{fld['field']}")

        stages = json.loads((TEXT_DIR / "stages.json").read_text(encoding="utf-8"))
        self.assertEqual(len(stages), 52)
        for st in stages:
            st_enc = crv2_text.encode_crv2(st["jp"])
            for site in st["sync_sites"]:
                self._assert_cstr_at(int(site["rom_off"], 16), site["slot_cap"], st_enc, f"{st['id']}@{site['source']}")
                if "ram_addr" in site:
                    self._assert_refs(
                        int(site["ram_addr"], 16),
                        site.get("ptr_sites", []),
                        site.get("text_refs", []),
                        f"{st['id']}@{site['source']}",
                    )
            desc = st["desc"]
            desc_enc = crv2_text.encode_richtext(desc["jp"])
            self._assert_richtext_at(int(desc["rom_off"], 16), desc["slot_cap"], desc_enc, f"{st['id']}.desc")
            self._assert_refs(int(desc["ram_addr"], 16), [desc["ptr_site"]], [], f"{st['id']}.desc")

        battles = json.loads((TEXT_DIR / "battles.json").read_text(encoding="utf-8"))
        self.assertEqual(len(battles), 385)
        for bt in battles:
            opp_enc = crv2_text.encode_crv2(bt["jp"])
            self._assert_cstr_at(int(bt["rom_off"], 16), bt["slot_cap"], opp_enc, bt["id"])

    def test_05_overlays_roundtrip_and_filtering(self) -> None:
        all_jps: dict[int, list[str]] = {}
        for ov_idx in range(13):
            rows = json.loads((TEXT_DIR / "overlays" / f"ov{ov_idx:02d}.json").read_text(encoding="utf-8"))
            all_jps[ov_idx] = [r["jp"] for r in rows]
            for r in rows:
                rom_off = int(r["rom_off"], 16)
                ram_addr = int(r["ram_addr"], 16)
                if r["format"] == "richtext":
                    enc = crv2_text.encode_richtext(r["jp"])
                    self._assert_richtext_at(rom_off, r["slot_cap"], enc, r["id"])
                else:
                    self.assertEqual(r["format"], "cstr", f"{r['id']}: unexpected format {r['format']}")
                    enc = crv2_text.encode_crv2(r["jp"])
                    self._assert_cstr_at(rom_off, r["slot_cap"], enc, r["id"])
                self._assert_refs(ram_addr, r["ptr_sites"], r["text_refs"], r["id"])

        for empty_ov in (2, 8, 9, 12):
            self.assertEqual(len(all_jps[empty_ov]), 0, f"ov{empty_ov:02d} should have 0 display strings")
        self.assertEqual(len(all_jps[5]), 1)
        self.assertEqual(len(all_jps[6]), 1)
        self.assertEqual(len(all_jps[7]), 14)

        ov11_rows = json.loads((TEXT_DIR / "overlays" / "ov11.json").read_text(encoding="utf-8"))
        self.assertEqual(sum(1 for r in ov11_rows if r["format"] == "richtext"), 35)

        for req in ("「%s」のデータを入手！", "%s型"):
            self.assertIn(req, all_jps[10], f"ov10 missing player string {req}")
        for req in ("バトル %d", "=%7d点"):
            self.assertIn(req, all_jps[4], f"ov04 missing player string {req}")
        self.assertFalse(any("{esc:" in j or "[B9]" in j for j in all_jps[10]))

        flat_jps = [j for jps in all_jps.values() for j in jps]
        for forbid in ("道場街１", "ＮＬ１＿１", "決定ボタン音"):
            self.assertNotIn(forbid, flat_jps, f"Internal key {forbid} leaked into overlays")
        self.assertFalse(any("うかきくけこ" in j for j in all_jps[0]), "ov0 dakuten table leaked")

    def test_07_empty_strings_stay_empty(self) -> None:
        """Empty strings sit in other strings' padding; a longer English text over one made "Mansion of Monkeys" show as "ys"."""
        built = (ROOT / "build" / "crv2_en.z64")
        if not built.is_file():
            self.skipTest("no English build")
        en = built.read_bytes()
        for ov in self.overlays:
            for off in range(ov.rom_start + ov.data_start - ov.text_start, ov.rom_end - 3, 4):
                ptr = struct.unpack_from(">I", self.rom, off)[0]
                if not ov.data_start < ptr < ov.bss_start or self.rom[off : off + 4] != en[off : off + 4]:
                    continue
                at = ov.ram_to_rom(ptr)
                if self.rom[at - 1 : at + 2] == b"\0\0\0":  # two zeros from here on: not a colour code
                    self.assertEqual(en[at], 0, f"ov{ov.index:02d} 0x{ptr:08X}: {en[at - 12 : at + 8]}")

    def test_06_gfx_roundtrip(self) -> None:
        manifest = json.loads((GFX_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest), 27)

        unpacked = {
            "ov0_ui_gfx": crv2_rom.unpack_archive(self.rom, crv2_rom.ARCHIVES["ov0_ui_gfx"], self.overlays, decompress=True)[0],
            "ov4_field_tex": crv2_rom.unpack_archive(self.rom, crv2_rom.ARCHIVES["ov4_field_tex"], self.overlays, decompress=True)[0],
        }
        unpacked["ov6_stage_tex"], spans = crv2_rom.unpack_stage_tex(self.rom)
        self.assertEqual((len(spans), sum(spans[-1])), (208, crv2_rom.STAGE_TEX_ROM[1]))
        for entry in manifest:
            png_path = ROOT / entry["orig_png"]
            self.assertTrue(png_path.is_file(), f"Missing PNG {png_path}")
            with Image.open(png_path) as im:
                if entry["format"] == "ci8_tlut":
                    re_raw = crv2_gfx.encode_ci8_tlut(im, entry)
                elif entry["format"] == "ci4_tlut":
                    re_raw = crv2_gfx.encode_ci4_tlut(im, entry)
                elif entry["format"] == "rgba16_hdr":
                    re_raw = crv2_gfx.encode_rgba16_hdr(im, entry)
                else:
                    self.fail(f"{entry['id']}: unknown gfx format {entry['format']}")
            self.assertEqual(len(re_raw), entry["decomp_len"], f"{entry['id']}: decomp_len mismatch")
            sha1 = hashlib.sha1(re_raw).hexdigest()
            self.assertEqual(sha1, entry["orig_sha1"], f"{entry['id']}: orig_sha1 mismatch")
            self.assertEqual(
                re_raw,
                unpacked[entry["archive"]][entry["index"]],
                f"{entry['id']}: archive block byte mismatch",
            )


if __name__ == "__main__":
    unittest.main()
