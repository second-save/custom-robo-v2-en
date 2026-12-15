"""Build JP/EN pair review files per batch or per story chapter."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import batches

REVIEW_DIR = ROOT / "work" / "qa" / "review"
STORY_CH_DIR = ROOT / "work" / "qa" / "story" / "chapters"


def _fmt_lines(rows: list[tuple[str, str, str, str]], idx: int, translated: dict[str, str]) -> str:
    rid, speaker, box, jp = rows[idx]
    en = translated.get(rid, "(untranslated)")
    return f">> {rid} | {speaker or box} | JP: {jp}\n   EN: {en}"


def emit_batch_pairs(batch_name: str) -> Path:
    in_tsv = batches.TL_DIR / f"{batch_name}.tsv"
    out_tsv = batches.TL_DIR / f"{batch_name}.out.tsv"
    if not in_tsv.is_file():
        raise FileNotFoundError(in_tsv)
    in_rows = [line.split("\t") for line in in_tsv.read_text(encoding="utf-8").splitlines() if line.strip()]
    parsed = [(r[0], r[1], r[3], r[5]) for r in in_rows]
    en_map: dict[str, str] = {}
    if out_tsv.is_file():
        for line in out_tsv.read_text(encoding="utf-8").splitlines():
            if line.strip():
                k, v = line.split("\t", 1)
                en_map[k] = v
    else:
        entries = batches.load_all_entries()
        en_map = {e["id"]: e["en"] for e in entries if e["en"]}

    lines: list[str] = [f"# Pairs review for {batch_name} ({len(parsed)} entries)\n"]
    for i in range(len(parsed)):
        lines.append(_fmt_lines(parsed, i, en_map))
        lines.append("")
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    dest = REVIEW_DIR / f"{batch_name}.pairs.txt"
    dest.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return dest


def emit_chapter_pairs() -> list[Path]:
    STORY_CH_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for bi in range(80):
        path = ROOT / "text" / "story" / f"ch_{bi:02d}.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        disp = [r for r in rows if r["kind"] != "dual_key"]
        if not disp:
            continue
        out_lines = [f"# Chapter {bi:02d} ({len(disp)} entries)\n"]
        for r in disp:
            spk = batches.extract_speaker(r["jp"]) or "narration"
            out_lines.append(f">> {r['id']} | {spk} | JP: {r['jp']}")
            out_lines.append(f"   EN: {r['en'] or '(untranslated)'}")
            out_lines.append("")
        dest = STORY_CH_DIR / f"ch_{bi:02d}.txt"
        dest.write_text("\n".join(out_lines), encoding="utf-8", newline="\n")
        written.append(dest)
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description="Emit JP/EN review pair files.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_b = sub.add_parser("batch", help="Emit pairs file for work/tl/bNNN.out.tsv")
    p_b.add_argument("batches", nargs="+")
    sub.add_parser("chapters", help="Emit story chapter pair files for Phase 8 review")
    args = ap.parse_args()

    if args.cmd == "batch":
        for b in args.batches:
            dest = emit_batch_pairs(b)
            print(f"Wrote {dest}")
    else:
        files = emit_chapter_pairs()
        print(f"Wrote {len(files)} chapter files to {STORY_CH_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
