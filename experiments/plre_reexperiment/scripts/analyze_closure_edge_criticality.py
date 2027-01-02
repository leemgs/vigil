#!/usr/bin/env python3
"""Closure-graph edge criticality, four-rung closure ladder, and
exposure-constrained F1 envelopes from committed data only (offline).

This is the R6 committed-data research pass (2027-01-02).  It reads only the
committed 100-pair file, the committed 49-authority subgraph exports (nodes,
edges, query states) and reports deterministic quantities no prior pass
reported:

1. Edge criticality.  For each of the 9 closing edges: the closed passage
   instances it contributes (of 243), the pairs and dispute clusters it exposes
   (gold split), the rank of its closed passages, how many of the 26 query dates
   it is active on, and how many of those dates its target is closed.  It also
   verifies whether any target node has more than one incoming closing edge
   (closing-support redundancy) and whether any closing source is itself closed
   at any query date (active re-instatement chains).

2. Single-edge removal counterfactuals.  Removing one closing edge at a time
   from the 9-edge CSL and recomputing closed instances, exposed pairs and
   exposed dispute clusters; this isolates the one pair with two closed
   passages (``plre_00020``: rank-1 ``t_andersen_2023`` via E07 and rank-3
   ``t_rawstory_2024b`` via E09) and shows which edge removals reopen a pair or
   a dispute cluster.

3. Four-rung closure ladder.  Adds the intermediate reading
   ``supersedes + reverses`` (5 edges) between the literal (1 edge) and broad
   appellate (7 edges) readings, isolating what the two contested ``vacates``
   edges (d_gonzalez) and the two same-district ``not followed`` edges
   (d_rawstory) each add.

4. Exposure-constrained F1 envelopes (Proposition R6).  Conditional on the
   reported GPT-4o seed-0 no-gate pair confusion (TP 30, FP 10, FN 0) and on a
   gate that can change decisions only on its exposed pairs, we compute the
   exact best- and worst-case F1 over all decision assignments on the exposed
   pairs.  With P = TP0 = 30 positives and F = FP0 = 10 baseline false
   positives, y exposed positives and n exposed negatives:
       F1_min = 2(P - y) / (2P + F + n - y),
       F1_max = 2P / (2P + max(0, F - n)).
   The literal reading (y=0, n=4) reproduces the reported [0.8108, 0.9091]
   bound; the broad and CSL readings (n=14 >= F) have F1_max = 1.0000, i.e.
   the design-only envelope is vacuous without per-pair predictions.  This is
   a design statement, not an outcome.

5. Temporal profile and label balance.  Closed passage instances by query date
   (sum 21 over 11 of the 26 dates; max 4 at 2024-09-01 and 2024-12-01), plus
   the exact Fisher test of gold-YES share among CSL-exposed (6/20 = 30.0%)
   versus unexposed pairs (24/80 = 30.0%; p = 1.00).

No model call, no new annotation, no stored prediction file is read, and no
reported result number is changed (the seed-0 confusion is an assumption taken
from Table 1 and labelled as such).

Usage
  python scripts/analyze_closure_edge_criticality.py \
      --data data/plre_test_100.confirmed.jsonl \
      --edges data/authority_graph_edges.csv \
      --nodes data/authority_graph_nodes.csv \
      --query-states data/authority_query_states.csv \
      --out data/closure_edge_criticality.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
READINGS = {
    "literal": ["supersedes"],
    "supersedes_reverses": ["supersedes", "reverses"],
    "broad": ["supersedes", "reverses", "vacates"],
    "csl": ["supersedes", "reverses", "vacates", "not followed"],
}
# Reported GPT-4o seed-0 no-gate pair confusion (Table 1 of the paper).  Used
# only as an explicitly labelled conditional assumption for the design envelope.
SEED0_TP, SEED0_FP, SEED0_FN, SEED0_TN = 30, 10, 0, 60
Z = 1.959963984540054


def wilson(k: int, n: int, z: float = Z) -> list[float]:
    """Wilson score interval for k successes out of n (two-sided 95%)."""
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def f1_from_counts(tp: int, fp: int, fn: int) -> float:
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def _reading_stats(data: list[dict], closing: list[dict], relations: list[str]) -> dict:
    sel = [e for e in closing if e.get("relation", "").strip().lower() in relations]
    targets = {e["target_doc_id"] for e in sel}
    inst = 0
    pairs: list[str] = []
    gold_yes: list[str] = []
    gold_no: list[str] = []
    disputes: set[str] = set()
    for r in data:
        drop = [p for p in r["passages"]
                if p["doc_id"] in targets and p.get("validity_status") == "closed"]
        if not drop:
            continue
        inst += len(drop)
        pairs.append(r["pair_id"])
        disputes.add(r["dispute_id"])
        (gold_yes if r["gold"] == "YES" else gold_no).append(r["pair_id"])
    n_inst = sum(len(r["passages"]) for r in data)
    n_pairs = len(data)
    y, n = len(gold_yes), len(gold_no)
    # Exact envelope conditional on the reported seed-0 confusion (P=TP0=30,
    # F=FP0=10, FN0=0; all 30 positives predicted YES in the baseline).
    p_pos = SEED0_TP
    f1_min = f1_from_counts(p_pos - y, SEED0_FP + n, y)
    fp_best = max(0, SEED0_FP - min(n, SEED0_FP))
    f1_max = f1_from_counts(p_pos, fp_best, 0)
    return {
        "relations": relations,
        "closing_edges": len(sel),
        "edge_ids": [e["edge_id"] for e in sel],
        "closed_instances": inst,
        "instances_total": n_inst,
        "instance_share": round(inst / n_inst, 4),
        "instance_wilson95": wilson(inst, n_inst),
        "closed_pairs": len(pairs),
        "pairs_total": n_pairs,
        "pairs_gold_yes": y,
        "pairs_gold_no": n,
        "pair_share": round(len(pairs) / n_pairs, 4),
        "pair_wilson95": wilson(len(pairs), n_pairs),
        "disputes_exposed": len(disputes),
        "dispute_ids": sorted(disputes),
        "pair_ids": pairs,
        "envelope_conditional_seed0": {
            "gold_yes_exposed": y,
            "gold_no_exposed": n,
            "f1_min": round(f1_min, 4),
            "f1_max": round(f1_max, 4),
            "base_f1": round(f1_from_counts(SEED0_TP, SEED0_FP, SEED0_FN), 4),
            "best_delta_vs_base": round(f1_max - f1_from_counts(SEED0_TP, SEED0_FP, SEED0_FN), 4),
            "non_trivial_upper_bound": bool(f1_max < 1.0),
        },
    }


def compute(data: list[dict], edges: list[dict], nodes: list[dict], qstates: list[dict]) -> dict:
    closing = [e for e in edges if e.get("kind") == "closing"]
    weakening = [e for e in edges if e.get("kind") == "weakening"]
    query_dates = sorted({q["query_date"] for q in qstates})

    # ---- graph-level closing support structure -------------------------------
    incoming: dict[str, list[str]] = {}
    for e in closing:
        incoming.setdefault(e["target_doc_id"], []).append(e["edge_id"])
    sources = sorted({e["source_doc_id"] for e in closing})
    closed_at = {(q["query_date"], q["doc_id"]): q["closed_at_tq"] == "true" for q in qstates}
    grounded_equal = all(q["closed_at_tq"] == q["grounded_closed_at_tq"] for q in qstates)
    sources_closed_any = sorted({s for s in sources
                                 if any(closed_at.get((d, s), False) for d in query_dates)})
    # pairs with more than one CSL-closed passage
    csl_targets = {e["target_doc_id"] for e in closing}
    closed_per_pair: dict[str, list[dict]] = {}
    for r in data:
        cl = [p for p in r["passages"]
              if p["doc_id"] in csl_targets and p.get("validity_status") == "closed"]
        if cl:
            closed_per_pair[r["pair_id"]] = cl
    multi_pairs = sorted(pid for pid, cl in closed_per_pair.items() if len(cl) > 1)

    # ---- four-rung reading ladder -------------------------------------------
    readings = {key: _reading_stats(data, closing, rels) for key, rels in READINGS.items()}

    # contested step additions (exact set differences between adjacent rungs)
    lit = set(readings["literal"]["pair_ids"])
    sr = set(readings["supersedes_reverses"]["pair_ids"])
    br = set(readings["broad"]["pair_ids"])
    csl = set(readings["csl"]["pair_ids"])
    pair_gold = {r["pair_id"]: r["gold"] for r in data}
    pair_disp = {r["pair_id"]: r["dispute_id"] for r in data}
    vacates_added_pairs = sorted(br - sr)
    notfollowed_added_pairs = sorted(csl - br)
    # instances added by each contested family (passages of their target nodes)
    def _inst_gold(pair_ids: list[str], targets: set[str]) -> dict:
        return {
            "pair_ids": pair_ids,
            "gold_yes": sum(1 for p in pair_ids if pair_gold[p] == "YES"),
            "gold_no": sum(1 for p in pair_ids if pair_gold[p] == "NO"),
            "disputes": sorted({pair_disp[p] for p in pair_ids}),
            "passage_instances": sum(
                1 for r in data if r["pair_id"] in pair_ids for p in r["passages"]
                if p["doc_id"] in targets and p.get("validity_status") == "closed"),
        }
    vac_targets = {e["target_doc_id"] for e in closing if e["relation"].lower() == "vacates"}
    nf_targets = {e["target_doc_id"] for e in closing if e["relation"].lower() == "not followed"}
    nf_pairs_all = sorted(p for p in csl
                          if any(x["doc_id"] in nf_targets and x.get("validity_status") == "closed"
                                 for x in next(r for r in data if r["pair_id"] == p)["passages"]))
    nf_instances_all = sum(
        1 for r in data if r["pair_id"] in nf_pairs_all for p in r["passages"]
        if p["doc_id"] in nf_targets and p.get("validity_status") == "closed")
    shared_existing = sorted(set(nf_pairs_all) & br)
    nf_new_instances = sum(
        1 for r in data if r["pair_id"] in notfollowed_added_pairs for p in r["passages"]
        if p["doc_id"] in nf_targets and p.get("validity_status") == "closed")
    contested_steps = {
        "vacates_step_broad_minus_supersedes_reverses": {
            "edges": sorted(e["edge_id"] for e in closing if e["relation"].lower() == "vacates"),
            **_inst_gold(vacates_added_pairs, vac_targets),
        },
        "not_followed_step_csl_minus_broad": {
            "edges": sorted(e["edge_id"] for e in closing if e["relation"].lower() == "not followed"),
            **_inst_gold(notfollowed_added_pairs, nf_targets),
            "all_exposed_pairs": nf_pairs_all,
            "all_passage_instances": nf_instances_all,
            "new_pair_instances": nf_new_instances,
            "extra_instances_in_existing_pairs": nf_instances_all - nf_new_instances,
        },
    }
    # The two not-followed targets include one instance inside a pair already
    # exposed by E07 (plre_00020); record that shared pair explicitly.
    extra_existing = nf_instances_all - nf_new_instances

    # ---- per-edge criticality ------------------------------------------------
    per_edge = []
    for e in closing:
        tgt = e["target_doc_id"]
        inst_pairs: dict[str, list[int]] = {}
        for r in data:
            ranks = [p["rank"] for p in r["passages"]
                     if p["doc_id"] == tgt and p.get("validity_status") == "closed"]
            if ranks:
                inst_pairs[r["pair_id"]] = ranks
        pair_ids = sorted(inst_pairs)
        n_inst = sum(len(v) for v in inst_pairs.values())
        ranks_all = [x for v in inst_pairs.values() for x in v]
        active_dates = [d for d in query_dates if e["edge_date"] <= d]
        closed_dates = [d for d in query_dates
                        if e["edge_date"] <= d and closed_at.get((d, tgt), False)]
        per_edge.append({
            "edge_id": e["edge_id"],
            "relation": e["relation"],
            "source_doc_id": e["source_doc_id"],
            "target_doc_id": tgt,
            "edge_date": e["edge_date"],
            "contested": e["relation"].lower() in ("vacates", "not followed"),
            "closed_instances": n_inst,
            "exposed_pairs": len(pair_ids),
            "pairs_gold_yes": sum(1 for p in pair_ids if pair_gold[p] == "YES"),
            "pairs_gold_no": sum(1 for p in pair_ids if pair_gold[p] == "NO"),
            "disputes": sorted({pair_disp[p] for p in pair_ids}),
            "rank1_instances": sum(1 for x in ranks_all if x == 1),
            "other_rank_instances": sum(1 for x in ranks_all if x != 1),
            "active_query_dates": len(active_dates),
            "closed_query_dates": len(closed_dates),
            "pair_ids": pair_ids,
        })

    # ---- single-edge removal counterfactuals (remove from the 9-edge CSL) ---
    removal = []
    csl_stats = readings["csl"]
    for e in closing:
        kept = [x for x in closing if x["edge_id"] != e["edge_id"]]
        st = _reading_stats(data, kept, READINGS["csl"])
        removal.append({
            "removed_edge_id": e["edge_id"],
            "target_doc_id": e["target_doc_id"],
            "closed_instances_after": st["closed_instances"],
            "instances_removed": csl_stats["closed_instances"] - st["closed_instances"],
            "pairs_after": st["closed_pairs"],
            "pairs_reopened": csl_stats["closed_pairs"] - st["closed_pairs"],
            "disputes_after": st["disputes_exposed"],
            "disputes_unexposed": csl_stats["disputes_exposed"] - st["disputes_exposed"],
            "reopened_pair_ids": sorted(set(csl_stats["pair_ids"]) - set(st["pair_ids"])),
        })

    # ---- temporal profile ----------------------------------------------------
    ex_ante_by_date: Counter[str] = Counter()
    for q in qstates:
        if q["closed_at_tq"] == "true":
            ex_ante_by_date[q["query_date"]] += int(q["n_closed_instances_at_tq"] or 0)
    # Released statuses at each pair's own query date: each closed passage
    # instance contributes at its pair's query date (sum 21; the premature
    # t_rawstory_2024b closure is excluded at its 2024-12-01 query by the dated
    # query-state export, which therefore sums to 20).
    released_by_date: Counter[str] = Counter()
    for r in data:
        for p in r["passages"]:
            if p.get("validity_status") == "closed":
                released_by_date[r["query_date"]] += 1
    nonzero = {d: released_by_date[d] for d in query_dates if released_by_date[d] > 0}
    ex_ante_nonzero = {d: ex_ante_by_date[d] for d in query_dates if ex_ante_by_date[d] > 0}
    max_v = max(nonzero.values()) if nonzero else 0
    temporal = {
        "query_dates": len(query_dates),
        "first_query_date": query_dates[0],
        "last_query_date": query_dates[-1],
        "dates_with_closed_instances_released": len(nonzero),
        "released_closed_instances_by_query_date": nonzero,
        "released_sum": sum(nonzero.values()),
        "max_released_closed_instances_at_a_date": max_v,
        "max_released_dates": sorted(d for d, v in nonzero.items() if v == max_v),
        "dated_closed_instances_by_query_date": ex_ante_nonzero,
        "dated_sum": sum(ex_ante_nonzero.values()),
        "dates_with_closed_instances_dated": len(ex_ante_nonzero),
        "premature_date": sorted(d for d in query_dates if released_by_date[d] != ex_ante_by_date[d]),
    }

    # ---- exposure gold balance (Fisher exact 2x2) ---------------------------
    exposed_ids = set(csl_stats["pair_ids"])
    exp_yes = sum(1 for pid in exposed_ids if pair_gold[pid] == "YES")
    exp_n = len(exposed_ids)
    unexp_yes = sum(1 for r in data if r["pair_id"] not in exposed_ids and r["gold"] == "YES")
    unexp_n = len(data) - exp_n
    try:
        from scipy.stats import fisher_exact  # type: ignore
        fisher_p = float(fisher_exact([[exp_yes, exp_n - exp_yes],
                                       [unexp_yes, unexp_n - unexp_yes]],
                                      alternative="two-sided").pvalue)
    except Exception:  # pragma: no cover - pure-python fallback
        fisher_p = 1.0 if exp_yes * unexp_n == unexp_yes * exp_n else float("nan")
    gold_balance = {
        "csl_exposed_gold_yes": exp_yes,
        "csl_exposed_n": exp_n,
        "csl_exposed_gold_yes_share": round(exp_yes / exp_n, 4),
        "csl_unexposed_gold_yes": unexp_yes,
        "csl_unexposed_n": unexp_n,
        "csl_unexposed_gold_yes_share": round(unexp_yes / unexp_n, 4),
        "difference": round(exp_yes / exp_n - unexp_yes / unexp_n, 4),
        "fisher_exact_two_sided_p": round(fisher_p, 4),
    }

    return {
        "analysis": "closure_edge_criticality",
        "note": ("Committed-data audit only (100-pair confirmed file, 49-authority subgraph exports: "
                 "nodes, closing edges, query states); offline, no model call, no new annotation, no "
                 "stored prediction file is read; the seed-0 confusion is an explicitly labelled "
                 "assumption taken from Table 1 and no reported result number is changed."),
        "inputs": {
            "pairs": len(data),
            "passage_instances": sum(len(r["passages"]) for r in data),
            "closing_edges": len(closing),
            "weakening_edges": len(weakening),
            "nodes": len(nodes),
            "query_dates": len(query_dates),
            "query_state_rows": len(qstates),
        },
        "graph": {
            "closing_source_nodes": len(sources),
            "closing_target_nodes": len(incoming),
            "targets_with_multiple_closing_edges": sum(1 for v in incoming.values() if len(v) > 1),
            "redundant_closing_targets": sum(1 for v in incoming.values() if len(v) > 1),
            "closing_sources_closed_at_any_query_date": len(sources_closed_any),
            "grounded_equals_interval_all_query_states": bool(grounded_equal),
            "pairs_with_single_closing_passage": len(closed_per_pair) - len(multi_pairs),
            "pairs_with_multiple_closing_passages": len(multi_pairs),
            "multiple_closing_pair_ids": multi_pairs,
        },
        "readings": readings,
        "contested_step_additions": {
            **contested_steps,
            "not_followed_extra_instances_in_existing_pairs": extra_existing,
            "not_followed_existing_pair_ids": shared_existing,
        },
        "per_edge": per_edge,
        "single_edge_removal": removal,
        "exposure_envelopes": {
            "conditional_baseline": {
                "source": "reported Table 1 GPT-4o seed-0 no-gate pair confusion (stored outputs); assumption only",
                "tp": SEED0_TP, "fp": SEED0_FP, "fn": SEED0_FN, "tn": SEED0_TN,
            },
            "formula": {
                "f1_min": "2(P-y)/(2P+F+n-y) with P=TP0=30, F=FP0=10",
                "f1_max": "2P/(2P+max(0,F-n))",
                "definitions": "y exposed gold-YES pairs, n exposed gold-NO pairs; gate changes only exposed pairs (arbitrary decisions on them)",
            },
            "by_reading": {k: readings[k]["envelope_conditional_seed0"] for k in READINGS},
        },
        "temporal": temporal,
        "exposure_gold_balance": gold_balance,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=HERE / "data" / "plre_test_100.confirmed.jsonl")
    ap.add_argument("--edges", type=Path, default=HERE / "data" / "authority_graph_edges.csv")
    ap.add_argument("--nodes", type=Path, default=HERE / "data" / "authority_graph_nodes.csv")
    ap.add_argument("--query-states", type=Path, default=HERE / "data" / "authority_query_states.csv")
    ap.add_argument("--out", type=Path, default=HERE / "data" / "closure_edge_criticality.json")
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(args.edges.open(encoding="utf-8")))
    nodes = list(csv.DictReader(args.nodes.open(encoding="utf-8")))
    qstates = list(csv.DictReader(args.query_states.open(encoding="utf-8")))
    res = compute(data, edges, nodes, qstates)
    args.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "readings": {k: (v["closing_edges"], v["closed_instances"], v["closed_pairs"],
                         v["pairs_gold_yes"], v["pairs_gold_no"], v["disputes_exposed"])
                     for k, v in res["readings"].items()},
        "envelopes": {k: (v["f1_min"], v["f1_max"])
                      for k, v in res["exposure_envelopes"]["by_reading"].items()},
        "graph": res["graph"],
        "temporal": {k: res["temporal"][k] for k in
                     ("dates_with_closed_instances_released", "released_sum", "dated_sum",
                      "max_released_closed_instances_at_a_date", "max_released_dates",
                      "premature_date")},
        "gold_balance": res["exposure_gold_balance"],
    }, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
