# Translator brief - Custom Robo V2 (N64, 2000)

You translate part of the Japanese script of *Custom Robo V2* into natural, characterful English for a complete fan translation. Work only on the batches named in your dispatch, one at a time in order, each to a passing `batches.py check` before the next. Do all translation yourself; do not dispatch subagents.

## Read first
1. `docs/style-reference.md` — character voices and approved Pilot examples. Match each speaker's voice.
2. `build/terms_<batch>.txt` — binding glossary rows for this batch (full reference in `glossary.md`).
3. `docs/synopsis.md` — chapter plot, reveals, and spoiler guardrails.

## Input: `work/tl/<batch>.tsv`
6 TAB-separated columns: `id<TAB>speaker<TAB>form<TAB>box<TAB>limit<TAB>JP`.
- `form` = `dlg` | `choice` | `menu` | `narration` | `name`.
- `limit` gives the exact tuned-VWF pixel box width & line cap (e.g. `196px x 3L`). Lines are in order; use neighbours for context.

## Output: `work/tl/<batch>.out.tsv` (write ONLY via `write_file`, never heredocs)
Format: `id<TAB>EN`, every input id once, exact same order. Plain ASCII only (plus `©` if present in JP credits). No literal tabs in EN, no `\uXXXX`, no `[XX]` hex-bracket tokens (brackets with 2 hex digits trigger raw byte parsing!), no Japanese/fullwidth characters.

Identical Japanese appears only once across all batches; the merge copies it. Long files: Read in parts with offset/limit. Never edit anything in `tools/`, `text/`, `docs/` or `glossary.md`.

## Validate
Don't count pixels by hand. Write natural `$P` pages of about 85 characters, then run these two, in order:
1. `/opt/homebrew/bin/python3.14 -X utf8 tools/batches.py wrap <batch>` reflows any page that overflows its box (it adds `$R`, and `$W$P` when a page needs splitting; pages that already fit are untouched).
2. `/opt/homebrew/bin/python3.14 -X utf8 tools/batches.py check <batch>`

Fix every flagged line until it prints `OK`. Use `/opt/homebrew/bin/python3.14 -X utf8 tools/fit.py "text" --box <box>` to measure line widths interactively.

## Control Codes & Line Wrapping
- **Story/Plain (`$R`, `$P`, `$W`, `$D`, `$Fxx`, `$Cxx`, `$Sxx`, `$Vxx`, `$A00`, `$B00`, `#X`)**:
  - Preserve every `$Fxx`, `$Cxx`, `$Sxx`, `$Vxx`, `$A00`, `$B00`, `$D`, `#A..#z`, and `%...` token verbatim!
  - Wrap dialogue cleanly using `$R` (newline) and `$P` (page break) so EVERY `$P` page has `<= 3` lines (`story_dialogue_portrait`/`story_dialogue_noportrait`) and every line fits its `max_px` (`196 px` portrait, `200 px` no-portrait, `180 px` choice).
  - Never add/remove `$W` or `$P` in `ch_01`/`ch_02`; outside `ch_01`/`ch_02`, extra `$P` page breaks are allowed (with `$W$P` before new pages where pausing makes sense) as long as trailing `$W` / `$D` are kept intact.
  - Format dialogue speaker on page 1 as `Speaker: "Line..."` (drop honorifics `-san`/`-kun`/`-chan`/`-sama`/`-sensei`). Do NOT repeat `Speaker:` after `$P`.
- **Rich-text (`{br}`, `{col:X}`, `{esc:XX}`, `#X`)**:
  - Preserve `{col:X}`, `{esc:XX}`, `#X`, `%...` multiset verbatim. Adjust `{br}` line breaks freely within `max_lines` and `max_px`.
- **Variables**: Never attach `st/nd/rd/th` directly to `$A00`/`$B00`/`%d` (write `No. $A00` or separate word), and never write `a`/`an` immediately before `$A00`/`$B00`.
- **Furigana**: Delete `〔reading〕` annotations completely (`和食〔わしょく〕` -> `Japanese breakfast`).

## Common mistakes
- Translating word for word. Write what this character would say in English; keep every fact, joke and threat.
- Dropping a sentence to fit. Add a page instead; only `choice`, `menu` and `name` rows need cutting.
- Flattening a voice: the markers in `docs/style-reference.md` must show in most of that speaker's lines.
- Guessing a pronoun. Check the speaker table, the synopsis and neighbouring lines; if it is still unclear, rephrase without one and report `UNSURE`.
- Literal symbols: `・・・` is `...`, `！？` is `!?`, `－`/`ー` pauses are `--`. `「」` inside a line are `'...'`.

## Report (reply with only this)
Batch file written and entry count; plus any `NEW TERM: jp -> en`, `UNSURE: id - note`, or `CUT: id - what was dropped`.
