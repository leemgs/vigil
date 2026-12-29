#!/usr/bin/env python3
"""Evaluate the paper's gate criteria on the frozen OSV mini-benchmark (offline).

The mini-benchmark (`data/osv_mini_benchmark/osv_advisory_mini_60.jsonl`) has 60
author-labelled pairs from public GitHub Advisory / OSV records.  This script
applies candidate decision criteria to the frozen public fields only and writes
the deterministic summary `osv_mini_benchmark_summary.json` next to the JSONL.

Criteria (all read the frozen fields `published`, `withdrawn`, `query_date` and
`version_in_affected_list` only):

  always_yes              predict YES on every pair (trivial reference);
  date_filter             published <= query_date (a date filter; no withdrawal
                          information, no version applicability);
  date_filter_version     published <= query_date AND version in affected list;
  version_only            version in affected list only;
  interval_gate           published <= query_date < withdrawn (Eq. (3) validity
                          interval; no version applicability);
  interval_gate_version   the full rule: interval gate AND version in affected
                          list (this is the rule that defines the gold label,
                          so 60/60 is exact by construction -- it is a
                          consistency check of the criterion, not a finding).

Usage::

  python scripts/evaluate_osv_mini_benchmark.py [--check] [--json PATH]
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA_DIR = HERE / "data" / "osv_mini_benchmark"
JSONL = "osv_advisory_mini_60.jsonl"
SUMMARY = "osv_mini_benchmark_summary.json"
CRITERIA = (
    "always_yes",
    "date_filter",
    "date_filter_version",
    "version_only",
    "interval_gate",
    "interval_gate_version",
)
STRATA = ("operative", "withdrawn", "post_query", "fixed_version")

# Registered headline values asserted by --check.
EXPECTED = {
    "n_pairs": 60,
    "gold": {"YES": 20, "NO": 40},
    "criteria": {
        "always_yes": {"tp": 20, "fp": 40, "fn": 0, "tn": 0, "accuracy": 0.3333333333333333, "f1": 0.5},
        "date_filter": {"tp": 20, "fp": 30, "fn": 0, "tn": 10, "accuracy": 0.5, "f1": 0.5714285714285715},
        "date_filter_version": {"tp": 20, "fp": 20, "fn": 0, "tn": 20, "accuracy": 0.6666666666666666, "f1": 0.6666666666666666},
        "version_only": {"tp": 20, "fp": 30, "fn": 0, "tn": 10, "accuracy": 0.5, "f1": 0.5714285714285715},
        "interval_gate": {"tp": 20, "fp": 10, "fn": 0, "tn": 30, "accuracy": 0.8333333333333334, "f1": 0.8},
        "interval_gate_version": {"tp": 20, "fp": 0, "fn": 0, "tn": 40, "accuracy": 1.0, "f1": 1.0},
    },
}


def load_pairs(data_dir: Path = DATA_DIR) -> list[dict]:
    p = data_dir / JSONL
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _dates(rec: dict):
    pub = date.fromisoformat(rec["published"][:10])
    wd = date.fromisoformat(rec["withdrawn"][:10]) if rec.get("withdrawn") else None
    tq = date.fromisoformat(rec["query_date"])
    return pub, wd, tq


def predict(rec: dict, criterion: str) -> str:
    pub, wd, tq = _dates(rec)
    in_range = bool(rec["version_in_affected_list"])
    if criterion == "always_yes":
        return "YES"
    if criterion == "date_filter":
        return "YES" if pub <= tq else "NO"
    if criterion == "date_filter_version":
        return "YES" if (pub <= tq and in_range) else "NO"
    if criterion == "version_only":
        return "YES" if in_range else "NO"
    if criterion == "interval_gate":
        return "YES" if (pub <= tq and (wd is None or tq < wd)) else "NO"
    if criterion == "interval_gate_version":
        return "YES" if (pub <= tq and (wd is None or tq < wd) and in_range) else "NO"
    raise ValueError(criterion)


def score(rows: list[dict], criterion: str) -> dict:
    tp = fp = fn = tn = 0
    per_stratum: dict[str, dict] = {s: {"correct": 0, "n": 0} for s in STRATA}
    for r in rows:
        p = predict(r, criterion)
        g = r["gold"]
        if p == "YES" and g == "YES":
            tp += 1
        elif p == "YES" and g == "NO":
            fp += 1
        elif p == "NO" and g == "YES":
            fn += 1
        else:
            tn += 1
        s = r["stratum"]
        per_stratum[s]["n"] += 1
        per_stratum[s]["correct"] += int(p == g)
    n = len(rows)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "accuracy": (tp + tn) / n,
        "precision": precision, "recall": recall, "f1": f1,
        "per_stratum": per_stratum,
        "withdrawn_cleared": per_stratum["withdrawn"]["correct"],
        "withdrawn_total": per_stratum["withdrawn"]["n"],
    }


def evaluate(data_dir: Path = DATA_DIR) -> dict:
    rows = load_pairs(data_dir)
    out = {
        "benchmark": "VIGIL-OSV public reproducibility mini-benchmark (author labels; security-advisory domain)",
        "n_pairs": len(rows),
        "gold": dict(Counter(r["gold"] for r in rows)),
        "strata": dict(Counter(r["stratum"] for r in rows)),
        "ecosystems": dict(Counter(r["ecosystem"] for r in rows)),
        "withdrawn_reason_counts": dict(Counter(_withdrawn_reason(r) for r in rows if r["stratum"] == "withdrawn")),
        "criteria": {c: score(rows, c) for c in CRITERIA},
        "note": ("Author-applied labels from the frozen public advisory fields; the full criterion "
                 "`interval_gate_version` defines the label rule, so its 60/60 is exact by construction "
                 "and is a consistency check of the criterion, not an empirical finding."),
    }
    return out


def _withdrawn_reason(rec: dict) -> str:
    s = (rec.get("summary") or "").lower()
    if s.startswith("duplicate advisory"):
        return "duplicate"
    if s.startswith("withdrawn advisory"):
        return "withdrawn"
    if "disputed" in s:
        return "disputed"
    return "other"


def check(summary: dict) -> list[str]:
    errs = []
    if summary["n_pairs"] != EXPECTED["n_pairs"]:
        errs.append(f"n_pairs {summary['n_pairs']}")
    if summary["gold"] != EXPECTED["gold"]:
        errs.append(f"gold {summary['gold']}")
    for c, want in EXPECTED["criteria"].items():
        got = summary["criteria"][c]
        for k, v in want.items():
            if isinstance(v, float):
                if abs(got[k] - v) > 1e-9:
                    errs.append(f"{c}.{k} {got[k]} != {v}")
            elif got[k] != v:
                errs.append(f"{c}.{k} {got[k]} != {v}")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", type=Path, default=DATA_DIR)
    ap.add_argument("--json", type=Path, default=None, help="write summary JSON here (default: next to the JSONL)")
    ap.add_argument("--check", action="store_true", help="assert the registered headline values")
    args = ap.parse_args()
    summary = evaluate(args.data_dir)
    errs = check(summary)
    text = json.dumps(summary, indent=1, ensure_ascii=False) + "\n"
    if args.json is not None:
        args.json.write_text(text, encoding="utf-8")
    elif not args.check:
        (args.data_dir / SUMMARY).write_text(text, encoding="utf-8")
    if errs:
        print("CHECK FAILED: " + "; ".join(errs))
        return 1
    for c in CRITERIA:
        s = summary["criteria"][c]
        print(f"{c:22s} acc={s['accuracy']:.3f} F1={s['f1']:.3f} "
              f"TP/FP/FN/TN={s['tp']}/{s['fp']}/{s['fn']}/{s['tn']} "
              f"withdrawn_cleared={s['withdrawn_cleared']}/{s['withdrawn_total']}")
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
