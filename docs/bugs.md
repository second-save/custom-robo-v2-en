# Playtest bugs

First playtest round, 2026-12-15: 13 agents on build `3176527033cd`. Twelve shared chapters 1-79, one covered the menus and other modes.
"Seen" = the fix was looked at in the game on a newer build.

## Fixed

| # | Where | Problem | Cause and fix | Seen |
|---|---|---|---|---|
| 1 | Part Info (C) with the cursor on any Robo: Customize, Rival Info, Free Battle, VS | **Game freezes for good** | The panel adds each rating to a two-byte "０" (`0x801C4FE0`), which had been translated to a one-byte "0". Now internal | yes |
| 2 | Part Info on Basic Gun | No bars, `???` | Its name was not translated in the lookup table: the extractor walked from NUL to NUL and missed names that follow a table. It now starts from the references. Standard Bomb in the battle overlay had the same gap | yes |
| 3 | Part Info panels | Labels, values and lines cut off | Panel 24 px wider, labels and values re-spaced | yes |
| 4 | Rival card, Rival Info | "Dark Comma", "Robo Docto" | A name wider than the plate now takes the place of the "COMMANDER" badge | yes |
| 5 | Stage select, "Block Train" | Part of the next name printed after it | Rich-text boxes only stop at two zero bytes; every overlay string now gets two | yes |
| 6 | Dialogue, line 3 | Full lines ran under the A-button icon (57 lines) | Icon moved into the corner of the box | yes |
| 7 | Name entry, Start with no letters | Message in Japanese | Second copy of the string, reached through a branch the extractor did not follow | yes |
| 8 | End of a building | Two reward messages in Japanese | Wrongly filed as internal keys | yes |
| 9 | Marine Park arena | Banner in Japanese | Texture 212, missed because the survey showed it at the wrong size. All 290 field textures were viewed again: no other Japanese | yes |
| 10 | Overall Results | "Battle 1Score"; in the towers "Battle 10" ran into both words | Number moved 8 px right, wider gap | yes |
| 11 | Mode Info | Two lines cut off | Rewrapped | yes |
| 12 | Last screen of the first ending | Caption ran over the Robo | Shortened | yes |
| 13 | ch 1, 2, 19, 23, 29, 39, reward box | Wording reported by testers, one typo | Rewritten | - |
| 14 | Sushi stage | Menu boards, tea cup and sign in Japanese | Battle stage textures (208 blocks from `0x1A6230`) were never surveyed. All viewed now: these three were the only readable text | yes (boards) |
| 15 | ch 9, 24, 44, 60, 62, 66, 67, 76 | Wording reported by testers | Rewritten | - |
| 16 | Second campaign, Jump list and building names | Five buildings had broken names: "ys", "1", "ns", "t", "2" | Their second name is an empty string inside the first name's padding, and the longer English ran over it. A slot now ends at the next address the game points to | yes |
| 17 | Part Info, 17 parts of the "Anti-Air" and "Movement" types | Same cause: a blank field would show a stray letter | Same fix; `test_07_empty_strings_stay_empty` checks every overlay | yes |
| 18 | Second campaign, Jump window | Trophies drawn over "High Score"; question and tower score cut off | Windows widened, values moved right | yes |
| 19 | Part Info, ten Robos | "Attack: Movement Type" ran into the right-hand column | "Mobility Type" | yes |
| 20 | ch 30, before Roga's battle | His line was labelled "Takuma" | The original uses one string for both battles. The name is dropped: the portrait shows who speaks | yes |
| 22 | Part Info, "Evasion Type" and "Anti-Air Type" | Touched the right-hand column ("Typepower") | Value moved 2 px left | yes |
| 23 | Strategy Tips list | "Getting Up Fast When Downed" touched the scroll bar | "Getting Up Fast" | yes |
| 21 | ch 1, 2, 5, 7, 8, 17, 19, 23, 26, 27, 28, 29, 51, 52, 56 | Wording reported in round 2 | Rewritten | - |
| 24 | Story "Saving..." box | The warning not to turn the power off was missing, text off-centre | The extractor stopped at the line break inside the string. No other overlay string is cut this way (scanned) | yes |
| 25 | Choice after the first ending | "(via title screen)" cut by the box | Shortened | yes |
| 26 | Name entry tabs | "Katakana" ran over "Hiragana" | Padding spaces removed | yes |

## Open

None known.

## Ruled: no change

- **Pages whose last line is a single word** ("Welcome to Bronze / Tower!"): readable and inside the box. Rewrapping would move breaks in 1,385 entries that were already playtested; not worth it for v0.9.
- **Single chevrons on the name screen, "Close" hint 36 px left of its original place in Customize**: cosmetic.
- **Enemy-strength box**: comes up after Start once a battle was lost 3 times (4 and 5 add weaker choices; counters at `0x800F42A8`, limits at `0x8012F2F0`). Two testers got it by losing (ch 17, 58). The Handicap line of the result was seen too. The game has no retry box.
- **ch79, "Next: The Grand Battle!" on the last ending**: only after a chapter jump, which leaves the first campaign selected (`0x8013529C` = 0). With the second campaign selected the game shows "Thank you for playing." (seen).
- **Strategy Tips hangs after a chapter jump**: the jump unlocks no tips, so the list is empty; the Japanese ROM does the same. With tips unlocked it opens normally (seen).
- **ch76-78, no trophy box in the three towers**: by design, the code skips trophies for the Bronze, Silver and Gold Towers (ov4 `0x80154C4C`, `0x80155498`).
- **Jump list, "Great Robo Cup Qualifiers" and "Takuma Academy Returns" touch the first trophy's outline**: cosmetic, every letter is readable.
- **Two-line pages broken before the first line is full** (ch 7-13): on purpose, the wrapper makes both lines about equal, counting the speaker's name.
- **ENEMY card, "Takuma Girl" has the COMMANDER badge and "Takuma Boy" does not**: the badge gives way only to names wider than the plate (row 4).
- **ch62, Ray Mk II offered although the rule is rental female-type Robos**: the chapter jump leaves the second campaign off (`0x8013529C` = 0). With it on, the English and Japanese games lend the same Robos (seen).
- **Free Battle has no result screen**: the enemy's energy stops at 10, it is endless practice.
- **ch19_00E4D**: the Japanese labels Taihei's line "Genta". The English gives it to Taihei.
- **"Eye Contact Register"**: glossary term.
- **"Well, here I come!" before a Yes/No choice** (ch66, 67, 69): the Japanese is a statement too.
- **"Shinonome", "Ground Freeze", "Long Vernier"** without the part type: shortened on purpose to fit the part list (glossary).
- **Gap after a part's letter tag** ("Seeker PodF "): the icon is as wide in the Japanese game.
- **"LEG" tab over "... Legs"**: the tab is a fixed category label, like GUN and POD.
- **RESULT rows a few pixels apart, gap after decimal points** ("86. 5%"): cosmetic, fixed-width digits of the original.
- **Rival Info, "Submarine Bomb" letter tag over the list's frame**: cosmetic, the tag is readable.
- **Selection frame touching the row's capitals**: cosmetic, the row stays readable.
- **Sushi stage, 16x16 tile 94 (signs and O/X) and the red seal on the fish print**: decoration, no readable word.
- **`$B00`'s reversed-kana name**: the hero's double, as in the original.
