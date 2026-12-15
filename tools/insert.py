"""Build-time inserter and marker generator for Custom Robo V2."""
from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import crv2_gfx
import crv2_lz
import crv2_patches
import crv2_rom
import crv2_text
import extract
import n64crc

TEXT_DIR = ROOT / "text"
GFX_DIR = ROOT / "gfx"

STORY_RAM_LIMIT = 0x28000  # 163,840 B buffer at 0x80180C60..0x801A8C60 in ov4
PCT_FMT_RE = re.compile(r"%[-+0 #]*\d*(?:\.\d+)?[a-zA-Z%]")

# ov10 Name Entry character grid & dakuten/handakuten lookup tables (2-byte fixed strides in ov10).
# English tab (0x801B87F8) already contains full-width A-Z, a-z, 0-9, '.', '@', '・'.
NAME_ENTRY_GRID_IDS = {
    "ov10_801B86F0", "ov10_801B8774", "ov10_801B87F8",
    "ov10_801B887C", "ov10_801B88E8", "ov10_801B8954", "ov10_801B8980",
}

# Page 1 (~<=195px/line, fits portrait 200px box & completes before shot_frame=2720)
# Page 2..5 match original ch01_000C5 pause count so all scenes.tsv routes advance cleanly.
TORTURE_DIALOGUE = (
    "$F00$S00#G#P Test $A00 Two  sp$R"
    "ilIlftri abcdefghijklmnopqrstuv$R"
    "wxyz ABCDEFGHIJ 0123456$W$P"
    "$S01KLMNOPQRSTUVWXYZ 789 !?\"'.,$R"
    "()[]{ }%&*+=<>@\\^_|~:- $C06Col$C07$R"
    "#G#H#I#J#K#P#Q#R#k#z$W$P"
    "[ch01_000C5] P3 torture OK$W$P"
    "[ch01_000C5] P4$W$R torture$W$P"
    "[ch01_000C5] P5$R end$W"
)


class ResidentArenaAllocator:
    """Packs relocated strings into RDRAM 0x80301000..0x80330000 with deduplication."""

    def __init__(self) -> None:
        self.buf = bytearray()
        self._dedup: dict[bytes, int] = {}

    def alloc(self, payload: bytes) -> int:
        hit = self._dedup.get(payload)
        if hit is not None:
            return hit
        pad = (-len(self.buf)) & 3
        if pad:
            self.buf.extend(b"\x00" * pad)
        va = crv2_patches.RESIDENT_STR_RAM_START + len(self.buf)
        if va + len(payload) > crv2_patches.RESIDENT_STR_RAM_END:
            raise OverflowError(
                f"Resident string arena overflow: need 0x{va + len(payload):X} > "
                f"0x{crv2_patches.RESIDENT_STR_RAM_END:X}"
            )
        self.buf.extend(payload)
        self._dedup[payload] = va
        return va

    def build_arena(self, code_block: bytes) -> tuple[bytes, int]:
        if len(code_block) != crv2_patches.RESIDENT_CODE_SIZE:
            raise ValueError(f"Expected {crv2_patches.RESIDENT_CODE_SIZE}-byte code block")
        total = bytearray(code_block)
        total.extend(self.buf)
        # Align to 64 KiB boundary so boot DMA stub loads size cleanly via single `lui`
        aligned = (len(total) + 0xFFFF) & ~0xFFFF
        if aligned > crv2_patches.RESIDENT_ARENA_MAX_SIZE:
            raise OverflowError(
                f"Resident arena 0x{aligned:X} exceeds max 0x{crv2_patches.RESIDENT_ARENA_MAX_SIZE:X}"
            )
        total.extend(b"\x00" * (aligned - len(total)))
        return bytes(total), aligned


def encode_mixed(text: str, en_tbl, jp_tbl, *, richtext: bool = False) -> bytes:
    """Encode using en.tbl (with fallback to jp.tbl characters only when JP remains)."""
    try:
        if richtext:
            return crv2_text.encode_richtext(text, en_tbl, allow_eucjp_fallback=False)
        return crv2_text.encode_crv2(text, en_tbl, allow_eucjp_fallback=False)
    except ValueError:
        # Mixed/untranslated fallback uses jp_tbl + EUC-JP fallback per segment
        merged = jp_tbl
        if richtext:
            return crv2_text.encode_richtext(text, merged, allow_eucjp_fallback=True)
        return crv2_text.encode_crv2(text, merged, allow_eucjp_fallback=True)


def _format_marker_richtext(tag: str, jp: str) -> str:
    cols = re.findall(r"\{col:[^}]+\}", jp)
    escs = re.findall(r"\{esc:[^}]+\}", jp)
    pcts = PCT_FMT_RE.findall(jp)
    icons = crv2_text.INLINE_ICON_RE.findall(jp)
    prefix = "".join(cols[:1] + escs)
    body1 = f"{tag} L1" + ((" " + " ".join(icons[:2])) if icons else "") + ((" " + " ".join(pcts)) if pcts else "")
    has_br = "{br}" in jp
    if not has_br:
        return f"{prefix}{body1}"
    col2 = cols[1] if len(cols) > 1 else ""
    return f"{prefix}{body1}{{br}}{col2}L2 width check ABCDE12345{{br}}L3 end"


