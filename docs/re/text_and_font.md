# Custom Robo V2 (JP) — Text, Font, Script & Credits Architecture

## 1. ROM Font & Character Tables (`ov0`)

- **Glyph Bitmaps**: `ROM 0x14B420..0x1529B0` (`0x7590` bytes) — **1,672** glyphs × **18 bytes** each (`12×12` 1bpp, 2 rows packed in 3 bytes MSB-first).
- **Runtime Glyph Cache**: `FUN_8002a390` (`0x8002A390`) expands each 18-byte glyph into **144 bytes** (`12×12` 4bpp with 1px black drop shadow) into `0x800ACBF0` (retrieved by `FUN_8002ad08`).
- **Charset LUT**: `RAM 0x80063A40` (`ROM 0x03EE40`) — 1,672 sorted `uint16` big-endian EUC-JP codes (`0xA1A1..0xEDA9`) binary-searched by `FUN_8002ad08`.
  - **Custom Glyphs**: Index `23` (`0xA1B8`, standard EUC-JP `仝`) holds **`©`** (`w=11`). Notice `仝２０００\u3000ＮＯＩＳＥ` in Credits renders as `©2000 NOISE`. Standard EUC-JP `0xA2AE` (`〓`) renders custom Roman numeral **`Ⅱ`** (`レイⅡ` = `Ray Mk II`).
- **Width LUT**: `RAM 0x80064750` (`ROM 0x03FB50`) — 1,672 `uint8` advance widths (`6..12` px).
  - Punctuation widths already present: `0xA1A4` `，` (`6`), `0xA1A5` `．` (`6`), `0xA1C6` `‘` (`6`), `0xA1C7` `’` (`6`), `0xA1C8` `“` (`6`), `0xA1C9` `”` (`6`), `0xA1A7` `：` (`6`), `0xA1A8` `；` (`7`), `0xA1A9` `？` (`6`), `0xA1AA` `！` (`6`), `0xA1BE` `‐` (`6`).
- **ASCII Punctuation Mapping (`FUN_8002ada0` @ `0x8002ADA0`)**:
  - `0-9`, `A-Z`, `a-z`: maps directly via `ch + 0xA380` -> full-width EUC-JP `0xA3B0..0xA3FA`.
  - 33 punctuation bytes at `ROM 0x04D8A0..0x04D8C1` map to `uint16` table at `ROM 0x04D8C4..0x04D906`:
    - **Quirks to fix in Phase 5**:
      - `0x20` `' '` -> `0xA1A1` (`w=7`, too wide for English words; narrow to `3..4` px).
      - `0x27` `"'"` -> `0xA1AD` (`´`, should point to `0xA1C7` `’`).
      - `0x2C` `','` -> `0xA1A2` (`、`, Japanese ideographic comma; change to `0xA1A4` `,`).
      - `0x2D` `'-'` -> `0xA1DD` (`−`, `w=9`; consider `0xA1BE` or tuned narrow hyphen).
      - `0x60` ``'`'`` -> `0xA1AE` (`｀`, can map to `0xA1C6` `‘`).

---

## 2. Screen Text & Icon Buffer Limits (`ov0`)

- **Glyph Queue**: `0x800D41E0` (counted at `0x800D4DE0`), hard cap **`256` (`0x100`) glyphs per screen** (`0xFF < count` prints debug `'フォントバッファがオーバーしました'`).
- **Inline Icon Queue**: `0x800D3F90` (counted at `0x800D4110`, 12B per entry, plus second queue `0x800D4118`), hard cap **`32` (`0x20`) icons per screen** (`0x1F < count`).
- **Inline `#X` Icon Table (`0x8006D584`, `53` entries `#A..#z`)**:
  - Dispatched in `FUN_8002f420` / `FUN_8002dc4c` whenever `'#'` (`0x23`) + ASCII letter is read, drawn via `FUN_8002d5c4`.
  - Pixel format: raw RGBA16 (`+0x200`/`+0x240`/`+0x120`/`+0x80`) + 8-byte `DF000000 00000000` tail.
  - Observed icons (`work/re/gfx_sheets/inline_icons_Az.png`):
    - `#A..#E` (`16×16`): Slot/Player badges `1..5` (note `#F` = **`OK`** `24×12`)
    - `#G`–`#O` (`12×12`): `(A)`, `(B)`, `(C)`, `[R]`, `[L]`, `[Z]`, `(S)` Start, Control Stick, `(X)` Cancel
    - `#P`–`#T` (`24×12`): Category plates — `#P` Robo, `#Q` Gun, `#R` Bomb, `#S` Pod, `#T` Legs
    - `#U` (`24×12`): `LIFE` badge; `#V..#Z`/`#a..#b` (`8×8`): cursor triangles/arrows/squares
    - `#f`–`#n` (`12×12`): Part letters (`B`, `D`, `F`, `G`, `H`, **`P` = `#k` Parts**, `S`, `C`, `T`)
    - `#o` (`12×12`): Beginner mark (`🔰`), `#p`: Skull, `#q`: Chick, `#r/#s/#t`: Gold/Silver/Bronze Trophies, `#u..#y`: Cyan pipe lines, `#z`: Target crosshair.
  - **Rule**: Keep `#X` tags verbatim in translated English strings (`#P`, `#I`, `#F`, `#S`, `#k`, `#A`, `#B`, etc.)!

