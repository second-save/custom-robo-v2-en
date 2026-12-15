# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4 (Extract) next — Phase 3 (Identity build) complete.
- **Done:** Isolated git repo, hooks, `rom/crv2.z64` SHA-1 + CIC-6102 checks, headless emulator (`tools/n64emu/n64_headless` + `tools/n64_emu.py`), 4-view PyGhidra DB (`work/ghidra/crv2`), `tools/crv2_lz.py` + `tests/test_compression.py` (1,098/1,098 LZSS blocks + lossless roundtrip verified), cold-boot warp harness (`tools/debug/warp.py` + `tools/debug/scenes.tsv`, 21/21 verified scenes), identity build & archive repacker (`tools/crv2_rom.py`, `build.py`, `tests/test_identity_build.py`, 20 MiB recompressed ROM verified end-to-end with `b"EDJ\x20"` 16-Kbit EEPROM header), graphics catalog (`work/re/gfx_sheets/`), and complete RE docs (`docs/re/{rom_map,compression,text_and_font,graphics,debug_and_ram}.md`).
- **Next:** Phase 4 (`tbl/`, `tools/crv2_text.py`, `tools/crv2_gfx.py`, `tools/extract.py`, `tools/gfx_extract.py`, `tests/test_roundtrip.py`) -> Phase 5 (VWF/ASCII engine spike & marker build).
- **Open bugs:** none.
- **Waiting on the user:** none (all decisions pre-approved in `docs/decisions.md`).