def _format_marker_story(cid: str, jp: str) -> str:
    if cid == "ch01_000C5":
        return TORTURE_DIALOGUE
    if "$P" not in jp and "$W" not in jp and "$R" not in jp:
        # Single-line choice or prompt (e.g. op_11)
        icons = crv2_text.INLINE_ICON_RE.findall(jp)
        names = re.findall(r"\$[AB][0-9A-Za-z]{2}", jp)
        tail = " ".join(icons[:2] + names[:1])
        return f"[{cid}] Opt" + (f" {tail}" if tail else "")

    pages = jp.split("$P")
    out_pages: list[str] = []
    for pi, pg in enumerate(pages):
        # Preserve sequential $Fxx, $Cxx, $Vxx, $Axx, $Bxx, $D, $W, #X; force fast typing $S01 on page 0
        chunks: list[str] = []
        if pi == 0 and "$F" not in pg:
            chunks.append("$S01")
        # Extract all $Fxx / $Cxx / $Axx / $Bxx / $D / $Vxx / #X before emitting content,
        # placing $W at original trailing positions cleanly
        tokens = crv2_text.TOKEN_RE.findall(pg)
        lead_f = [t for t in tokens if t.startswith("$F")]
        other_ctrl = [t for t in tokens if t.startswith(("$C", "$V", "$A", "$B", "$D"))]
        icons = [t for t in tokens if t.startswith("#")]
        w_cnt = sum(1 for t in tokens if t == "$W")

        if lead_f:
            chunks.append(lead_f[0])
            if pi == 0:
                chunks.append("$S01")
        chunks.append(f"[{cid}] P{pi}")
        # Preserve inline tokens safely cleanly
        for tok in other_ctrl:
            if tok != "$D":
                chunks.append(tok)
        if icons:
            chunks.append("".join(icons[:2]))
        if pi == 0 and len(pages) == 1:
            chunks.append("$Rline2 check")
        # Put extra $Fxx (after first) before end wait if needed, plus exact $W count & trailing $D
        for extra_f in lead_f[1:]:
            chunks.append(extra_f)
        if "$D" in other_ctrl:
            chunks.append("$D")
        chunks.append("$W" * w_cnt)
        out_pages.append("".join(chunks))
    return "$P".join(out_pages)


