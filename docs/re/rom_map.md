# Custom Robo V2 (JP) — ROM Map

- **File**: `rom/crv2.z64`
- **Format**: N64 Big-Endian (`.z64`), 16 MiB (`0x1000000` bytes)
- **Header**: Title `"CUSTOM ROBO V2      "`, Game Code `NCZJ`, Version `0`, CIC-6102 (`CRC1 = 0x079501B9`, `CRC2 = 0xAB0232AB`), Entry PC `0x80025C00` (jumps to `0x800462C0`)
- **SHA-1**: `f9515c2482af8df791339536f60260509c424f6a`
- **ROM Expansion**: Padded 24 MiB copy (`0x1800000`, `0xFF`-filled) boots cleanly in headless `parallel_n64_libretro` (smoke test exited 0). Tail assets/scripts can be safely placed beyond `0x1000000` (modulo updating 32-bit ROM offsets/tables) or inside the `338,448` B tail pad `0xFAD5F0..0x1000000`.

---

## Top-Level ROM Layout (`0x000000..0x1000000`)

| ROM Range | Size | Format | Description / Primary Consumers |
|---|---:|---|---|
| `0x000000..0x000040` | `0x40` | Raw header | N64 PI header (`NCZJ`, `CUSTOM ROBO V2`, Entry `0x80025C00`) |
| `0x000040..0x001000` | `0xFC0` | IPL3 | CIC-6102 bootcode (`0x000040..0x001000`) |
| `0x001000..0x001060` | `0x60` | Code | Entry stub at `0x80025C00` |
| `0x001060..0x052990` | `0x51930` | Code + Data | **`ov0`** (Resident engine, LZSS, font/text, UI, audio, DMA, debug menus) |
| `0x052990..0x05E990` | `0xC000` | Code + Data | **`ov1`** (Field / Story controller) |
| `0x05E990..0x061CE0` | `0x3350` | Code + Data | **`ov2`** (VS Demo / Quick Battle setup) |
| `0x061CE0..0x06D480` | `0xB7A0` | Code + Data | **`ov3`** (Part browser / stats UI) |
| `0x06D480..0x0B1A90` | `0x44610` | Code + Data | **`ov4`** (Story/Campaign engine, dialogue, field sprites, credits, debug menu) |
| `0x0B1A90..0x0B1C40` | `0x1B0` | Code + Data | **`ov5`** (Battle Controls diagram modal) |
| `0x0B1C40..0x0D0120` | `0x1E4E0` | Code + Data | **`ov6`** (3D Robo & Stage geometry/texture loader) |
| `0x0D0120..0x100D80` | `0x30C60` | Code + Data | **`ov7`** (Battle loop, combat HUD, battle debug menu, parts/effects) |
| `0x100D80..0x127370` | `0x265F0` | Code + Data | **`ov10`** (Customize, Name Entry, Towers, Save/Load UI) |
| `0x127370..0x12C080` | `0x4D10` | Code + Data | **`ov11`** (Battle Fort / Arcade setups) |
| `0x12C080..0x147F00` | `0x1BE80` | Code + Data | **`ov8`** (Battle AI, stage physics, battle string renderer) |
| `0x147F00..0x148650` | `0x750` | Code + Data | **`ov9`** (Battle VFX controller) |
| `0x148650..0x14B420` | `0x2DD0` | Code + Data | **`ov12`** (Logos, Title screen, Mode Select) |
| `0x14B420..0x1529B0` | `0x7590` | Raw 1bpp | ROM Font bitmaps: 1,672 × 18-byte `12×12` 1bpp glyphs (`FUN_8002a390`) |
| `0x1529B0..0x1A6228` | `0x53878` | LZSS (×45) | **`ov6_stage_3d`**: 45 battle stage 3D geometry blocks (`ov6` `0x8015C374`) |
| `0x1A6230..0x1E8C88` | `0x42A58` | LZSS (×208) | **`ov6_stage_tex`**: 208 chained battle stage texture blocks (`ov6` `FUN_80157c40`) |
| `0x1E8C90..0x210B1C` | `0x27E8C` | LZSS (×46) | **`ov10_menu_3d`**: 46 stage select 3D thumbnail models (`ov10` `0x801B3E9C`) |
| `0x210B20..0x30B480` | `0xFA960` | Raw 3D (`FUN_8003a310`) | **`ov6_robo_3d`**: 347 Robo/part 3D models + float tracks (`ov6` `0x8015AB64`) |
| `0x30B480..0x3E7F40` | `0xDCAC0` | LZSS + raw | 6 battle/stage asset sub-blocks indexed by `ov0` (`0x80031EB0..`) & `ov6` (`0x8014B664..`): `0x30B480`, `0x311F70`, `0x371F70`, `0x396F20`, `0x3B78A0`, `0x3D6B10` |
| `0x3E7F40..0x3FAE64` | `0x12F24` | LZSS (×51) | **`ov7_tex`**: 51 pod/bomb/character billboard sprites (`ov7` `0x801CC094`, `FUN_801b89b0`) |
| `0x3FAE70..0x41F790` | `0x24920` | Raw structs | Parts tables (6 sub-tables + `0x40`B tail params `0x41F790..0x41F7D0`): `0x3FAE70..0x3FF388` (+8B pad to `0x3FF390`) = `66 × 0x10C` B Robo records (`+0x00` 32B name, `+0x88`/`+0xCC` internal keys); `0x3FF390..0x414E10` = `66 × 0x540` B Robo anim/SFX key tables (`+0x00` 32B name); `0x414E10..0x418872` (+14B pad to `0x418880`) = `47 × 0x13E` B Gun records (`+0x00` 32B name); `0x418880..0x41B79C` (+4B pad to `0x41B7A0`) = `45 × 0x10C` B Bomb records (`+0x00` 32B name); `0x41B7A0..0x41ED38` (+8B pad to `0x41ED40`) = `49 × 0x118` B Pod records (`+0x00` 32B name); `0x41ED40..0x41F790` = `24 × 0x6E` B Legs records (`+0x00` 32B name) |
| `0x41F7D0..0x435FB4` | `0x167E4` | LZSS (×6) | **`ov7_stage_bg`**: 6 battle background/skybox 3D assemblies (`ov7` `0x801C33A4`) |
| `0x435FC0..0x449018` | `0x13058` | LZSS (×9) | **`ov7_sky`**: 9 stage backdrop images (`ov7` `0x801C3488`) |
| `0x449020..0x44B8B0` | `0x2890` | Raw DL/structs | **`ov7`** battle HUD/effect meshes & cubes (`FUN_801a6a38` @ `0x449020`, `FUN_801a6c18` @ `0x44A9D0`) |
| `0x44B8B0..0x55FFBC` | `0x11470C` | LZSS (×80) | **`ov4_story_scripts`**: All 80 chapters/scenes (`0..36` *A New Journey* + EDs, `37..41` demos, `42..79` *The Grand Battle* + Towers + ED; `ov4` `0x80156DC4`) |
| `0x55FFC0..0x62EA9C` | `0xCEADC` | LZSS (×115) | **`ov4_field_maps`**: 115 overworld/room 3D map geometry blocks (`ov4` `0x8015A354`) |
| `0x62EAA0..0x673CA0` | `0x45200` | LZSS (×290) | **`ov4_field_tex`**: 290 overworld RGBA16/RGBA32 textures (`ov4` `0x8015A8BC`) |
| `0x673CA0..0x84F930` | `0x1DBC90` | Raw CI8 chunks | **`ov4` sprite sheets**: 87 × `0x400`-byte (`32×32`) sprite frame banks (`FUN_8014ba64`, table `0x8015B580`) |
| `0x84F930..0x897538` | `0x47C08` | LZSS (×37) | **`ov4_portraits`**: 37 character portrait banks (`512B TLUT + N×48×48` CI8, `ov4` `0x801571AC`) |
| `0x897538..0x8D7300` | `0x3FDC8` | Offset table | Audio sequence / SFX / waveform data table (referenced `ov0` `0x80031EC0`, `ov7` `0x801BEF14`) |
| `0x8D7300..0x92CF3C` | `0x55C3C` | LZSS (×93) | **`ov0_ui_gfx`**: 93 UI/title/HUD/banner/button/controls graphics (`ov0` `0x8006EC90`, `FUN_80033d70`) |
| `0x92CF40..0x94DAE4` | `0x20BA4` | LZSS (×68) | **`ov7_missile_fx`**: 68 missile/shot 3D effects (`ov7` `0x801CC3D0`, `FUN_801ba110`) |
| `0x94DAF0..0x96BE08` | `0x1E318` | LZSS (×21) | **`ov7_bomb_fx`**: 21 bomb explosion 3D effects (`ov7` `0x801CC5F0`, `FUN_801baa80`) |
| `0x96BE10..0x979CD8` | `0xDEC8` | LZSS (×24) | **`ov7_leg_fx`**: 24 leg dash/jump 3D effects (`ov7` `0x801CC2E0`, `FUN_801b970c`) |
| `0x979CE0..0x980340` | `0x6660` | LZSS (×5) | **`ov9_effects`**: 5 battle VFX containers (`ov9` `0x802856E0`) |
| `0x980340..0x9B6020` | `0x55CE0` | Raw structs | 388 × `0x238`-byte battle encounter configs (title, stage key, AI/BGM key, opponent name, parts keys) |
| `0x9B6020..0x9B6600` | `0x5E0` | Raw structs | Preset / parameter tail before audio banks |
| `0x9B6600..0xFAD5F0` | `0x5F6FF0` | N64 Audio | `"N64 PtrTablesV2"` instrument/sample banks & sequences (`ov0` `0x8006D660`) |
| `0xFAD5F0..0x1000000` | `0x52A10` | `0xFF` padding | `338,448` bytes of untouched `0xFF` ROM free space |