---

## 3. 1-Byte vs 2-Byte String Parser Audit (ALL Overlays)

| Component | Functions | 1-Byte ASCII Safe? | Notes / Phase 5 Action |
|---|---|---:|---|
| Core `ov0` text boxes & width | `FUN_8002f6bc`, `FUN_8002f420`, `FUN_8002f754`, `FUN_8002dc4c` | **Yes** | Checks `< 0x20` or `> 0x7F` for 2B EUC-JP; routes `0x20..0x7F` through `FUN_8002ada0` (except `0x23` `'#'`). |
| `ov0` multiline UI textbox | `FUN_80040e88` | **Mostly yes** | Calls `FUN_8002f6bc` / `FUN_80058fb0` (`strlen`), uses 2-byte inline escape codes `\x00`/`\x5a`/`\x47+` (`c >= 0x47`). Keep `\x5a` (`$Z`-style UI breaks) intact! |
| `ov8` battle HUD/string draw | `FUN_8029d960`, `FUN_8029da58` | **Yes** | Both explicitly branch on `0x20 <= b <= 0x7F` via `FUN_8002ada0`. |
| `ov4` Misc banner helper | `FUN_80154234` | **Yes** | Explicitly branches on `0x20 <= b <= 0x7F` via `FUN_8002ada0`. |
| **`ov4` Story dialogue stepper, expander & drawer** | `FUN_801419d0`, `FUN_80141e10`, `FUN_8014210c` | **NO (steps `+2`)** | Unconditionally advance by `+2` (`pbVar6 += 2` / `param_1 += 2` / `DAT_801a8cc4 += 2`) after reading 2B non-`$` characters; `1,333` `op 0x10` dialogue strings also embed `#X` inline icons (incl. `#$` = icon `3` in `FUN_8002f754`). **Needs MIPS patch in Phase 5** (keep `#X` as 2B tokens and advance 1B for ASCII `0x20..0x7F`!). |
| **`ov4` 3D field floating labels** | `FUN_80148950`, `FUN_80148bcc` | **NO (steps `+2`)** | Unconditionally steps `+2` on non-NUL strings (`param_1 += 2`). **Needs MIPS patch in Phase 5**. |
| **`ov4` End Credits renderer** | `FUN_801534d0`, `FUN_8015374c` | **NO (steps `+2`)** | Unconditionally steps `+2`. **Needs MIPS patch in Phase 5** (plus note `©` = `0xA1B8`). |
| **`ov10` Name Entry & `ov0` `$Axx`/`$Bxx`** | `0x801AF140..0x801AF6E0`, `FUN_8003b324`, `FUN_8003b35c` | **NO (`sll 1`, 2B chars)** | Stores up to **6 × 2-byte chars** (12 bytes + NUL in `DAT_802206d8` / `DAT_800f4080`). Already has built-in full-width English tab `0x801B87F8` (`Ａ-Ｚａ-ｚ０-９．＠・`) — if `ov10` & `ov4` are kept compatible or patched for 1-byte ASCII, test `$A00`/`$B00` carefully! |

---

## 4. `ov4_story_scripts` Binary Format (`0x44B8B0..0x55FFBC`, 80 Chapters)

- Loaded and relocated by `FUN_80140e70` (`ov4`) into static `.bss` **`0x80180C60..0x801A8C60`** (`0x28000` = **`163,840` B RAM capacity**; largest vanilla decompressed block is `story[4]` at **`138,226` B = `0x21BF2`**, leaving **`25.6 KiB` headroom**). Across all 80 chapters, all **`18,168 / 18,168`** strings in `str_pool` are accounted for by `FUN_80140e70` relocations (`op 0x10` dialogue, `op 0x11` choices, `op 0x13`/`0x14`/`0x15` encyclopedia/tips/grand-battle topics, `op 0x0D`/`0x2F`/`0x30` & `ev 0x0B`/`0x0C` chapter/area titles, and internal keys `op 0x06`/`0x09`/`0x0B`/`0x0C`/`0x16`/`0x1D`/`0x1E`/`0x1F`/`0x21`/`0x22`/`0x26`/`0x28`/`0x2D`/`0x32` + `ev 0x02`/`0x04`).
- **Relocated Header at `0x80180C60`** (`DAT_801a8c60`):
  - `+0x00`: `uint32 total_size`
  - `+0x04`: `uint16 scene_count`, `+0x06`: `uint16 map_count`
  - `+0x08`: `uint32 str_pool_off` (relocated to `0x80180C60 + str_pool_off`)
  - `+0x0C`: `uint32 map_table_off` (array of `map_count` string offsets into `str_pool`, relocated `+ str_base`)
  - `+0x10..`: `scene_count` offsets to scene descriptors; each scene points to event entries containing opcode arrays (`8` bytes/op) & event arrays (`12` bytes/ev), whose string/data arguments at `+4` are relocated `+ str_base`.
