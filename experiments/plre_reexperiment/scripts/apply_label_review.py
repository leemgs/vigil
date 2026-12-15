#!/usr/bin/env python3
"""Apply an author's label review to the 100-pair set.

Reads data/label_review_sheet.csv (columns ``pair_id`` and ``confirmed_gold``)
and writes a new JSONL in which

  * rows with a ``confirmed_gold`` value get ``gold`` set to it and
    ``label_status`` set to ``"confirmed"``;
  * every other row keeps the proposal and ``label_status: "proposed"``;
  * the confirmed value is also copied to ``confirmed_gold`` for the audit trail.

Nothing is overwritten in place unless ``--in-place`` is given; the default is to
write ``data/plre_test_100.confirmed.jsonl``.

Usage:
  python apply_label_review.py --review ../data/label_review_sheet.csv
  python apply_label_review.py --review ../data/label_review_sheet.csv --in-place
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=DATA / "plre_test_100.jsonl")
    ap.add_argument("--review", type=Path, default=DATA / "label_review_sheet.csv")
    ap.add_argument("--out", type=Path, default=DATA / "plre_test_100.confirmed.jsonl")
    ap.add_argument("--in-place", action="store_true",
                    help="write back to --data after saving a .bak copy")
    args = ap.parse_args()

    confirmed: dict[str, str] = {}
    with args.review.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            value = (row.get("confirmed_gold") or "").strip().upper()
            if not value:
                continue
            if value not in {"YES", "NO"}:
                raise SystemExit(
                    f"{row.get('pair_id')}: confirmed_gold must be YES or NO, got {value!r}")
            confirmed[row["pair_id"]] = value

    rows = [json.loads(line) for line in args.data.open(encoding="utf-8") if line.strip()]
    changed = 0
    for row in rows:
        value = confirmed.get(row["pair_id"])
        if value is None:
            row.setdefault("label_status", "proposed")
            continue
        if value != row.get("suggested_gold"):
            changed += 1
        row["gold"] = value
        row["confirmed_gold"] = value
        row["label_status"] = "confirmed"

    target = args.data if args.in_place else args.out
    if args.in_place:
        shutil.copy2(args.data, Path(f"{args.data}.bak"))
    with target.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    confirmed_n = sum(1 for r in rows if r.get("label_status") == "confirmed")
    yes = sum(1 for r in rows if r["gold"] == "YES")
    print(f"reviewed: {confirmed_n}/{len(rows)}  (changed {changed})  -> {target}")
    print(f"gold after review: YES {yes} / NO {len(rows) - yes}")
    if confirmed_n < len(rows):
        print("note: unreviewed rows keep label_status 'proposed' and the proposed gold value")


if __name__ == "__main__":
    main()
