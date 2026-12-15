"""Extract all localizable text and verified dual-key sync sites from rom/crv2.z64."""
from __future__ import annotations

import collections
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import crv2_rom
import crv2_text

ROM_PATH = ROOT / "rom" / "crv2.z64"
TEXT_DIR = ROOT / "text"

RELOC_OPS = {
    0x06, 0x09, 0x0B, 0x0C, 0x0D, 0x10, 0x11, 0x13, 0x14, 0x15, 0x16,
    0x1D, 0x1E, 0x1F, 0x21, 0x22, 0x26, 0x28, 0x2D, 0x2E, 0x2F, 0x30, 0x32,
}
RELOC_EVS = {2, 4, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F}
STORY_DISPLAY_OPS = {"op_10", "op_11"}
STORY_TOPIC_OPS = {"op_13", "op_14", "op_15", "ev_0D", "ev_0E", "ev_0F"}
STORY_ARENA_OPS = {"op_0D", "op_2F", "op_30", "ev_0B", "ev_0C"}

# Exact SFX / BGM / engine utility JAL addresses in ov0..ov12 used to auto-classify internal keys
INTERNAL_CALLEE_TAGS = {
    0x80030A10,  # SFX
    0x8003041C,  # SFX extended
    0x80030880,  # SFX named
    0x80031484,  # BGM / jingle playback
    0x80031A60,  # BGM
    0x80031B80,  # BGM transition
    0x80058F30,  # osSyncPrintf
    0x8012EF20,  # Menu token ($A)
    0x8014FC7C,  # 3D animation clip playback
}


def _save_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")


def _load_existing_en(path: Path) -> dict[str, dict[str, str]]:
    """Return {id: {'en': ..., 'desc_en': ...}} so re-extract never clobbers translations."""
    if not path.is_file():
        return {}
    old = json.loads(path.read_text(encoding="utf-8"))
    items = old if isinstance(old, list) else old.get("entries", [])
    saved: dict[str, dict[str, str]] = {}
    for row in items:
        if isinstance(row, dict) and "id" in row:
            saved[row["id"]] = row
    return saved


def _apply_saved_en(rows: list[dict], path: Path, force: bool) -> list[dict]:
    if force:
        return rows
    saved = _load_existing_en(path)
    for row in rows:
        old = saved.get(row["id"])
        if not old:
            continue
        if old.get("en"):
            row["en"] = old["en"]
        if "notes" in row and old.get("notes") and not row["notes"]:
            row["notes"] = old["notes"]
        if "fields" in row and isinstance(old.get("fields"), list):
            old_f = {f.get("field"): f.get("en", "") for f in old["fields"]}
            for f in row["fields"]:
                if old_f.get(f["field"]):
                    f["en"] = old_f[f["field"]]
        if "desc" in row and isinstance(old.get("desc"), dict) and old["desc"].get("en"):
            row["desc"]["en"] = old["desc"]["en"]
    return rows


def _is_valid_cstr(raw: bytes) -> bool:
    if not raw:
        return False
    has_text = False
    i = 0
    n = len(raw)
    while i < n:
        b = raw[i]
        if 0x20 <= b <= 0x7E or b in (0x09, 0x0A, 0x0D):
            if b >= 0x21:
                has_text = True
            i += 1
        elif 0xA1 <= b <= 0xFE and i + 1 < n and 0xA1 <= raw[i + 1] <= 0xFE:
            has_text = True
            i += 2
        else:
            return False
    if not has_text:
        return False
    decoded = crv2_text.decode_crv2(raw)
    return not re.search(r"\[[0-9A-F]{2}\]", decoded)


def _slot_cap(rom: bytes, pos: int, end_lim: int, is_richtext: bool) -> int:
    """Measure allocated slot bytes (up to next 4-byte non-zero aligned field) including terminator."""
    if is_richtext:
        raw = crv2_text.read_richtext_bytes(rom, pos)
        end = pos + len(raw) + 2
    else:
        nul = rom.index(0, pos, end_lim)
        end = nul + 1
    while end < end_lim and rom[end] == 0 and (end - pos) % 4 != 0:
        end += 1
    while end + 3 < end_lim and rom[end : end + 4] == b"\x00\x00\x00\x00":
        end += 4
    return end - pos


def _next_ref(end: int, d_ptrs, t_refs) -> int:
    """First address after a string's text that the overlay points to. Its padding can hold an empty string that is
    used on its own: a building's blank second name, the catch-all row that ends a table."""
    return min((t for t in (*d_ptrs, *t_refs) if t > end), default=1 << 32)


