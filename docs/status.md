# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7 (Insert, fit, check) and 8 (QA in the emulator), under way. Phase 6 (translate + redraw graphics) complete on 2026-12-15.
- **Done:** all text translated and reviewed by 11 independent reviewers (Critical/Important fixes applied); surveyed graphics redrawn (`gfx/en/`); menu windows widened for English (end of `apply_engine_patches`); warp tour 21/21 scenes against the original game; openings of chapters 2-30 and 43-79 looked at on screen (`tools/debug/chapters.py`).
- **Playtest round 1 (2026-12-15):** fixes and open items in `docs/bugs.md`. Build `fb142a5befb3` passes romdiff, smoke and `tools/check.py`. Seen on screen since: pause menus, score and trophy screens, second-campaign menus (Jump, Grand Battle Rules, Practice).
- **Next:**
  1. Playtest round 2 on that build: the chapters round 1 did not finish (`work/playtest/`). Still never seen: enemy-strength box (ov1 `0x8012C3A8`) and retry box.
  2. Phase 8 gates: visual-QA manifest, story-pass manifest, `textcover.py`. None set up yet.
  3. Phase 9: `tools/release.py` (not written yet). Never publish without the user's approval.
- **Tools:** correct a line with `tools/batches.py fix FILE.tsv` (id, TAB, full English); it wraps and updates identical lines.
- **Open questions:** `ch19_00E4D` is labelled Genta in the original but sounds like Taihei (kept as Genta); `part_gun_01` "3 rows of 3 shots" not checked in play.
- **Known quirk:** name entry opens on the Katakana tab; Letters is two R presses away.
- **Waiting on the user:** none.
