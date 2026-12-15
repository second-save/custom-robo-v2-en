# Custom Robo V2 (JP) — Graphics Survey & Translation Catalog

Visual inspection completed across:
- **93 `ov0_ui_gfx`** blocks (`ROM 0x8D7300`, table `ov0 0x8006EC90`) -> `work/re/gfx_sheets/ui_gfx_*.png`
- **53 `#A..#z`** inline icons (`ov0 0x8006D584`) -> `work/re/gfx_sheets/inline_icons_Az.png`
- **37 `ov4_portraits`** (`0x84F930`, `48×48` CI8 + 512B TLUT) -> `work/re/gfx_sheets/ov4_portraits.png` (no Japanese text)
- **290 `ov4_field_tex`** (`0x62EAA0`, RGBA16/RGBA32) -> `work/re/gfx_sheets/ov4_field_tex_*.png` & `ftex_zoom.png`
- **51 `ov7_tex`**, **6 `ov7_stage_bg`**, **9 `ov7_sky`** -> `ov7_tex_palettes.png`, `ov7_bg_check.png`, `ov7_sky.png` (no Japanese text)
- **Headless JP UI tours** -> `work/re/tour_jp/` (`01_boot_mode` through `05h_customize`)

---

## 1. Graphics Containing Japanese Text (To Translate in Phase 6)

Every block below uses **512-byte RGB5A1 TLUT + W×H CI8 pixels** (`ui[i]`) or **8-byte header + W×H×2 RGBA16 pixels** (`ftex[i]`):

### A. `ov0_ui_gfx` (`0x8D7300`, `ov0` table `0x8006EC90`)

