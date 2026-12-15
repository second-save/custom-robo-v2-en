# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-14 | Honorifics and name order | keep (-san), drop; JP or Western order | Drop all Japanese honorifics (`-san`, `-kun`, `-chan`, `-sama`, `-sensei`, etc.); use Western name order; translate genuine titles (Prof./Dr./Chief) naturally. (User request) |
| D2 | 2026-12-14 | Romanization source for names | official art, earlier patch, Hepburn | Official *Custom Robo* English localization (GC *Custom Robo: Battle Revolution* / DS *Custom Robo Arena* / N64 *Custom Robo* community conventions, e.g., *Ray Mk II*, *A New Journey* / *The Grand Battle*). |
| D3 | 2026-12-14 | Credits | stay Japanese, translate | Translate end credits into English. (User request) |
| D4 | 2026-12-14 | Abbreviations | engine work first (default), abbreviate | Prefer full names and terms via engine/box work over abbreviations. (Default) |
| D5 | 2026-12-14 | Graphics text left in Japanese | none (default), list | None: translate ALL text, including text drawn as graphics (titles, menus, battle banners, chapter cards, credits, etc.). (User request) |
| D6 | 2026-12-14 | Specs and plans | need approval, pre-approved | Pre-approved: proceed autonomously across all phases without pausing for user confirmation. (User request) |
| D7 | 2026-12-14 | Reverse-engineering & headless QA tools | pyghidra + headless N64 libretro runner | Use `pyghidra` (Ghidra 12.1.4 + `/opt/homebrew/bin/python3.14`) for RE, and `tools/n64emu/n64_headless` driving `parallel_n64_libretro.dylib` with Angrylion software RDP + CXD4 LLE RSP for deterministic headless QA on macOS arm64. |
| D8 | 2026-12-15 | First public release | - | v0.9 beta on the Second Save GitHub, like the sibling projects: text coverage and real hardware are still unchecked, so not called v1.0. (User asked to publish; version chosen by Claude) |
| D9 | 2026-12-15 | Version | v0.9 beta, v1.0 | v1.0, not a beta, replaces the version in D8. The README keeps the list of what was not tested. (User request) |
