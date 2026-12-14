# Reverse-engineering notes

One file per subsystem. Mark every finding as **verified** (with how: decompiled routine, corrupt-and-boot, RDRAM check, roundtrip test) or **guess**.
Addresses are for the dump in `rom.sha1` (`rom/crv2.z64`, 16 MiB, `NCZJ`) unless noted otherwise.

| File | Covers | State |
|---|---|---|
| `rom_map.md` | Boot segment, overlays, file/offset tables, free space & ROM expansion | pending |
| `compression.md` | Compression algorithm(s), header magic, block index & roundtrip test | pending |
| `text_and_font.md` | Text encoding, font tables/glyphs, VWF widths, control codes, all text regions & credits | pending |
| `graphics.md` | Tile/texture graphics with text, F3DEX/sprite headers, palettes, duplicates | pending |
| `debug_and_ram.md` | Debug menus/hooks, RDRAM state addresses, warp targets, EEPROM saves | pending |
