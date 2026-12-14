# Custom Robo V2 (JP) — Compression (`FUN_80027250`)

All 15 compressed asset archives (`1,098` individual blocks total) use a single 12-bit sliding-window LZSS algorithm decoded by `FUN_80027250` (`ov0`, `ROM 0x002650`).

> **Note on `FUN_8003a310`**: Despite decompress-like loop structure, `FUN_8003a310` is **not** general-purpose compression — it unpacks 3D skeletal/keyframe float-track records for `ov6_robo_3d` (`0x210B20`) and `ov7` HUD/effect meshes (`0x449020`). No text resides inside `FUN_8003a310` tracks.

---

## Container Format (`>III`)

Each compressed block starts with a 12-byte big-endian header:

| Offset | Field | Meaning |
|---:|---|---|
| `+0x00` | `uint32 w0` | 4-byte-aligned total ROM block size (`(12 + len(stream) + 3) & ~3`). Chained blocks step by `pos += w0`. |
| `+0x04` | `uint32 w1` | `len(stream) + 4`. `FUN_80027250` stops when its input cursor reaches `src + 8 + w1 == src + 12 + len(stream)`. |
| `+0x08` | `uint32 decomp_sz` | Exact decompressed byte count. |
| `+0x0C` | `stream[..]` | LZSS bitstream followed by `0..3` zero padding bytes to reach `w0`. |

---

## Bitstream & Ring Buffer (`FUN_80027250`)

- **Ring buffer**: `4096` bytes (`0x1000`), **zero-initialized** (`0x00` in every slot).
- **Initial write cursor**: `rpos = 0xFEE` (`4078`).
- **Flag byte**: Read 1 byte at a time and consumed **LSB-first** (`bit = 0..7`):
  - **Bit `== 1` (literal)**: Read 1 byte `b`; append to output and write `ring[rpos] = b`, `rpos = (rpos + 1) & 0xFFF`.
  - **Bit `== 0` (back-reference)**: Read 2 bytes `(b1, b2)`:
    - `off = b1 | ((b2 & 0xF0) << 4)` (12-bit ring-buffer address `0..4095`)
    - `length = (b2 & 0x0F) + 3` (`3..18` bytes)
    - Repeat `length` times: `b = ring[off]; off = (off + 1) & 0xFFF; out.append(b); ring[rpos] = b; rpos = (rpos + 1) & 0xFFF`.

### Encoder Constraints (`tools/crv2_lz.py`)
- Distances in ring history are `1 <= dist <= 4095` (`dist == 4096` is invalid because `off == rpos` would read pre-existing stale bytes before overwriting).
- Self-overlapping copy (`dist < length`) matches repeating periods (including `dist = 1` RLE byte runs) cleanly.
- Pre-initialized zero slots `ring[0xFDC..0xFED]` (`4060..4077`) are guaranteed zero and untouched while `pos < 4060`, safely compressing leading zeros even at `pos = 0`.
- `DAT_80063880` (`0x80000400`): compressed staging buffer in RDRAM (`0x80000400..0x80025C60` = `153,696` bytes) used by `FUN_8003a87c` + `FUN_80027250` before decompressing into destination RAM. Keep individual recompressed blocks safely well under `150 KiB` (all current blocks are `<= 78 KiB`).

---

## Verified LZSS Archives (`1,098` Blocks)

| Archive | Base ROM | Blocks | Offset Table / Method | Contains Translated Assets? |
|---|---|---:|---|---|
| `ov6_stage_3d` | `0x1529B0` | 45 | `ov6` `0x8015C374` | 3D geometry only |
| `ov6_stage_tex` | `0x1A6230` | 208 | Chained via `w0` (`ov6` `FUN_80157c40`) | Stage textures (check for signs if needed) |
| `ov10_menu_3d` | `0x1E8C90` | 46 | `ov10` `0x801B3E9C` | 3D stage icons only |
| `ov7_tex` | `0x3E7F40` | 51 | `ov7` `0x801CC094` | Pod/bomb/character 2D/3D sprites (no text) |
| `ov7_stage_bg` | `0x41F7D0` | 6 | `ov7` `0x801C33A4` | 3D background domes |
| `ov7_sky` | `0x435FC0` | 9 | `ov7` `0x801C3488` | Background skyboxes |
| **`ov4_story_scripts`** | `0x44B8B0` | 80 | `ov4` `0x80156DC4` | **Yes — all Story/Grand Battle/ED scripts** |
| `ov4_field_maps` | `0x55FFC0` | 115 | `ov4` `0x8015A354` | 3D field rooms/maps |
| **`ov4_field_tex`** | `0x62EAA0` | 290 | `ov4` `0x8015A8BC` | **Yes — in-world Japanese signs (`187`, `191`)** |
| `ov4_portraits` | `0x84F930` | 37 | `ov4` `0x801571AC` | Character portraits (`48×48` CI8, no text) |
| **`ov0_ui_gfx`** | `0x8D7300` | 93 | `ov0` `0x8006EC90` | **Yes — UI buttons, title, banners, controls** |
| `ov7_missile_fx` | `0x92CF40` | 68 | `ov7` `0x801CC3D0` | 3D missile VFX |
| `ov7_bomb_fx` | `0x94DAF0` | 21 | `ov7` `0x801CC5F0` | 3D explosion VFX |
| `ov7_leg_fx` | `0x96BE10` | 24 | `ov7` `0x801CC2E0` | 3D leg VFX |
| `ov9_effects` | `0x979CE0` | 5 | `ov9` `0x802856E0` | 3D battle VFX |

Verification: `tests/test_compression.py` (`tools/check.py`) decompresses **1,098/1,098** blocks matching `len(raw) == decomp_sz`, tests edge-case lossless round-trips, and verifies real-block recompression within `1.05x` of original ROM size.
