# Translation reviewer brief - Custom Robo V2

You review one batch of the JP -> EN fan translation. Read-only: no edits, no git, no subagents. Return your report as your final message.

## Inputs (paths in your dispatch)
- Pairs file (`work/qa/review/<batch>.pairs.txt`): `>> id | speaker | JP` / `EN`. Read ALL of it.
- `glossary.md`, `docs/style-reference.md`, `docs/synopsis.md`.

## Judge
- **Accuracy**: mistranslation, omission, addition, wrong speaker/addressee, flipped meaning. Quote JP and explain what it means.
- **Consistency**: glossary terms exact (`Ray Mk II`, `Holosseum`, `A New Journey`, `The Grand Battle`, no honorifics, no ugly abbreviations), stable tone within scene.
- **Voice**: check every named speaker against `docs/style-reference.md` (Futaba's playful kid cadence, Genta's brash slang, Prof. Kusama's `Muhaha!` swagger, Gosetsu's hearty rural tone, Yaiba's punk edge, etc.). Neutralized voices are **Important**, not Minor!
- **Pitfalls**: stale jokes/wordplay losing their punch, awkward calques, spoiled reveals (`Kengo` / `Tsurugi` / `Yurie` / `$B00`), broken grammar around `$A00`/`$B00` or `#X` inline icons, `〔furigana〕` leaked into EN.

## Report
### Issues
#### Critical (meaning reversed, wrong speaker/variable, spoiler leaked)
#### Important (mistranslation, glossary slip, abbreviation, flattened character voice, dead joke)
#### Minor (polish — deferred to `docs/polish.md`)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`Approved` | `Needs fixes` - one sentence why.