def _scan_ov_refs(rom: bytes, ov: crv2_rom.OverlayInfo):
    """Return (data_ptrs: ram->[ptr_rom_offs], text_refs: ram->[(hi_rom, lo_rom, kind, jal_tgt)])."""
    d_rom = ov.rom_start + (ov.data_start - ov.text_start)
    data_ptrs: dict[int, list[int]] = collections.defaultdict(list)
    for off in range(d_rom, ov.rom_end - 3, 4):
        val = struct.unpack_from(">I", rom, off)[0]
        if ov.data_start <= val < ov.bss_start:
            data_ptrs[val].append(off)

    t_start = ov.rom_start
    t_end = d_rom
    words = struct.unpack_from(f">{(t_end - t_start) // 4}I", rom, t_start)
    jals = [None] * len(words)
    for idx, w in enumerate(words):
        if (w >> 26) == 3:
            pc = ov.text_start + idx * 4
            jals[idx] = (pc & 0xF0000000) | ((w & 0x03FFFFFF) << 2)

    lui_state: dict[int, tuple[int, int]] = {}
    text_refs: dict[int, list[dict]] = collections.defaultdict(list)
    at_target: dict[int, dict[int, tuple[int, int]]] = {}  # registers as a forward branch leaves them
    far_hi: dict[int, int] = {}  # LUI reached through a branch -> that branch's target; the low half follows at once
    for idx, w in enumerate(words):
        op = w >> 26
        rs = (w >> 21) & 0x1F
        rt = (w >> 16) & 0x1F
        imm = w & 0xFFFF
        if idx in at_target:
            prev = words[idx - 2]
            if prev >> 16 == 0x1000 or prev >> 26 == 2 or prev == 0x03E00008:  # b, j, jr ra: no fall-through
                lui_state.clear()
            for reg, st in at_target[idx].items():
                if reg not in lui_state:
                    lui_state[reg] = st
                    far_hi[st[1]] = idx
        if op in (0x01, 0x04, 0x05, 0x06, 0x07, 0x14, 0x15, 0x16, 0x17) and 1 < imm < 0x8000:
            left = dict(lui_state)
            slot = words[idx + 1]
            if slot >> 26 == 0x0F:
                left[(slot >> 16) & 0x1F] = ((slot & 0xFFFF) << 16, idx + 1)
            for reg, st in left.items():
                at_target.setdefault(idx + 1 + imm, {}).setdefault(reg, st)
        if op == 0x0F:
            lui_state[rt] = ((imm << 16) & 0xFFFFFFFF, idx)
        elif op in (0x09, 0x08):
            if rs in lui_state:
                hi, hi_idx = lui_state[rs]
                if idx - hi_idx <= 24 or idx - far_hi.get(hi_idx, -99) <= 2:
                    simm = imm - 0x10000 if (imm & 0x8000) else imm
                    addr = (hi + simm) & 0xFFFFFFFF
                    if ov.data_start <= addr < ov.bss_start:
                        jal = None
                        for j in range(idx + 1, min(len(jals), idx + 14)):
                            if jals[j] is not None:
                                jal = jals[j]
                                break
                        text_refs[addr].append({
                            "hi_rom": t_start + hi_idx * 4,
                            "lo_rom": t_start + idx * 4,
                            "mode": "ADDIU",
                            "jal": f"0x{jal:08X}" if jal else None,
                        })
                if rt == rs:
                    lui_state.pop(rt, None)
            elif rt != 0:
                lui_state.pop(rt, None)
        elif op == 0x0D:
            if rs in lui_state:
                hi, hi_idx = lui_state[rs]
                if idx - hi_idx <= 24 or idx - far_hi.get(hi_idx, -99) <= 2:
                    addr = (hi | imm) & 0xFFFFFFFF
                    if ov.data_start <= addr < ov.bss_start:
                        jal = None
                        for j in range(idx + 1, min(len(jals), idx + 14)):
                            if jals[j] is not None:
                                jal = jals[j]
                                break
                        text_refs[addr].append({
                            "hi_rom": t_start + hi_idx * 4,
                            "lo_rom": t_start + idx * 4,
                            "mode": "ORI",
                            "jal": f"0x{jal:08X}" if jal else None,
                        })
            if rt != 0:
                lui_state.pop(rt, None)
        elif op in (0x01, 0x03, 0x04, 0x05, 0x06, 0x07, 0x14, 0x15, 0x16, 0x17):
            pass
        else:
            if op == 0 and (w & 0x3F) == 0x08:
                lui_state.clear()
            elif rt != 0 and op < 0x20:
                lui_state.pop(rt, None)
    return data_ptrs, text_refs


