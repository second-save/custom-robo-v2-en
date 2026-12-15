"""Translation batch splitter, validator, and merger for Custom Robo V2.

    /opt/homebrew/bin/python3.14 -X utf8 tools/batches.py status
    /opt/homebrew/bin/python3.14 -X utf8 tools/batches.py split [--size 3800] [--only STORE]
    /opt/homebrew/bin/python3.14 -X utf8 tools/batches.py check [bNNN ...]
    /opt/homebrew/bin/python3.14 -X utf8 tools/batches.py merge bNNN ... [--overwrite]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import crv2_text
import fit
import insert

TEXT_DIR = ROOT / "text"
TL_DIR = ROOT / "work" / "tl"
BUILD_DIR = ROOT / "build"
GLOSSARY_PATH = ROOT / "glossary.md"
MAX_ENTRIES = 120

STORY_CTRL_RE = re.compile(r"\$(?:[FCSV][0-9A-Za-z]{2}|[AB]00|[ABWDPR])|#[A-Za-z]|%[-+0 #]*\d*(?:\.\d+)?[a-zA-Z%]")
STORY_FIXED_RE = re.compile(r"\$(?:[FCSV][0-9A-Za-z]{2}|[AB]00|[ABD])|#[A-Za-z]|%[-+0 #]*\d*(?:\.\d+)?[a-zA-Z%]")
RT_CTRL_RE = re.compile(r"\{(?:col:[^}]+|esc:[0-9A-Fa-f]{2}|br)\}|#[A-Za-z]|%[-+0 #]*\d*(?:\.\d+)?[a-zA-Z%]")
RT_FIXED_RE = re.compile(r"\{(?:col:[^}]+|esc:[0-9A-Fa-f]{2})\}|#[A-Za-z]|%[-+0 #]*\d*(?:\.\d+)?[a-zA-Z%]")
HEX_BRACKET_RE = re.compile(r"\[[0-9A-Fa-f]{2}\]")
JP_CHAR_RE = re.compile(r"[\u3040-\u309F\u30A0-\u30FF\u4E00-\u9FFF\u3005\uFF01-\uFF60「」『』、。〔〕【】〜]")
SPEAKER_RE = re.compile(r"^(?:\$[FCSV][0-9A-Za-z]{2})*([^\$「\n]{1,18})「")
ORDINAL_VAR_RE = re.compile(r"(?:\$[AB]00|\$[AB]|%[0-9]*[diuxX])(?:st|nd|rd|th)\b")

# UI option toggle & header ids needing tighter box limits
OPTIONS_TOGGLE_IDS = {
    "ov10_801B8D64", "ov10_801B8D70", "ov10_801B8D7C", "ov10_801B8D84",
    "ov10_801B8D8C", "ov10_801B8D94", "ov10_801B8DA0", "ov10_801B8DA8",
}
OPTIONS_LABEL_IDS = {
    "ov10_801B8D04", "ov10_801B8D10", "ov10_801B8D20", "ov10_801B8D30", "ov10_801B8D40",
}

# Takuma and Roga both say this one string; naming either is wrong in the other's battle
UNNAMED_ON_PURPOSE = {"ch30_03CE8"}

# Unambiguous terms excluded from strict story-prose substring matching if generic EN words differ slightly
# (e.g. generic stage words or single-kana false triggers; character names & core terms ARE strictly checked)
SOFT_GLOSSARY_SECTIONS = {
    "General terms (advisory: use these unless the sentence needs another word)",
    "Parts (`parts.json` - 231 items, max 112 px / 31 B)",
    "Robos (66)",
    "Guns (47)",
    "Bombs (45)",
    "Pods (49)",
    "Legs (24)",
    "Stages (`stages.json` - 52 items, max 120 px / 31 B)",
}


def extract_speaker(jp: str) -> str:
    m = SPEAKER_RE.match(jp.strip())
    if m:
        s = re.sub(r"\s+", "", m.group(1)).strip()
        if s and s not in ("　",):
            return s
    return ""


def _ov_box_name(ov_idx: int, row: dict) -> tuple[str, int | None]:
    rid = row["id"]
    sg = row.get("sync_group", "")
    fmt = row["format"]
    jp = row["jp"]
    if rid == "ov10_801B86D4":
        return "file_tab_header", None
    if rid == "ov10_801B86B4":
        return "file_select_prompt", None
    if rid in OPTIONS_TOGGLE_IDS:
        return "options_toggle", None
    if rid in OPTIONS_LABEL_IDS:
        return "options_label", None
    if sg == "ov1_topics":
        return "ov1_topic_title", None
    if sg == "ov11_arenas":
        return "ov11_arena_name", None
    if fmt == "richtext":
        lines = jp.count("{br}") + 1
        if ov_idx == 1:
            return "ov1_topic_body", max(9, lines)
        if ov_idx == 11:
            return "ov11_arena_desc", max(3, lines)
        if ov_idx == 10:
            if lines > 3:
                return "ov1_topic_body", max(9, lines)
            return "ov10_prompt_hint", max(2, lines)
        return "ov1_topic_body", max(9, lines)
    # Plain cstr UI
    if ov_idx == 1:
        return "ov1_modal_short", 1
    if ov_idx == 10 and ("$R" in jp or len(jp) > 30):
        return "ov1_modal_short", max(1, jp.count("$R") + 1)
    return "ov1_modal_short", max(1, jp.count("$R") + 1)


def load_all_entries() -> list[dict]:
    """Load all player-facing entries across all 6 JSON stores in stable order."""
    entries: list[dict] = []

    # 1. parts
    for p in json.loads((TEXT_DIR / "parts.json").read_text(encoding="utf-8")):
        entries.append({
            "id": p["id"],
            "store": "parts",
            "file": TEXT_DIR / "parts.json",
            "kind": "part_name",
            "speaker": p["category"],
            "form": "name",
            "box": "part_name",
            "max_lines": 1,
            "richtext": False,
            "sync_group": "parts",
            "jp": p["jp"],
            "en": p.get("en", ""),
        })
        for fld in p["fields"]:
            box = "part_desc" if fld["field"] == "desc" else "part_field"
            entries.append({
                "id": f"{p['id']}__{fld['field']}",
                "store": "part_fields",
                "file": TEXT_DIR / "parts.json",
                "part_id": p["id"],
                "field_name": fld["field"],
                "kind": "part_field",
                "speaker": f"{p['id']}.{fld['field']}",
                "form": "menu",
                "box": box,
                "max_lines": None,
                "richtext": True,
                "sync_group": "",
                "jp": fld["jp"],
                "en": fld.get("en", ""),
            })

    # 2. stages
    for st in json.loads((TEXT_DIR / "stages.json").read_text(encoding="utf-8")):
        entries.append({
            "id": st["id"],
            "store": "stages",
            "file": TEXT_DIR / "stages.json",
            "kind": "stage_name",
            "speaker": "stage",
            "form": "name",
            "box": "stage_name",
            "max_lines": 1,
            "richtext": False,
            "sync_group": "stages",
            "jp": st["jp"],
            "en": st.get("en", ""),
        })
        d = st["desc"]
        entries.append({
            "id": f"{st['id']}__desc",
            "store": "stage_descs",
            "file": TEXT_DIR / "stages.json",
            "stage_id": st["id"],
            "kind": "stage_desc",
            "speaker": st["id"],
            "form": "menu",
            "box": "stage_desc",
            "max_lines": 2,
            "richtext": True,
            "sync_group": "",
            "jp": d["jp"],
            "en": d.get("en", ""),
        })

    # 3. battles
    for bt in json.loads((TEXT_DIR / "battles.json").read_text(encoding="utf-8")):
        entries.append({
            "id": bt["id"],
            "store": "battles",
            "file": TEXT_DIR / "battles.json",
            "kind": "battle",
            "speaker": "opponent",
            "form": "name",
            "box": "battle_opponent",
            "max_lines": 1,
            "richtext": False,
            "sync_group": "battles",
            "jp": bt["jp"],
            "en": bt.get("en", ""),
        })

    # 4. credits
    for c in json.loads((TEXT_DIR / "credits.json").read_text(encoding="utf-8")):
        entries.append({
            "id": c["id"],
            "store": "credits",
            "file": TEXT_DIR / "credits.json",
            "kind": "credits",
            "speaker": f"slide_{c['slide']:02d}",
            "form": "menu",
            "box": "credits_title" if c["role"] == "title" else "credits_member",
            "max_lines": 1,
            "richtext": False,
            "sync_group": "",
            "jp": c["jp"],
            "en": c.get("en", ""),
        })

    # 5. overlays
    for ov_idx in range(13):
        p = TEXT_DIR / "overlays" / f"ov{ov_idx:02d}.json"
        for r in json.loads(p.read_text(encoding="utf-8")):
            if r.get("dev_only") or r["id"] in insert.NAME_ENTRY_GRID_IDS:
                continue
            box, ml = _ov_box_name(ov_idx, r)
            entries.append({
                "id": r["id"],
                "store": "overlays",
                "file": p,
                "ov_idx": ov_idx,
                "kind": "overlay",
                "speaker": f"ov{ov_idx:02d}",
                "form": "menu",
                "box": box,
                "max_lines": ml,
                "richtext": r["format"] == "richtext",
                "sync_group": r.get("sync_group", ""),
                "jp": r["jp"],
                "en": r.get("en", ""),
            })

    # 6. story chapters
    for bi in range(80):
        p = TEXT_DIR / "story" / f"ch_{bi:02d}.json"
        for r in json.loads(p.read_text(encoding="utf-8")):
            if r["kind"] == "dual_key":
                continue
            jp = r["jp"]
            if jp.endswith("$D") and "$R" not in jp and "$P" not in jp and "$F" not in jp:
                box = "story_choice"
                form = "choice"
            elif "$F" in jp:
                box = "story_dialogue_portrait"
                form = "dlg"
            else:
                box = "story_dialogue_noportrait"
                form = "narration" if not extract_speaker(jp) else "dlg"
            entries.append({
                "id": r["id"],
                "store": "story",
                "chapter": bi,
                "file": p,
                "kind": "story",
                "speaker": extract_speaker(jp) or f"ch{bi:02d}",
                "form": form,
                "box": box,
                "max_lines": None,
                "richtext": False,
                "sync_group": "",
                "jp": jp,
                "en": r.get("en", ""),
            })

    return entries


def char_kind(ch: str) -> str:
    if "\u3040" <= ch <= "\u309F":
        return "hiragana"
    if "\u30A0" <= ch <= "\u30FF" or ch in ("ー", "Ⅱ"):
        return "katakana"
    if "\u4E00" <= ch <= "\u9FFF" or ch == "々":
        return "kanji"
    return "other"


def has_term(jp_plain: str, term: str) -> bool:
    if not term:
        return False
    for m in re.finditer(re.escape(term), jp_plain):
        a, b = m.start(), m.end()
        if (a == 0 or char_kind(jp_plain[a - 1]) != char_kind(term[0])) and (
            b == len(jp_plain) or char_kind(jp_plain[b]) != char_kind(term[-1])
        ):
            return True
    return False


def load_glossary() -> list[tuple[list[str], list[str], list[str], str]]:
    """Return [(jps, ens, avoids, section)] from glossary.md."""
    rows: list[tuple[list[str], list[str], list[str], str]] = []
    if not GLOSSARY_PATH.is_file():
        return rows
    section = ""
    for line in GLOSSARY_PATH.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            section = line.lstrip("#").strip()
            continue
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[0] in ("JP", "") or set(cells[0]) <= set("-: "):
            continue
        jps = [x.strip() for x in cells[0].split("/") if x.strip()]
        ens = [x.strip() for x in cells[1].split("/") if x.strip()]
        avoid = [x.strip() for x in cells[4].split(",") if x.strip()] if len(cells) > 4 else []
        rows.append((jps, ens, avoid, section))
    return rows


def check_entry(
    entry: dict,
    en: str,
    terms: list[tuple[list[str], list[str], list[str], str]],
    boxes: dict[str, dict],
    metrics: crv2_text.CRV2FontMetrics,
    en_tbl,
) -> list[str]:
    if entry["kind"] == "credits" and entry["jp"] == "　" and en == " ":
        return []
    errs: list[str] = []
    jp = entry["jp"]
    if not en or not en.strip():
        return ["empty English"]
    if "\t" in en or re.search(r"\\u[0-9a-fA-F]{4}", en):
        errs.append("tab or \\uXXXX escape in English")
    if HEX_BRACKET_RE.search(en):
        errs.append("raw [XX] hex bracket token forbidden in English")
    if "%" in en and "%" not in jp:
        errs.append("ASCII % outside a printf string (write ％, as the Japanese does)")
    if JP_CHAR_RE.search(en.replace("％", "")):
        errs.append("untranslated Japanese or fullwidth character in English")
    if ORDINAL_VAR_RE.search(en):
        errs.append("ordinal suffix attached to variable (write No. $A00)")

    # Encodable check via tbl/en.tbl (no JP fallback!)
    try:
        if entry["richtext"]:
            crv2_text.encode_richtext(en, en_tbl, allow_eucjp_fallback=False)
        else:
            crv2_text.encode_crv2(en, en_tbl, allow_eucjp_fallback=False)
    except ValueError as exc:
        errs.append(f"unencodable: {exc}")

    # Control-code multiset check
    if entry["richtext"]:
        want = Counter(RT_FIXED_RE.findall(jp))
        have = Counter(RT_FIXED_RE.findall(en))
        if want != have:
            errs.append(f"richtext tokens differ: want {dict(want)}, got {dict(have)}")
    else:
        # Preserve gauges on custom stat icons
        if "{gauge_" in en:
            pass
        else:
            want = Counter(STORY_FIXED_RE.findall(jp))
            have = Counter(STORY_FIXED_RE.findall(en))
            if want != have:
                errs.append(f"tokens differ: want {dict(want)}, got {dict(have)}")
            if entry["store"] == "story" and entry.get("chapter") in (1, 2):
                # Ch 1 & Ch 2 must keep exact $W and $P counts for scenes.tsv routes!
                for tok in ("$W", "$P"):
                    if jp.count(tok) != en.count(tok):
                        errs.append(f"ch_{entry['chapter']:02d} requires exact {tok} count ({jp.count(tok)} != {en.count(tok)})")
            elif entry["store"] == "story":
                if ("$W" in jp) and ("$W" not in en):
                    errs.append("missing $W wait terminator")
                if jp.endswith("$D") and not en.endswith("$D"):
                    errs.append("missing trailing $D choice trigger")

    # Pixel / line / byte fit check (dev .act filenames are longer than dialog boxes in JP too)
    if not (".act" in jp or "．ａｃｔ" in jp):
        max_px_ovr = 420 if entry["id"] == "ov10_801B79A8" else None
        errs.extend(
            fit.check_fit(
                en,
                entry["box"],
                is_richtext=entry["richtext"],
                boxes=boxes,
                metrics=metrics,
                en_tbl=en_tbl,
                max_lines_override=entry.get("max_lines"),
                max_px_override=max_px_ovr,
            )
        )

    # Glossary checks (skip developer .act filename stamps)
    if not (".act" in jp or "．ａｃｔ" in jp):
        jp_plain = STORY_CTRL_RE.sub("", RT_CTRL_RE.sub("", jp))
        en_norm = re.sub(r"\$(?:R|W|P|D)|\$\w[0-9A-Za-z]{2}|\{br\}|\{col:[^}]+\}|\{esc:[^}]+\}|#[A-Za-z]", " ", en)
        en_norm = re.sub(r"\s+", " ", en_norm).strip()
        for jps, ens, avoids, section in terms:
            for a in avoids:
                if a and re.search(rf"\b{re.escape(a)}\b", en_norm, re.IGNORECASE):
                    errs.append(f"glossary Avoid spelling used: {a!r}")
            if section in SOFT_GLOSSARY_SECTIONS or entry["id"] in UNNAMED_ON_PURPOSE:
                continue
            if any(has_term(jp_plain, j) for j in jps):
                # Allow natural variants for Prof. Kusama / Professor, Mamoru, etc. via glossary '/' list
                if not any(e.lower() in en_norm.lower() for e in ens):
                    errs.append(f"glossary missing: {jps[0]} -> {' / '.join(ens)}")

    return errs


def group_of(e: dict) -> str:
    sg = e.get("sync_group", "")
    if sg in ("ov1_topics", "ov11_arenas"):
        return f"{sg}:{e['jp']}"
    # Identical JP in the same kind of box shares one translation (split emits only the first copy, merge fills the rest).
    # Ch 1/2 keep exact $W/$P counts for the warp routes, so they stay separate.
    if e["jp"].strip() and (e["store"] in ("part_fields", "overlays") or e.get("chapter", 0) > 2):
        return f"{e['store']}:{e['box']}:{e['jp']}"
    return e["id"]


def _balanced(text: str, max_px: int, metrics) -> list[str]:
    """Same number of lines as greedy wrapping, with the narrowest box that still gives it (no one-word last line)."""
    best = _greedy(text, max_px, metrics)
    for px in range(max_px - 4, max_px // 2, -4):
        rows = _greedy(text, px, metrics)
        if len(rows) > len(best) or any(fit.measure_line_px(r, metrics) > px for r in rows):
            break
        best = rows
    return best


def _greedy(text: str, max_px: int, metrics) -> list[str]:
    lines = [""]
    for word in text.split():
        cand = f"{lines[-1]} {word}" if lines[-1] else word
        if lines[-1] and fit.measure_line_px(cand, metrics) > max_px:
            lines.append(word)
        else:
            lines[-1] = cand
    return lines


def wrap_text(en: str, *, richtext: bool, max_px: int, max_lines: int, metrics) -> str:
    """Reflow only the pages that overflow. A break after $W, or after a name-only header line, is kept."""
    br = "{br}" if richtext else "$R"
    out: list[str] = []
    px = lambda s: fit.measure_line_px(s, metrics)
    for pi, page in enumerate([en] if richtext else en.split("$P")):
        if pi:  # the portrait code comes before the opening quote
            page = re.sub(r'^"((?:\$F\w\w)+)"?', r'\1"', page)
        lines = page.split(br)
        fits = all(px(ln) <= max_px for ln in lines)
        ragged = not richtext and any(  # a stub line whose next word would have fitted, or a stub last line
            not a.endswith("$W") and not (pi == 0 and a is lines[0] and '"' not in a and b.startswith('"'))
            and ((px(a) < .4 * max_px and a[-1:] not in '.!?"-,~' and px(f"{a} {b.split(' ')[0]}") <= max_px)
                 or (b is lines[-1] and px(b) < 34 and px(a) > .5 * max_px))
            for a, b in zip(lines, lines[1:])
        )
        if fits and len(lines) <= max_lines and not ragged:
            out.append(page)
            continue
        if richtext:
            # Each authored line is its own item (lists, labels): wrap inside it, never join items
            out.append(br.join(w for ln in lines for w in (_greedy(ln, max_px, metrics) if fit.measure_line_px(ln, metrics) > max_px else [ln])))
            continue
        segs = [lines[0]]
        for i, ln in enumerate(lines[1:], 1):
            header = pi == 0 and i == 1 and '"' not in lines[0] and fit.ZERO_WIDTH_RE.sub("", ln).startswith('"')
            if header or lines[i - 1].endswith("$W"):
                segs.append(ln)
            else:
                segs[-1] += " " + ln
        rows = [r for s in segs for r in _balanced(s, max_px, metrics)]
        quoted = '"' in en
        while rows:
            k = min(max_lines, len(rows))
            if len(rows) > max_lines:
                k = next((n for n in range(max_lines, 1, -1) if re.search(r'[.!?]"?(?:\$W)*$', rows[n - 1])),
                         2 if len(rows) == 4 else max_lines)
            chunk, rows = br.join(rows[:k]), rows[k:]
            if rows:
                chunk += "" if chunk.endswith("$W") else "$W"
                if quoted and not rows[0].startswith('"'):
                    rows[0] = '"' + rows[0]
                    if fit.measure_line_px(rows[0], metrics) > max_px:
                        head, _, tail = rows[0].rpartition(" ")
                        rows[0:1] = [head, tail]
            out.append(chunk)
    return "$P".join(out)


def wrap_entry(e: dict, en: str, boxes: dict, metrics) -> str:
    if is_dev_stamp(e) or e.get("chapter") in (1, 2) or not (e["richtext"] or e["box"].startswith("story_dialogue")):
        return en
    spec = boxes[e["box"]]
    return wrap_text(en, richtext=e["richtext"], max_px=spec["max_px"],
                     max_lines=e["max_lines"] or spec["max_lines"], metrics=metrics)


def cmd_wrap(entries: list[dict], batch_names: list[str]) -> int:
    by_id = {e["id"]: e for e in entries}
    boxes, metrics = fit.load_boxes(), crv2_text.get_tuned_metrics()
    for name in batch_names:
        p = TL_DIR / f"{name}.out.tsv"
        rows, changed = [], 0
        for line in p.read_text(encoding="utf-8").splitlines():
            rid, tab, en = line.partition("\t")
            e = by_id.get(rid)
            if e:
                new = wrap_entry(e, en, boxes, metrics)
                changed += new != en
                en = new
            rows.append(rid + tab + en)
        p.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        print(f"wrapped {name}: {changed} entries reflowed")
    return 0


def is_dev_stamp(e: dict) -> bool:
    return ".act" in e["jp"] or "．ａｃｔ" in e["jp"]


def existing_batches() -> list[Path]:
    if not TL_DIR.is_dir():
        return []
    return sorted(TL_DIR.glob("b[0-9][0-9][0-9].tsv"))


def cmd_status(entries: list[dict]) -> int:
    by_store: dict[str, list[dict]] = {}
    for e in entries:
        by_store.setdefault("dev_labels" if is_dev_stamp(e) else e["store"], []).append(e)
    dev = by_store.pop("dev_labels", [])
    print(f"  (developer .act labels, not counted: {len(dev)})")
    tot_done = 0
    tot_all = 0
    for st, rows in by_store.items():
        nonempty = [r for r in rows if r["jp"].strip()]
        done = sum(1 for r in nonempty if r["en"].strip())
        tot_done += done
        tot_all += len(nonempty)
        print(f"  {st:<12s}: {done:5d} / {len(nonempty):5d} ({len(nonempty) - done:5d} remaining)")
    print(f"TOTAL        : {tot_done:5d} / {tot_all:5d} ({tot_all - tot_done:5d} remaining)")
    return 0


def cmd_split(entries: list[dict], size: int, only: str | None) -> int:
    TL_DIR.mkdir(parents=True, exist_ok=True)
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    boxes = fit.load_boxes()
    taken = set()
    for p in existing_batches():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                taken.add(line.split("\t", 1)[0])
    n = max((int(p.stem[1:]) for p in existing_batches()), default=0)

    groups: list[tuple[str, list[dict]]] = []
    seen_grp: dict[str, list[dict]] = {}
    for e in entries:
        if only and e["store"] != only:
            continue
        if not e["jp"].strip() or e["en"].strip() or e["id"] in taken:
            continue
        gk = group_of(e)
        if gk not in seen_grp:
            lst: list[dict] = []
            seen_grp[gk] = lst
            groups.append((e["store"], lst))
        seen_grp[gk].append(e)

    batches: list[list[dict]] = []
    cur: list[dict] = []
    cur_store = ""
    chars = 0
    for store, grp in groups:
        lead = grp[0]
        c = len(STORY_CTRL_RE.sub("", RT_CTRL_RE.sub("", lead["jp"])))
        if cur and (store != cur_store or chars + c > size or len(cur) >= MAX_ENTRIES):
            batches.append(cur)
            cur, chars = [], 0
        cur_store = store
        cur.append(lead)
        chars += c
    if cur:
        batches.append(cur)

    terms = load_glossary()
    created = 0
    for batch in batches:
        n += 1
        name = f"b{n:03d}"
        out_tsv = TL_DIR / f"{name}.tsv"
        term_txt = BUILD_DIR / f"terms_{name}.txt"
        lines = []
        batch_jp_parts = []
        for e in batch:
            spec = boxes[e["box"]]
            ml = e.get("max_lines") or spec["max_lines"]
            lim = f"{spec['max_px']}px x {ml}L"
            if spec["max_bytes"] is not None:
                lim += f" / {spec['max_bytes']}B"
            jp_clean = e["jp"].replace("\t", " ")
            lines.append(f"{e['id']}\t{e['speaker']}\t{e['form']}\t{e['box']}\t{lim}\t{jp_clean}")
            batch_jp_parts.append(STORY_CTRL_RE.sub("", RT_CTRL_RE.sub("", jp_clean)))
        out_tsv.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

        blob = "\n".join(batch_jp_parts)
        rel_terms = []
        for jps, ens, avoids, sec in terms:
            if any(has_term(blob, j) for j in jps):
                av = f" [Avoid: {', '.join(avoids)}]" if avoids else ""
                rel_terms.append(f"{' / '.join(jps)} -> {' / '.join(ens)}{av} ({sec})")
        term_txt.write_text("\n".join(rel_terms) + ("\n" if rel_terms else ""), encoding="utf-8", newline="\n")
        created += 1

    print(f"Created {created} batch file(s) (b{n - created + 1:03d}..b{n:03d})" if created else "Nothing untranslated to batch.")
    return 0


def cmd_check(entries: list[dict], batch_names: list[str]) -> int:
    by_id = {e["id"]: e for e in entries}
    terms = load_glossary()
    boxes = fit.load_boxes()
    metrics = crv2_text.get_tuned_metrics()
    en_tbl = crv2_text.load_table(crv2_text.EN_TBL_PATH)

    total_errs = 0
    if batch_names:
        for b in batch_names:
            name = b[:-8] if b.endswith(".out.tsv") else b
            in_p = TL_DIR / f"{name}.tsv"
            out_p = TL_DIR / f"{name}.out.tsv"
            if not in_p.is_file():
                print(f"FAIL {name}: missing {in_p}")
                total_errs += 1
                continue
            if not out_p.is_file():
                print(f"FAIL {name}: missing {out_p}")
                total_errs += 1
                continue
            want_ids = [line.split("\t", 1)[0] for line in in_p.read_text(encoding="utf-8").splitlines() if line.strip()]
            raw_rows = [line.split("\t") for line in out_p.read_text(encoding="utf-8").splitlines() if line.strip()]
            got_ids = [r[0] for r in raw_rows]
            if len(got_ids) != len(set(got_ids)):
                print(f"FAIL {name}: duplicate IDs in output")
                total_errs += 1
                continue
            if got_ids != want_ids:
                missing = set(want_ids) - set(got_ids)
                extra = set(got_ids) - set(want_ids)
                print(f"FAIL {name}: ID mismatch/order error (missing={len(missing)}, extra={len(extra)})")
                total_errs += 1
                continue
            b_errs = 0
            for row in raw_rows:
                if len(row) != 2:
                    print(f"FAIL {name} {row[0]}: expected exactly 2 TAB columns, got {len(row)}")
                    b_errs += 1
                    continue
                rid, en = row
                errs = check_entry(by_id[rid], en, terms, boxes, metrics, en_tbl)
                for err in errs:
                    print(f"FAIL {name} {rid}: {err}")
                    b_errs += 1
            total_errs += b_errs
            if b_errs == 0:
                print(f"OK {name} ({len(want_ids)} entries)")
    else:
        checked = 0
        missing = [e for e in entries if e["jp"].strip() and not e["en"].strip()]
        if missing:
            print(f"FAIL: {len(missing)} entries untranslated (first: {', '.join(e['id'] for e in missing[:5])})")
            total_errs += 1
        for e in entries:
            if not e["en"].strip():
                continue
            checked += 1
            errs = check_entry(e, e["en"], terms, boxes, metrics, en_tbl)
            for err in errs:
                print(f"FAIL {e['id']}: {err}")
                total_errs += 1
        if total_errs == 0:
            print(f"OK ({checked} translated entries valid)")
    return 1 if total_errs else 0


def cmd_merge(entries: list[dict], batch_names: list[str], overwrite: bool) -> int:
    if cmd_check(entries, batch_names) != 0:
        print("Aborting merge due to check failures.")
        return 1

    merged_map: dict[str, str] = {}
    for b in batch_names:
        name = b[:-8] if b.endswith(".out.tsv") else b
        out_p = TL_DIR / f"{name}.out.tsv"
        for line in out_p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rid, en = line.split("\t", 1)
                merged_map[rid] = en
    return apply_map(entries, merged_map, overwrite)


def cmd_fix(entries: list[dict], path: Path, dry: bool) -> int:
    """Apply reviewer fixes from an id<TAB>EN file, replacing existing English (and every identical-JP copy)."""
    by_id = {e["id"]: e for e in entries}
    terms, boxes = load_glossary(), fit.load_boxes()
    metrics = crv2_text.get_tuned_metrics()
    en_tbl = crv2_text.load_table(crv2_text.EN_TBL_PATH)
    fixes: dict[str, str] = {}
    errs = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rid, _, en = line.partition("\t")
        if rid in by_id:
            en = wrap_entry(by_id[rid], en, boxes, metrics)
        found = ["unknown id"] if rid not in by_id else check_entry(by_id[rid], en, terms, boxes, metrics, en_tbl)
        if rid in fixes:
            found.append("duplicate id")
        for err in found:
            print(f"FAIL {rid}: {err}")
        errs += len(found)
        fixes[rid] = en
    if errs:
        return 1
    print(f"OK ({len(fixes)} fixes valid)")
    return 0 if dry else apply_map(entries, fixes, True)


def apply_map(entries: list[dict], merged_map: dict[str, str], overwrite: bool) -> int:
    by_id = {e["id"]: e for e in entries}
    sync_en: dict[str, str] = {}
    for rid, en in merged_map.items():
        gk = group_of(by_id[rid])
        if gk != rid:
            sync_en[gk] = en

    touched_files: dict[Path, object] = {}

    def load_doc(p: Path):
        if p not in touched_files:
            touched_files[p] = json.loads(p.read_text(encoding="utf-8"))
        return touched_files[p]

    written_count = 0
    for e in entries:
        rid = e["id"]
        new_en = merged_map.get(rid)
        if new_en is None:
            new_en = sync_en.get(group_of(e))
        if new_en is None:
            continue
        if rid not in merged_map and e["en"].strip() and not overwrite:
            if e["en"] != new_en:
                print(f"note: {rid} keeps {e['en']!r}; its twin now says {new_en!r}")
            continue
        if e["en"].strip() and not overwrite and e["en"] != new_en:
            raise ValueError(f"Refusing to overwrite {rid} without --overwrite")
        doc = load_doc(e["file"])
        if e["kind"] == "part_name":
            for p in doc:
                if p["id"] == rid:
                    p["en"] = new_en
        elif e["kind"] == "part_field":
            for p in doc:
                if p["id"] == e["part_id"]:
                    for fld in p["fields"]:
                        if fld["field"] == e["field_name"]:
                            fld["en"] = new_en
        elif e["kind"] == "stage_name":
            for st in doc:
                if st["id"] == rid:
                    st["en"] = new_en
        elif e["kind"] == "stage_desc":
            for st in doc:
                if st["id"] == e["stage_id"]:
                    st["desc"]["en"] = new_en
        else:
            for row in doc:
                if row["id"] == rid:
                    row["en"] = new_en
        written_count += 1

    for p, doc in touched_files.items():
        p.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"Merged {written_count} entries into {len(touched_files)} JSON file(s).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Custom Robo V2 translation batch manager.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status", help="Show per-store translation progress.")
    p_sp = sub.add_parser("split", help="Create work/tl/bNNN.tsv and build/terms_bNNN.txt.")
    p_sp.add_argument("--size", type=int, default=3800)
    p_sp.add_argument("--only", default=None)
    p_ch = sub.add_parser("check", help="Validate batch outputs or all translated entries.")
    p_ch.add_argument("batches", nargs="*")
    p_mg = sub.add_parser("merge", help="Check and merge batches into text/*.json.")
    p_mg.add_argument("batches", nargs="+")
    p_mg.add_argument("--overwrite", action="store_true")
    p_wr = sub.add_parser("wrap", help="Reflow overflowing pages of work/tl/bNNN.out.tsv to their boxes.")
    p_wr.add_argument("batches", nargs="+")
    p_fx = sub.add_parser("fix", help="Check and apply an id<TAB>EN file of corrections.")
    p_fx.add_argument("file", type=Path)
    p_fx.add_argument("--dry", action="store_true")
    args = ap.parse_args()

    entries = load_all_entries()
    if args.cmd == "status":
        return cmd_status(entries)
    if args.cmd == "split":
        return cmd_split(entries, args.size, args.only)
    if args.cmd == "check":
        return cmd_check(entries, args.batches)
    if args.cmd == "wrap":
        return cmd_wrap(entries, args.batches)
    if args.cmd == "fix":
        return cmd_fix(entries, args.file, args.dry)
    return cmd_merge(entries, args.batches, args.overwrite)


if __name__ == "__main__":
    raise SystemExit(main())