---

## Overlay Table (`ROM 0x04A210`, `RAM 0x8006EE10`, 13 × `0x24` bytes)

Note: `ov0` covers `0x001060..0x052990` directly (resident in RDRAM at `0x80025C60`). Overlays `ov1..ov12` share overlapping RDRAM slots:
- Slot A (`0x80129290`): `ov1`, `ov2`, `ov3`
- Slot B (`0x8013C5A0` / `0x80140940`): `ov4` (`0x8013C5A0..0x80272610`), `ov5` (`0x80140940..0x80149950`)
- Slot C (`0x80149950`): `ov6` (`0x80149950..0x8019EBA0`)
- Slot D (`0x8019EBA0`): `ov7` (`..0x80285060`), `ov10` (`..0x80278CE0`), `ov12` (`..0x801DCBF0`)
- Slot E (`0x80278CE0`): `ov11`
- Slot F (`0x80285060`): `ov8` (`..0x802E42B0`), `ov9` (`..0x802E18B0`)

| Idx | ROM Range | Size | RAM Dest | `.text` Range | `.data` Range | `.bss` Range |
|---:|---|---:|---|---|---|---|
| `0` | `0x001060..0x052990` | `0x51930` | `0x80025C60` | `0x80025C60..0x80063880` | `0x80063880..0x80077590` | `0x80077590..0x80129290` |
| `1` | `0x052990..0x05E990` | `0x0C000` | `0x80129290` | `0x80129290..0x8012F2D0` | `0x8012F2D0..0x80135290` | `0x80135290..0x8013C5A0` |
| `2` | `0x05E990..0x061CE0` | `0x03350` | `0x80129290` | `0x80129290..0x8012BB40` | `0x8012BB40..0x8012C5E0` | `0x8012C5E0..0x80140940` |
| `3` | `0x061CE0..0x06D480` | `0x0B7A0` | `0x80129290` | `0x80129290..0x80132280` | `0x80132280..0x80134A30` | `0x80134A30..0x80149380` |
| `4` | `0x06D480..0x0B1A90` | `0x44610` | `0x8013C5A0` | `0x8013C5A0..0x80156DB0` | `0x80156DB0..0x80180BB0` | `0x80180BB0..0x80272610` |
| `5` | `0x0B1A90..0x0B1C40` | `0x001B0` | `0x80140940` | `0x80140940..0x80140AB0` | `0x80140AB0..0x80140AF0` | `0x80140AF0..0x80149950` |
| `6` | `0x0B1C40..0x0D0120` | `0x1E4E0` | `0x80149950` | `0x80149950..0x8015A280` | `0x8015A280..0x80167E30` | `0x80167E30..0x8019EBA0` |
| `7` | `0x0D0120..0x100D80` | `0x30C60` | `0x8019EBA0` | `0x8019EBA0..0x801C33A0` | `0x801C33A0..0x801CF800` | `0x801CF800..0x80285060` |
| `8` | `0x12C080..0x147F00` | `0x1BE80` | `0x80285060` | `0x80285060..0x8029E6F0` | `0x8029E6F0..0x802A0EE0` | `0x802A0EE0..0x802E42B0` |
| `9` | `0x147F00..0x148650` | `0x00750` | `0x80285060` | `0x80285060..0x802856D0` | `0x802856D0..0x802857B0` | `0x802857B0..0x802E18B0` |
| `10` | `0x100D80..0x127370` | `0x265F0` | `0x8019EBA0` | `0x8019EBA0..0x801B3760` | `0x801B3760..0x801C5190` | `0x801C5190..0x80278CE0` |
| `11` | `0x127370..0x12C080` | `0x04D10` | `0x80278CE0` | `0x80278CE0..0x80279480` | `0x80279480..0x8027D9F0` | `0x8027D9F0..0x8027D9F0` |
| `12` | `0x148650..0x14B420` | `0x02DD0` | `0x8019EBA0` | `0x8019EBA0..0x801A16E0` | `0x801A16E0..0x801A1970` | `0x801A1970..0x801DCBF0` |