def _build_ov_table_ranges(rom: bytes, ovs: list[crv2_rom.OverlayInfo], arena_names: set[str]) -> dict[int, set[int]]:
    """Collect RAM addresses belonging to known internal/non-display pointer tables so we never misclassify them."""
    internal_addrs: dict[int, set[int]] = collections.defaultdict(set)
    # ov0 internal lookup tables
    ov0 = ovs[0]
    def read_ptr_array(ov, ram_tbl, cnt, stride=4):
        base = ov.rom_start + (ram_tbl - ov.text_start)
        for i in range(cnt):
            v = struct.unpack_from(">I", rom, base + i * stride)[0]
            if ov.data_start <= v < ov.bss_start:
                internal_addrs[ov.index].add(v)
    read_ptr_array(ov0, 0x8006D734, 11, 8)   # stage internal keys
    read_ptr_array(ov0, 0x8006D79C, 86, 28)  # SFX/seq keys
    read_ptr_array(ov0, 0x8006E10C, 158, 12) # SFX/stage mappings
    read_ptr_array(ov0, 0x8006EA00, 157, 4)  # default part inventory internal list (keeps part_ov_addrs synced)
    read_ptr_array(ov0, 0x8006FD70, 385, 4)  # 385 battle keys
    internal_addrs[0].update({
        0x80071EE4, 0x800720A0, 0x800720B4, 0x80072AB8, 0x800745E8, 0x800745FC,
        0x80074738, 0x8007480C, 0x800748E0, 0x800749F4, 0x80076674, 0x80076770,
        0x800767B8, 0x800767C0,
    })

    # ov1 internal demo/chapter/menu keys
    internal_addrs[1].update({0x8012F6F0, 0x8012F88C, 0x8012F894, 0x8012FAC0, 0x80135250})

    # ov2 AI macro input sequences & default cannon key
    read_ptr_array(ovs[2], 0x8012C3F0, 16, 4)
    internal_addrs[2].add(0x8012C56C)

    # ov4 internal portrait keys (0x80157084) + internal map/chapter lists
    ov4 = ovs[4]
    read_ptr_array(ov4, 0x80157084, 37, 4)
    # ov4:0x80156F04 has 80 chapter keys (35 in arena_names are dual_key display; 45 non-arena keys are internal)
    ch_base = ov4.rom_start + (0x80156F04 - ov4.text_start)
    for i in range(80):
        p = struct.unpack_from(">I", rom, ch_base + i * 4)[0]
        if ov4.data_start <= p < ov4.bss_start:
            o = ov4.rom_start + (p - ov4.text_start)
            s = crv2_text.decode_crv2(rom[o : rom.index(0, o, ov4.rom_end)])
            if s not in arena_names:
                internal_addrs[4].add(p)
    internal_addrs[4].update({0x80178AD0, 0x80178AF8, 0x80178C7C, 0x80178C84, 0x80179070, 0x80180908})
    # ov4 map/actor/scene internal lookup ptrs (0x80157250..0x80178880 targeting < 0x8017FB40)
    o4_start = ov4.rom_start + (0x80157250 - ov4.text_start)
    o4_end = ov4.rom_start + (0x80178880 - ov4.text_start)
    for o in range(o4_start, o4_end, 4):
        v = struct.unpack_from(">I", rom, o)[0]
        if ov4.data_start <= v < 0x8017FB40:
            internal_addrs[4].add(v)
    # 0x80178E2C: "no portrait" key compared by FUN_8014210c; translating it keeps the last speaker's face on screen
    internal_addrs[4].update({0x80178E2C, 0x80179748, 0x80179750, 0x8017ECDC})

    # 0x801C4FE0: "０", the two-byte base the Robo stats panel adds each rating to; one-byte "0" crashes the game
    internal_addrs[10].add(0x801C4FE0)

    # ov6 internal projectile/3D/anim keys
    ov6 = ovs[6]
    read_ptr_array(ov6, 0x8015AAD8, 19, 4)
    read_ptr_array(ov6, 0x8015B0D0, 348, 4)
    read_ptr_array(ov6, 0x8015C4F4, 101, 24)
    read_ptr_array(ov6, 0x8015D1E0, 7, 4)
    read_ptr_array(ov6, 0x8015D2B0, 208, 20)
    # ov6 stage info p1/p2 (BG & cannon internal keys)
    o6 = ov6.rom_start + (0x801623C0 - ov6.text_start)
    for i in range(52):
        _, p1, p2, _, _ = struct.unpack_from(">5I", rom, o6 + i * 20)
        internal_addrs[6].add(p1)
        internal_addrs[6].add(p2)

    # ov7 internal cannon/pose/SFX/FX lookup keys
    ov7 = ovs[7]
    for tbl, cnt in [
        (0x801C33BC, 6), (0x801C3464, 9), (0x801C38EC, 6), (0x801CBA30, 179),
        (0x801CBE00, 45), (0x801CBF10, 62), (0x801CC160, 51), (0x801CC280, 24),
        (0x801CC340, 24), (0x801CC4E0, 68), (0x801CC644, 21), (0x801CC6B4, 5), (0x801CC6E4, 5),
    ]:
        read_ptr_array(ov7, tbl, cnt, 4)

    # ov8 demo keys & internal AI tactic keys
    read_ptr_array(ovs[8], 0x8029E6F0, 5, 4)

    # ov9 VFX keys
    read_ptr_array(ovs[9], 0x80285700, 5, 4)

    # ov10 internal menu token ($A) & internal realization SFX/tag ('item_get')
    internal_addrs[10].update({0x801B74E8, 0x801B82C0})

    # ov11 internal map/stage keys (0x80279480 +0x0C) and 222 battle keys (0x802798E0)
    ov11 = ovs[11]
    o11 = ov11.rom_start + (0x80279480 - ov11.text_start)
    for i in range(35):
        p3 = struct.unpack_from(">I", rom, o11 + i * 0x20 + 0x0C)[0]
        if ov11.data_start <= p3 < ov11.bss_start:
            internal_addrs[11].add(p3)
    read_ptr_array(ov11, 0x802798E0, 222, 4)

    # ov12 internal close-range AI/anim label
    internal_addrs[12].add(0x801A1940)
    return internal_addrs


def _is_internal_str(ov_idx: int, ram_addr: int, jp: str, raw: bytes, refs_info: list[dict], internal_addrs: set[int]) -> str | None:
    """Return internal category string if this overlay string is internal-only, else None."""
    if ram_addr in internal_addrs:
        return "table_internal_key"
    if ov_idx == 8:
        return "ov8_ai_key"
    if ov_idx == 9:
        return "ov9_vfx_key"
    if ov_idx == 6 and 0x80163820 <= ram_addr <= 0x80165D10:
        return "ov6_internal_key"
    if ov_idx == 7 and not (0x801CF5A0 <= ram_addr <= 0x801CF6D0):
        return "ov7_internal_key"
    if jp.endswith(("{nl}", "\n")) or "===" in jp or jp.startswith(("{tab}", "\t")):
        return "debug_printf"
    if "%" in jp and not any(ord(c) > 0x7F for c in jp):
        return "c_format_ascii"
    if any(tok in jp for tok in (
        "俳優", "イベントと重なって", "引数は", "移動中の人物", "warp()", "send先",
        "情報が捨てられました", "THRU", "オーバーしました", "巻がありません", "そのような巻はありません",
        "設定が違います",
    )):
        return "debug_assert"
    if jp in ("A", "B", "C", "__", "____", "01", "C@", "?"):
        return "internal_symbol"
    if raw.startswith((b"DRU", b"EEE", b"RRD", b"btr_", b"select")):
        return "internal_asset_or_bgm"
    jals = {int(r["jal"], 16) for r in refs_info if r.get("jal")}
    # a polite sentence is a message: for two of them the next call happens to be a sound
    if jals and jals <= INTERNAL_CALLEE_TAGS and not jp.endswith(("ます", "ました")):
        return "sfx_bgm_or_printf"
    if jp in (
        "カーソル移動", "決定音", "決定キャンセル", "ウィンドウオープン", "ウィンドウクローズ",
        "ウインドウオープン", "ウインドウクローズ", "決定ボタン音", "勝利ファンファーレ",
        "時限爆弾着地", "ガンキャンセル", "爆発タイプＲ", "被弾エフェクト", "オーバーロードエフェクト",
        "チェンジエフェクト", "女負け", "parfect", "標準大砲", "近接１",
        "develop", "volume", "message", "choise_item", "choise_num", "battle", "battleresult",
        "partsget", "realize", "save", "demo", "arenainfo", "exit",
        "選択画面オープン", "ブザー音", "通常の着地音", "アイコンタクトレジスター", "バトルポーズ音",
        "扉開く", "扉閉る", "木箱崩壊", "WARNING", "デモテスト", "シナリオデモ１", "シナリオデモ２",
        "対戦デモ１", "対戦デモ２",
    ):
        return "sfx_or_demo_key"
    return None


