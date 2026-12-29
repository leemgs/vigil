#!/usr/bin/env python3
"""Build (and check) the v2 structured response template for the 100-pair blind packet.

The v2 kit reuses the same frozen 100-pair blind cases
(``human_eval_packet_100/vigil_100_blind_cases.csv``, VGL-001..VGL-100, seed
20261222) and replaces the free-text response columns with structured columns:

  blinded_id, operative_precedents, discounted_precedents, decisive_fact,
  annotator_label, annotator_confidence, annotator_rationale, annotator_notes,
  time_spent_min, ai_assistance_declared

Usage::

  python scripts/build_human_eval_packet_v2.py          # (re)write the blank template
  python scripts/build_human_eval_packet_v2.py --check  # verify the committed template
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
CASES = HERE / "human_eval_packet_100" / "vigil_100_blind_cases.csv"
OUT_DIR = HERE / "human_eval_packet_v2"
TEMPLATE = OUT_DIR / "vigil_100_response_template_v2.csv"
V2_COLUMNS = [
    "blinded_id",
    "operative_precedents",
    "discounted_precedents",
    "decisive_fact",
    "annotator_label",
    "annotator_confidence",
    "annotator_rationale",
    "annotator_notes",
    "time_spent_min",
    "ai_assistance_declared",
]


def read_ids(cases_path: Path = CASES) -> list[str]:
    with cases_path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    ids = [r["blinded_id"].strip() for r in rows]
    assert ids == [f"VGL-{i:03d}" for i in range(1, 101)], ids[:5]
    return ids


def write_template(cases_path: Path = CASES, out_path: Path = TEMPLATE) -> int:
    ids = read_ids(cases_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\r\n")
        w.writerow(V2_COLUMNS)
        for bid in ids:
            w.writerow([bid] + [""] * (len(V2_COLUMNS) - 1))
    return len(ids)


def check_template(path: Path = TEMPLATE, cases_path: Path = CASES) -> dict:
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 100, len(rows)
    assert list(rows[0].keys()) == V2_COLUMNS, list(rows[0].keys())
    assert [r["blinded_id"] for r in rows] == read_ids(cases_path)
    for r in rows:
        for c in V2_COLUMNS[1:]:
            assert (r[c] or "").strip() == "", (r["blinded_id"], c)
    return {"n_rows": len(rows), "columns": V2_COLUMNS}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        print(check_template())
        return 0
    n = write_template()
    print(f"wrote {TEMPLATE} ({n} rows)")
    print(check_template())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
