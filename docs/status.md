# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6 (Translate & Graphics Redraw) next — Phase 5 (Engine spike & marker build) complete.
- **Done:** Phases 0–5 complete: isolated git repo + hooks, `rom/crv2.z64` SHA-1 + CIC-6102 checks, headless emulator (`tools/n64emu/n64_headless` + `tools/n64_emu.py`), 4-view PyGhidra DB (`work/ghidra/crv2`), `tools/crv2_lz.py` + `tests/test_compression.py` (1,098/1,098 LZSS blocks), cold-boot warp harness (`tools/debug/warp.py` + `tools/debug/scenes.tsv`, 21/21 scenes), identity build & archive repacker (`tools/crv2_rom.py`, `build.py`, `tests/test_identity_build.py`, `b"EDJ\x20"` 16-Kbit EEPROM header), full extractor & roundtrip test suite (`tbl/`, `tools/crv2_text.py`, `tools/crv2_gfx.py`, `tools/extract.py`, `tools/gfx_extract.py`, `tests/test_roundtrip.py`), and Phase 5 engine spike & marker build (`tools/crv2_patches.py`, `tools/insert.py`, 1-byte ASCII MIPS hooks, `0x80300000` resident string/code arena DMA, 1,024-entry glyph queue relocation at `0x80334000`, VWF width/left-shift/punctuation tuning reducing EN avg width `7.30 -> 6.33 px/char`, `21/21` marker warp verification, `romdiff.py` clean pass, `0` unintended JP leftovers, `docs/re/boxes.json`, `docs/fonts.md`, and `tests/test_engine_spike.py` 8/8 passing).
- **Next:** Phase 6 — seed `glossary.md`, author `docs/synopsis.md` + `docs/style-reference.md` + `docs/translator-brief.md` + `docs/reviewer-brief.md`, build `tools/batches.py` + `tools/fit.py`, run parallel text translation/review waves, and redraw all 23 Japanese graphics assets (`gfx/en/*.png`).
- **Open bugs:** none.
- **Waiting on the user:** none (all decisions pre-approved in `docs/decisions.md`).
