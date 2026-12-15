# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7 (Insert, fit, check) and 8 (QA in the emulator), under way. Phase 6 (translate + redraw graphics) complete on 2026-12-15.
- **Done:** all text translated and reviewed by 11 independent reviewers (Critical/Important fixes applied); surveyed graphics redrawn (`gfx/en/`); menu windows widened for English (end of `apply_engine_patches`); warp tour 21/21 scenes against the original game; openings of chapters 2-30 and 43-79 looked at on screen (`tools/debug/chapters.py`).
- **Next:**
  1. See on screen: story pause menu, battle and free-battle pause menus (ov7), enemy-strength box (ov1 `0x8012C3A8`), score and trophy screens (ov4 `0x80155E88`), signs. Their widths are patched from the code and measured, not seen.
  2. Phase 8 gates: visual-QA manifest, story-pass manifest, `textcover.py`, agent playtest of each chapter. None set up yet.
  3. Phase 9: `tools/release.py` (not written yet). Never publish without the user's approval.
- **Tools:** correct a line with `tools/batches.py fix FILE.tsv` (id, TAB, full English); it wraps and updates identical lines.
- **Open questions:** `ch19_00E4D` is labelled Genta in the original but sounds like Taihei (kept as Genta); `part_gun_01` "3 rows of 3 shots" not checked in play.
- **Known quirk:** name entry opens on the Katakana tab; Letters is two R presses away.
- **Waiting on the user:** none.
