#!/usr/bin/env python3
"""Import an author's filled label-review workbook and rewrite the sheet files.

The author reviews ``data/label_review_sheet.xlsx`` and returns it with
``confirmed_gold`` (YES / NO) and, where useful, ``reviewer_notes`` filled in.
This script reads the ``labels`` sheet of that returned workbook, checks it
against ``data/plre_test_100.jsonl``, and re-emits the three sheet artefacts in
the reviewed state:

  data/label_review_sheet.csv    - same columns, confirmed_gold / reviewer_notes filled
  data/label_review_sheet.xlsx   - same rows, colour coded, readme sheet updated
  data/label_review_sheet.md     - the human-readable summary with review status

It does not modify ``data/plre_test_100.jsonl``; run ``apply_label_review.py``
afterwards to produce ``data/plre_test_100.confirmed.jsonl``.

Checks (exit code 1 on any failure):
  * the header is exactly the header this repo writes;
  * every pair_id appears once and matches the dataset;
  * confirmed_gold is YES, NO, or empty;
  * a row whose label_status says "confirmed" carries a confirmed_gold value;
  * non-ASCII oddities such as stray whitespace are stripped.

Usage:
  python scripts/export_label_review.py --xlsx ~/label_review_sheet_returned.xlsx
  python scripts/export_label_review.py --xlsx returned.xlsx --reviewed-on 2026-12-15
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_plre_100 as builder  # noqa: E402

COLUMNS = [
    "pair_id", "product_archetype", "product_attribute", "risk_theory",
    "query_date", "suggested_gold", "label_status", "is_stale_distractor",
    "n_passages", "top_case", "top_date", "top_validity", "closed_in_top2",
    "proposal_rationale", "confirmed_gold", "reviewer_notes",
]


def cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value).strip()


def read_labels_sheet(path: Path) -> list[dict]:
    from openpyxl import load_workbook

    wb = load_workbook(path, data_only=True)
    if "labels" not in wb.sheetnames:
        raise SystemExit(f"{path}: no 'labels' sheet (found {wb.sheetnames})")
    ws = wb["labels"]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise SystemExit(f"{path}: the 'labels' sheet is empty")
    header = [cell(v) for v in rows[0]]
    if header != COLUMNS:
        raise SystemExit(
            f"{path}: unexpected header\n  expected {COLUMNS}\n  found    {header}")
    out = []
    for raw in rows[1:]:
        if not any(cell(v) for v in raw):
            continue
        rec = {k: cell(v) for k, v in zip(header, raw)}
        rec["n_passages"] = int(rec["n_passages"]) if rec["n_passages"].isdigit() else rec["n_passages"]
        out.append(rec)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", type=Path, required=True,
                    help="the filled workbook returned by the author")
    ap.add_argument("--data", type=Path, default=DATA / "plre_test_100.jsonl")
    ap.add_argument("--csv", type=Path, default=DATA / "label_review_sheet.csv")
    ap.add_argument("--out-xlsx", type=Path, default=DATA / "label_review_sheet.xlsx")
    ap.add_argument("--markdown", type=Path, default=DATA / "label_review_sheet.md")
    ap.add_argument("--reviewed-on", default=date.today().isoformat(),
                    help="review date recorded in the sheet (YYYY-MM-DD)")
    args = ap.parse_args()

    with args.data.open(encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    by_id = {r["pair_id"]: r for r in rows}

    sheet = read_labels_sheet(args.xlsx)
    errors: list[str] = []
    seen: list[str] = []
    review: dict[str, dict] = {}
    for rec in sheet:
        pid = rec["pair_id"]
        seen.append(pid)
        if pid not in by_id:
            errors.append(f"{pid}: not in {args.data.name}")
            continue
        base = by_id[pid]
        value = rec["confirmed_gold"].upper()
        if value and value not in {"YES", "NO"}:
            errors.append(f"{pid}: confirmed_gold must be YES or NO, got {rec['confirmed_gold']!r}")
        status = rec["label_status"].lower()
        if status == "confirmed" and not value:
            errors.append(f"{pid}: label_status is 'confirmed' but confirmed_gold is empty")
        if status not in {"proposed", "confirmed"}:
            errors.append(f"{pid}: label_status must be 'proposed' or 'confirmed', got {status!r}")
        # The sheet must describe the same pairs as the dataset.
        if rec["suggested_gold"].upper() != base["suggested_gold"]:
            errors.append(f"{pid}: suggested_gold changed on the sheet "
                          f"({rec['suggested_gold']!r} vs {base['suggested_gold']!r})")
        if rec["product_archetype"] != base["product_archetype"]:
            errors.append(f"{pid}: product_archetype changed on the sheet")
        if rec["query_date"] != base["query_date"]:
            errors.append(f"{pid}: query_date changed on the sheet")
        review[pid] = {"confirmed_gold": value, "reviewer_notes": rec["reviewer_notes"]}

    missing = [r["pair_id"] for r in rows if r["pair_id"] not in review]
    if missing:
        errors.append(f"{len(missing)} dataset row(s) absent from the sheet: {missing[:5]}")
    if len(set(seen)) != len(seen):
        dupes = sorted({pid for pid in seen if seen.count(pid) > 1})
        errors.append(f"duplicate pair_id on the sheet: {dupes[:5]}")

    if errors:
        print(f"FAILED: {len(errors)} problem(s) in {args.xlsx}")
        for e in errors[:40]:
            print(" -", e)
        return 1

    builder.write_csv(rows, args.csv, review=review)
    builder.write_xlsx(rows, args.out_xlsx, review=review, reviewed_on=args.reviewed_on)
    builder.write_markdown(rows, args.markdown, review=review, reviewed_on=args.reviewed_on)

    confirmed = sum(1 for v in review.values() if v["confirmed_gold"])
    yes = sum(1 for v in review.values() if v["confirmed_gold"] == "YES")
    changed = sum(1 for pid, v in review.items()
                  if v["confirmed_gold"] and v["confirmed_gold"] != by_id[pid]["suggested_gold"])
    notes = sum(1 for v in review.values() if v["reviewer_notes"])

    meta = {
        "reviewed_on": args.reviewed_on,
        "source_workbook": args.xlsx.name,
        "rows": len(rows),
        "confirmed": confirmed,
        "changed": changed,
        "reviewer_notes": notes,
    }
    meta_path = DATA / "label_review_meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"imported {confirmed}/{len(rows)} confirmed labels "
          f"(YES {yes} / NO {confirmed - yes}; {changed} change(s) from the proposal; "
          f"{notes} annotation note(s))")
    print(f"wrote {args.csv}, {args.out_xlsx}, {args.markdown}, {meta_path}")
    if confirmed < len(rows):
        print(f"note: {len(rows) - confirmed} row(s) still unreviewed "
              "(keep label_status 'proposed' for them)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