def build_marker_dataset() -> dict[str, object]:
    """Generate deterministic, valid-token marker strings across all 7 JSON text stores."""
    parts = json.loads((TEXT_DIR / "parts.json").read_text(encoding="utf-8"))
    stages = json.loads((TEXT_DIR / "stages.json").read_text(encoding="utf-8"))
    battles = json.loads((TEXT_DIR / "battles.json").read_text(encoding="utf-8"))
    credits_rows = json.loads((TEXT_DIR / "credits.json").read_text(encoding="utf-8"))
    overlays = {
        i: json.loads((TEXT_DIR / "overlays" / f"ov{i:02d}.json").read_text(encoding="utf-8"))
        for i in range(13)
    }

    part_by_id: dict[str, str] = {}
    part_by_jp: dict[str, str] = {}
    part_fields: dict[tuple[str, str], str] = {}
    for p in parts:
        # Keep leading #X prefix (#I / #Y) intact for illegal-part checks
        m_ico = re.match(r"^(#[$#A-Za-z0-9@])+", p["jp"])
        pfx = m_ico.group(0) if m_ico else ""
        val = f"{pfx}P{p['category'][0].upper()}{p['index']:02d} Part"
        if len(val.encode("ascii")) > 31:
            val = val[:31]
        part_by_id[p["id"]] = val
        part_by_jp[p["jp"]] = val
        for fld in p["fields"]:
            part_fields[(p["id"], fld["field"])] = _format_marker_richtext(
                f"pf_{p['category'][0]}{p['index']:02d}", fld["jp"]
            )

    stage_by_id: dict[str, str] = {}
    stage_by_jp: dict[str, str] = {}
    stage_descs: dict[str, str] = {}
    for st in stages:
        val = f"S{st['index']:02d} Stage"
        stage_by_id[st["id"]] = val
        stage_by_jp[st["jp"]] = val
        stage_descs[st["id"]] = _format_marker_richtext(f"st{st['index']:02d}", st["desc"]["jp"])

    battle_by_id = {b["id"]: f"[b{b['index']:03d}] Opp" for b in battles}

    credits_by_id: dict[str, str] = {}
    for c in credits_rows:
        if not c["jp"].strip():
            credits_by_id[c["id"]] = " "
        elif "©" in c["jp"]:
            credits_by_id[c["id"]] = f"©2000 NOISE [c{c['slide']:02d}_{c['line_idx']:02d}]"
        elif c["role"] == "title":
            credits_by_id[c["id"]] = f"[c{c['slide']:02d}_{c['line_idx']:02d}] Role Title"
        else:
            credits_by_id[c["id"]] = f"[c{c['slide']:02d}_{c['line_idx']:02d}] Member Name"

    # Canonical ov1_topics & ov11_arenas
    topic_by_jp: dict[str, str] = {}
    for idx, row in enumerate(r for r in overlays[1] if r["sync_group"] == "ov1_topics"):
        topic_by_jp[row["jp"]] = f"[t{idx:02d}] Topic"
    if "レイⅡ" in part_by_jp and "レイⅡ" not in topic_by_jp:
        topic_by_jp["レイⅡ"] = part_by_jp["レイⅡ"]

    arena_by_jp: dict[str, str] = {}
    unique_arenas = sorted({r["jp"] for r in overlays[11] if r["sync_group"] == "ov11_arenas"})
    for idx, jp in enumerate(unique_arenas):
        arena_by_jp[jp] = f"[a{idx:02d}] Arena"

    ov_by_id: dict[str, str] = {}
    for ov_idx, rows in overlays.items():
        for idx, row in enumerate(rows):
            if row.get("dev_only") or row["id"] in NAME_ENTRY_GRID_IDS:
                continue
            if row["sync_group"] == "ov1_topics":
                ov_by_id[row["id"]] = topic_by_jp[row["jp"]]
            elif row["sync_group"] == "ov11_arenas":
                ov_by_id[row["id"]] = arena_by_jp[row["jp"]]
            elif row["format"] == "richtext":
                ov_by_id[row["id"]] = _format_marker_richtext(f"[r{ov_idx:X}_{idx:03d}]", row["jp"])
            else:
                pcts = PCT_FMT_RE.findall(row["jp"])
                icons = crv2_text.INLINE_ICON_RE.findall(row["jp"])
                tag = f"[o{ov_idx:X}_{idx:03d}]"
                if pcts:
                    # Keep short so printf formatting stays clean & well under stack buffer sizes
                    ov_by_id[row["id"]] = f"{tag} " + " ".join(pcts)
                elif icons:
                    ov_by_id[row["id"]] = f"{tag} " + "".join(icons[:2])
                elif not row["jp"].strip():
                    ov_by_id[row["id"]] = " "
                else:
                    ov_by_id[row["id"]] = f"{tag} UI"

    story_by_id: dict[str, str] = {}
    for bi in range(80):
        rows = json.loads((TEXT_DIR / "story" / f"ch_{bi:02d}.json").read_text(encoding="utf-8"))
        for r in rows:
            if r["sync_group"] == "ov1_topics":
                story_by_id[r["id"]] = topic_by_jp[r["jp"]]
            elif r["sync_group"] == "ov11_arenas":
                story_by_id[r["id"]] = arena_by_jp[r["jp"]]
            else:
                story_by_id[r["id"]] = _format_marker_story(r["id"], r["jp"])

    return {
        "parts": part_by_id,
        "parts_jp": part_by_jp,
        "part_fields": part_fields,
        "stages": stage_by_id,
        "stages_jp": stage_by_jp,
        "stage_descs": stage_descs,
        "battles": battle_by_id,
        "credits": credits_by_id,
        "topics_jp": topic_by_jp,
        "arenas_jp": arena_by_jp,
        "overlays": ov_by_id,
        "story": story_by_id,
    }


