"""Extract all text-bearing UI and field graphics to gfx/orig/ + gfx/manifest.json."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import crv2_gfx
import crv2_rom

ROM_PATH = ROOT / "rom" / "crv2.z64"
GFX_ORIG_DIR = ROOT / "gfx" / "orig"
MANIFEST_PATH = ROOT / "gfx" / "manifest.json"

ASSETS: list[tuple[str, str, int, str, int, int, str]] = [
    ("ui_008_title_bg", "ov0_ui_gfx", 8, "ci8_tlut", 320, 240, "Title BG with Custom Robo V2 logo & copyright"),
    ("ui_009_title_v_emblem", "ov0_ui_gfx", 9, "ci8_tlut", 256, 130, "Title V-emblem / logo backplate"),
    ("ui_010_title_customrobo", "ov0_ui_gfx", 10, "ci8_tlut", 192, 96, "Extruded Custom Robo title blocks"),
    ("ui_011_title_bevels", "ov0_ui_gfx", 11, "ci8_tlut", 160, 64, "Extruded title bevels"),
    ("ui_012_title_v2", "ov0_ui_gfx", 12, "ci8_tlut", 192, 32, "Metallic V2 bevels"),
    ("ui_013_mode_story", "ov0_ui_gfx", 13, "ci8_tlut", 128, 32, "Mode Select: Story (シナリオ)"),
    ("ui_014_mode_vs", "ov0_ui_gfx", 14, "ci8_tlut", 128, 32, "Mode Select: VS Battle (ＶＳバトル)"),
    ("ui_015_mode_2on2", "ov0_ui_gfx", 15, "ci8_tlut", 128, 32, "Mode Select: 2-on-2 Battle (２ｏｎ２バトル)"),
    ("ui_016_mode_free", "ov0_ui_gfx", 16, "ci8_tlut", 128, 32, "Mode Select: Free Battle (フリーバトル)"),
    ("ui_017_mode_options", "ov0_ui_gfx", 17, "ci8_tlut", 128, 32, "Mode Select: Options (オプション)"),
    ("ui_018_camp_new_journey", "ov0_ui_gfx", 18, "ci8_tlut", 128, 48, "Campaign Select: A New Journey (旅立ち編)"),
    ("ui_019_camp_grand_unlocked", "ov0_ui_gfx", 19, "ci8_tlut", 128, 48, "Campaign Select: The Grand Battle unlocked (激闘編)"),
    ("ui_020_camp_grand_locked", "ov0_ui_gfx", 20, "ci8_tlut", 128, 48, "Campaign Select: The Grand Battle locked (激闘編)"),
    ("ui_024_btn_rules", "ov0_ui_gfx", 24, "ci8_tlut", 192, 32, "Rules/Info button (せつめい)"),
    ("ui_025_btn_point_match", "ov0_ui_gfx", 25, "ci8_tlut", 128, 32, "Point Match button (ポイントマッチ)"),
    ("ui_026_btn_endless", "ov0_ui_gfx", 26, "ci8_tlut", 128, 32, "Endless Battle button (むげんバトル)"),
    ("ui_065_customize_done", "ov0_ui_gfx", 65, "ci8_tlut", 160, 32, "Customize Complete banner (カスタマイズ完了)"),
    ("ui_066_done", "ov0_ui_gfx", 66, "ci8_tlut", 96, 16, "Complete/Done stamp (完了)"),
    ("ui_078_controls_diagram", "ov0_ui_gfx", 78, "ci8_tlut", 224, 160, "N64 Controller diagram (操作方法)"),
    ("ui_084_ending_a", "ov0_ui_gfx", 84, "ci8_tlut", 320, 240, "Ending A illustration with corner logo"),
    ("ui_085_ending_b", "ov0_ui_gfx", 85, "ci8_tlut", 320, 240, "Ending B illustration with corner logo"),
    ("ftex_187_drk_warning", "ov4_field_tex", 187, "rgba16_hdr", 64, 32, "DRK_WARNING sign (関係者以外 立入禁止)"),
    ("ftex_191_drk_siyou", "ov4_field_tex", 191, "rgba16_hdr", 16, 32, "DRK_SIYOU sign (使用禁止)"),
    ("ftex_212_mrn_banner", "ov4_field_tex", 212, "rgba16_hdr", 128, 16, "Marine Park arena rail banner (マリンパーク フェスティバル)"),
    ("stex_086_tea", "ov6_stage_tex", 86, "ci4_tlut", 16, 16, "Sushi stage: tea cup (茶)"),
    ("stex_091_menu", "ov6_stage_tex", 91, "ci4_tlut", 64, 64, "Sushi stage: menu board (トロ うに 玉お カッパ様 えび)"),
    ("stex_099_sushi", "ov6_stage_tex", 99, "ci4_tlut", 16, 16, "Sushi stage: sign (すし)"),
]


def extract_all(rom_path: Path = ROM_PATH) -> list[dict]:
    rom = rom_path.read_bytes()
    ovs = crv2_rom.read_overlays(rom)
    ui_blocks, _ = crv2_rom.unpack_archive(rom, crv2_rom.ARCHIVES["ov0_ui_gfx"], ovs, decompress=True)
    ftex_blocks, _ = crv2_rom.unpack_archive(rom, crv2_rom.ARCHIVES["ov4_field_tex"], ovs, decompress=True)
    archives_map = {"ov0_ui_gfx": ui_blocks, "ov4_field_tex": ftex_blocks,
                    "ov6_stage_tex": crv2_rom.unpack_stage_tex(rom)[0]}

    GFX_ORIG_DIR.mkdir(parents=True, exist_ok=True)
    entries: list[dict] = []
    for asset_id, archive, index, fmt, w, h, notes in ASSETS:
        raw = archives_map[archive][index]
        if fmt == "ci8_tlut":
            img, meta = crv2_gfx.decode_ci8_tlut(raw, w, h)
        elif fmt == "ci4_tlut":
            img, meta = crv2_gfx.decode_ci4_tlut(raw, w, h)
        elif fmt == "rgba16_hdr":
            img, meta = crv2_gfx.decode_rgba16_hdr(raw, w, h)
        else:
            raise ValueError(f"Unsupported format {fmt}")

        out_png = GFX_ORIG_DIR / f"{asset_id}.png"
        img.save(out_png)
        entry = {
            "id": asset_id,
            "archive": archive,
            "index": index,
            **meta,
            "decomp_len": len(raw),
            "orig_sha1": hashlib.sha1(raw).hexdigest(),
            "orig_png": str(out_png.relative_to(ROOT)),
            "en_png": f"gfx/en/{asset_id}.png",
            "notes": notes,
        }
        entries.append(entry)

    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with MANIFEST_PATH.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(entries, f, indent=1, ensure_ascii=False)
        f.write("\n")
    return entries


if __name__ == "__main__":
    items = extract_all()
    print(f"Extracted {len(items)} graphic assets to {GFX_ORIG_DIR.relative_to(ROOT)}/ and {MANIFEST_PATH.relative_to(ROOT)}")