| Idx | Decomp Bytes | Dimensions & Format | Callers | Original Text / Appearance | English Replacement Plan |
|---:|---:|---|---|---|---|
| **`8`** | `77,312` (`0x12E00`) | `320×240` CI8 (512B TLUT) | `ov12:0x8019EDF4` | Title BG with `カスタムロボ V2` logo & `©2000 NOISE (Marigul)` | **Custom Robo V2** official logo + clean `©2000 NOISE (Marigul)` |
| **`9`** | `33,792` (`0x8400`) | `256×130` (3D) CI8 | `ov12:0x801A0FF0` | Animated Title V-emblem / logo backplate | Replace/coordinate with English Title logo (`9..12` drawn together by `FUN_801a1190`) |
| **`10`** | `18,944` (`0x4A00`) | `192×96` (tiled) CI8 | `ov12:0x801A1000` | Extruded `カスタムロボ` title blocks | Replace with **CUSTOM ROBO** extruded title blocks |
| **`11`** | `10,752` (`0x2A00`) | `160×64` (tiled) CI8 | `ov12:0x801A1010` | Extruded title kanji/katakana bevels | Pair with English title blocks |
| **`12`** | `6,656` (`0x1A00`) | `192×32` (tiled) CI8 | `ov12:0x801A1020` | Metallic `V2` bevels | Keep `V2` (verify UV alignment against `9..11`) |
| **`13`** | `4,608` (`0x1200`) | `128×32` CI8 (512B TLUT) | `ov12:0x8019EE34` | `シナリオ` (Mode button 1, yellow) | **Story** (or **Scenario**; check glossary) |
| **`14`** | `4,608` (`0x1200`) | `128×32` CI8 (512B TLUT) | `ov12:0x8019EE44` | `ＶＳバトル` (Mode button 2, pink) | **VS Battle** |
| **`15`** | `4,608` (`0x1200`) | `128×32` CI8 (512B TLUT) | `ov12:0x8019EE54` | `２ｏｎ２バトル` (Mode button 3, purple) | **2-on-2 Battle** |
| **`16`** | `4,608` (`0x1200`) | `128×32` CI8 (512B TLUT) | `ov12:0x8019EE64` | `フリーバトル` (Mode button 4, cyan) | **Free Battle** |
| **`17`** | `4,608` (`0x1200`) | `128×32` CI8 (512B TLUT) | `ov12:0x8019EE74` | `オプション` (Mode button 5, teal) | **Options** |
| **`18`** | `6,656` (`0x1A00`) | `128×48` CI8 (512B TLUT) | `ov10:0x801B0500` | `旅立ち編` (`たびだちへん`, blue plate) | **A New Journey** |
| **`19`** | `6,656` (`0x1A00`) | `128×48` CI8 (512B TLUT) | `ov10:0x801B0524` | `激闘編` (`げきとうへん`, orange unlocked) | **The Grand Battle** |
| **`20`** | `6,656` (`0x1A00`) | `128×48` CI8 (512B TLUT) | `ov10` (`0x13`/`0x14`) | `激闘編` (`げきとうへん`, grey locked) | **The Grand Battle** (greyed palette) |
| **`24`** | `6,656` (`0x1A00`) | `192×32` CI8 (512B TLUT) | `ov12:0x8019EEB4` | `せつめい` (Rules button, green) | **Rules** / **Info** |
| **`25`** | `4,608` (`0x1200`) | `128×32` CI8 (512B TLUT) | `ov12:0x8019EED4` | `[ ] ポイントマッチ` (`3`/`5`/`10` overlaid) | `[ ] Pt. Match` / `[ ] Point Match` |
| **`26`** | `4,608` (`0x1200`) | `128×32` CI8 (512B TLUT) | `ov12:0x8019EEE4` | `むげんバトル` (VS rule button, magenta) | **Endless Battle** |
| **`65`** | `5,632` (`0x1600`) | `320×16` (160×32?) CI8 | `ov10:0x801A21E4` | `カスタマイズ完了` (`Customize Complete`) | **Customize Complete!** |
| **`66`** | `2,048` (`0x800`) | `96×16` CI8 (512B TLUT) | `ov10:0x801A5D5C` | `完了` (`Complete`) | **Done** / **Complete** |
| **`78`** | `36,352` (`0x8E00`) | `224×160` CI8 (512B TLUT) | `ov5:0x80140A10` | Controller Controls diagram (`チェンジ(2on2専用)`, `ジャンプ`, `アタック`, `ガン`, `ボム`, `ポッド`, `移動`, `ポーズ`) | Translate all 8 blue callout boxes: **Change (2-on-2 only)**, **Jump**, **Attack**, **Gun**, **Bomb**, **Pod**, **Move**, **Pause** |
| **`84`** | `77,312` (`0x12E00`) | `320×240` CI8 (512B TLUT) | `ov4:0x80153CD0` | Ending/Credits illustration A w/ `カスタムロボ V2` logo | Replace corner logo with **Custom Robo V2** |
| **`85`** | `77,312` (`0x12E00`) | `320×240` CI8 (512B TLUT) | `ov4` (Ending B) | Ending/Credits illustration B w/ `カスタムロボ V2` logo | Replace corner logo with **Custom Robo V2** |

> **Check before finalizing Phase 6**: Verify whether any unused/alt UI blocks (`ui[2..4]`, `ui[80..81]`, `ui[4]`, `ui[7]`) have text baked into sub-regions (`ui[4]`/`ui[81]` are `"CANNOBOT SYSTEM"` blueprint BG already in English!).

### B. `ov4_field_tex` (`0x62EAA0`, `ov4` table `0x8015A8BC`)

| Idx | Name | Dimensions & Format | Notes | Replacement |
|---:|---|---|---|---|
| **`187`** | `DRK_WARNING` | `64×32` RGBA16 (`+8` hdr) | Inverted/flipped UV red sign: `関係者以外 / 立入禁止` | Flip vertically to match UV: **RESTRICTED / KEEP OUT** |
| **`191`** | `DRK_SIYOU` | `16×32` RGBA16 (`+8` hdr) | Rotated/flipped vertical red sign: `使用禁止` | Match UV orientation: **OUT OF ORDER** (or **DO NOT USE**) |
| **`212`** | Marine Park arena banner | RGBA16 (`+8` hdr) | Missed at first: the header bytes give the size as powers of two, and the survey showed it at the wrong width | Redrawn |

### C. Battle stage textures (`0x1A6230`, 208 chained LZSS blocks)

16-colour TLUT + CI4 pixels, stored upside down. The compressed stage models hold offsets to them, so `tools/insert.py` writes each block back in place and fails if it no longer fits. All 208 were viewed; only the sushi stage has readable Japanese: `86` (tea cup), `91` (menu board), `99` (sign), all redrawn.