def extract_all(rom_path: Path = ROM_PATH, force: bool = False) -> dict:
    rom = rom_path.read_bytes()
    ovs = crv2_rom.read_overlays(rom)
    internal_summary: dict[str, list[dict]] = collections.defaultdict(list)
    summary: dict[str, object] = {}

    # --- 1. Collect ov11 arena names (35 arenas + 3 Towers) ---
    ov11 = ovs[11]
    arena_names: set[str] = set()
    ov11_off = ov11.rom_start + (0x80279480 - ov11.text_start)
    for i in range(35):
        p0 = struct.unpack_from(">I", rom, ov11_off + i * 32)[0]  # 0x80279480 stride 8 ptrs = 32B? Wait: 0x20 per arena! Check exact stride!
        # Earlier output showed stride=8 inside 3-ptr groups spaced by 0x20: 0x80279480, 0x802794A0, ...
        if ov11.data_start <= p0 < ov11.bss_start:
            o = ov11.rom_start + (p0 - ov11.text_start)
            nul = rom.index(0, o)
            arena_names.add(crv2_text.decode_crv2(rom[o:nul]))
    arena_names.update({"ブロンズ・タワー", "シルバー・タワー", "ゴールド・タワー"})

    # --- 2. Credits (ov4 0x80178880 -> ROM 0x0B1060..0x0B143D) ---
    ov4 = ovs[4]
    cred_tbl_off = ov4.rom_start + (crv2_rom.CREDITS_PTR_TABLE_RAM - ov4.text_start)
    cred_ptrs = struct.unpack_from(f">{crv2_rom.CREDITS_PTR_COUNT}I", rom, cred_tbl_off)
    credits_rows: list[dict] = []
    for slide in range(crv2_rom.CREDITS_PTR_COUNT - 1):
        ram = cred_ptrs[slide]
        pos = ov4.rom_start + (ram - ov4.text_start)
        li = 0
        while True:
            nul = rom.index(0, pos)
            if nul == pos:
                break
            raw = rom[pos:nul]
            credits_rows.append({
                "id": f"cred_{slide:02d}_{li:02d}",
                "slide": slide,
                "line_idx": li,
                "role": "title" if li == 0 else "member",
                "ram_addr": f"0x{ov4.text_start + (pos - ov4.rom_start):08X}",
                "rom_off": f"0x{pos:06X}",
                "slot_cap": len(raw),
                "jp": crv2_text.decode_crv2(raw),
                "en": "",
            })
            pos = nul + 1
            li += 1
    cred_path = TEXT_DIR / "credits.json"
    _apply_saved_en(credits_rows, cred_path, force)
    _save_json(cred_path, credits_rows)

    # --- 3. Parts (231 parts + ov10 0x801B4F90 + sync_sites across ROM & overlays) ---
    ov10 = ovs[10]
    ov10_pinfo_off = ov10.rom_start + (0x801B4F90 - ov10.text_start)
    ov10_part_by_name: dict[str, tuple[int, tuple[int, ...]]] = {}
    ov10_part_string_addrs: set[int] = set()
    for idx in range(226):
        fields = struct.unpack_from(">9I", rom, ov10_pinfo_off + idx * 36)
        p0 = fields[0]
        o = ov10.rom_start + (p0 - ov10.text_start)
        nm = crv2_text.decode_crv2(rom[o : rom.index(0, o)])
        ov10_part_by_name[nm] = (idx, fields)
        for v in fields[:7]:
            if ov10.data_start <= v < ov10.bss_start:
                ov10_part_string_addrs.add(v)

    anim_by_name: dict[str, list[int]] = collections.defaultdict(list)
    for i in range(crv2_rom.ROBO_ANIM_KEYS_COUNT):
        off = crv2_rom.ROBO_ANIM_KEYS_ROM + i * crv2_rom.ROBO_ANIM_KEYS_STRIDE
        nm = crv2_text.decode_crv2(rom[off : rom.index(0, off, off + 32)])
        anim_by_name[nm].append(off)

    battle_part_sites: dict[str, list[dict]] = collections.defaultdict(list)
    for bi in range(crv2_rom.BATTLE_CONFIG_COUNT):
        boff = crv2_rom.BATTLE_CONFIGS_ROM + bi * crv2_rom.BATTLE_CONFIG_STRIDE
        for slot_name, rel in [("robo", 0x104), ("gun", 0x128), ("bomb", 0x14C), ("pod", 0x170), ("legs", 0x194)]:
            p = boff + rel
            raw = rom[p : p + 35].split(b"\x00", 1)[0]
            if raw:
                nm = crv2_text.decode_crv2(raw)
                if nm != "なし":
                    battle_part_sites[nm].append({"rom_off": f"0x{p:06X}", "slot_cap": 35, "source": f"battle[{bi}].{slot_name}"})
    for di in range(crv2_rom.DEMO_BATTLES_COUNT):
        doff = crv2_rom.DEMO_BATTLES_ROM + di * crv2_rom.DEMO_BATTLES_STRIDE
        for player, base_rel in [("p1", 0x40), ("p2", 0xE0)]:
            for idx_p, sname in enumerate(("robo", "gun", "bomb", "pod", "legs")):
                p = doff + base_rel + idx_p * 0x20
                raw = rom[p : p + 32].split(b"\x00", 1)[0]
                if raw:
                    nm = crv2_text.decode_crv2(raw)
                    battle_part_sites[nm].append({"rom_off": f"0x{p:06X}", "slot_cap": 32, "source": f"demo_battle[{di}].{player}.{sname}"})

    # Pre-scan all overlay refs once so parts, stages, and overlays reuse them accurately
    ov_scans = {ov.index: _scan_ov_refs(rom, ov) for ov in ovs}

    part_name_set: set[str] = set()
    for kind, base, stride, cnt in crv2_rom.PARTS_TABLES:
        for i in range(cnt):
            off = base + i * stride
            part_name_set.add(crv2_text.decode_crv2(rom[off : rom.index(0, off, off + 32)]))

    # Find exact overlay part string sync sites in ov0, ov1, ov4, ov6, ov7, ov10, ov11, ov12
    ov_part_sites: dict[str, list[dict]] = collections.defaultdict(list)
    part_ov_addrs: dict[int, set[int]] = collections.defaultdict(set)
    for ov_idx in (0, 1, 4, 6, 7, 10, 11, 12):
        ov = ovs[ov_idx]
        d_ptrs, t_refs = ov_scans[ov_idx]
        # Start from the references: a walk from NUL to NUL misses a name that follows a table with no zero byte
        for ram in sorted({*d_ptrs, *t_refs}):
            pos = ov.rom_start + (ram - ov.text_start)
            raw = rom[pos : max(pos, rom.find(0, pos, ov.rom_end))]
            if _is_valid_cstr(raw):
                s = crv2_text.decode_crv2(raw)
                if s in part_name_set:
                    cap = min(_slot_cap(rom, pos, ov.rom_end, False), _next_ref(ram + len(raw), d_ptrs, t_refs) - ram)
                    part_ov_addrs[ov_idx].add(ram)
                    ov_part_sites[s].append({
                        "rom_off": f"0x{pos:06X}",
                        "ram_addr": f"0x{ram:08X}",
                        "slot_cap": cap,
                        "ptr_sites": [f"0x{p:06X}" for p in d_ptrs.get(ram, [])],
                        "text_refs": t_refs.get(ram, []),
                        "source": f"ov{ov_idx:02d}",
                    })

    parts_rows: list[dict] = []
    for kind, base, stride, cnt in crv2_rom.PARTS_TABLES:
        for i in range(cnt):
            off = base + i * stride
            raw = rom[off : off + 32].split(b"\x00", 1)[0]
            jp = crv2_text.decode_crv2(raw)
            sites: list[dict] = [{"rom_off": f"0x{off:06X}", "slot_cap": 32, "source": f"parts.{kind}[{i}]"}]
            for aoff in anim_by_name.get(jp, ()):
                sites.append({"rom_off": f"0x{aoff:06X}", "slot_cap": 32, "source": "robo_anim_keys"})
            sites.extend(battle_part_sites.get(jp, ()))
            sites.extend(ov_part_sites.get(jp, ()))
            fields_list: list[dict] = []
            if jp in ov10_part_by_name:
                pidx, fptrs = ov10_part_by_name[jp]
                field_labels = ["desc", "flight", "range_or_compat1", "compat2", "type_or_compat3", "compat4"]
                for flabel, fptr in zip(field_labels, fptrs[1:7]):
                    if fptr == 0 or not (ov10.data_start <= fptr < ov10.bss_start):
                        continue
                    foff = ov10.rom_start + (fptr - ov10.text_start)
                    rt_raw = crv2_text.read_richtext_bytes(rom, foff)
                    if not rt_raw:
                        continue
                    ptr_rom = ov10_pinfo_off + pidx * 36 + (1 + field_labels.index(flabel)) * 4
                    fields_list.append({
                        "field": flabel,
                        "format": "richtext",
                        "ram_addr": f"0x{fptr:08X}",
                        "rom_off": f"0x{foff:06X}",
                        "ptr_site": f"0x{ptr_rom:06X}",
                        "slot_cap": min(_slot_cap(rom, foff, ov10.rom_end, True),
                                        _next_ref(fptr + len(rt_raw), *ov_scans[10]) - fptr),
                        "jp": crv2_text.decode_richtext(rt_raw),
                        "en": "",
                    })
            parts_rows.append({
                "id": f"part_{kind}_{i:02d}",
                "category": kind,
                "index": i,
                "sync_group": "parts",
                "illegal_prefix": jp.startswith("#I"),
                "jp": jp,
                "en": "",
                "sync_sites": sites,
                "fields": fields_list,
            })
    parts_path = TEXT_DIR / "parts.json"
    _apply_saved_en(parts_rows, parts_path, force)
    _save_json(parts_path, parts_rows)

    # --- 4. Stages (52 stages from ov6:0x801623C0 + sync_sites) ---
    ov6 = ovs[6]
    o6_tbl = ov6.rom_start + (0x801623C0 - ov6.text_start)
    stage_desc_addrs: set[int] = set()
    stage_name_set: set[str] = set()
    raw_stages = []
    for i in range(52):
        p0, p1, p2, p3, u4 = struct.unpack_from(">5I", rom, o6_tbl + i * 20)
        o0 = ov6.rom_start + (p0 - ov6.text_start)
        o3 = ov6.rom_start + (p3 - ov6.text_start)
        nm = crv2_text.decode_crv2(rom[o0 : rom.index(0, o0)])
        rt_raw = crv2_text.read_richtext_bytes(rom, o3)
        desc_jp = crv2_text.decode_richtext(rt_raw)
        stage_name_set.add(nm)
        stage_desc_addrs.add(p0)
        stage_desc_addrs.add(p3)
        raw_stages.append((i, nm, p0, o0, desc_jp, p3, o3, rt_raw))

    stage_ov_sites: dict[str, list[dict]] = collections.defaultdict(list)
    stage_ov_addrs: dict[int, set[int]] = collections.defaultdict(set)
    for ov_idx in (0, 6, 8, 10):
        ov = ovs[ov_idx]
        d_ptrs, t_refs = ov_scans[ov_idx]
        for ram in sorted({*d_ptrs, *t_refs}):
            pos = ov.rom_start + (ram - ov.text_start)
            raw = rom[pos : max(pos, rom.find(0, pos, ov.rom_end))]
            if _is_valid_cstr(raw):
                s = crv2_text.decode_crv2(raw)
                if s in stage_name_set:
                    cap = min(_slot_cap(rom, pos, ov.rom_end, False), _next_ref(ram + len(raw), d_ptrs, t_refs) - ram)
                    stage_ov_addrs[ov_idx].add(ram)
                    stage_ov_sites[s].append({
                        "rom_off": f"0x{pos:06X}",
                        "ram_addr": f"0x{ram:08X}",
                        "slot_cap": cap,
                        "ptr_sites": [f"0x{p:06X}" for p in d_ptrs.get(ram, [])],
                        "text_refs": t_refs.get(ram, []),
                        "source": f"ov{ov_idx:02d}",
                    })

    # Also battle[] +0xA0 and demo_battles[] +0x20
    battle_stage_sites: dict[str, list[dict]] = collections.defaultdict(list)
    for bi in range(crv2_rom.BATTLE_CONFIG_COUNT):
        p = crv2_rom.BATTLE_CONFIGS_ROM + bi * crv2_rom.BATTLE_CONFIG_STRIDE + 0xA0
        nm = crv2_text.decode_crv2(rom[p : p + 32].split(b"\x00", 1)[0])
        battle_stage_sites[nm].append({"rom_off": f"0x{p:06X}", "slot_cap": 32, "source": f"battle[{bi}].stage"})
    for di in range(crv2_rom.DEMO_BATTLES_COUNT):
        p = crv2_rom.DEMO_BATTLES_ROM + di * crv2_rom.DEMO_BATTLES_STRIDE + 0x20
        nm = crv2_text.decode_crv2(rom[p : p + 32].split(b"\x00", 1)[0])
        battle_stage_sites[nm].append({"rom_off": f"0x{p:06X}", "slot_cap": 32, "source": f"demo_battle[{di}].stage"})

    stages_rows: list[dict] = []
    for i, nm, p0, o0, desc_jp, p3, o3, rt_raw in raw_stages:
        sites = stage_ov_sites.get(nm, []) + battle_stage_sites.get(nm, [])
        stages_rows.append({
            "id": f"stage_{i:02d}",
            "index": i,
            "sync_group": "stages",
            "jp": nm,
            "en": "",
            "sync_sites": sites,
            "desc": {
                "format": "richtext",
                "ram_addr": f"0x{p3:08X}",
                "rom_off": f"0x{o3:06X}",
                "ptr_site": f"0x{o6_tbl + i * 20 + 12:06X}",
                "slot_cap": _slot_cap(rom, o3, ov6.rom_end, True),
                "jp": desc_jp,
                "en": "",
            },
        })
    stages_path = TEXT_DIR / "stages.json"
    _apply_saved_en(stages_rows, stages_path, force)
    _save_json(stages_path, stages_rows)

    # --- 5. Battles (385 opponents +0xE4) ---
    battles_rows: list[dict] = []
    for bi in range(crv2_rom.BATTLE_CONFIG_COUNT):
        boff = crv2_rom.BATTLE_CONFIGS_ROM + bi * crv2_rom.BATTLE_CONFIG_STRIDE
        key_jp = crv2_text.decode_crv2(rom[boff : boff + 32].split(b"\x00", 1)[0])
        opp_off = boff + 0xE4
        opp_raw = rom[opp_off : opp_off + 32].split(b"\x00", 1)[0]
        opp_jp = crv2_text.decode_crv2(opp_raw)
        internal_summary["battle_keys"].append({"id": f"battle_{bi:03d}_key", "jp": key_jp})
        battles_rows.append({
            "id": f"battle_{bi:03d}",
            "index": bi,
            "rom_off": f"0x{opp_off:06X}",
            "slot_cap": 32,
            "jp": opp_jp,
            "en": "",
            "notes": f"battle_key={key_jp}",
        })
    battles_path = TEXT_DIR / "battles.json"
    _apply_saved_en(battles_rows, battles_path, force)
    _save_json(battles_path, battles_rows)

    # --- 6. Story Scripts (80 chapters) ---
    blocks, _ = crv2_rom.unpack_archive(rom, crv2_rom.ARCHIVES["ov4_story_scripts"], ovs, decompress=True)
    story_total_entries = 0
    story_display = 0
    story_dual = 0
    story_dir = TEXT_DIR / "story"
    for bi, b in enumerate(blocks):
        total_sz, sc, mc, sp_off, mp_off = struct.unpack_from(">IHHII", b, 0)
        pool = b[sp_off:total_sz]
        refs: dict[int, set[str]] = collections.defaultdict(set)
        for i in range(mc):
            refs[struct.unpack_from(">I", b, mp_off + i * 4)[0]].add("hdr_map")
        for si in range(sc):
            soff = struct.unpack_from(">I", b, 0x10 + si * 4)[0]
            for foff, fnm in ((4, "scene_f04"), (8, "scene_f08"), (12, "scene_f0C")):
                refs[struct.unpack_from(">I", b, soff + foff)[0]].add(fnm)
            n_act = struct.unpack_from(">i", b, soff + 16)[0]
            for ai in range(n_act):
                aoff = soff + struct.unpack_from(">I", b, soff + 20 + ai * 4)[0]
                _, n_st, ops_r, evs_r, aname = struct.unpack_from(">HHIII", b, aoff)
                refs[aname].add("actor_name")
                for st in range(n_st):
                    oc, ec, oi0, ei0 = struct.unpack_from(">HHHH", b, aoff + 0x10 + st * 8)
                    for k in range(oc):
                        oo = aoff + ops_r + (oi0 + k) * 8
                        opc = b[oo]
                        arg = struct.unpack_from(">i", b, oo + 4)[0]
                        if opc in RELOC_OPS and not (opc in (0x09, 0x0D, 0x16) and arg == -1):
                            refs[arg].add(f"op_{opc:02X}")
                    for k in range(ec):
                        eo = aoff + evs_r + (ei0 + k) * 12
                        evc, _, arg = struct.unpack_from(">HHi", b, eo)
                        if evc in RELOC_EVS:
                            refs[arg].add(f"ev_{evc:02X}")

        ch_rows: list[dict] = []
        pos = 0
        while pos < len(pool):
            nul = pool.index(0, pos)
            raw = pool[pos:nul]
            jp = crv2_text.decode_crv2(raw)
            opset = refs.get(pos, set())
            story_total_entries += 1

            is_disp = bool(opset & STORY_DISPLAY_OPS)
            is_topic = bool(opset & STORY_TOPIC_OPS)
            is_arena = bool(opset & STORY_ARENA_OPS) and jp in arena_names
            if is_disp or is_topic or is_arena:
                kind = "display" if is_disp else "dual_key"
                sync_grp = "ov1_topics" if is_topic else ("ov11_arenas" if is_arena else "")
                # Any non-display / non-topic / non-arena opcode referencing same offset is an internal key!
                other_ops = opset - STORY_DISPLAY_OPS - STORY_TOPIC_OPS - (STORY_ARENA_OPS if is_arena else set())
                shared_internal = bool(other_ops)
                if kind == "display":
                    story_display += 1
                else:
                    story_dual += 1
                ch_rows.append({
                    "id": f"ch{bi:02d}_{pos:05X}",
                    "pool_off": pos,
                    "raw_len": len(raw),
                    "opcodes": sorted(opset),
                    "kind": kind,
                    "sync_group": sync_grp,
                    "shared_with_internal": shared_internal,
                    "jp": jp,
                    "en": "",
                })
            else:
                internal_summary["story_pool"].append({
                    "id": f"ch{bi:02d}_{pos:05X}",
                    "opcodes": sorted(opset),
                    "jp": jp,
                })
            pos = nul + 1

        ch_path = story_dir / f"ch_{bi:02d}.json"
        _apply_saved_en(ch_rows, ch_path, force)
        _save_json(ch_path, ch_rows)

    # --- 7. Overlays (ov00..ov12, including explicit rich-text tables) ---
    internal_tbl_addrs = _build_ov_table_ranges(rom, ovs, arena_names)
    ov_dir = TEXT_DIR / "overlays"
    ov_counts: dict[str, dict[str, int]] = {}

    # Known ov1 topic title sets for dual_key tagging
    ov1 = ovs[1]
    ov1_topic_addrs: set[int] = set()
    for t_addr, cnt in ((0x8012F3A0, 33), (0x8012F4B0, 49), (0x8012F640, 7)):
        to = ov1.rom_start + (t_addr - ov1.text_start)
        for p in struct.unpack_from(f">{cnt}I", rom, to):
            ov1_topic_addrs.add(p)

    # Known rich-text pointer lists per overlay
    known_rt_addrs: dict[int, set[int]] = collections.defaultdict(set)
    for t_addr, cnt in ((0x8012F424, 33), (0x8012F574, 49), (0x8012F65C, 7)):
        to = ov1.rom_start + (t_addr - ov1.text_start)
        for p in struct.unpack_from(f">{cnt}I", rom, to):
            known_rt_addrs[1].add(p)
    # ov10 known rich-text outside 0x801B4F90 (exact 8 UI notice/help blocks; avoid 'POD\0LEG' false match!)
    known_rt_addrs[10].update({
        0x801B7B9C, 0x801B7BE0, 0x801B7C34, 0x801B84E8,
        0x801B85D0, 0x801B8AB0, 0x801B8C14, 0x801B8C98,
    })
    known_rt_addrs[4].add(0x80180034)  # story "Saving" box, the only one of its kind in ov4
    # ov11 arena rich-text descriptions from exact 35 x 0x3C struct table at 0x8027A088 (+0x38)
    o11_rt_tbl = ov11.rom_start + (0x8027A088 - ov11.text_start)
    for i in range(35):
        p_desc = struct.unpack_from(">I", rom, o11_rt_tbl + i * 0x3C + 0x38)[0]
        if ov11.data_start <= p_desc < ov11.bss_start:
            known_rt_addrs[11].add(p_desc)

    # Also detect packed NUL-delimited UI label blocks pointed by start+sub (like ov10:0x801B7564 POD\0LEG\0LIFE? No, ov10 has individual pointers in data_ptrs!)
    for ov in ovs:
        d_ptrs, t_refs = ov_scans[ov.index]
        candidate_addrs = sorted(set(d_ptrs) | set(t_refs) | known_rt_addrs[ov.index])
        ov_rows: list[dict] = []
        skipped_subranges: list[tuple[int, int]] = []
        # Skip ov6 stage_desc_addrs / ov10 part_string_addrs / credits bytes
        for ram in candidate_addrs:
            if any(lo <= ram < hi for lo, hi in skipped_subranges):
                continue
            if ram in part_ov_addrs[ov.index] or ram in stage_ov_addrs[ov.index]:
                continue
            if ov.index == 10 and ram in ov10_part_string_addrs:
                continue
            if ov.index == 6 and ram in stage_desc_addrs:
                continue
            off = ov.rom_start + (ram - ov.text_start)
            if ov.index == 4 and crv2_rom.CREDITS_STRINGS_ROM_START <= off < crv2_rom.CREDITS_STRINGS_ROM_END:
                continue

            is_rt = ram in known_rt_addrs[ov.index]
            if is_rt:
                raw = crv2_text.read_richtext_bytes(rom, off)
                jp = crv2_text.decode_richtext(raw)
                skipped_subranges.append((ram, ram + len(raw) + 2))
            else:
                nul = rom.find(0, off, ov.rom_end)
                if nul < 0:
                    continue
                raw = rom[off:nul]
                if not _is_valid_cstr(raw):
                    continue
                jp = crv2_text.decode_crv2(raw)

            refs_info = t_refs.get(ram, [])
            int_cat = _is_internal_str(ov.index, ram, jp, raw, refs_info, internal_tbl_addrs[ov.index])
            if int_cat is not None:
                internal_summary[f"ov{ov.index:02d}_{int_cat}"].append({
                    "ram_addr": f"0x{ram:08X}",
                    "jp": jp,
                })
                continue

            sync_grp = ""
            kind = "display"
            if ov.index == 1 and ram in ov1_topic_addrs:
                kind = "dual_key"
                sync_grp = "ov1_topics"
            elif ov.index in (4, 10, 11) and (jp in arena_names or (ov.index == 4 and ram in (0x80178B3C, 0x80178B50, 0x80178B9C))):
                kind = "dual_key"
                sync_grp = "ov11_arenas"

            # Keep empty string check safe
            if not jp.strip() and not jp:
                continue

            is_dev = (
                (ov.index == 3)
                or (ov.index == 0 and (0x800737E0 <= ram <= 0x80073B80 or 0x80076360 <= ram <= 0x80076380))
                or (ov.index == 1 and ram in (0x8012F6A0, 0x8012F6AC, 0x8012F6E8))
                or (ov.index == 4 and 0x8017FB40 <= ram < 0x80180000)
            )
            row = {
                "id": f"ov{ov.index:02d}_{ram:08X}",
                "overlay": ov.index,
                "format": "richtext" if is_rt else "cstr",
                "ram_addr": f"0x{ram:08X}",
                "rom_off": f"0x{off:06X}",
                "slot_cap": min(_slot_cap(rom, off, ov.rom_end, is_rt), _next_ref(ram + len(raw), d_ptrs, t_refs) - ram),
                "ptr_sites": [f"0x{p:06X}" for p in d_ptrs.get(ram, [])],
                "text_refs": refs_info,
                "kind": kind,
                "sync_group": sync_grp,
                "dev_only": is_dev,
                "jp": jp,
                "en": "",
            }
            ov_rows.append(row)

        ov_path = ov_dir / f"ov{ov.index:02d}.json"
        _apply_saved_en(ov_rows, ov_path, force)
        _save_json(ov_path, ov_rows)
        ov_counts[f"ov{ov.index:02d}"] = {
            "total": len(ov_rows),
            "richtext": sum(1 for r in ov_rows if r["format"] == "richtext"),
            "dual_key": sum(1 for r in ov_rows if r["kind"] == "dual_key"),
        }

    # --- 8. Internal keys & Summary ---
    internal_out = {
        "counts": {k: len(v) for k, v in sorted(internal_summary.items())},
        "total": sum(len(v) for v in internal_summary.values()),
        "entries": dict(sorted(internal_summary.items())),
    }
    _save_json(TEXT_DIR / "internal_keys.json", internal_out)

    summary = {
        "story": {"chapters": len(blocks), "total_pool_strings": story_total_entries, "display": story_display, "dual_key": story_dual},
        "credits": {"slides": 16, "lines": len(credits_rows)},
        "parts": {"total": len(parts_rows), "with_ov10_info": sum(1 for r in parts_rows if r["fields"])},
        "stages": {"total": len(stages_rows)},
        "battles": {"opponents": len(battles_rows)},
        "overlays": ov_counts,
        "internal_keys_excluded": internal_out["counts"],
    }
    _save_json(TEXT_DIR / "summary.json", summary)
    return summary


if __name__ == "__main__":
    force_flag = "--force" in sys.argv
    res = extract_all(force=force_flag)
    print(json.dumps(res, indent=2, ensure_ascii=False))
