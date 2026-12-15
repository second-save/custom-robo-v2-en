# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3 (Identity build) next — Phase 2 (Debug tool) complete.
- **Done:** Isolated git repo, hooks, `rom/crv2.z64` SHA-1 + CIC-6102 checks, headless emulator (`tools/n64emu/n64_headless` + `tools/n64_emu.py`), 4-view PyGhidra DB (`work/ghidra/crv2`), `tools/crv2_lz.py` + `tests/test_compression.py` (1,098/1,098 LZSS blocks + lossless roundtrip verified), cold-boot warp harness (`tools/debug/warp.py` + `tools/debug/scenes.tsv`, 21/21 verified scenes covering menus, battles, story, debug, credits, ending, and controller diagram), graphics catalog (`work/re/gfx_sheets/`), and complete RE docs (`docs/re/{rom_map,compression,text_and_font,graphics,debug_and_ram}.md`).
- **Next:** Phase 3 (`tools/crv2_rom.py`, `build.py`, `tests/test_identity_build.py`) -> Phase 4–5 (extractor, round-trip tests, VWF/ASCII patches).
- **Open bugs:** none.
- **Waiting on the user:** none (all decisions pre-approved in `docs/decisions.md`).
