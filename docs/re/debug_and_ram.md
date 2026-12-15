# Custom Robo V2 (JP) — Debug Menus, Save Format & Key RAM Addresses

## 1. Key Resident Engine Globals (`ov0`)

| Address | Symbol | Purpose |
|---|---|---|
| `0x80063880` | `DAT_80063880` | Points to `0x80000400` (`~150 KiB` LZSS DMA staging buffer `0x80000400..0x80025C60`). |
| `0x8006EE10` | Overlay Table | 13 × `0x24`-byte descriptors (`ov0..ov12`), ROM `0x04A210`. |
| `0x80063A40` | Font Charset | 1,672 sorted `uint16` EUC-JP glyph codes (`ROM 0x03EE40`). |
| `0x80064750` | Font Widths | 1,672 `uint8` glyph advance widths (`ROM 0x03FB50`). |
| `0x8006D584` | Inline Icons | 53 pointers (`#A..#z`), NULL-terminated at `0x8006D658`. |
| `0x800776D0` | Pad / Analog | Active controller state; `0x800776D2`/`D3` = stick `X`/`Y`, **`0x800776D6`** = newly-pressed buttons bitmask. |
| `0x800ACBB4` | Analog X/Y | `FUN_80028140(p)` reads `+p*0x10` (`ax`), `FUN_80028190(p)` reads `0x800ACBB5 + p*0x10` (`ay`). Menu navigation uses Analog Stick (`ay=28000` down / `-28000` up)! |
| `0x800D3F90` | Icon Queue | 32-entry max (`0x800D4110` count, `0x800D4118` secondary). |
| `0x800D41E0` | Glyph Queue | 256-entry max (`0x800D4DE0` count). |
| `0x800F1BC0` | `DAT_800f1bc0` | **Master Game State (`0..4`)**: `1` = Boot Debug Menu, `2` = Scenario (`ov4`), `3` = Menu/VS, `4` = Title/Logos (`ov12`). |
| `0x800F1BC4` | `DAT_800f1bc4` | Master state transition countdown (`FUN_800329bc`). |
| `0x800F4080` | `DAT_800f4080` | Active player name (`$A00` via `FUN_8003b324`, max 6 EUC-JP chars / 12B + NUL; `$B00` flipped at `0x800F4890`). |

### Controller Bitmask (`DAT_800776D6`)
Standard N64 `OSContPad` halfword:
- `0x8000` = `A`, `0x4000` = `B`, `0x2000` = `Z`, `0x1000` = `START`
- `0x0800` = `D-Up`, `0x0400` = `D-Down`, `0x0200` = `D-Left`, `0x0100` = `D-Right`
- `0x0020` = `L`, `0x0010` = `R`, `0x0008` = `C-Up`, `0x0004` = `C-Down`, `0x0002` = `C-Left`, `0x0001` = `C-Right`

---

## 2. Built-In Developer Debug Menus & Verified Warp Pokes

### A. Boot Debug Menu (`ov0`, `FUN_800329bc`)
Build label displayed at top: **`SEP 9 2000 211517`**.
- **How to Trigger Headlessly**:
  ```bash
  --poke 15:0x800F1BC0:00000001 --poke 15:0x800F1BC4:00000002
  ```
- **Menu Options** (`ay=28000` moves cursor, `A` confirms):
  1. **`開発用バトル` (Dev Battle)**: Launches directly into Arena + Start menu (`MAIN`: Resume, 2P Viewer, Battle selector out of all 388 configs, Stage selector out of all 45 stages, Sky selector, **Parts Setup 1 & 2** / Customize all parts, Textures, 1P Viewer, Field list, etc.).
  2. **`開発用シナリオ` (Dev Scenario)**: Launches Scenario mode with debug flag enabled (`ov4`).
  3. **`製品版` (Retail Mode)**: Boots into Logos -> Title (`ov12`).
  4. **`容量` (`FUN_8003245c`)**: Displays `VOLUME` ROM size calculations (`ov0` `0x80031EB0..`).
  5. **`セグメント`**: Displays overlay segment table.
  6. **`ハング情報`**: Displays EEPROM crash/hang diagnostic log.

### B. Scenario Debug Menu (`ov4`, `FUN_80152504` via `FUN_80152ea8`)
- Opened from `ov1` (`FUN_80129648`): when `DAT_801352a0 != 0` and player is in free-roam (`*DAT_80135290 == 0` and not mid-script) pressing `C-Down` (`DAT_800776d6 & 0x0004`) opens the full **`ov4` Debug Menu**:
  - `MAP` / `MAP MODEL` / `CHAR` / `VOLUME` / `CHAPTER` (jump to ANY of the 80 story blocks `0..79` including **`ＥＤ開始` [31]..`ＥＤ完` [36]**, **`ブロンズ・タワー` [76]..`ＥＤ激闘編` [79]**!) / `ACTOR` / `ETC` (`マックス状態に変身` unlock-all, `全館で#kをゲット`) / `SE` / `BGM`.

---

## 3. Mode Unlocks, Credits & Save Data (EEPROM)

- **VS / 2-on-2 / Free Battle Unlock (`ov12`, `0x801C7FA4`)**:
  - `FUN_8019f090` scans saved Robo unlock bits via `FUN_8003b7d4(0..63)`. On a blank EEPROM, `DAT_801c7fa4 == 0`, which blocks VS/2on2/Free Battle with a buzzer (`0x801A1898`).
  - **Quick Override Poke**: `--poke 620:0x801C7FA4:00000001` unlocks all Battle modes on the Mode Select screen (or use an `.eep` from Scenario Mode after unlocking a Robo / stages).
- **Name Entry (`ov10`)**:
  - Cursor/buffer `DAT_802206d8`, character count `DAT_802206e8` (max `6`, `0x801AF5AC`), character page index `DAT_802206c4` (`0`=Katakana, `1`=Hiragana, `2`=Full-width English/Digits `0x801B87F8`).
- **Story Script RAM Buffer (`ov4`)**:
  - Active decompressed script lives at `0x80180C60..0x801A8C60` (`DAT_801a8c60 = 0x80180C60`, `0x28000` = `163,840` bytes `.bss` span).
- **End Credits (`ov4`, `FUN_80153330` / `FUN_801537e4` / `FUN_80153900`)**:
  - Slide index `DAT_8025d990` (`0..15`), frame timer `DAT_8025d994` (`0..465` ticks per 3-line page). Pointer table at `0x80178880`, strings at `0x80180180..0x8018055C`.
  - Also accessible directly via Scenario Chapters `[31..36]` (*A New Journey* endings) and `[79]` (*The Grand Battle* ending).
- **EEPROM Type**: 16-Kbit (`2,048` bytes, `SaveType = Eeprom 16KB`; modified builds set the N64 Advanced Homebrew Header `0x3C..0x3F = b"EDJ\x20"` so emulators and flashcarts auto-select 16-Kbit EEPROM) handled via `FUN_8004bf38` / `FUN_8004c118` (`--sav` / `--sav-out` in `tools/n64_emu.py`).
