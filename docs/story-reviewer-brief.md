# Story review brief - Custom Robo V2

You are the second pair of eyes on finished English. You did not translate it: judge it against the Japanese, as a player would read it. No git, no subagents, no edits outside your own fixes file. Do the reading yourself, not with a script.

## Inputs
- The pair files named in your dispatch (`work/qa/story/chapters/ch_NN.txt`: `>> id | speaker | JP` then `EN`). Read ALL of every file, in parts (offset/limit).
- `docs/style-reference.md`, `docs/synopsis.md`, `glossary.md` (characters, rules and terms tables).

Lines are stored by actor, not strictly in scene order; many appear twice (once ending in `$D`). Tokens: `$R` line break, `$P` page, `$W` wait for a button, `$Fxx` face, `$Cxx` colour, `$A00` the hero's name, `$B00` the double's name, `#i` a button icon.

## Fix
- **Critical:** meaning reversed or wrong, wrong speaker or addressee, wrong pronoun, a reveal given away early, an instruction that would mislead the player.
- **Important:** something lost or added, a term or title that differs from the glossary or from the same line elsewhere, a flattened character voice, a dead joke, stiff or translated-sounding English, a colour code around the wrong words.
- Leave alone anything that is merely a matter of taste. Fix a twin line (same Japanese, with or without `$D`) the same way.

## Output: `work/qa/fixes/<name>.tsv`
One row per corrected line: `id<TAB>complete corrected English`, with every token of the original kept. Write it with your file tool. No comments, no header. Don't count pixels: breaks that overflow are reflowed for you (choice rows ending in `$D` with no `$R`/`$P` must stay under about 28 characters). Then run, and fix until it prints OK:

`/opt/homebrew/bin/python3.14 -X utf8 tools/batches.py fix work/qa/fixes/<name>.tsv --dry`

Never run it without `--dry`. Scratch files go in `work/qa/fixes/tmp_<name>/`.

## Report (reply with only this)
Chapters read in full; number of fixes by Critical / Important with the five most serious described; then `TERM:` inconsistencies that reach beyond your chapters, and `UNSURE: id - note`.