def build_translation_dataset() -> dict[str, object]:
    """Load translated EN strings (falling back to JP where untranslated) with sync enforcement."""
    parts = json.loads((TEXT_DIR / "parts.json").read_text(encoding="utf-8"))
    stages = json.loads((TEXT_DIR / "stages.json").read_text(encoding="utf-8"))
    battles = json.loads((TEXT_DIR / "battles.json").read_text(encoding="utf-8"))
    credits_rows = json.loads((TEXT_DIR / "credits.json").read_text(encoding="utf-8"))
    overlays = {
        i: json.loads((TEXT_DIR / "overlays" / f"ov{i:02d}.json").read_text(encoding="utf-8"))
        for i in range(13)
    }

    part_by_id: dict[str, str] = {}
    part_by_jp: dict[str, str] = {}
    part_fields: dict[tuple[str, str], str] = {}
    for p in parts:
        txt = p["en"] or p["jp"]
        part_by_id[p["id"]] = txt
        part_by_jp[p["jp"]] = txt
        for fld in p["fields"]:
            part_fields[(p["id"], fld["field"])] = fld["en"] or fld["jp"]

    stage_by_id: dict[str, str] = {}
    stage_by_jp: dict[str, str] = {}
    stage_descs: dict[str, str] = {}
    for st in stages:
        txt = st["en"] or st["jp"]
        stage_by_id[st["id"]] = txt
        stage_by_jp[st["jp"]] = txt
        stage_descs[st["id"]] = st["desc"]["en"] or st["desc"]["jp"]

    battle_by_id = {b["id"]: (b["en"] or b["jp"]) for b in battles}
    credits_by_id = {c["id"]: (c["en"] or c["jp"]) for c in credits_rows}

    topic_by_jp: dict[str, str] = {}
    for row in overlays[1]:
        if row["sync_group"] == "ov1_topics":
            topic_by_jp[row["jp"]] = row["en"] or row["jp"]
    if "レイⅡ" in part_by_jp and "レイⅡ" not in topic_by_jp:
        topic_by_jp["レイⅡ"] = part_by_jp["レイⅡ"]

    arena_by_jp: dict[str, str] = {}
    for row in overlays[11]:
        if row["sync_group"] == "ov11_arenas" and row["jp"] not in arena_by_jp:
            arena_by_jp[row["jp"]] = row["en"] or row["jp"]

    ov_by_id: dict[str, str] = {}
    for rows in overlays.values():
        for row in rows:
            if row.get("dev_only") or row["id"] in NAME_ENTRY_GRID_IDS:
                continue
            if row["sync_group"] == "ov1_topics":
                ov_by_id[row["id"]] = topic_by_jp.get(row["jp"], row["en"] or row["jp"])
            elif row["sync_group"] == "ov11_arenas":
                ov_by_id[row["id"]] = arena_by_jp.get(row["jp"], row["en"] or row["jp"])
            else:
                ov_by_id[row["id"]] = row["en"] or row["jp"]

    story_by_id: dict[str, str] = {}
    for bi in range(80):
        rows = json.loads((TEXT_DIR / "story" / f"ch_{bi:02d}.json").read_text(encoding="utf-8"))
        for r in rows:
            if r["sync_group"] == "ov1_topics":
                story_by_id[r["id"]] = topic_by_jp.get(r["jp"], r["en"] or r["jp"])
            elif r["sync_group"] == "ov11_arenas":
                story_by_id[r["id"]] = arena_by_jp.get(r["jp"], r["en"] or r["jp"])
            else:
                story_by_id[r["id"]] = r["en"] or r["jp"]

    return {
        "parts": part_by_id,
        "parts_jp": part_by_jp,
        "part_fields": part_fields,
        "stages": stage_by_id,
        "stages_jp": stage_by_jp,
        "stage_descs": stage_descs,
        "battles": battle_by_id,
        "credits": credits_by_id,
        "topics_jp": topic_by_jp,
        "arenas_jp": arena_by_jp,
        "overlays": ov_by_id,
        "story": story_by_id,
    }


def patch_overlay_refs(
    writer: crv2_rom.RomWriter,
    ptr_sites: list[str],
    text_refs: list[dict],
    new_va: int,
    shared_hi_check: dict[int, int],
    reason: str,
) -> None:
    for phex in ptr_sites:
        poff = int(phex, 16)
        writer.put(poff, struct.pack(">I", new_va), f"{reason}_ptr")
    for ref in text_refs:
        hi_rom = int(ref["hi_rom"])
        lo_rom = int(ref["lo_rom"])
        mode = ref["mode"]
        hi_orig = struct.unpack_from(">I", writer.orig, hi_rom)[0]
        lo_orig = struct.unpack_from(">I", writer.orig, lo_rom)[0]
        if (hi_orig >> 26) != 0x0F:
            raise AssertionError(f"{reason}: expected LUI at 0x{hi_rom:X}, got 0x{hi_orig:08X}")
        if mode == "ADDIU":
            if (lo_orig >> 26) not in (0x08, 0x09):
                raise AssertionError(f"{reason}: expected ADDIU at 0x{lo_rom:X}, got 0x{lo_orig:08X}")
            hi = ((new_va + 0x8000) >> 16) & 0xFFFF
            lo = new_va & 0xFFFF
        elif mode == "ORI":
            if (lo_orig >> 26) != 0x0D:
                raise AssertionError(f"{reason}: expected ORI at 0x{lo_rom:X}, got 0x{lo_orig:08X}")
            hi = (new_va >> 16) & 0xFFFF
            lo = new_va & 0xFFFF
        else:
            raise ValueError(f"{reason}: unknown text_ref mode {mode!r}")

        prev_hi = shared_hi_check.get(hi_rom)
        if prev_hi is not None and prev_hi != hi:
            raise AssertionError(
                f"{reason}: hi_rom 0x{hi_rom:X} shared with conflicting LUI upper half "
                f"0x{prev_hi:04X} != 0x{hi:04X}"
            )
        shared_hi_check[hi_rom] = hi
        writer.put(hi_rom, struct.pack(">I", (hi_orig & 0xFFFF0000) | hi), f"{reason}_lui")
        writer.put(lo_rom, struct.pack(">I", (lo_orig & 0xFFFF0000) | lo), f"{reason}_lo")


