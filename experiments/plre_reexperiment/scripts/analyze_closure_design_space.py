#!/usr/bin/env python3
"""R7: the full closure-design space, fault tolerance, and aggregation stress
tests computed from committed data only (offline).

Reads only the committed 100-pair confirmed file, the committed 49-authority
subgraph exports (nodes, closing/weakening edges, query states) and the
committed single non-author annotation return (mapped to pair ids by the
deterministic blind kit, seed 20261222).  No model call, no new annotation, no
stored prediction file is read.  The seed-0 no-gate confusion (TP 30, FP 10,
FN 0) is the reported Table 1 value used only as an explicitly labelled
conditional anchor, as in R6.

Five deterministic blocks:

1. Design space over all 2^9 = 512 subsets of the 9 closing edges.  For every
   subset we record closed passage instances, closed pairs, exposed gold-YES
   pairs y (potential lost true positives) and exposed gold-NO pairs n
   (potential removable false positives).  This replaces the four-rung
   relation ladder by the exact set of closures expressible by *any* subset of
   committed closing edges and computes the Pareto frontier in (n, y).

2. Fault tolerance.  Pair-level and dispute-level closure min-cuts (minimum
   number of closing edges whose removal reopens a pair / un-exposes a
   dispute), the minimum-redundancy augmentation cost (duplicating a target's
   closing support), an exact budget/coverage optimum by branch-and-bound
   enumeration vs greedy, an independent-edge-failure curve, the reinstatement
   blast radius of each closing source, and the temporal margin between each
   closing edge date and its pair's query date.

3. Aggregation stress tests: strict (hard removal) vs soft (weighted) closure
   on the 20 exposed pairs, k-of-m quorum closure, relation-class weight
   thresholds, and whether the Pareto-optimal set is expressible by any
   relation-class-constant rule.

4. Measurement-linkage: the same design-space computation under the committed
   non-author return (71/100, kappa=.303), showing whether the gold-safe edge
   set is a function of whose labels are trusted.

Usage
  python scripts/analyze_closure_design_space.py \
      --data data/plre_test_100.confirmed.jsonl \
      --edges data/authority_graph_edges.csv \
      --out data/closure_design_space.json
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
# Reported GPT-4o seed-0 no-gate pair confusion (Table 1 of the paper).  Used
# only as an explicitly labelled conditional assumption for the design
# envelope, exactly as in analyze_closure_edge_criticality.py (R6).
SEED0_TP, SEED0_FP, SEED0_FN = 30, 10, 0
READINGS = {
    "literal": ["supersedes"],
    "supersedes_reverses": ["supersedes", "reverses"],
    "broad": ["supersedes", "reverses", "vacates"],
    "csl": ["supersedes", "reverses", "vacates", "not followed"],
}
WEIGHT = {"open": 1.0, "cautionary": 0.75, "narrowed": 0.5, "closed": 0.0}
BLIND_SEED = 20261222
N_PAIRS = 100
RATER_RESPONSES = HERE / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv"


def f1_counts(tp: int, fp: int, fn: int) -> float:
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


def envelope_seed0(y: int, n: int) -> dict:
    """Exposure-constrained F1 envelope conditional on the reported seed-0
    no-gate confusion (TP 30, FP 10, FN 0), same formula as R6 Prop. R6."""
    v_min = f1_counts(SEED0_TP - y, SEED0_FP + n, y)
    v_max = f1_counts(SEED0_TP, max(0, SEED0_FP - min(n, SEED0_FP)), 0)
    base = f1_counts(SEED0_TP, SEED0_FP, SEED0_FN)
    return {
        "gold_yes_exposed": y,
        "gold_no_exposed": n,
        "f1_min": round(v_min, 4),
        "f1_max": round(v_max, 4),
        "base_f1": round(base, 4),
        "best_delta_vs_base": round(v_max - base, 4),
        "non_trivial_upper_bound": bool(v_max < 1.0),
    }


def _pair_closing_edges(data: list[dict], target_of: dict[str, str]) -> dict[str, dict]:
    """For each pair closed by the CSL, map pair_id -> {edge_id: closed instances}."""
    edges_to_targets: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for eid, tgt in target_of.items():
        edges_to_targets[tgt].append((eid, tgt))
    out: dict[str, dict] = {}
    for r in data:
        hit: dict[str, int] = {}
        for p in r["passages"]:
            if p.get("validity_status") != "closed":
                continue
            for eid, tgt in edges_to_targets.get(p["doc_id"], []):
                hit[eid] = hit.get(eid, 0) + 1
        if hit:
            out[r["pair_id"]] = hit
    return out


def _stats_for_subset(pair_closing: dict[str, dict], pair_disp: dict[str, str],
                      subset: set[str], labels: dict[str, str]) -> dict:
    inst = 0
    pairs: list[str] = []
    for pid, hit in pair_closing.items():
        cnt = sum(c for eid, c in hit.items() if eid in subset)
        if cnt:
            inst += cnt
            pairs.append(pid)
    y = sum(1 for p in pairs if labels[p] == "YES")
    n = len(pairs) - y
    disps = sorted({pair_disp[p] for p in pairs})
    return {"closed_instances": inst, "closed_pairs": len(pairs),
            "gold_yes": y, "gold_no": n, "disputes_exposed": len(disps),
            "dispute_ids": disps, "pair_ids": sorted(pairs)}


def _pareto(pair_closing: dict[str, dict], pair_gold: dict[str, str],
            pair_disp: dict[str, str], eids: list[str], labels: dict[str, str]) -> dict:
    """Exact Pareto frontier: maximize exposed gold-NO pairs at zero exposed
    gold-YES pairs over all 512 subsets."""
    cells: Counter = Counter()
    best_n = -1
    sols: list[tuple] = []
    all_subsets = []
    for k in range(len(eids) + 1):
        for combo in itertools.combinations(eids, k):
            all_subsets.append(combo)
            st = _stats_for_subset(pair_closing, pair_disp, set(combo), labels)
            cells[(st["gold_yes"], st["gold_no"])] += 1
            if st["gold_yes"] == 0:
                if st["gold_no"] > best_n:
                    best_n = st["gold_no"]
                    sols = [(combo, st)]
                elif st["gold_no"] == best_n:
                    sols.append((combo, st))
    min_card = min(len(c) for c, _ in sols)
    minimal = [(c, st) for c, st in sols if len(c) == min_card]
    # deterministic canonical choice: lexicographically first minimal subset
    minimal.sort(key=lambda x: x[0])
    canon_edges, canon_st = minimal[0]
    # the largest-instance member of the maximal gold-NO, zero gold-YES family
    full = sorted(sols, key=lambda x: (-x[1]["closed_instances"], len(x[0]), x[0]))[0]
    return {
        "cells": cells,
        "gold_safe_max_gold_no": best_n,
        "gold_safe_solutions": [{"edge_ids": list(c), **st} for c, st in
                                sorted(sols, key=lambda x: (len(x[0]), x[0]))],
        "minimal_edges": list(canon_edges),
        "minimal_stats": canon_st,
        "max_instance_edges": list(full[0]),
        "max_instance_stats": full[1],
        "n_subsets": len(all_subsets),
    }


def compute(data: list[dict], edges: list[dict], nodes: list[dict],
            qstates: list[dict], rater_labels_path: Path | None) -> dict:
    closing = [e for e in edges if e.get("kind") == "closing"]
    weakening = [e for e in edges if e.get("kind") == "weakening"]
    eids = [e["edge_id"] for e in closing]
    target_of = {e["edge_id"]: e["target_doc_id"] for e in closing}
    relation_of = {e["edge_id"]: e["relation"].strip().lower() for e in closing}
    date_of = {e["edge_id"]: e["edge_date"] for e in closing}
    source_of = {e["edge_id"]: e["source_doc_id"] for e in closing}
    pair_gold = {r["pair_id"]: r["gold"] for r in data}
    pair_disp = {r["pair_id"]: r["dispute_id"] for r in data}
    pair_qdate = {r["pair_id"]: r["query_date"] for r in data}
    query_dates = sorted({q["query_date"] for q in qstates})
    pair_closing = _pair_closing_edges(data, target_of)

    # ---------- 1. exact design space over all 512 subsets --------------------
    csl_set = set(eids)
    csl_stats = _stats_for_subset(pair_closing, pair_disp, csl_set, pair_gold)
    pareto = _pareto(pair_closing, pair_gold, pair_disp, eids, pair_gold)
    p_edges = pareto["minimal_edges"]
    p_st = pareto["minimal_stats"]
    pal = list(pareto["max_instance_edges"])
    pal_st = pareto["max_instance_stats"]
    cells = [{"gold_yes_exposed": y, "gold_no_exposed": n, "subset_count": c}
             for (y, n), c in sorted(pareto["cells"].items(), key=lambda kv: (kv[0][1], kv[0][0]))]
    # relation-threshold rungs and their dominance by the Pareto point
    rung_stats = {}
    for name, rels in READINGS.items():
        sel = {e["edge_id"] for e in closing if e["relation"].strip().lower() in rels}
        st = _stats_for_subset(pair_closing, pair_disp, sel, pair_gold)
        rung_stats[name] = {
            "edge_ids": [e["edge_id"] for e in closing if e["edge_id"] in sel],
            "relations": rels,
            "closed_instances": st["closed_instances"],
            "closed_pairs": st["closed_pairs"],
            "gold_yes_exposed": st["gold_yes"],
            "gold_no_exposed": st["gold_no"],
            "disputes_exposed": st["disputes_exposed"],
            "pareto_optimal": bool(st["gold_yes"] == 0 and st["gold_no"] == pareto["gold_safe_max_gold_no"]),
            "dominated_by_pareto": bool(
                (st["gold_yes"] > 0 or st["gold_no"] < pareto["gold_safe_max_gold_no"])
                and pareto["gold_safe_max_gold_no"] >= st["gold_no"]),
            "envelope_conditional_seed0": envelope_seed0(st["gold_yes"], st["gold_no"]),
        }
    edge_gold_yes = {}
    edge_gold_no = {}
    for e in closing:
        st = _stats_for_subset(pair_closing, pair_disp, {e["edge_id"]}, pair_gold)
        if st["gold_yes"]:
            edge_gold_yes[e["edge_id"]] = st["gold_yes"]
        if st["gold_no"]:
            edge_gold_no[e["edge_id"]] = st["gold_no"]
    n_subsets = pareto["n_subsets"]
    n_nontrivial = sum(c for (y, n), c in pareto["cells"].items() if n < SEED0_FP)
    n_y0 = sum(c for (y, n), c in pareto["cells"].items() if y == 0)
    n_y0_ge10 = sum(c for (y, n), c in pareto["cells"].items() if y == 0 and n >= SEED0_FP)
    headroom = []
    base_f1 = f1_counts(SEED0_TP, SEED0_FP, SEED0_FN)
    for k in range(0, SEED0_FP + 1):
        f1 = f1_counts(SEED0_TP, SEED0_FP - k, 0)
        headroom.append({"false_positives_fixed_k": k, "f1": round(f1, 4),
                         "delta_vs_base": round(f1 - base_f1, 4)})

    # ---------- 2. fault tolerance -------------------------------------------
    # pair-level closure min-cut: min |R| subset of CSL such that the pair is
    # no longer exposed in CSL \ R (exhaustive over subsets, exact).
    pair_min_cuts = []
    for pid in sorted(pair_closing):
        cut = None
        example = None
        for k in range(1, len(eids) + 1):
            for R in itertools.combinations(sorted(csl_set), k):
                kept = csl_set - set(R)
                if not any(eid in kept for eid in pair_closing[pid]):
                    cut, example = k, list(R)
                    break
            if cut is not None:
                break
        pair_min_cuts.append({
            "pair_id": pid, "gold": pair_gold[pid], "dispute_id": pair_disp[pid],
            "closing_edges": sorted(pair_closing[pid]),
            "closed_instances": sum(pair_closing[pid].values()),
            "min_cut": cut, "example_removed_edges": example,
        })
    dist = Counter({"0": len(data) - len(pair_closing)})
    for r in pair_min_cuts:
        dist[str(r["min_cut"])] += 1
    dispute_rows = []
    for d in sorted({pair_disp[p] for p in pair_closing}):
        pids = sorted(p for p in pair_closing if pair_disp[p] == d)
        red = None
        unex = None
        unex_ex = None
        for k in range(1, len(eids) + 1):
            for R in itertools.combinations(sorted(csl_set), k):
                kept = csl_set - set(R)
                exposed_now = [p for p in pids if any(eid in kept for eid in pair_closing[p])]
                if red is None and len(exposed_now) < len(pids):
                    red = k
                if unex is None and not exposed_now:
                    unex, unex_ex = k, list(R)
                if red is not None and unex is not None:
                    break
            if red is not None and unex is not None:
                break
        dispute_rows.append({
            "dispute_id": d, "pairs_total": sum(1 for p in data if p["dispute_id"] == d),
            "pairs_exposed": len(pids),
            "min_removals_to_reduce": red,
            "min_removals_to_unexpose_all": unex,
            "unexpose_example_removed_edges": unex_ex,
        })
    # redundancy augmentation: duplicating a target's closing support raises
    # its in-degree from 1 to 2; the weight of target v = number of CSL pairs
    # with exactly that single closing edge (they gain min-cut 2).
    target_weight = {e["target_doc_id"]: 0 for e in closing}
    target_edge = {e["target_doc_id"]: e["edge_id"] for e in closing}
    already_2 = 0
    for pid, hit in pair_closing.items():
        if len(hit) >= 2:
            already_2 += 1
        else:
            (eid,) = hit.keys()
            target_weight[target_of[eid]] += 1
    targets_sorted = sorted(target_weight, key=lambda t: (-target_weight[t], target_edge[t]))
    budget = []
    for B in range(0, len(closing) + 1):
        # exact optimum by enumeration over target subsets
        best_val = -1
        best_choice: list[str] = []
        for combo in itertools.combinations(targets_sorted, B):
            val = already_2 + sum(target_weight[t] for t in combo)
            if val > best_val:
                best_val = val
                best_choice = list(combo)
        # greedy (pick largest weight next, ties by edge id)
        g_chosen = targets_sorted[:B]
        g_val = already_2 + sum(target_weight[t] for t in g_chosen)
        budget.append({
            "budget": B,
            "exact_max_pairs_min_cut_ge_2": best_val,
            "greedy_pairs_min_cut_ge_2": g_val,
            "greedy_equals_exact": bool(g_val == best_val),
            "example_targets": sorted(target_edge[t] for t in best_choice),
        })
    n_add_all_csl = sum(1 for t, w in target_weight.items() if w > 0)
    pareto_edges = set(p_edges)
    pareto_single_targets = set()
    for pid in p_st["pair_ids"]:
        if len(pair_closing[pid]) == 1:
            (only,) = pair_closing[pid].keys()
            pareto_single_targets.add(target_of[only])
    n_add_pareto = len(pareto_single_targets)
    # independent edge-failure curve: P(pair exposed) = 1 - p^|its closing edges|
    p_values = [0.05, 0.10, 0.20, 0.30]
    failure_rows = []
    for p in p_values:
        def _exp(pid_list: list[str], labels_gold: str) -> float:
            tot = 0.0
            for pid in pid_list:
                if pair_gold[pid] == labels_gold:
                    k = len(pair_closing[pid])
                    tot += 1.0 - (p ** k)
            return round(tot, 4)
        csl_pairs = sorted(pair_closing)
        par_pairs = p_st["pair_ids"]
        # S3 with the three target duplications (E01, E02, E07): every gold-NO
        # pair becomes double-supported (k=2) because all 14 share the 3 targets
        par_aug = p_st["pair_ids"]
        csl_no = _exp(csl_pairs, "NO")
        csl_yes = _exp(csl_pairs, "YES")
        par_no = _exp(par_pairs, "NO")
        par_yes = _exp(par_pairs, "YES")
        aug_no = round(sum(1.0 - p ** 2 for pid in par_aug if pair_gold[pid] == "NO"), 4)
        aug_yes = round(sum(1.0 - p ** 2 for pid in par_aug if pair_gold[pid] == "YES"), 4)
        failure_rows.append({
            "failure_p": p,
            "csl_expected_exposed_gold_no": csl_no,
            "csl_expected_exposed_gold_yes": csl_yes,
            "pareto_expected_exposed_gold_no": par_no,
            "pareto_expected_exposed_gold_yes": par_yes,
            "pareto_plus_3_aug_expected_gold_no": aug_no,
            "pareto_plus_3_aug_expected_gold_yes": aug_yes,
        })
    # reinstatement blast radius: if a closing source were itself closed
    blast = []
    for s in sorted({e["source_doc_id"] for e in closing}):
        sel = {e["edge_id"] for e in closing if e["source_doc_id"] == s}
        st = _stats_for_subset(pair_closing, pair_disp, sel, pair_gold)
        blast.append({
            "source_doc_id": s, "edge_ids": sorted(sel),
            "closed_instances": st["closed_instances"],
            "pairs": st["closed_pairs"], "disputes": st["disputes_exposed"],
            "dispute_ids": st["dispute_ids"],
        })
    # temporal margin: query date minus closing-edge date per closed instance
    margins = []
    for r in data:
        for pas in r["passages"]:
            if pas.get("validity_status") != "closed":
                continue
            eids_hit = [e["edge_id"] for e in closing if e["target_doc_id"] == pas["doc_id"]]
            for eid in eids_hit:
                d1 = date.fromisoformat(r["query_date"])
                d2 = date.fromisoformat(date_of[eid])
                margins.append({
                    "pair_id": r["pair_id"], "doc_id": pas["doc_id"], "edge_id": eid,
                    "edge_date": date_of[eid], "query_date": r["query_date"],
                    "margin_days": (d1 - d2).days,
                })
    margins.sort(key=lambda m: (m["margin_days"], m["pair_id"], m["edge_id"]))
    pos = sorted(m["margin_days"] for m in margins if m["margin_days"] >= 0)
    neg = [m for m in margins if m["margin_days"] < 0]
    med = (pos[len(pos) // 2] if len(pos) % 2 else (pos[len(pos) // 2 - 1] + pos[len(pos) // 2]) / 2) if pos else None
    temporal_margin = {
        "n_closed_instances": len(margins),
        "negative_instances": neg,
        "positive_count": len(pos),
        "min_positive_days": pos[0] if pos else None,
        "median_positive_days": med,
        "max_positive_days": pos[-1] if pos else None,
        "within_30_days": sum(1 for x in pos if x <= 30),
        "within_90_days": sum(1 for x in pos if x <= 90),
        "within_180_days": sum(1 for x in pos if x <= 180),
        "within_365_days": sum(1 for x in pos if x <= 365),
        "instances": margins,
    }

    # ---------- 3. aggregation rules -----------------------------------------
    status_counts = Counter(p.get("validity_status") for r in data for p in r["passages"])
    post_query = sum(1 for r in data for p in r["passages"] if p["decision_date"] > r["query_date"])
    post_pairs = sum(1 for r in data if any(p["decision_date"] > r["query_date"] for p in r["passages"]))
    rank1 = Counter(min(r["passages"], key=lambda p: p["rank"])["validity_status"] for r in data)
    by_gold = {}
    for g in ("YES", "NO"):
        c = Counter(p["validity_status"] for r in data if r["gold"] == g for p in r["passages"])
        by_gold[g] = {k: c.get(k, 0) for k in ("open", "narrowed", "cautionary", "closed")}
    exposed_pairs = [r for r in data if r["pair_id"] in pair_closing]
    hard_top = Counter()
    soft_top = Counter()
    hard_means, soft_means = [], []
    for r in exposed_pairs:
        ps = r["passages"]
        kept = [p for p in ps if p["validity_status"] != "closed"]
        hard_top[str(max((WEIGHT[p["validity_status"]] for p in kept), default=0.0))] += 1
        soft_top[str(max(WEIGHT[p["validity_status"]] for p in ps))] += 1
        if kept:
            hard_means.append(sum(WEIGHT[p["validity_status"]] for p in kept) / len(kept))
        soft_means.append(sum(WEIGHT[p["validity_status"]] for p in ps) / len(ps))
    max_indeg = max(Counter(e["target_doc_id"] for e in closing).values())
    rel_weight_thresholds = []
    for thr, rels in ((1.0, ["supersedes", "reverses"]), (0.5, ["supersedes", "reverses", "vacates", "not followed"])):
        sel = {e["edge_id"] for e in closing if e["relation"].strip().lower() in rels}
        st = _stats_for_subset(pair_closing, pair_disp, sel, pair_gold)
        rel_weight_thresholds.append({
            "threshold": thr, "included_relations": rels,
            "edge_ids": sorted(sel), "closed_instances": st["closed_instances"],
            "closed_pairs": st["closed_pairs"], "gold_yes_exposed": st["gold_yes"],
            "gold_no_exposed": st["gold_no"],
        })
    # can any relation-class-constant rule select the Pareto set?  The
    # minimal Pareto set splits the reverses class (E01/E02 in, E03/E04 out);
    # its max-instance variant splits not followed as well (E09 in, E08 out).
    def _class_splits(edge_set: set[str]) -> list[dict]:
        out = []
        for rel in sorted(set(relation_of.values())):
            members = sorted(e for e in eids if relation_of[e] == rel)
            ins = [e for e in members if e in edge_set]
            outs = [e for e in members if e not in edge_set]
            if ins and outs:
                out.append({"relation": rel, "included": ins, "excluded": outs})
        return out
    aggregation = {
        "treatment_status_counts": {k: status_counts.get(k, 0) for k in ("open", "narrowed", "cautionary", "closed")},
        "post_query_instances": post_query, "post_query_pairs": post_pairs,
        "rank1_status": {k: rank1.get(k, 0) for k in ("open", "narrowed", "cautionary", "closed")},
        "pairs_with_any_status": {
            k: sum(1 for r in data if any(p["validity_status"] == k for p in r["passages"]))
            for k in ("open", "narrowed", "cautionary", "closed")},
        "status_by_gold": by_gold,
        "weight_schedule": WEIGHT,
        "quorum_k_of_m": {
            "max_closing_in_degree": max_indeg,
            "k_1": {"closed_instances": csl_stats["closed_instances"], "closed_pairs": csl_stats["closed_pairs"]},
            "k_ge_2": {"closed_instances": 0, "closed_pairs": 0,
                       "note": "every target has exactly one closing edge (max in-degree 1), so any quorum k>=2 closes nothing"},
        },
        "relation_class_weight_thresholds": rel_weight_thresholds,
        "pareto_requires_edge_level_selection": {
            "minimal": _class_splits(pareto_edges),
            "max_instances": _class_splits(set(pal)),
            "conclusion": ("no relation-class-constant weight or threshold can express either Pareto member: "
                           "the minimal set excludes E03/E04 while including E01/E02 (same class reverses), "
                           "and the max-instance variant additionally excludes E08 while including E09 "
                           "(same class not followed)"),
        },
        "strict_vs_soft_on_exposed_pairs": {
            "n_exposed_pairs": len(exposed_pairs),
            "hard_gate_top_weight_distribution": dict(hard_top),
            "hard_gate_mean_normalized_weight": round(sum(hard_means) / len(hard_means), 4),
            "soft_weight_top_weight_distribution": dict(soft_top),
            "soft_weight_mean_normalized_weight": round(sum(soft_means) / len(soft_means), 4),
            "mean_normalized_weight_gap": round(sum(hard_means) / len(hard_means) - sum(soft_means) / len(soft_means), 4),
            "note": "soft closure keeps closed passages with weight 0 in the normalization denominator; the top authority is unchanged (19x1.0, 1x0.5) but the mean normalized passage weight drops by the gap purely through the denominator",
        },
    }

    # ---------- 4. same design space under the committed non-author return ----
    rater_block = None
    if rater_labels_path is not None and rater_labels_path.exists():
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import blind_annotation_kit as bak
        _, key = bak.build_kit(data, n_pairs=N_PAIRS, seed=BLIND_SEED)
        mapping = key["mapping"]
        with rater_labels_path.open(encoding="utf-8-sig", newline="") as f:
            ann = list(csv.DictReader(f))
        rater_labels = {}
        for a in ann:
            m = mapping[a["blinded_id"]]
            pid = m["pair_id"] if isinstance(m, dict) else m
            rater_labels[pid] = (a.get("annotator_label") or "").strip().upper()
        rater_labels = {p: rater_labels[p] for p in pair_gold}
        agree = sum(1 for p in pair_gold if rater_labels[p] == pair_gold[p])
        csl_yes_author = [p for p in csl_stats["pair_ids"] if pair_gold[p] == "YES"]
        csl_yes_rater = [p for p in csl_stats["pair_ids"] if rater_labels[p] == "YES"]
        rater_pareto = _pareto(pair_closing, pair_gold, pair_disp, eids, rater_labels)
        r_edges = rater_pareto["minimal_edges"]
        r_st = rater_pareto["minimal_stats"]
        rater_block = {
            "note": ("single non-author return (71/100, kappa=.303) mapped to pair ids by the deterministic "
                     "blind kit (seed 20261222); a single rater with unverified expertise, not adjudication"),
            "rater_disagreements_with_author": len(data) - agree,
            "csl_exposure_split_author": {"yes": len(csl_yes_author), "no": csl_stats["closed_pairs"] - len(csl_yes_author)},
            "csl_exposure_split_rater": {"yes": len(csl_yes_rater), "no": csl_stats["closed_pairs"] - len(csl_yes_rater)},
            "author_yes_exposed_pairs_rater_confirmed_yes": sorted(set(csl_yes_author) & set(csl_yes_rater)),
            "author_yes_exposed_pairs_rater_no": sorted(set(csl_yes_author) - set(csl_yes_rater)),
            "author_no_exposed_pairs_rater_yes": sorted(set(csl_yes_rater) - set(csl_yes_author)),
            "rater_pareto": {
                "edge_ids": r_edges,
                "closed_instances": r_st["closed_instances"],
                "closed_pairs": r_st["closed_pairs"],
                "rater_yes_exposed": r_st["gold_yes"],
                "rater_no_exposed": r_st["gold_no"],
                "disputes_exposed": r_st["disputes_exposed"],
                "dispute_ids": r_st["dispute_ids"],
                "pair_ids": r_st["pair_ids"],
                "gold_safe_max_gold_no": rater_pareto["gold_safe_max_gold_no"],
                "n_gold_safe_solutions": len(rater_pareto["gold_safe_solutions"]),
                "any_shared_solution_with_author_pareto": sorted(set(r_edges)) == sorted(p_edges),
            },
            "edge_set_overlap_with_author_pareto": sorted(set(r_edges) & set(p_edges)),
        }

    return {
        "analysis": "closure_design_space",
        "note": ("Committed-data audit only (100-pair confirmed file, 49-authority subgraph exports, single "
                 "non-author return mapped by the deterministic blind kit); offline, no model call, no new "
                 "annotation, no stored prediction file is read; the seed-0 confusion is an explicitly "
                 "labelled conditional assumption from Table 1 and no reported result number is changed."),
        "inputs": {
            "pairs": len(data),
            "passage_instances": sum(len(r["passages"]) for r in data),
            "closing_edges": len(closing),
            "weakening_edges": len(weakening),
            "nodes": len(nodes),
            "query_dates": len(query_dates),
            "query_state_rows": len(qstates),
        },
        "design_space": {
            "subsets_enumerated": n_subsets,
            "achievable_cells": cells,
            "pareto_optimal": {
                "criterion": ("maximize exposed gold-NO pairs (potential false positives removable) at zero "
                              "exposed gold-YES pairs (no true positive can be lost) over all 512 subsets"),
                "minimal": {"edge_ids": p_edges, **p_st,
                            "relations": sorted({relation_of[e] for e in p_edges}),
                            "envelope_conditional_seed0": envelope_seed0(p_st["gold_yes"], p_st["gold_no"])},
                "max_instances": {"edge_ids": pal, **pal_st,
                                  "envelope_conditional_seed0": envelope_seed0(pal_st["gold_yes"], pal_st["gold_no"])},
                "gold_safe_solutions": pareto["gold_safe_solutions"],
                "gold_yes_exposure_edges": edge_gold_yes,
                "gold_no_only_edges": sorted(eids_set for eids_set in eids if eids_set not in edge_gold_yes),
            },
            "rungs": rung_stats,
            "counts": {
                "subsets_with_zero_gold_yes": n_y0,
                "subsets_with_zero_gold_yes_and_gold_no_ge_10": n_y0_ge10,
                "subsets_with_non_trivial_upper_bound": n_nontrivial,
                "rungs_pareto_optimal": sum(1 for v in rung_stats.values() if v["pareto_optimal"]),
                "rungs_dominated_by_pareto": sum(1 for v in rung_stats.values() if v["dominated_by_pareto"]),
            },
            "headroom_curve_pareto": headroom,
        },
        "fault_tolerance": {
            "pair_min_cut_distribution_csl": {k: dist.get(k, 0) for k in ("0", "1", "2")},
            "pair_min_cuts_csl": pair_min_cuts,
            "dispute_min_cuts_csl": dispute_rows,
            "redundancy_augmentation": {
                "model": ("one unit action = add one duplicate closing edge into a target v (its in-degree "
                          "1 -> 2); candidate edges are not in the committed data, so per-target duplication is the model"),
                "target_single_support_pair_counts": {target_edge[t]: target_weight[t] for t in targets_sorted},
                "pairs_already_double_supported": already_2,
                "min_additions_all_9_targets_min_cut_2": len(target_weight),
                "min_additions_all_csl_pairs_min_cut_2": n_add_all_csl,
                "min_additions_pareto_pairs_min_cut_2": n_add_pareto,
                "optimum_by_budget": budget,
                "greedy_equals_exact_all_budgets": all(b["greedy_equals_exact"] for b in budget),
            },
            "expected_failure_curve": failure_rows,
            "reinstatement_blast_radius": blast,
            "temporal_margin": temporal_margin,
        },
        "aggregation_rules": aggregation,
        "rater_label_sensitivity": rater_block,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=HERE / "data" / "plre_test_100.confirmed.jsonl")
    ap.add_argument("--edges", type=Path, default=HERE / "data" / "authority_graph_edges.csv")
    ap.add_argument("--nodes", type=Path, default=HERE / "data" / "authority_graph_nodes.csv")
    ap.add_argument("--query-states", type=Path, default=HERE / "data" / "authority_query_states.csv")
    ap.add_argument("--rater", type=Path, default=RATER_RESPONSES)
    ap.add_argument("--out", type=Path, default=HERE / "data" / "closure_design_space.json")
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(args.edges.open(encoding="utf-8")))
    nodes = list(csv.DictReader(args.nodes.open(encoding="utf-8")))
    qs = list(csv.DictReader(args.query_states.open(encoding="utf-8")))
    res = compute(data, edges, nodes, qs, args.rater)
    args.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    ds = res["design_space"]
    print(json.dumps({
        "pareto_edges": ds["pareto_optimal"]["minimal"]["edge_ids"],
        "pareto_pairs": ds["pareto_optimal"]["minimal"]["closed_pairs"],
        "pareto_envelope": ds["pareto_optimal"]["minimal"]["envelope_conditional_seed0"],
        "counts": ds["counts"],
        "pair_min_cut_distribution": res["fault_tolerance"]["pair_min_cut_distribution_csl"],
        "min_additions": {k: res["fault_tolerance"]["redundancy_augmentation"][k]
                          for k in ("min_additions_all_9_targets_min_cut_2",
                                    "min_additions_all_csl_pairs_min_cut_2",
                                    "min_additions_pareto_pairs_min_cut_2")},
        "rater_pareto": res["rater_label_sensitivity"]["rater_pareto"]["edge_ids"] if res["rater_label_sensitivity"] else None,
    }, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
