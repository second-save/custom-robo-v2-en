# Custom Robo V2 (N64, JP) — Reverse Engineering Notes

Reverse engineering documentation produced in Phase 1 from `rom/crv2.z64`, `work/ghidra/crv2`, and headless `parallel_n64_libretro` UI/asset inspection:

- [rom_map.md](rom_map.md) — Complete `0x000000..0x1000000` ROM layout, all 13 overlays (`ov0..ov12`), RAM slots, data/struct regions, and 24 MiB expansion compatibility.
- [compression.md](compression.md) — `FUN_80027250` 12-bit LZSS container & ring-buffer spec (`0xFEE` zero-init), `tools/crv2_lz.py` encoder constraints, and all 15 LZSS archives (`1,098` blocks).
- [text_and_font.md](text_and_font.md) — `12×12` 1bpp ROM font, charset/width LUTs, ASCII LUT punctuation quirks, `#A..#z` inline icons, screen glyph/icon buffer limits, 1B vs 2B parser audit across all overlays, story script binary format (`$A..$W`), End Credits (`0x80178880`), Name Entry (`ov10`), and internal `strcmp` key safety rules.
- [graphics.md](graphics.md) — Complete visual catalog of all graphical Japanese text in `ov0_ui_gfx` (`0x8D7300`) and `ov4_field_tex` (`0x62EAA0`), English/untranslated asset exclusions, and measured UI textbox dimensions from the JP UI tour (`work/re/tour_jp/`).
- [debug_and_ram.md](debug_and_ram.md) — Resident globals, Analog Stick vs D-pad menu input rules, verified boot/battle/scenario debug menu warps (`DAT_800f1bc0`), VS unlock flag (`DAT_801c7fa4`), and EEPROM save details.