def write_overlay_slot(
    writer: crv2_rom.RomWriter,
    arena: ResidentArenaAllocator,
    rom_off: int,
    slot_cap: int,
    ptr_sites: list[str],
    text_refs: list[dict],
    payload_with_term: bytes,
    shared_hi_check: dict[int, int],
    reason: str,
) -> bool:
    """Write in-place if fitting slot_cap, else relocate to ResidentArenaAllocator. Returns True if relocated."""
    # Rich-text boxes read NUL + byte as a colour code and only stop at two NULs. Every Japanese string had two.
    two_nul = payload_with_term + b"\x00" * (not payload_with_term.endswith(b"\x00\x00"))
    if ptr_sites or text_refs:
        payload_with_term = two_nul
    if len(payload_with_term) <= slot_cap:
        writer.put(rom_off, payload_with_term.ljust(slot_cap, b"\x00"), reason)
        return False
    if not ptr_sites and not text_refs:
        raise ValueError(
            f"{reason}: string overflowed slot_cap ({len(payload_with_term)} > {slot_cap}) with no relocatable refs"
        )
    new_va = arena.alloc(payload_with_term)
    patch_overlay_refs(writer, ptr_sites, text_refs, new_va, shared_hi_check, reason)
    return True


def _collect_story_ref_sites(blk: bytes) -> list[tuple[int, int, str]]:
    """Return every (field_byte_off_in_blk, pool_off, tag) pointing into str_pool."""
    total_sz, sc, mc, sp_off, mp_off = struct.unpack_from(">IHHII", blk, 0)
    sites: list[tuple[int, int, str]] = []
    for i in range(mc):
        off = mp_off + i * 4
        sites.append((off, struct.unpack_from(">I", blk, off)[0], "hdr_map"))
    for si in range(sc):
        soff = struct.unpack_from(">I", blk, 0x10 + si * 4)[0]
        for foff, fnm in ((4, "scene_f04"), (8, "scene_f08"), (12, "scene_f0C")):
            sites.append((soff + foff, struct.unpack_from(">I", blk, soff + foff)[0], fnm))
        n_act = struct.unpack_from(">i", blk, soff + 16)[0]
        for ai in range(n_act):
            aoff = soff + struct.unpack_from(">I", blk, soff + 20 + ai * 4)[0]
            _, n_st, ops_r, evs_r, _ = struct.unpack_from(">HHIII", blk, aoff)
            sites.append((aoff + 12, struct.unpack_from(">I", blk, aoff + 12)[0], "actor_name"))
            for st in range(n_st):
                oc, ec, oi0, ei0 = struct.unpack_from(">HHHH", blk, aoff + 0x10 + st * 8)
                for k in range(oc):
                    oo = aoff + ops_r + (oi0 + k) * 8
                    opc = blk[oo]
                    arg = struct.unpack_from(">i", blk, oo + 4)[0]
                    if opc in extract.RELOC_OPS and not (opc in (0x09, 0x0D, 0x16) and arg == -1):
                        sites.append((oo + 4, arg, f"op_{opc:02X}"))
                for k in range(ec):
                    eo = aoff + evs_r + (ei0 + k) * 12
                    evc, _, arg = struct.unpack_from(">HHi", blk, eo)
                    if evc in extract.RELOC_EVS:
                        sites.append((eo + 4, arg, f"ev_{evc:02X}"))
    return sites


