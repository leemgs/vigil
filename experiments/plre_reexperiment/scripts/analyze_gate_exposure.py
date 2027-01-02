#!/usr/bin/env python3
"""Gate-exposure audit of the 100-pair benchmark (committed data only, offline).

Question a reviewer can ask of any "validity gate" audit from the released
data alone: how much of the benchmark could the gate ever touch?

A closing-edge gate removes only passages the reference closure marks closed,
so two conditions (no gate vs. matched removal) receive identical input on
every pair without a closed passage.  This script quantifies that exposure from
the committed 100-pair file (``data/plre_test_100.confirmed.jsonl``) and the
committed 49-authority closing-edge table (``data/authority_graph_edges.csv``):

1. Per closure reading (literal Eq. (1): SUPERSEDES only; broad appellate:
   SUPERSEDES+REVERSES+VACATES; CSL as shipped: plus NOT FOLLOWED), count the
   exposed pairs (of 100), their gold split (NO/YES), the exposed dispute
   clusters (of 27), whether every exposed pair is one of the 20 pairs flagged
   ``is_stale_distractor``, the rank of each closed passage, and the share of
   exposed instances (of 243) and pairs (of 100) with a Wilson 95% interval
   and a dispute-cluster bootstrap 95% interval (27 disputes resampled with
   replacement, 10,000 resamples, seed 20270102, ratio estimator).

2. CSL details: closed pairs vs. the flagged stale-distractor pairs, overlap
   with the 11 post-query instances (0 pairs), and, for the six exposed gold-YES
   pairs, whether at least one open passage survives removal.

3. Resolution: at most D exposed dispute clusters can carry a non-zero net
   discordant count for a matched-removal contrast; the exact two-sided
   dispute-level sign-flip test over D informative clusters has smallest
   attainable p = 2^(1-D) (1.0 for D=1, 0.125 for D=4, 0.0625 for D=5).  With
   D=5 the test cannot reach alpha=0.05 whatever the effect.

No model call, no new annotation, no stored prediction file is read.  The
sign-flip floor is a design statement, not an outcome: it says nothing about
what the stored predictions did; it bounds what any gate could have shown.

Usage
  python scripts/analyze_gate_exposure.py \
      --data data/plre_test_100.confirmed.jsonl \
      --edges data/authority_graph_edges.csv \
      --out data/gate_exposure_audit.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
READINGS = {
    "literal": ["supersedes"],
    "broad": ["supersedes", "reverses", "vacates"],
    "csl": ["supersedes", "reverses", "vacates", "not followed"],
}
Z = 1.959963984540054
BOOT_RESAMPLES = 10000
BOOT_SEED = 20270102


def wilson(k: int, n: int, z: float = Z) -> list[float]:
    """Wilson score interval for k successes out of n (two-sided 95%)."""
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def _cluster_boot_share(data: list[dict], targets: set[str], metric: str,
                        resamples: int = BOOT_RESAMPLES, seed: int = BOOT_SEED) -> list[float]:
    """Dispute-cluster bootstrap 95% interval of a ratio share.

    The 27 disputes are resampled with replacement (a resampled dispute brings
    all of its pairs); the statistic is the pooled ratio sum(num)/sum(den) over
    the resampled clusters.  metric: 'instance' (passage instances) or 'pair'.
    """
    by_dispute: dict[str, list[dict]] = {}
    for r in data:
        by_dispute.setdefault(r["dispute_id"], []).append(r)
    disputes = sorted(by_dispute)
    rng = random.Random(seed)
    vals: list[float] = []
    for _ in range(resamples):
        num = 0
        den = 0
        for _i in range(len(disputes)):
            d = disputes[rng.randrange(len(disputes))]
            for r in by_dispute[d]:
                if metric == "instance":
                    den += len(r["passages"])
                    num += sum(1 for p in r["passages"] if p["doc_id"] in targets)
                else:
                    den += 1
                    if any(p["doc_id"] in targets for p in r["passages"]):
                        num += 1
        vals.append(num / den if den else 0.0)
    vals.sort()
    lo = vals[int(0.025 * resamples)]
    hi = vals[min(resamples - 1, int(0.975 * resamples))]
    return [round(lo, 4), round(hi, 4)]


def compute(data: list[dict], edges: list[dict]) -> dict:
    closing = [e for e in edges if e.get("kind") == "closing"]
    n_inst_total = sum(len(r["passages"]) for r in data)
    n_pairs_total = len(data)
    n_disputes_total = len({r["dispute_id"] for r in data})
    stale_pairs = {r["pair_id"] for r in data if r.get("is_stale_distractor")}
    post_query_pairs = {
        r["pair_id"] for r in data
        if any(p["decision_date"] > r["query_date"] for p in r["passages"])
    }

    out_readings: dict[str, dict] = {}
    for key, rels in READINGS.items():
        sel = [e for e in closing if e.get("relation", "").strip().lower() in rels]
        targets = {e["target_doc_id"] for e in sel}
        exposed = [r for r in data
                   if any(p["doc_id"] in targets and p.get("validity_status") == "closed"
                          for p in r["passages"])]
        closed_inst = [p for r in exposed for p in r["passages"]
                       if p["doc_id"] in targets and p.get("validity_status") == "closed"]
        disp_counts: dict[str, int] = {}
        for r in exposed:
            disp_counts[r["dispute_id"]] = disp_counts.get(r["dispute_id"], 0) + 1
        d_exposed = len(disp_counts)
        ranks = [p["rank"] for p in closed_inst]
        out_readings[key] = {
            "relations": rels,
            "closing_edges": len(sel),
            "closed_instances": len(closed_inst),
            "instances_total": n_inst_total,
            "closed_pairs": len(exposed),
            "pairs_total": n_pairs_total,
            "pairs_gold_no": sum(1 for r in exposed if r["gold"] == "NO"),
            "pairs_gold_yes": sum(1 for r in exposed if r["gold"] == "YES"),
            "disputes_exposed": d_exposed,
            "disputes_total": n_disputes_total,
            "dispute_pair_counts": dict(sorted(disp_counts.items())),
            "exposed_pairs_flagged_stale_distractor": sum(1 for r in exposed
                                                          if r["pair_id"] in stale_pairs),
            "all_exposed_pairs_flagged_stale_distractor": all(r["pair_id"] in stale_pairs
                                                              for r in exposed),
            "instances_rank1": sum(1 for x in ranks if x == 1),
            "instances_other_rank": sum(1 for x in ranks if x != 1),
            "instance_share": round(len(closed_inst) / n_inst_total, 4),
            "instance_wilson95": wilson(len(closed_inst), n_inst_total),
            "instance_cluster_boot95": _cluster_boot_share(data, targets, "instance"),
            "pair_share": round(len(exposed) / n_pairs_total, 4),
            "pair_wilson95": wilson(len(exposed), n_pairs_total),
            "pair_cluster_boot95": _cluster_boot_share(data, targets, "pair"),
            "two_sided_exact_sign_flip_floor_at_exposed_clusters": round(2 ** (1 - d_exposed), 4),
            "pair_ids": [r["pair_id"] for r in exposed],
        }

    csl = out_readings["csl"]
    csl_targets = {e["target_doc_id"] for e in closing
                   if e.get("relation", "").strip().lower() in READINGS["csl"]}
    csl_pairs = set(csl["pair_ids"])
    lit_pairs = set(out_readings["literal"]["pair_ids"])
    broad_pairs = set(out_readings["broad"]["pair_ids"])
    gy_details = []
    for r in data:
        if r["gold"] == "YES" and r["pair_id"] in csl_pairs:
            dropped = [p for p in r["passages"]
                       if p["doc_id"] in csl_targets and p.get("validity_status") == "closed"]
            remaining = [p for p in r["passages"] if p not in dropped]
            gy_details.append({
                "pair_id": r["pair_id"],
                "dispute_id": r["dispute_id"],
                "n_passages": len(r["passages"]),
                "n_dropped_closed": len(dropped),
                "remaining_statuses": [p["validity_status"] for p in remaining],
                "remaining_ranks": [p["rank"] for p in remaining],
                "keeps_an_open_passage": any(p["validity_status"] == "open" for p in remaining),
            })

    out = {
        "analysis": "gate_exposure_audit",
        "note": ("Committed-data audit only (100-pair confirmed file, 49-authority closing-edge "
                 "table); offline, no model call, no new annotation, no stored prediction file "
                 "read; no reported result number is changed."),
        "passage_instances_total": n_inst_total,
        "pairs_total": n_pairs_total,
        "disputes_total": n_disputes_total,
        "post_query_instances": sum(1 for r in data for p in r["passages"]
                                    if p["decision_date"] > r["query_date"]),
        "post_query_pairs": len(post_query_pairs),
        "pairs_with_both_closed_and_post_query": len(csl_pairs & post_query_pairs),
        "stale_distractor_pairs_total": len(stale_pairs),
        "csl_closed_pairs_equal_stale_distractor_pairs": csl_pairs == stale_pairs,
        "nested": {
            "literal_subset_of_broad": lit_pairs <= broad_pairs,
            "broad_subset_of_csl": broad_pairs <= csl_pairs,
        },
        "exposed_gold_yes_after_removal": gy_details,
        "all_exposed_gold_yes_keep_an_open_passage": all(d["keeps_an_open_passage"] for d in gy_details),
        "dispute_exposure_share": round(csl["disputes_exposed"] / n_disputes_total, 4),
        "dispute_exposure_wilson95": wilson(csl["disputes_exposed"], n_disputes_total),
        "cluster_bootstrap": {"resamples": BOOT_RESAMPLES, "seed": BOOT_SEED,
                              "unit": "dispute (27 clusters resampled with replacement; ratio estimator)"},
        "readings": out_readings,
    }
    return out


def render_md(res: dict) -> str:
    L = ["# Gate-exposure audit (committed data only)", "",
         "How much of the 100-pair benchmark can a closing-edge gate touch at all? "
         "Computed offline from `data/plre_test_100.confirmed.jsonl` and "
         "`data/authority_graph_edges.csv`; no prediction file is read.", ""]
    L.append("| Reading | edges | closed inst. | exposed pairs (NO/YES) | stale-flagged | disputes (paired) | rank-1 | "
             "inst. share [Wilson; cluster] | pair share [Wilson; cluster] | sign-flip floor 2^(1-D) |")
    L.append("|---|---:|---:|---|---:|---|---:|---|---|---:|")
    for key in ("literal", "broad", "csl"):
        r = res["readings"][key]
        L.append(
            f"| {key} | {r['closing_edges']} | {r['closed_instances']}/{r['instances_total']} | "
            f"{r['closed_pairs']} ({r['pairs_gold_no']}/{r['pairs_gold_yes']}) | "
            f"{r['exposed_pairs_flagged_stale_distractor']}/{r['closed_pairs']} | "
            f"{r['disputes_exposed']}/{r['disputes_total']} ({', '.join(f'{k}:{v}' for k, v in r['dispute_pair_counts'].items())}) | "
            f"{r['instances_rank1']}/{r['closed_instances']} | "
            f"{100*r['instance_share']:.1f}% [{100*r['instance_wilson95'][0]:.1f},{100*r['instance_wilson95'][1]:.1f}; "
            f"{100*r['instance_cluster_boot95'][0]:.1f},{100*r['instance_cluster_boot95'][1]:.1f}] | "
            f"{100*r['pair_share']:.1f}% [{100*r['pair_wilson95'][0]:.1f},{100*r['pair_wilson95'][1]:.1f}; "
            f"{100*r['pair_cluster_boot95'][0]:.1f},{100*r['pair_cluster_boot95'][1]:.1f}] | "
            f"{r['two_sided_exact_sign_flip_floor_at_exposed_clusters']:.4f} |")
    L.append("")
    L.append(f"- CSL-closed pairs equal the is_stale_distractor pairs: "
             f"{res['csl_closed_pairs_equal_stale_distractor_pairs']} "
             f"({res['stale_distractor_pairs_total']} flagged pairs).")
    L.append(f"- Nested exposure sets: literal subset broad = {res['nested']['literal_subset_of_broad']}, "
             f"broad subset CSL = {res['nested']['broad_subset_of_csl']}.")
    L.append(f"- Post-query instances {res['post_query_instances']} in {res['post_query_pairs']} pairs; "
             f"pairs carrying both a closed and a post-query instance: "
             f"{res['pairs_with_both_closed_and_post_query']}.")
    L.append(f"- Every exposed gold-YES pair keeps at least one open passage after removal: "
             f"{res['all_exposed_gold_yes_keep_an_open_passage']}.")
    for d in res["exposed_gold_yes_after_removal"]:
        L.append(f"  - {d['pair_id']} ({d['dispute_id']}): drops {d['n_dropped_closed']} of "
                 f"{d['n_passages']}; remaining statuses {', '.join(d['remaining_statuses'])}.")
    L.append(f"- Dispute exposure (CSL): {res['readings']['csl']['disputes_exposed']}/{res['disputes_total']} "
             f"= {100*res['dispute_exposure_share']:.1f}% (Wilson 95% "
             f"[{100*res['dispute_exposure_wilson95'][0]:.1f},{100*res['dispute_exposure_wilson95'][1]:.1f}]%).")
    L.append("- Resolution: a matched gate can change only exposed clusters, so the exact two-sided "
             "dispute-level sign-flip test over D informative clusters has smallest attainable p = 2^(1-D): "
             "at D=5 (CSL) it cannot go below 0.0625, i.e. it cannot reach alpha=0.05 whatever the effect.")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=HERE / "data" / "plre_test_100.confirmed.jsonl")
    ap.add_argument("--edges", type=Path, default=HERE / "data" / "authority_graph_edges.csv")
    ap.add_argument("--out", type=Path, default=HERE / "data" / "gate_exposure_audit.json")
    args = ap.parse_args(argv)
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(args.edges.open(encoding="utf-8")))
    res = compute(data, edges)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(render_md(res))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
