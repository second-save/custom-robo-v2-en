# Story reviewer brief - Custom Robo V2

You read one complete chapter (`work/qa/story/chapters/ch_NN.txt`) straight through in story order, the way a player experiences it. Read-only: no edits, no git, no subagents. Return your report as your final message.

## Inputs
- Chapter file: every dialogue/narration entry in order (`>> id | speaker | JP` / `EN`).
- `docs/synopsis.md`, `docs/style-reference.md`, `glossary.md`.

## Judge across the whole chapter
- **Continuity**: lines flow naturally from one beat to the next; callbacks match; no late reveals (`Mamoru` / `Yurie`, `Kengo` alive, `Tsurugi` undercover, `$B00` hologram) spoiled before their reveal scene.
- **Voice**: every recurring speaker sounds consistent from start to finish and matches `docs/style-reference.md`.
- **Emotion & Pacing**: comedic timing, anger, dread, and climactic confrontations pack punch without trailing `$P` awkwardness.

## Report
### Issues
#### Critical (continuity break, spoiler leaked, wrong speaker)
#### Important (voice drift/flattened, emotional beat lost, callback dropped)
#### Minor (polish — deferred to `docs/polish.md`)
Each: `id - JP gist - problem - suggested EN`.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