- **Dialogue Control Codes (`$`)** handled in `FUN_801419d0` / `FUN_80141e10` / `FUN_8014210c`:
  - `$Axx`: Insert player name (`FUN_8003b324`)
  - `$Bxx`: Insert rival/flipped player name (`FUN_8003b35c`)
  - `$Cxx`: Set text color (`xx` = `00..09`)
  - `$D`: Trigger choice menu (`FUN_8014182c`)
  - `$Fxx`: Set speaker portrait frame/expression (`FUN_801424f0`)
  - `$P`: Page break / clear textbox after wait
  - `$R`: Newline (`y += 16`)
  - `$Sxx`: Set typewriter speed (`00` = default setting)
  - `$Vxx`: Screen shake effect
  - `$W`: Wait for `A` button press
- **Dialogue Box Geometry (Observed in `02c_story_dialogue` / `02f_story_pause` & `FUN_8014210c` / `FUN_80141e10`)**:
  - `FUN_8014210c` sets box width `0xCC` (`204` px) without portrait or `0xFC` (`252` px) with portrait (`0x34` = `52` px left offset -> `200` px text area width), showing **3 visible lines** (`$R` linefeed, `$P` page break).

---

## 5. End Credits (`ov4`, `0x80178880` -> `0x80180180..0x8018055C`)

- Rendered by `FUN_80153900` & `FUN_801537e4`:
  - `PTR_DAT_80178880` (`ROM 0x0A9760`) holds **17 pointers** (16 content slides `[0..15]` + empty string sentinel `[16]` `@ 0x8018055C`).
  - Each slide at `ROM 0x0B1060..0x0B143C` consists of consecutive `\0`-terminated strings ending with an extra `\0`:
    - First string = **Role Title** (`y = 0xA4`, purple/gold highlight, auto-centered via `FUN_801534d0`)
    - Remaining strings = **Member lines** shown **3 lines per page** (`y = 0xB4, 0xC0, 0xCC`), `0x1D1` (465) frames per page, auto-centered horizontally using `(-width + 320) >> 1`.

---

## 6. CRITICAL RULE: Internal `strcmp` Lookup Keys vs Display Text

`FUN_8005f130` (`strcmp`) is used pervasively to resolve assets, audio, stages, parts, maps, and script jumps by **exact EUC-JP string matching**:

| Category | ROM Locations Using Keys | Rule for Translation |
|---|---|---|
| **Audio SFX / BGM names** (`カーソル移動`, `決定ボタン音`, `ブザー音`, etc.) | Code literals in `ov0..ov12`, `ov4_story_scripts`, `battle[] +0xC0` | **DO NOT TRANSLATE** — internal sound table lookup keys! |
| **3D Models / VFX / Stage Asset keys** (`標準大砲`, `ミサイル１`, `爆発タイプＡ`, `ゴキブリ`, `ベーシックステージＶ２`) | `ov6_stage_3d`, `ov7_tex`, `ov7_*_fx`, `ov10_menu_3d`, `battle[] +0xA0/+0xC0`, `ov4_story_scripts` | Internal stage/VFX asset keys! Keep stage keys synchronized OR translate `ov6`/`ov10` display names cleanly separately from internal lookup keys (audit every consumer in Phase 2!). |
| **Maps / Scenes / Animations / Portraits** (`控室`, `リビング`, `道場街１`, portrait names, field textures) | `ov4_story_scripts`, `ov4_field_maps`, `ov4_portraits`, `ov1` room checks | **DO NOT TRANSLATE** internal map/scene/animation IDs! (Display location titles shown to player are separate strings — extract with structural context!). |
| **Dual-Use: Part Names (`0x3FAE70` / `0x418880` / `battle[]` / `ov1` / `ov4_story`)** | Parts table `+0x00` (`レイＩＩ`), `battle[] +0x104..+0x194`, `ov1`, story rewards (`$19`/`$1A`/debug) | **Translate identically across ALL tables** via glossary/ID lookup so part `strcmp` calls (`FUN_8014b358` etc.) continue matching seamlessly! |
