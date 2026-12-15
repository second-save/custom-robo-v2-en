# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Released:** v1.0 (2026-12-15), https://github.com/second-save/custom-robo-v2-en, build `b7dd7cdda560` (the same ROM as the v0.9 beta).
- **Phase:** 9, released on the user's decision (D9) with the gates under Next still open.
- **Done:** all text translated and reviewed; graphics redrawn (`gfx/en/`); two playtest rounds, nearly every chapter played to its end (`docs/bugs.md`).
- **Visual QA for v0.9:** the openings of all 80 chapters and the 21 warp scenes, read by three independent reviewers (`work/qa/v09/`). It found the missing power-off warning, a cut-off choice and overlapping tabs; all fixed and seen on the final build.
- **Never read on screen:** most bystanders, most "No" answers and loss lines, hub lines that depend on later progress (ch43), ch40-41 (developer plazas without an ending). The README says so.
- **Next:**
  1. Story-pass manifest and `textcover.py`: neither is set up, `tools/release.py` skips text coverage.
  2. A test on real hardware or another emulator: only the ParaLLEl core was used.
  3. Issues reported on GitHub.
- **Release:** `tools/release.py --version X.Y` builds, checks and zips; `tools/trailer.py record`, then `cut`, makes the trailer (`dist/`), the GIF and the screenshots. After any rebuild, update the hashes in `README.md`.
- **Tools:** correct a line with `tools/batches.py fix FILE.tsv` (id, TAB, full English); it wraps and updates identical lines.
- **Open questions:** `part_gun_01` "3 rows of 3 shots" not checked in play.
- **Known quirk:** name entry opens on the Katakana tab; Letters is two R presses away.
- **Waiting on the user:** uploading the trailer to YouTube (`dist/custom-robo-v2-en-trailer.mp4`, text in `dist/youtube.txt`).
