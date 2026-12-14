# Custom Robo V2 (N64) English Translation

Skill: translate-retro-game (`/opt/homebrew/bin/python3.14 -X utf8 tools/skill.py`). Read SKILL.md before ROM, text or QA work.

## Commands (run from repo root)
- Python: `/opt/homebrew/bin/python3.14 -X utf8` (has `pyghidra`, `jpype1`, `PIL`, `capstone`). `GHIDRA_INSTALL_DIR=/opt/homebrew/opt/ghidra/libexec`.
- Check:  `/opt/homebrew/bin/python3.14 -X utf8 tools/check.py` (tests + ROM SHA-1; pre-commit hook runs this via `git config core.hooksPath tools/hooks`).
- Smoke:  `/opt/homebrew/bin/python3.14 -X utf8 tools/n64_emu.py rom/crv2.z64 --out work/qa/smoke --route tools/routes/boot.txt --smoke --sheet`
- Build:  `/opt/homebrew/bin/python3.14 -X utf8 build.py` (added in Phase 3+) -> `build/crv2_en.z64`
- Warp:   `/opt/homebrew/bin/python3.14 -X utf8 tools/n64_emu.py build/crv2_en.z64 --out work/qa/warp --frames 900 --sheet` (Phase 2+)

## Paths
- Base ROM: `rom/crv2.z64` (`rom.sha1`, SHA-1 `f9515c2482af8df791339536f60260509c424f6a`, 16 MiB, `NCZJ`, CIC-6102).
- Headless emulator: `tools/n64emu/n64_headless` + `parallel_n64_libretro.dylib` (Angrylion software RDP + CXD4 RSP, macOS arm64).
- Ghidra project: `work/ghidra/crv2` (built/queried via `tools/re/`).
- RE notes: `docs/re/README.md` (`rom_map.md`, `compression.md`, `text_and_font.md`, `graphics.md`, `debug_and_ram.md`).
- Glossary & decisions: `glossary.md`, `docs/decisions.md` (pre-approved: drop honorifics, translate all graphics & credits).
- Fonts & status: `docs/fonts.md`, `docs/status.md`, `docs/status.json`.

## Rulings
- Edit source files only with file-edit tools (`write_file`/`edit_file`), never `sed -i` or heredocs.
- Never run `pytest | tail && git commit` (run tests directly and verify exit code 0).
- Never fetch `tcrf.net`; never push/publish without explicit user approval.
- Keep `docs/status.md` and `docs/status.json` updated at every phase boundary.