def _rebuild_story_blocks(
    orig: bytes,
    overlays: list[crv2_rom.OverlayInfo],
    dataset: dict[str, object],
    arena_names: set[str],
    en_tbl,
    jp_tbl,
) -> list[bytes]:
    blocks, _ = crv2_rom.unpack_archive(orig, crv2_rom.ARCHIVES["ov4_story_scripts"], overlays, decompress=True)
    story_map: dict[str, str] = dataset["story"]  # type: ignore[assignment]
    topics_jp: dict[str, str] = dataset["topics_jp"]  # type: ignore[assignment]
    arenas_jp: dict[str, str] = dataset["arenas_jp"]  # type: ignore[assignment]

    rebuilt: list[bytes] = []
    for bi, orig_blk in enumerate(blocks):
        total_sz, _, _, sp_off, _ = struct.unpack_from(">IHHII", orig_blk, 0)
        orig_pool = orig_blk[sp_off:total_sz]

        # Precompute original slices per pool_off
        orig_raw_at: dict[int, bytes] = {}
        pos = 0
        while pos < len(orig_pool):
            nul = orig_pool.index(0, pos)
            orig_raw_at[pos] = orig_pool[pos:nul]
            pos = nul + 1

        sites = _collect_story_ref_sites(orig_blk)
        new_pool = bytearray()
        dedup_pool: dict[bytes, int] = {}

        def intern_cstr(raw_no_nul: bytes) -> int:
            with_nul = raw_no_nul + b"\x00"
            off = dedup_pool.get(with_nul)
            if off is not None:
                return off
            off = len(new_pool)
            new_pool.extend(with_nul)
            dedup_pool[with_nul] = off
            return off

        out_blk = bytearray(orig_blk[:sp_off])
        resolved_trans_cache: dict[int, bytes] = {}

        for field_off, old_off, tag in sites:
            raw_orig = orig_raw_at[old_off]
            is_display = tag in extract.STORY_DISPLAY_OPS
            is_topic = tag in extract.STORY_TOPIC_OPS
            jp_str = crv2_text.decode_crv2(raw_orig, jp_tbl)
            is_arena = (tag in extract.STORY_ARENA_OPS) and (jp_str in arena_names)

            if is_display or is_topic or is_arena:
                enc = resolved_trans_cache.get(old_off)
                if enc is None:
                    cid = f"ch{bi:02d}_{old_off:05X}"
                    if cid in story_map:
                        txt = story_map[cid]
                    elif is_topic and jp_str in topics_jp:
                        txt = topics_jp[jp_str]
                    elif is_arena and jp_str in arenas_jp:
                        txt = arenas_jp[jp_str]
                    else:
                        txt = jp_str
                    enc = encode_mixed(txt, en_tbl, jp_tbl, richtext=False)
                    resolved_trans_cache[old_off] = enc
                new_off = intern_cstr(enc)
            else:
                # Preserve internal lookup string verbatim (even when pool_off shared with display/topic)
                new_off = intern_cstr(raw_orig)

            struct.pack_into(">I", out_blk, field_off, new_off)

        full_blk = bytearray(out_blk) + new_pool
        if len(full_blk) > STORY_RAM_LIMIT:
            raise OverflowError(
                f"ov4_story_scripts chapter {bi:02d} exceeded RAM limit: "
                f"{len(full_blk)} > {STORY_RAM_LIMIT}"
            )
        struct.pack_into(">I", full_blk, 0, len(full_blk))
        rebuilt.append(bytes(full_blk))
    return rebuilt