---

## 2. Graphics Confirmed Already English / Non-Text (Leave Unchanged)

- **Boot & Title**: `ui[0]` Noise logo (`128×112`), `ui[1]` Nintendo 64 logo (`128×112`), `ui[5]` `PUSH START` (`96×16`), `ui[6]` `NO CONTROLLER` (`128×16`), `ui[81]`/`ui[4]` `CANNOBOT SYSTEM` blueprints (`320×240`), `ui[80]` Stage 3D BG preview.
- **Battle HUD / Banners**: `ui[21..23]` (`1P VS 2P`, `1P VS 2P/3P`, `1P/2P VS 3P/4P`, `192×48`), `ui[38]` `3..2..1` (`128×36`), `ui[39]` `SHOOT!` (`160×48`), `ui[42]` `READY!` (`192×48`), `ui[43]` `BATTLE`, `ui[47..48]` `K.O.`, `ui[49]` `PERFECT` (`208×48`), `ui[50]` `SETUP!` (`160×48`), `ui[52..53]` `YOU WIN` (`208×48`), `ui[54..55]` `YOU LOSE` (`208×48`), `ui[56..57]` `1P WIN` (`176×48`), `ui[58..59]` `2P WIN` (`176×48`), `ui[60..61]` `DRAW` (`128×48`), `ui[62..63]` `THE` (`64×32`) + `END` (`80×32`), `ui[64]` `SECRET` (`64×20`), `ui[67]` `0..9, -` timer digits, `ui[79]` `TIME` (`192×6`), `ui[76..77]` small digits, `ui[86..92]` ammo/markers.
- **Inline `#A..#z` Icons**: `#F` (`OK`), `#U` (`LIFE`), `#G..#O` buttons (`A`/`B`/`C`/`R`/`L`/`Z`/`S`), `#P..#T` category plates, `#f..#t` rank/part letters & trophies — all universal icons/English letters.
- **In-World Field Textures already English**: `024: LV_BACK` (`WORLD NEWS`), `050..053: AM_POS / RAY_POS` (`CUSTOM / ROBO / RAY`), `104: MRN_FESTIVAL` (`FESTIVAL MARINE PARK`), `121..122, 159: PGEN` (`PARTS / CUSTOM PARTS`), `141..142: GR_TEX` (`G.ROBO CUP`), `155..156, 287..288: AM_KAN` (`CUSTOM ROBO / SPACE / KIT`), `205: MRN_WELCOM` (`WELCOME`), `245..246: GOLIATH_A/B`, `281: BIS_CHAMPION` (`CHAMPION`).
- **`ov4_portraits` (`37`), `ov7_tex` (`51`), `ov7_stage_bg` (`6`), `ov7_sky` (`9`)**: No Japanese text found.

---

## 3. UI Layout & Text-Box Measurements (Observed in `work/re/tour_jp/`)

- **Screen Resolution**: `320×240` (`NTSC` 60 Hz / `240p` framebuffer).
- **Mode Select (`ov12`)**: Five stacked `128×32` graphic plates centered over the logo (`y ≈ 40..200`); `Option` shows 12×12 font inside `CANNOBOT SYSTEM` frame.
- **File Select & Name Entry (`ov10`)**:
  - `FILE`: Box holds `ファイルを選択してください` (`FILE 1..3`), `~200` px wide.
  - **Name Entry**: Box header `名前：` (`6` char cap, cursor `《`), `13×5` char grid, 3 graphical/UI tabs `[Z] カタカナ | ひらがな | 英数字 [R]` (`英数字` tab ALREADY provides full `A-Z a-z 0-9 . @ ・`), footer `#A文字入力 #B一文字消す #S決定`.
- **Story Dialogue (`ov4`)**:
  - Left `48×48` CI8 portrait + 3 lines of `12×12` font (~`216–224` px horizontal space per line, `$R` linefeed, `$P` page break).
- **Dev Battle / Customize UI**: Scrollable dropdown lists and label+value boxes (`FUN_80041e70`/`FUN_80042100`); `Customize` shows Robo/Gun/Bomb/Pod/Legs list on left and part names on right.
