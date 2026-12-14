# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2 (Debug tool) next — Phase 1 (Research and recon) complete.
- **Done:** Isolated git repo, hooks, `rom/crv2.z64` SHA-1 + CIC-6102 checks, headless emulator (`tools/n64emu/n64_headless` + `tools/n64_emu.py`), 4-view PyGhidra DB (`work/ghidra/crv2`), `tools/crv2_lz.py` + `tests/test_compression.py` (1,098/1,098 LZSS blocks + lossless roundtrip verified), JP UI tour (`work/re/tour_jp/`), graphics catalog (`work/re/gfx_sheets/`), and complete RE docs (`docs/re/{rom_map,compression,text_and_font,graphics,debug_and_ram}.md`).
- **Next:** Phase 2 (Debug & warp harness `tools/debug/scenes.tsv`) -> Phase 3–5 (identity build, extractor, VWF/ASCII patches).
- **Open bugs:** none.
- **Waiting on the user:** none (all decisions pre-approved in `docs/decisions.md`).
