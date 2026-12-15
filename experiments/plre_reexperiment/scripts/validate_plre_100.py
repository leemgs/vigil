#!/usr/bin/env python3
"""Validate a PLRE 100-pair file against data/SCHEMA.md and the set's design.

Checks:
  * exactly 100 rows, pair_id plre_00001..plre_00100, unique
  * five archetypes, 20 rows each
  * gold / suggested_gold in {YES, NO}; in the proposed file they are equal and
    ``label_status`` is "proposed"; in the confirmed file ``label_status`` is
    "confirmed", ``confirmed_gold`` carries the reviewed label, and ``gold``
    equals it
  * non-empty proposal_rationale on every row
  * 20 stale-distractor rows, and 30 YES labels in the proposed design (the
    confirmed file is allowed to differ where the review changed a label)
  * ISO dates that are real calendar dates; query_date within 2020-2025
  * >=1 passage per row, non-empty text, valid validity_status
  * ranks contiguous from 1, scores strictly decreasing
  * no closed authority in the top two of a non-distractor row
  * every distractor row has a closed authority ranked first
  * no post-query passage ranked first

Exit code 0 on success, 1 on any failure (each failure is printed).

The file's label state is inferred from its name (``*.confirmed.jsonl`` is the
reviewed set) unless ``--status`` says otherwise.

Usage:
  python validate_plre_100.py [--data path/to/plre_test_100.jsonl] [--status proposed|confirmed]
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "data" / "plre_test_100.jsonl"

ARCHETYPES = {
    "training-data ingestion",
    "output reproduction",
    "model-weight release",
    "deployment / product liability",
    "privacy / publicity",
}
VALIDITY = {"open", "closed", "narrowed", "cautionary", "unknown"}
PER_ARCH = 20
N_ROWS = 100
N_YES = 30
N_DISTRACTOR = 20


def parse_iso(value: str, where: str, errors: list[str]) -> date | None:
    if not isinstance(value, str):
        errors.append(f"{where}: date is not a string ({value!r})")
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        errors.append(f"{where}: invalid ISO date {value!r}")
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=DEFAULT)
    ap.add_argument("--status", choices=["proposed", "confirmed"], default=None,
                    help="label state to expect (default: from the file name)")
    args = ap.parse_args()
    status = args.status or ("confirmed" if args.data.name.endswith(".confirmed.jsonl")
                             else "proposed")

    errors: list[str] = []
    rows = []
    with args.data.open(encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                errors.append(f"line {i}: invalid JSON ({exc})")

    # --- shape ---------------------------------------------------------
    if len(rows) != N_ROWS:
        errors.append(f"expected {N_ROWS} rows, found {len(rows)}")

    expected_ids = [f"plre_{i:05d}" for i in range(1, N_ROWS + 1)]
    ids = [r.get("pair_id") for r in rows]
    if ids != expected_ids:
        missing = sorted(set(expected_ids) - set(ids))
        extra = sorted(set(ids) - set(expected_ids))
        errors.append(f"pair_id sequence mismatch (missing={missing[:5]}, extra={extra[:5]})")
    if len(set(ids)) != len(ids):
        errors.append("duplicate pair_id values")

    # --- aggregate design ---------------------------------------------
    arch_counts = Counter(r.get("product_archetype") for r in rows)
    for arch in ARCHETYPES:
        if arch_counts.get(arch, 0) != PER_ARCH:
            errors.append(f"archetype {arch!r}: {arch_counts.get(arch, 0)} rows, expected {PER_ARCH}")
    unknown = set(arch_counts) - ARCHETYPES
    if unknown:
        errors.append(f"unknown product_archetype values: {sorted(unknown)}")

    gold_counts = Counter(r.get("gold") for r in rows)
    if gold_counts.get("YES", 0) != N_YES and status == "proposed":
        errors.append(f"expected {N_YES} YES rows, found {gold_counts.get('YES', 0)}")
    if set(gold_counts) - {"YES", "NO"}:
        errors.append(f"unexpected gold values: {sorted(set(gold_counts) - {'YES', 'NO'})}")

    n_dist = sum(1 for r in rows if r.get("is_stale_distractor") is True)
    if n_dist != N_DISTRACTOR:
        errors.append(f"expected {N_DISTRACTOR} stale-distractor rows, found {n_dist}")

    # --- per row -------------------------------------------------------
    for r in rows:
        pid = r.get("pair_id", "<no id>")
        for field in ("dispute_id", "product_attribute", "risk_theory",
                      "product_archetype", "proposal_rationale"):
            if not str(r.get(field, "")).strip():
                errors.append(f"{pid}: {field} is empty")
        if r.get("split") != "test":
            errors.append(f"{pid}: split must be 'test'")
        if status == "proposed":
            if r.get("label_status") != "proposed":
                errors.append(f"{pid}: label_status must be 'proposed' in the proposed file")
            if r.get("suggested_gold") != r.get("gold"):
                errors.append(f"{pid}: suggested_gold differs from gold")
        else:
            if r.get("label_status") != "confirmed":
                errors.append(f"{pid}: label_status must be 'confirmed' in the confirmed file")
            if r.get("confirmed_gold") not in {"YES", "NO"}:
                errors.append(f"{pid}: confirmed_gold must be YES or NO, "
                              f"got {r.get('confirmed_gold')!r}")
            elif r.get("gold") != r.get("confirmed_gold"):
                errors.append(f"{pid}: gold does not match the confirmed label")
            if r.get("suggested_gold") not in {"YES", "NO"}:
                errors.append(f"{pid}: suggested_gold must be kept for the audit trail")
        if not isinstance(r.get("is_stale_distractor"), bool):
            errors.append(f"{pid}: is_stale_distractor must be a boolean")

        q = parse_iso(r.get("query_date", ""), f"{pid} query_date", errors)
        if q is not None and not (date(2020, 1, 1) <= q <= date(2025, 12, 31)):
            errors.append(f"{pid}: query_date {q} outside the 2020-2025 coverage window")
        if r.get("year") != (q.year if q else None):
            errors.append(f"{pid}: year does not match query_date")

        passages = r.get("passages")
        if not isinstance(passages, list) or not passages:
            errors.append(f"{pid}: passages must be a non-empty list")
            continue

        ranks = []
        scores = []
        closed_top2 = 0
        for idx, p in enumerate(passages):
            where = f"{pid} passage {idx + 1}"
            if not str(p.get("doc_id", "")).strip():
                errors.append(f"{where}: doc_id is empty")
            if not str(p.get("text", "")).strip():
                errors.append(f"{where}: text is empty")
            if p.get("validity_status") not in VALIDITY:
                errors.append(f"{where}: invalid validity_status {p.get('validity_status')!r}")
            d = parse_iso(p.get("decision_date", ""), f"{where} decision_date", errors)
            if d is not None and q is not None and d > q and idx == 0:
                errors.append(f"{where}: a post-query authority is ranked first")
            if p.get("validity_status") == "closed" and idx < 2:
                closed_top2 += 1
            ranks.append(p.get("rank"))
            scores.append(p.get("score"))

        if ranks != list(range(1, len(passages) + 1)):
            errors.append(f"{pid}: ranks are not 1..n ({ranks})")
        numeric = [s for s in scores if isinstance(s, (int, float))]
        if len(numeric) != len(scores):
            errors.append(f"{pid}: non-numeric score")
        elif any(a <= b for a, b in zip(numeric, numeric[1:])):
            errors.append(f"{pid}: scores are not strictly decreasing ({scores})")

        if r.get("is_stale_distractor"):
            if passages[0].get("validity_status") != "closed":
                errors.append(f"{pid}: distractor row but the top passage is not closed")
        elif closed_top2:
            errors.append(f"{pid}: closed authority in the top two of a non-distractor row")

    # --- report --------------------------------------------------------
    if errors:
        print(f"FAILED: {len(errors)} problem(s) in {args.data}")
        for e in errors[:60]:
            print(" -", e)
        if len(errors) > 60:
            print(f" ... and {len(errors) - 60} more")
        return 1

    print(f"OK: {len(rows)} rows validated in {args.data}")
    print("label state:", status)
    print("archetypes:", dict(sorted(arch_counts.items())))
    print("gold:", dict(gold_counts), "| distractors:", n_dist)
    if status == "confirmed":
        changed = sum(1 for r in rows if r.get("suggested_gold") != r.get("gold"))
        print(f"review changed {changed} of {len(rows)} proposed label(s)")
    print("query dates:", min(r["query_date"] for r in rows), "to",
          max(r["query_date"] for r in rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
