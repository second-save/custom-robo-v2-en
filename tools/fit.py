"""Dry-run line width, line count, and byte-capacity checker against docs/re/boxes.json."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import crv2_text

BOXES_PATH = ROOT / "docs" / "re" / "boxes.json"

ZERO_WIDTH_RE = re.compile(r"\$(?:[FCSV][0-9A-Za-z]{2}|[WD])|\{col:[^}]+\}|\{esc:[^}]+\}")
NAME_VAR_RE = re.compile(r"\$[AB]00|\$[AB]")
ICON_RE = re.compile(r"#[A-Za-z]")
PCT_RE = re.compile(r"%[-+0 #]*\d*(?:\.\d+)?[a-zA-Z%]")


def load_boxes() -> dict[str, dict]:
    return json.loads(BOXES_PATH.read_text(encoding="utf-8"))["boxes"]


def measure_line_px(line: str, metrics: crv2_text.CRV2FontMetrics) -> int:
    """Compute tuned pixel width of a single line, counting $A00/$B00=72px and #X=12px."""
    clean = ZERO_WIDTH_RE.sub("", line)
    total = 0
    pos = 0
    n = len(clean)
    while pos < n:
        m = NAME_VAR_RE.match(clean, pos)
        if m:
            total += 72
            pos = m.end()
            continue
        m = ICON_RE.match(clean, pos)
        if m:
            total += 12
            pos = m.end()
            continue
        m = PCT_RE.match(clean, pos)
        if m:
            tok = m.group(0)
            total += 12 if tok == "%%" else 48
            pos = m.end()
            continue
        total += metrics.char_width(clean[pos])
        pos += 1
    return total


def check_fit(
    text: str,
    box_name: str,
    *,
    is_richtext: bool = False,
    boxes: dict[str, dict] | None = None,
    metrics: crv2_text.CRV2FontMetrics | None = None,
    en_tbl: dict | None = None,
    max_lines_override: int | None = None,
    max_px_override: int | None = None,
) -> list[str]:
    """Return list of fit errors (empty list means OK)."""
    if boxes is None:
        boxes = load_boxes()
    if metrics is None:
        metrics = crv2_text.get_tuned_metrics()
    if en_tbl is None:
        en_tbl = crv2_text.load_table(crv2_text.EN_TBL_PATH)

    if box_name not in boxes:
        return [f"unknown box {box_name!r}"]
    spec = boxes[box_name]
    max_px = max_px_override if max_px_override is not None else spec["max_px"]
    max_lines = max_lines_override if max_lines_override is not None else spec["max_lines"]
    max_bytes = spec["max_bytes"]

    errors: list[str] = []
    if is_richtext:
        pages = [text.split("{br}")]
    elif box_name in ("story_dialogue_portrait", "story_dialogue_noportrait"):
        pages = [pg.split("$R") for pg in text.split("$P")]
    else:
        pages = [text.split("$R")]

    for pi, lines in enumerate(pages, 1):
        if len(lines) > max_lines:
            errors.append(
                f"page {pi}: {len(lines)} lines exceeds {box_name} max_lines={max_lines}"
            )
        for li, line in enumerate(lines, 1):
            px = measure_line_px(line, metrics)
            if px > max_px:
                errors.append(
                    f"page {pi} line {li}: {px}px > {max_px}px ({box_name}): {line!r}"
                )

    if max_bytes is not None:
        try:
            raw = (
                crv2_text.encode_richtext(text, en_tbl, allow_eucjp_fallback=False)
                if is_richtext
                else crv2_text.encode_crv2(text, en_tbl, allow_eucjp_fallback=False)
            )
            if len(raw) > max_bytes:
                errors.append(f"encoded {len(raw)}B > {max_bytes}B ({box_name})")
        except ValueError as exc:
            errors.append(f"encode error: {exc}")

    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description="Measure Custom Robo V2 text fit against box specs.")
    ap.add_argument("text", help="Text string (use $R/$P for story or {br} with --richtext)")
    ap.add_argument("--box", default="story_dialogue_portrait", help="Box class from docs/re/boxes.json")
    ap.add_argument("--richtext", action="store_true", help="Treat text as rich-text ({br}/{col:X})")
    args = ap.parse_args()

    boxes = load_boxes()
    metrics = crv2_text.get_tuned_metrics()
    spec = boxes[args.box]
    text = args.text
    pages = (
        [text.split("{br}")]
        if args.richtext
        else ([pg.split("$R") for pg in text.split("$P")] if args.box.startswith("story_dialogue") else [text.split("$R")])
    )
    for pi, lines in enumerate(pages, 1):
        widths = [measure_line_px(l, metrics) for l in lines]
        print(f"Page {pi} ({len(lines)}/{spec['max_lines']} lines, max {spec['max_px']}px): widths={widths}")
    errs = check_fit(text, args.box, is_richtext=args.richtext, boxes=boxes, metrics=metrics)
    if errs:
        for e in errs:
            print(f"FAIL: {e}")
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