def apply_all(
    writer: crv2_rom.RomWriter,
    overlays: list[crv2_rom.OverlayInfo],
    *,
    marker: bool = False,
) -> dict[str, object]:
    """Apply font tuning, all text/gfx insertions, resident code/string arena DMA, and engine hooks."""
    orig = writer.orig
    en_tbl = crv2_text.load_table(crv2_text.EN_TBL_PATH)
    jp_tbl = crv2_text.load_table(crv2_text.JP_TBL_PATH)

    dataset = build_marker_dataset() if marker else build_translation_dataset()
    arena = ResidentArenaAllocator()
    shared_hi_check: dict[int, int] = {}
    reloc_count = 0

    # --- 1. Overlays (skip dev_only and Name Entry 2-byte grid lookup tables) ---
    for ov_idx in range(13):
        rows = json.loads((TEXT_DIR / "overlays" / f"ov{ov_idx:02d}.json").read_text(encoding="utf-8"))
        for row in rows:
            if row.get("dev_only") or row["id"] in NAME_ENTRY_GRID_IDS:
                continue
            txt = dataset["overlays"][row["id"]]  # type: ignore[index]
            is_rt = row["format"] == "richtext"
            enc = encode_mixed(txt, en_tbl, jp_tbl, richtext=is_rt)
            payload = enc + (b"\x00\x00" if is_rt else b"\x00")
            if write_overlay_slot(
                writer,
                arena,
                int(row["rom_off"], 16),
                row["slot_cap"],
                row["ptr_sites"],
                row["text_refs"],
                payload,
                shared_hi_check,
                row["id"],
            ):
                reloc_count += 1

    # --- 2. Parts (fixed ROM sync_sites + overlay sync_sites + ov10 rich-text fields) ---
    parts = json.loads((TEXT_DIR / "parts.json").read_text(encoding="utf-8"))
    for p in parts:
        txt = dataset["parts"][p["id"]]  # type: ignore[index]
        name_payload = encode_mixed(txt, en_tbl, jp_tbl, richtext=False) + b"\x00"
        for site in p["sync_sites"]:
            off = int(site["rom_off"], 16)
            cap = site["slot_cap"]
            if "ram_addr" in site:
                if write_overlay_slot(
                    writer,
                    arena,
                    off,
                    cap,
                    site.get("ptr_sites", []),
                    site.get("text_refs", []),
                    name_payload,
                    shared_hi_check,
                    f"{p['id']}@{site['source']}",
                ):
                    reloc_count += 1
            else:
                if len(name_payload) > cap:
                    raise OverflowError(
                        f"{p['id']}@{site['source']}: {len(name_payload)}B > fixed slot_cap {cap}B ({txt!r})"
                    )
                writer.put(off, name_payload.ljust(cap, b"\x00"), f"{p['id']}@{site['source']}")
        for fld in p["fields"]:
            ftxt = dataset["part_fields"][(p["id"], fld["field"])]  # type: ignore[index]
            rt_payload = encode_mixed(ftxt, en_tbl, jp_tbl, richtext=True) + b"\x00\x00"
            if write_overlay_slot(
                writer,
                arena,
                int(fld["rom_off"], 16),
                fld["slot_cap"],
                [fld["ptr_site"]],
                [],
                rt_payload,
                shared_hi_check,
                f"{p['id']}.{fld['field']}",
            ):
                reloc_count += 1

    # --- 3. Stages (sync_sites + ov06 stage description rich-text) ---
    stages = json.loads((TEXT_DIR / "stages.json").read_text(encoding="utf-8"))
    for st in stages:
        txt = dataset["stages"][st["id"]]  # type: ignore[index]
        st_payload = encode_mixed(txt, en_tbl, jp_tbl, richtext=False) + b"\x00"
        for site in st["sync_sites"]:
            off = int(site["rom_off"], 16)
            cap = site["slot_cap"]
            if "ram_addr" in site:
                if write_overlay_slot(
                    writer,
                    arena,
                    off,
                    cap,
                    site.get("ptr_sites", []),
                    site.get("text_refs", []),
                    st_payload,
                    shared_hi_check,
                    f"{st['id']}@{site['source']}",
                ):
                    reloc_count += 1
            else:
                if len(st_payload) > cap:
                    raise OverflowError(
                        f"{st['id']}@{site['source']}: {len(st_payload)}B > fixed slot_cap {cap}B ({txt!r})"
                    )
                writer.put(off, st_payload.ljust(cap, b"\x00"), f"{st['id']}@{site['source']}")
        desc = st["desc"]
        dtxt = dataset["stage_descs"][st["id"]]  # type: ignore[index]
        dpayload = encode_mixed(dtxt, en_tbl, jp_tbl, richtext=True) + b"\x00\x00"
        if write_overlay_slot(
            writer,
            arena,
            int(desc["rom_off"], 16),
            desc["slot_cap"],
            [desc["ptr_site"]],
            [],
            dpayload,
            shared_hi_check,
            f"{st['id']}.desc",
        ):
            reloc_count += 1

    # --- 4. Battles (385 fixed 32-byte opponent names) ---
    battles = json.loads((TEXT_DIR / "battles.json").read_text(encoding="utf-8"))
    for bt in battles:
        txt = dataset["battles"][bt["id"]]  # type: ignore[index]
        payload = encode_mixed(txt, en_tbl, jp_tbl, richtext=False) + b"\x00"
        cap = bt["slot_cap"]
        if len(payload) > cap:
            raise OverflowError(f"{bt['id']}: {len(payload)}B > fixed slot_cap {cap}B ({txt!r})")
        writer.put(int(bt["rom_off"], 16), payload.ljust(cap, b"\x00"), bt["id"])

    # --- 5. End Credits (16 slides in ov4) ---
    credits_rows = json.loads((TEXT_DIR / "credits.json").read_text(encoding="utf-8"))
    slides: list[list[dict]] = [[] for _ in range(16)]
    for c in credits_rows:
        slides[c["slide"]].append(c)
    slide_blobs: list[bytes] = []
    for s_idx, s_rows in enumerate(slides):
        s_rows.sort(key=lambda r: r["line_idx"])
        blob = bytearray()
        for r in s_rows:
            txt = dataset["credits"][r["id"]]  # type: ignore[index]
            blob.extend(encode_mixed(txt, en_tbl, jp_tbl, richtext=False))
            blob.append(0)
        blob.extend(b"\x00" * 3)  # pad short pages so all 3 member slots read empty
        slide_blobs.append(bytes(blob))

    cred_total = sum(len(b) for b in slide_blobs)
    cred_span = crv2_rom.CREDITS_STRINGS_ROM_END - crv2_rom.CREDITS_STRINGS_ROM_START
    ov4 = overlays[4]
    cred_tbl_rom = ov4.ram_to_rom(crv2_rom.CREDITS_PTR_TABLE_RAM)
    if cred_total <= cred_span:
        pos = crv2_rom.CREDITS_STRINGS_ROM_START
        for s_idx, sblob in enumerate(slide_blobs):
            va = ov4.rom_to_ram(pos)
            writer.put(pos, sblob, f"credits_slide_{s_idx:02d}")
            writer.put(cred_tbl_rom + s_idx * 4, struct.pack(">I", va), f"credits_ptr_{s_idx:02d}")
            pos += len(sblob)
        if pos < crv2_rom.CREDITS_STRINGS_ROM_END:
            writer.put(pos, b"\x00" * (crv2_rom.CREDITS_STRINGS_ROM_END - pos), "credits_pad")
    else:
        for s_idx, sblob in enumerate(slide_blobs):
            va = arena.alloc(sblob)
            writer.put(cred_tbl_rom + s_idx * 4, struct.pack(">I", va), f"credits_ptr_{s_idx:02d}")
            reloc_count += 1

    # --- 6. Story Scripts (80 chapters, ov4_story_scripts) ---
    arena_names = set(dataset["arenas_jp"].keys())  # type: ignore[attr-defined]
    story_blocks = _rebuild_story_blocks(orig, overlays, dataset, arena_names, en_tbl, jp_tbl)
    story_payload, story_offs = crv2_rom.repack_archive(story_blocks, compress=True)
    story_spec = crv2_rom.ARCHIVES["ov4_story_scripts"]
    overflow_cursor = crv2_rom.FREE_TAIL_START
    if len(story_payload) <= story_spec.orig_span:
        crv2_rom.write_archive(writer, story_spec, story_payload, story_offs, overlays, allow_overflow_at=None)
    else:
        _, d1 = crv2_rom.write_archive(
            writer, story_spec, story_payload, story_offs, overlays, allow_overflow_at=overflow_cursor
        )
        overflow_cursor = (d1 + 15) & ~15

    # --- 7. Graphics (only repack archives where gfx/en/*.png files exist) ---
    manifest = json.loads((GFX_DIR / "manifest.json").read_text(encoding="utf-8"))
    edited_by_archive: dict[str, list[dict]] = {}
    for entry in manifest:
        en_png = GFX_DIR / "en" / Path(entry["orig_png"]).name
        if en_png.is_file():
            edited_by_archive.setdefault(entry["archive"], []).append(entry)
    stage_spans = crv2_rom.unpack_stage_tex(orig)[1]
    for entry in edited_by_archive.pop("ov6_stage_tex", []):
        pos, size = stage_spans[entry["index"]]
        with Image.open(GFX_DIR / "en" / Path(entry["orig_png"]).name) as im:
            packed = crv2_lz.compress(crv2_gfx.encode_ci4_tlut(im, entry))
        if len(packed) > size:
            raise ValueError(f"{entry['id']}: {len(packed)} bytes compressed, slot holds {size}")
        # keep the block's own size word: the next block is found with it
        writer.put(pos + 4, packed[4:].ljust(size - 4, b"\x00"), f"gfx:{entry['id']}")
    for arch_name, entries in edited_by_archive.items():
        spec = crv2_rom.ARCHIVES[arch_name]
        arch_blocks, _ = crv2_rom.unpack_archive(orig, spec, overlays, decompress=True)
        for entry in entries:
            en_png = GFX_DIR / "en" / Path(entry["orig_png"]).name
            with Image.open(en_png) as im:
                if entry["format"] == "ci8_tlut":
                    encoded = crv2_gfx.encode_ci8_tlut(im, entry)
                elif entry["format"] == "rgba16_hdr":
                    encoded = crv2_gfx.encode_rgba16_hdr(im, entry)
                else:
                    raise ValueError(f"Unsupported gfx format {entry['format']}")
            arch_blocks[entry["index"]] = encoded
        arch_payload, arch_offs = crv2_rom.repack_archive(arch_blocks, compress=True)
        if len(arch_payload) <= spec.orig_span:
            crv2_rom.write_archive(writer, spec, arch_payload, arch_offs, overlays, allow_overflow_at=None)
        else:
            _, d1 = crv2_rom.write_archive(
                writer, spec, arch_payload, arch_offs, overlays, allow_overflow_at=overflow_cursor
            )
            overflow_cursor = (d1 + 15) & ~15

    # --- 8. Resident Code + String Arena DMA + Engine Hooks + Font Tuning ---
    res_code, labels = crv2_patches.build_resident_code()
    arena_bytes, arena_aligned = arena.build_arena(res_code)

    # Place resident arena 64 KiB aligned after ov4_story_scripts / gfx overflow (past 16 MiB base ROM)
    arena_rom = (max(overflow_cursor, crv2_rom.BASE_ROM_SIZE) + 0xFFFF) & ~0xFFFF
    writer.put(arena_rom, arena_bytes, "resident_arena")

    crv2_patches.apply_font_patches(writer)
    crv2_patches.apply_engine_patches(writer, overlays, labels, arena_rom, arena_aligned)

    # --- 9. Header EEPROM 16-Kbit flag, 4 MiB ROM padding & CIC-6102 CRC ---
    writer.put(0x3C, b"EDJ\x20", "homebrew_hdr_eeprom16k")
    if len(writer.buf) > crv2_rom.BASE_ROM_SIZE:
        writer.ensure_size((len(writer.buf) + 0x3FFFFF) & ~0x3FFFFF)
    crc1, crc2 = n64crc.compute_crc_6102(writer.buf)
    writer.put(0x10, struct.pack(">II", crc1, crc2), "n64crc_6102")

    return {
        "mode": "marker" if marker else "en",
        "reloc_overlay_count": reloc_count,
        "arena_str_bytes": len(arena.buf),
        "arena_rom": f"0x{arena_rom:X}",
        "arena_size": f"0x{arena_aligned:X}",
        "story_max_ram": max(len(b) for b in story_blocks),
        "gfx_replaced": sum(len(v) for v in edited_by_archive.values()),
    }
