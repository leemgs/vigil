#!/usr/bin/env python3
"""Reach-only sensitivity of the curated status layer (CSL) to the reference definition.

Computes, from committed files only, how many of the 243 released passage
instances (and in how many of the 100 pairs) would be closed under alternative
readings of Eq. (1):

  * released CSL, ex-post (all 9 registry closing edges, no date check): 21/243
  * released CSL, dated (edge date <= query date): 20/243 (one premature ex-post
    closure, t_rawstory_2024b at t_q = 2024-12-01)
  * strict Eq. (1) (Overrules/Supersedes only; here one Supersedes edge): 4/243
  * broad appellate invalidation (adds Reverses and Vacates): 19/243
  * broad appellate minus the cautionary Gonzalez vacatur: 16/243
  * released dated, with the two Raw Story "not followed" rulings treated open: 19/243

These are reach counts only: the gate's F1 under a reclassified reference
cannot be recomputed here because the per-run prediction files are not in the
release (the supplementary archive ships data, labels and scripts only).

Inputs (committed):
  data/plre_test_100.confirmed.jsonl   (100 pairs, 243 passage instances)
  data/authority_graph_edges.csv       (9 closing + 3 weakening edges)

Usage:
  python scripts/analyze_reference_sensitivity.py [--json out.json]
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
PAIRS = EXP / "data" / "plre_test_100.confirmed.jsonl"
EDGES = EXP / "data" / "authority_graph_edges.csv"

STRICT = {"overrules", "supersedes"}
BROAD = {"overrules", "supersedes", "reverses", "vacates"}
ALL_CLOSING = {"overrules", "supersedes", "reverses", "vacates", "not followed"}


def load():
    pairs = [json.loads(line) for line in PAIRS.read_text(encoding="utf-8").splitlines() if line.strip()]
    with EDGES.open(newline="", encoding="utf-8") as f:
        closing = [r for r in csv.DictReader(f) if r["kind"] == "closing"]
    by_target: dict[str, list[dict]] = {}
    for e in closing:
        by_target.setdefault(e["target_doc_id"], []).append(
            {"relation": e["relation"], "date": e["edge_date"], "source": e["source_doc_id"]}
        )
    return pairs, closing, by_target


def variant(pairs, by_target, relations: set[str], dated: bool, drop: set[str] | None = None):
    drop = drop or set()
    instances = 0
    pairs_hit: set[str] = set()
    for p in pairs:
        tq = p["query_date"]
        for ps in p["passages"]:
            did = ps["doc_id"]
            if did in drop:
                continue
            for e in by_target.get(did, []):
                if e["relation"] in relations and (not dated or e["date"] <= tq):
                    instances += 1
                    pairs_hit.add(p["pair_id"])
                    break
    return instances, len(pairs_hit)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args()

    pairs, closing, by_target = load()
    released_closed = sum(1 for p in pairs for ps in p["passages"] if ps.get("validity_status") == "closed")
    total_instances = sum(len(p["passages"]) for p in pairs)

    out = {
        "n_pairs": len(pairs),
        "n_passage_instances": total_instances,
        "n_closing_edges": len(closing),
        "released_closed_instances": released_closed,
        "variants": {
            "released_csl_expost": dict(zip(("instances", "pairs"), variant(pairs, by_target, ALL_CLOSING, dated=False))),
            "released_csl_dated": dict(zip(("instances", "pairs"), variant(pairs, by_target, ALL_CLOSING, dated=True))),
            "strict_eq1_dated": dict(zip(("instances", "pairs"), variant(pairs, by_target, STRICT, dated=True))),
            "broad_appellate_dated": dict(zip(("instances", "pairs"), variant(pairs, by_target, BROAD, dated=True))),
            "broad_appellate_minus_gonzalez": dict(zip(("instances", "pairs"), variant(pairs, by_target, {"supersedes", "reverses"}, dated=True))),
            "released_dated_rawstory_open": dict(zip(("instances", "pairs"), variant(pairs, by_target, ALL_CLOSING, dated=True, drop={"t_rawstory_2024", "t_rawstory_2024b"}))),
        },
        "note": "Reach counts from committed files only. Gate F1 under a reclassified reference is not recomputable without per-run prediction files (not in the release).",
    }
    assert out["variants"]["released_csl_expost"]["instances"] == released_closed == 21
    assert out["variants"]["released_csl_dated"]["instances"] == 20
    assert out["variants"]["strict_eq1_dated"] == {"instances": 4, "pairs": 4}
    assert out["variants"]["broad_appellate_dated"] == {"instances": 19, "pairs": 19}
    assert out["variants"]["released_dated_rawstory_open"] == {"instances": 19, "pairs": 19}

    text = json.dumps(out, indent=2)
    print(text)
    if args.json:
        args.json.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
