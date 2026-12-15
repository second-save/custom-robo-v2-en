# Custom Robo V2: English translation (N64)

Unofficial English fan translation of **Custom Robo V2** (カスタムロボV2, Noise / Nintendo, Nintendo 64, 2000).

**Just want to play?** Get the patch from [Releases](../../releases). You need your own dump of the Japanese game;
nothing here is playable on its own.

![Custom Robo V2 in English](docs/screenshots/custom-robo-v2-en.gif)

| | |
|---|---|
| ![](docs/screenshots/1_title.png) | ![](docs/screenshots/2_story.png) |
| ![](docs/screenshots/3_battle.png) | ![](docs/screenshots/4_customize.png) |

## Translation status

| Part | Status |
|---|---|
| Story, both campaigns (*A New Journey* and *The Grand Battle*) | English |
| Robos, parts, stages, battle screens, menus, strategy tips | English |
| Title screen, mode select, controls diagram, signs and other graphics with words | English |
| Name entry | English letters, on the third tab: press R twice |
| Endings and staff credits | English |

Names follow the official English *Custom Robo* games where they have one. No honorifics.

## Applying the patch

| | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Original (`.z64`, big-endian) | 16,777,216 | `c8201454` | `115118dd5e0f02d82ba1bf070a7b78f1` | `f9515c2482af8df791339536f60260509c424f6a` |
| Patched | 20,971,520 | `9d1fdf6d` | `90ba1925e7f02b094f5ee6e5ac4654e2` | `b7dd7cdda5609d250407e05f8b41f077435d3197` |

If your dump is a `.v64` or `.n64` file, convert it to `.z64` first. Apply the `.xdelta` file with
[Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or [xdelta3](https://github.com/jmacd/xdelta):

```
xdelta3 -d -s "Custom Robo V2 (Japan).z64" Custom_Robo_V2_EN_v0.9.xdelta "Custom Robo V2 (English).z64"
```

Start the patched game from a cold boot: savestates made with the Japanese game will not work. The game saves to a
16-Kbit EEPROM; if saving fails, choose that save type in your emulator or flashcart menu.

Tested only in the ParaLLEl N64 emulator core (software renderer). Not tested on a real console: reports are welcome.

## Known issues

This is a beta. Every story chapter was opened and nearly all were played to their end, but:

- many optional lines (bystanders, "No" answers, lines after a lost battle) were checked by tools and reviewers, not
  read in the game;
- name entry opens on the Katakana tab.

Found something? [Open an issue](../../issues/new/choose) with a screenshot.

## Build it yourself

Needs Python 3.12+ with Pillow, and your own dump as `rom/crv2.z64` (the build refuses any other file).

```
python3 -X utf8 build.py          # -> build/crv2_en.z64
```

| Path | What it is |
|---|---|
| `text/` | Every line: original Japanese and English. Translation fixes go here. |
| `gfx/en/` | Redrawn graphics |
| `glossary.md` | Names, terms and style rules |
| `tools/`, `tests/` | Extractor, inserter, checks, emulator runner, debug warps |
| `docs/` | Reverse-engineering notes, decisions, bugs found in testing |

## Licence

Tools and English translation: MIT. The original Japanese text and graphics belong to Nintendo and Noise and are here
only so the translation can be checked against them. Not affiliated with either company. No game data is included in
the patch; please do not ask for ROMs or share patched ones.

Translated with extensive AI assistance (Claude by Anthropic) and tested in an emulator. Corrections are very welcome.

If you enjoy it: [ko-fi.com/second_save](https://ko-fi.com/second_save)
