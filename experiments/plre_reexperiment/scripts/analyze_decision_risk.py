#!/usr/bin/env python3
"""R7: exact finite-sample power, adversarial label-flip envelopes, cluster-
correlated label-error bounds, and cost-asymmetric decision-risk envelopes.

Committed-data audit only (offline): reads the 100-pair confirmed file, the
closing-edge table, the 27-dispute cluster structure and the single non-author
annotation return (mapped to pair ids by the deterministic blind kit, seed
20261222).  The five reported GPT-4o seed-0 condition confusions of Table 1
are quoted from the paper as printed (they derive from the stored outputs,
which are not in this snapshot) and are used as explicitly labelled conditional
anchors; no stored prediction file is read, no model call and no new annotation
is made, and no reported result number is changed.

Blocks:

1. Reported confusions and exact recomputation of their F1 values.

2. Exact finite-sample power of the two-sided dispute-level sign-flip test:
   the smallest critical concordant count K*(D) at alpha = .05 for D = 5..30
   (exact binomial/Rademacher tails, no simulation), the exact power curve by
   effect delta = 2q - 1, the 80%-power MDE delta at D = 5, 6, 8, 10, 14, 20,
   27, 54, 108, and the implied pairs at the committed cluster size (100/27).

3. Exact adversarial label-flip envelopes.  For each reported condition and for
   the matched-removal / announced-prompt contrasts, we enumerate every
   aggregate label-flip pattern of up to k gold labels (a flip turns a gold
   YES into NO or vice versa; predictions are fixed) and report the exact
   worst- and best-case F1 and Delta F1.

4. Cluster-correlated label error: the binary ANOVA intra-cluster correlation
   of the 71/100 non-author agreement across the 27 committed disputes, the
   agreement split between CSL-exposed and unexposed pairs (exact Fisher),
   and exact single-cluster / multi-cluster label-flip bounds on the exposure
   gold split.

5. Cost-asymmetric decision-risk envelope: with cost ratio tau = c_miss /
   c_alarm (a lost true positive vs an over-flagged pair), the expected-cost
   break-even ratio under exchangeability of exposed pairs is tau* = n/(7y)
   (since 10/70 gold-NO pairs are baseline false positives), and only a
   closure set with y = 0 is non-harmful for every tau >= 0.

Usage
  python scripts/analyze_decision_risk.py \
      --data data/plre_test_100.confirmed.jsonl \
      --edges data/authority_graph_edges.csv \
      --out data/decision_risk_audit.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
N_PAIRS = 100
BLIND_SEED = 20261222
RATER_RESPONSES = HERE / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv"

# Table 1 of the paper (GPT-4o seed 0; stored outputs, not in this snapshot):
# (TP, FP, FN, TN) and the printed F1 to three decimals.  Conditional anchors.
REPORTED = {
    "no_gate": {"tp": 30, "fp": 10, "fn": 0, "tn": 60, "f1_printed": 0.857},
    "matched": {"tp": 29, "fp": 9, "fn": 1, "tn": 61, "f1_printed": 0.853},
    "gate_only": {"tp": 30, "fp": 7, "fn": 0, "tn": 63, "f1_printed": 0.896},
    "full": {"tp": 29, "fp": 13, "fn": 1, "tn": 57, "f1_printed": 0.806},
    "date_filter": {"tp": 30, "fp": 9, "fn": 0, "tn": 61, "f1_printed": 0.870},
}
READINGS = {
    "literal": ["supersedes"],
    "supersedes_reverses": ["supersedes", "reverses"],
    "broad": ["supersedes", "reverses", "vacates"],
    "csl": ["supersedes", "reverses", "vacates", "not followed"],
}
TAU_BASE_FP_RATE = 10 / 70  # reported seed-0 no-gate: 10 FP among 70 gold-NO pairs


def f1(tp: int, fp: int, fn: int) -> float:
    return 2 * tp / (2 * tp + fp + fn) if tp else 0.0


# ---------------------------------------------------------------- sign-flip --
def sign_flip_two_sided_p(D: int, k: int) -> float:
    dev = abs(2 * k - D)
    tot = sum(math.comb(D, j) for j in range(D + 1) if abs(2 * j - D) >= dev)
    return min(1.0, tot / (2 ** D))


def sign_flip_critical(D: int, alpha: float = 0.05) -> int | None:
    """Smallest concordant count K >= ceil(D/2) rejecting at two-sided alpha."""
    for k in range((D + 1) // 2, D + 1):
        if sign_flip_two_sided_p(D, k) <= alpha:
            return k
    return None


def sign_flip_power(D: int, delta: float, alpha: float = 0.05) -> float:
    kc = sign_flip_critical(D, alpha)
    if kc is None:
        return 0.0
    q = (1.0 + delta) / 2.0
    return sum(math.comb(D, k) * q ** k * (1 - q) ** (D - k) for k in range(kc, D + 1))


def sign_flip_block() -> dict:
    crit = {}
    crit_p = {}
    for D in list(range(5, 31)) + [54, 108]:
        kc = sign_flip_critical(D)
        crit[str(D)] = kc
        crit_p[str(D)] = None if kc is None else round(sign_flip_two_sided_p(D, kc), 8)
    deltas = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
    curve = []
    for d in deltas:
        d80 = next((D for D in range(5, 800) if sign_flip_power(D, d) >= 0.80), None)
        d90 = next((D for D in range(5, 800) if sign_flip_power(D, d) >= 0.90), None)
        curve.append({
            "delta": d,
            "q_concordant": round((1 + d) / 2, 4),
            "D_for_80pct_power": d80,
            "D_for_90pct_power": d90,
            "pairs_equivalent_80pct": None if d80 is None else round(d80 * 100 / 27),
            "power_at_D27": round(sign_flip_power(27, d), 4),
            "power_at_D54": round(sign_flip_power(54, d), 4),
            "power_at_D108": round(sign_flip_power(108, d), 4),
        })
    mde = []
    for D in (5, 6, 8, 10, 14, 20, 27, 54, 108):
        delta = None
        for x in range(5, 1000):
            if sign_flip_power(D, x / 1000) >= 0.80:
                delta = x / 1000
                break
        mde.append({
            "D": D, "critical_k": sign_flip_critical(D),
            "delta_mde_80pct": None if delta is None else round(delta, 3),
            "pairs_equivalent": round(D * 100 / 27),
        })
    return {
        "test": "exact two-sided dispute-level sign-flip test, alpha=.05",
        "critical_k_by_D": crit,
        "critical_p_by_D": crit_p,
        "power_curve": curve,
        "mde_80pct_by_D": mde,
        "note": ("all D clusters assumed informative (design ideal); at D=5 the test cannot reject at "
                 "alpha=.05 because the smallest attainable p is 2^(1-5)=0.0625"),
    }


# ------------------------------------------------------- label-flip bounds --
def flip_bounds_single(tp: int, fp: int, fn: int, tn: int, k: int) -> tuple[float, float]:
    """Exact min/max F1 after flipping up to k gold labels (predictions fixed)."""
    worst = 1.0
    best = 0.0
    for a in range(min(tp, k) + 1):          # TP -> FP
        for b in range(min(fn, k - a) + 1):  # FN -> TN
            for c in range(min(fp, k - a - b) + 1):  # FP -> TP
                d = k - a - b - c
                if d > tn:                       # TN -> FN
                    continue
                t2, f2, n2 = tp - a + c, fp + a - c, fn + d - b
                v = f1(t2, f2, n2)
                worst = min(worst, v)
                best = max(best, v)
    # up to k flips includes fewer flips; monotonicity of the extremes holds,
    # but guard anyway by allowing the maximum over fewer flips via closure
    return worst, best


def flip_bounds_exact_k_counts(tp: int, fp: int, fn: int, tn: int, kmax: int) -> list[dict]:
    """Exact min/max F1 over 0..k flips for k = 0..kmax (monotone envelope)."""
    rows = []
    running_min, running_max = 1.0, 0.0
    for k in range(0, kmax + 1):
        w, b = flip_bounds_single(tp, fp, fn, tn, k)
        running_min = min(running_min, w)
        running_max = max(running_max, b)
        rows.append({"k": k, "f1_min": round(running_min, 4), "f1_max": round(running_max, 4)})
    return rows


def _joint_delta_bounds(cells: list[tuple[int, str, int, int]], kmax: int) -> list[dict]:
    """Exact min/max DeltaF1 = F1(condition_m) - F1(condition_ng) over <=k flips.

    cells: (count, gold, y_ng, y_m).  A flip toggles the gold label of a pair.
    """
    n = len(cells)
    out = []
    running_min, running_max = 9.0, -9.0
    # enumerate exact-k patterns (k <= kmax) by recursive composition
    for k in range(0, kmax + 1):
        best, worst = -9.0, 9.0
        counts = [0] * n

        def rec(i: int, rem: int) -> None:
            nonlocal best, worst
            if i == n:
                if rem != 0:
                    return
                tp_ng = fp_ng = fn_ng = tp_m = fp_m = fn_m = 0
                for (c, g, yn, ym), f in zip(cells, counts):
                    for grow, cnt in ((g, c - f), ("NO" if g == "YES" else "YES", f)):
                        if cnt == 0:
                            continue
                        if yn == 1:
                            if grow == "YES":
                                tp_ng += cnt
                            else:
                                fp_ng += cnt
                        elif grow == "YES":
                            fn_ng += cnt
                        if ym == 1:
                            if grow == "YES":
                                tp_m += cnt
                            else:
                                fp_m += cnt
                        elif grow == "YES":
                            fn_m += cnt
                d = f1(tp_m, fp_m, fn_m) - f1(tp_ng, fp_ng, fn_ng)
                best = max(best, d)
                worst = min(worst, d)
                return
            for f in range(min(cells[i][0], rem) + 1):
                counts[i] = f
                rec(i + 1, rem - f)
            counts[i] = 0

        rec(0, k)
        running_min = min(running_min, worst)
        running_max = max(running_max, best)
        out.append({"k": k, "delta_min": round(running_min, 4), "delta_max": round(running_max, 4)})
    return out


def label_flip_block() -> dict:
    conditions = {}
    for name, c in REPORTED.items():
        rows = flip_bounds_exact_k_counts(c["tp"], c["fp"], c["fn"], c["tn"], 10)
        by_k = {str(r["k"]): [r["f1_min"], r["f1_max"]] for r in rows}
        rows30 = flip_bounds_exact_k_counts(c["tp"], c["fp"], c["fn"], c["tn"], 30)
        below = {}
        for thr in (0.80, 0.75, 0.70):
            below[f"{thr:.2f}"] = next((r["k"] for r in rows30 if r["f1_min"] < thr), None)
        conditions[name] = {
            "f1_at_k0": round(f1(c["tp"], c["fp"], c["fn"]), 4),
            "bounds_by_k": by_k,
            "min_k_for_f1_min_below": below,
        }
    # matched vs no gate: joint cells derived from the two reported confusions
    # and the reported two decision changes (1 FP removed, 1 TP lost, s4.3).
    matched_cells = [(29, "YES", 1, 1), (1, "YES", 1, 0), (9, "NO", 1, 1),
                     (1, "NO", 1, 0), (60, "NO", 0, 0)]
    matched_rows = _joint_delta_bounds(matched_cells, 10)
    matched_full = _joint_delta_bounds(matched_cells, 30)
    matched = {
        "cells": {"both_yes_gold_yes": 29, "no_gate_yes_matched_no_gold_yes": 1,
                  "both_yes_gold_no": 9, "no_gate_yes_matched_no_gold_no": 1,
                  "both_no_gold_no": 60},
        "delta_at_k0": matched_rows[0]["delta_min"],
        "bounds_by_k": {str(r["k"]): [r["delta_min"], r["delta_max"]] for r in matched_rows},
        "first_k_with_max_delta_positive": next((r["k"] for r in matched_full if r["delta_max"] > 0), None),
        "max_delta_up_to_30": max(r["delta_max"] for r in matched_full),
        "min_delta_up_to_10": min(r["delta_min"] for r in matched_rows),
        "min_delta_up_to_30": min(r["delta_min"] for r in matched_full),
    }
    # gate only vs no gate: 3 FP removed, 0 TP lost (reported).
    gate_cells = [(30, "YES", 1, 1), (7, "NO", 1, 1), (3, "NO", 1, 0), (60, "NO", 0, 0)]
    gate_rows = _joint_delta_bounds(gate_cells, 10)
    gate_full = _joint_delta_bounds(gate_cells, 30)
    gate = {
        "cells": {"both_yes_gold_yes": 30, "both_yes_gold_no": 7,
                  "no_gate_yes_gate_only_no_gold_no": 3, "both_no_gold_no": 60},
        "delta_at_k0": gate_rows[0]["delta_min"],
        "bounds_by_k": {str(r["k"]): [r["delta_min"], r["delta_max"]] for r in gate_rows},
        "first_k_with_min_delta_nonpositive": next((r["k"] for r in gate_full if r["delta_min"] <= 0), None),
        "min_delta_up_to_30": min(r["delta_min"] for r in gate_full),
    }
    return {
        "conditions": conditions,
        "matched_vs_no_gate": matched,
        "gate_only_vs_no_gate": gate,
        "note": ("exact enumeration at the aggregate cell level (predictions fixed, up to k gold labels "
                 "flipped); a pair's identity is not needed for F1, so the bounds are exact given the "
                 "reported Table 1 confusions and the reported decision changes; no stored prediction read"),
    }


# ------------------------------------------- cluster-correlated label error --
def _load_rater(path: Path, data: list[dict]) -> dict[str, str]:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import blind_annotation_kit as bak
    _, key = bak.build_kit(data, n_pairs=N_PAIRS, seed=BLIND_SEED)
    mapping = key["mapping"]
    with path.open(encoding="utf-8-sig", newline="") as f:
        ann = list(csv.DictReader(f))
    labels = {}
    for a in ann:
        m = mapping[a["blinded_id"]]
        pid = m["pair_id"] if isinstance(m, dict) else m
        labels[pid] = (a.get("annotator_label") or "").strip().upper()
    return labels


def cluster_error_block(data: list[dict], edges: list[dict], rater: dict[str, str]) -> dict:
    gold = {r["pair_id"]: r["gold"] for r in data}
    disp = {r["pair_id"]: r["dispute_id"] for r in data}
    closing = [e for e in edges if e.get("kind") == "closing"]
    targets = {e["target_doc_id"] for e in closing}
    exposed = {r["pair_id"] for r in data
               if any(p["doc_id"] in targets and p.get("validity_status") == "closed" for p in r["passages"])}
    # binary ANOVA ICC of non-author agreement across the 27 disputes (same
    # estimator as analyze_committed_statistics.py for gold/exposure)
    clusters: dict[str, list[int]] = defaultdict(list)
    for r in data:
        pid = r["pair_id"]
        clusters[r["dispute_id"]].append(1 if rater[pid] == gold[pid] else 0)
    K = len(clusters)
    N = sum(len(v) for v in clusters.values())
    sizes = [len(v) for v in clusters.values()]
    k0 = (N - sum(s * s for s in sizes) / N) / (K - 1)
    pbar = sum(sum(v) for v in clusters.values()) / N
    msb = sum(len(v) * (sum(v) / len(v) - pbar) ** 2 for v in clusters.values()) / (K - 1)
    msw = sum(sum((x - sum(v) / len(v)) ** 2 for x in v) for v in clusters.values()) / (N - K)
    icc = (msb - msw) / (msb + (k0 - 1) * msw) if msb is not None else 0.0
    deff = 1 + (k0 - 1) * icc
    dis_per = Counter(len([x for x in v if x == 0]) for v in clusters.values())
    cluster_of = {r["pair_id"]: r["dispute_id"] for r in data}
    per_cluster_dis = sorted(((d, sum(1 for x in v if x == 0)) for d, v in clusters.items()),
                             key=lambda x: (-x[1], x[0]))
    top3 = sum(c for _, c in per_cluster_dis[:3])
    total_dis = sum(c for _, c in per_cluster_dis)
    # exposure-conditional agreement (exact Fisher via scipy if available)
    exp_n = len(exposed)
    exp_ag = sum(1 for p in exposed if rater[p] == gold[p])
    unexp_n = len(data) - exp_n
    unexp_ag = sum(1 for p in data if p["pair_id"] not in exposed and rater[p["pair_id"]] == gold[p["pair_id"]])
    try:
        from scipy.stats import fisher_exact
        fisher_p = float(fisher_exact([[exp_ag, exp_n - exp_ag], [unexp_ag, unexp_n - unexp_ag]],
                                      alternative="two-sided").pvalue)
    except Exception:  # pragma: no cover
        fisher_p = float("nan")
    author_yes_exposed = sorted(p for p in exposed if gold[p] == "YES")
    # exact single-cluster flip effect on the CSL exposure gold split (flip all
    # gold labels of one dispute cluster)
    def split_for(flip_clusters: set[str]) -> tuple[int, int]:
        y = n = 0
        for p in exposed:
            g = gold[p]
            if cluster_of[p] in flip_clusters:
                g = "NO" if g == "YES" else "YES"
            if g == "YES":
                y += 1
            else:
                n += 1
        return y, n
    single_cluster_effects = []
    for d in sorted(clusters):
        y, n = split_for({d})
        if (y, n) != (6, 14):
            single_cluster_effects.append({"dispute_id": d, "cluster_size": len(clusters[d]),
                                           "csl_gold_yes_exposed": y, "csl_gold_no_exposed": n})
    # minimal cluster set that removes all exposed gold-YES pairs: the three
    # clusters carrying the 6 exposed gold-YES pairs (unique, disjoint)
    yes_clusters = sorted({cluster_of[p] for p in author_yes_exposed})
    flip3 = set(yes_clusters)
    y3, n3 = split_for(flip3)
    labels_flipped = sum(len(clusters[d]) for d in flip3)
    # S3 Pareto set (E01, E02, E07): clusters whose flip makes it expose a gold-YES pair
    pareto_targets = {e["target_doc_id"] for e in closing if e["edge_id"] in {"E01", "E02", "E07"}}
    s3_exposed = [r["pair_id"] for r in data
                  if any(p["doc_id"] in pareto_targets and p.get("validity_status") == "closed"
                         for p in r["passages"])]
    s3_clusters = sorted({cluster_of[p] for p in s3_exposed})
    s3_gold_no_by_cluster = {d: sum(1 for p in s3_exposed if cluster_of[p] == d and gold[p] == "NO")
                             for d in s3_clusters}
    return {
        "agreement_cluster_design": {
            "n_pairs": N, "disputes": K, "agreement_rate": round(pbar, 4),
            "k0": round(k0, 4), "ms_between": round(msb, 4), "ms_within": round(msw, 4),
            "icc": round(icc, 4), "design_effect": round(deff, 4),
            "effective_n": round(N / deff, 1),
            "disagreements_per_cluster_distribution": {str(k): v for k, v in sorted(dis_per.items())},
            "disputes_with_any_disagreement": sum(1 for _, c in per_cluster_dis if c > 0),
            "top3_clusters": [{"dispute_id": d, "disagreements": c} for d, c in per_cluster_dis[:3]],
            "top3_share_of_disagreements": round(top3 / total_dis, 4),
        },
        "exposure_conditional_agreement": {
            "exposed_pairs": exp_n, "exposed_agree": exp_ag,
            "exposed_accuracy": round(exp_ag / exp_n, 4),
            "unexposed_pairs": unexp_n, "unexposed_agree": unexp_ag,
            "unexposed_accuracy": round(unexp_ag / unexp_n, 4),
            "difference": round(exp_ag / exp_n - unexp_ag / unexp_n, 4),
            "fisher_exact_two_sided_p": round(fisher_p, 4),
            "author_yes_exposed_pairs": author_yes_exposed,
            "author_yes_exposed_rater_yes": sorted(p for p in author_yes_exposed if rater[p] == "YES"),
            "author_yes_exposed_rater_no": sorted(p for p in author_yes_exposed if rater[p] == "NO"),
        },
        "single_cluster_flip_effects_on_csl_split": single_cluster_effects,
        "minimal_cluster_set_for_csl_zero_gold_yes": {
            "dispute_ids": yes_clusters, "n_clusters": len(yes_clusters),
            "labels_flipped": labels_flipped,
            "csl_split_after_flip": {"gold_yes": y3, "gold_no": n3},
            "envelope_after_flip_conditional_seed0": {
                "f1_min": round(f1(30, 10 + n3, 0), 4), "f1_max": 1.0},
            "compare_single_label_flips_needed": len(author_yes_exposed),
        },
        "pareto_set_cluster_fragility": {
            "pareto_edge_ids": ["E01", "E02", "E07"],
            "exposed_pairs": len(s3_exposed),
            "disputes_carrying_pareto_exposure": s3_clusters,
            "gold_no_pairs_by_dispute": s3_gold_no_by_cluster,
            "clusters_whose_flip_makes_pareto_expose_gold_yes": [d for d in s3_clusters
                                                                  if s3_gold_no_by_cluster[d] > 0],
            "min_clusters_to_break_gold_safety": 1,
        },
    }


# --------------------------------------------------- decision-risk envelope --
def decision_risk_block(data: list[dict], edges: list[dict]) -> dict:
    closing = [e for e in edges if e.get("kind") == "closing"]
    pair_gold = {r["pair_id"]: r["gold"] for r in data}
    sets = {}
    for name, rels in READINGS.items():
        sel = [e for e in closing if e["relation"].strip().lower() in rels]
        sets[name] = _exposure_split(data, sel, pair_gold, "YES", "NO")
    sel_s3 = [e for e in closing if e["edge_id"] in {"E01", "E02", "E07"}]
    sel_s4 = [e for e in closing if e["edge_id"] in {"E01", "E02", "E07", "E09"}]
    sets["pareto_minimal"] = _exposure_split(data, sel_s3, pair_gold, "YES", "NO")
    sets["pareto_max_instances"] = _exposure_split(data, sel_s4, pair_gold, "YES", "NO")
    break_even = {}
    for name, s in sets.items():
        y, n = s["gold_yes"], s["gold_no"]
        exp_fp = round(n * TAU_BASE_FP_RATE, 4)
        tau = None if y == 0 else round(exp_fp / y, 4)
        break_even[name] = {
            "gold_yes_exposed": y, "gold_no_exposed": n,
            "expected_baseline_fp_among_exposed": exp_fp,
            "break_even_tau_star": tau,
            "guaranteed_non_harmful_for_all_tau": bool(y == 0),
        }
    # observed reported points: matched gate vs no gate (b=1 fixed FP, a=1 lost
    # TP), gate only vs no gate (b=3, a=0), date filter vs no gate (b=1, a=0)
    observed = {
        "matched_vs_no_gate": {"baseline_fp_fixed_b": 1, "true_positives_lost_a": 1,
                               "realized_b_over_a": 1.0,
                               "note": "cost-improving only if tau = c_miss/c_alarm < 1"},
        "gate_only_vs_no_gate": {"baseline_fp_fixed_b": 3, "true_positives_lost_a": 0,
                                 "realized_b_over_a": None,
                                 "note": "announced-prompt framing effect (prompt wording), not gate evidence"},
        "date_filter_vs_no_gate": {"baseline_fp_fixed_b": 1, "true_positives_lost_a": 0,
                                   "realized_b_over_a": None,
                                   "note": "removes 11 post-query passages, not closed authorities"},
    }
    return {
        "model": ("matched removal on exposed pairs; baseline reported seed-0 no-gate confusion "
                  "(TP 30, FP 10, FN 0); under exchangeability of gold-NO pairs the expected baseline "
                  "false positives among n exposed gold-NO pairs is 10n/70; with a common per-exposed-pair "
                  "change rate q the expected cost change is c_miss*y*q - c_alarm*(10n/70)*q, so the gate "
                  "is expected-cost-improving iff tau = c_miss/c_alarm < n/(7y)"),
        "break_even_tau_star": break_even,
        "observed_reported_points": observed,
        "interpretation": ("for tau >= 1 (a missed litigation risk costs at least as much as an over-flagged "
                           "pair) no CSL rung that exposes a gold-YES pair is expected-cost-improving: "
                           "supersedes+reverses tau*=1.00 (boundary), broad 0.40, CSL 0.33; the Pareto "
                           "gold-safe set (y=0) is weakly non-harmful for every tau >= 0 and strictly "
                           "beneficial whenever at least one exposed false positive is fixed"),
    }


def _exposure_split(data: list[dict], sel_edges: list[dict], pair_gold: dict[str, str],
                    yes: str, no: str) -> dict:
    targets = {e["target_doc_id"] for e in sel_edges}
    y = n = 0
    for r in data:
        if any(p["doc_id"] in targets and p.get("validity_status") == "closed" for p in r["passages"]):
            if pair_gold[r["pair_id"]] == yes:
                y += 1
            else:
                n += 1
    return {"gold_yes": y, "gold_no": n, "pairs": y + n}


def compute(data: list[dict], edges: list[dict], rater_path: Path | None) -> dict:
    conf = {}
    ok_f1 = True
    for name, c in REPORTED.items():
        v = f1(c["tp"], c["fp"], c["fn"])
        ok = round(v, 3) == c["f1_printed"]
        ok_f1 = ok_f1 and ok
        conf[name] = {
            "tp": c["tp"], "fp": c["fp"], "fn": c["fn"], "tn": c["tn"],
            "predicted_yes": c["tp"] + c["fp"],
            "f1": round(v, 4), "f1_printed": c["f1_printed"], "matches_printed": ok,
        }
    rater_block = None
    if rater_path is not None and rater_path.exists():
        rater = _load_rater(rater_path, data)
        if len(rater) == len(data):
            rater_block = cluster_error_block(data, edges, rater)
    return {
        "analysis": "decision_risk_audit",
        "note": ("Committed-data audit only (100-pair confirmed file, closing-edge table, 27 dispute "
                 "clusters, single non-author return via the deterministic blind kit); offline, no model "
                 "call, no new annotation, no stored prediction file is read. The five Table 1 seed-0 "
                 "condition confusions are quoted from the paper as printed and used as explicitly labelled "
                 "conditional anchors; no reported result number is changed."),
        "reported_confusions": {
            "source": "paper/050-experiments.tex Table 1 (GPT-4o seed 0; stored outputs, not in this snapshot)",
            "conditions": conf,
            "f1_recompute_matches_printed": ok_f1,
        },
        "exact_sign_flip": sign_flip_block(),
        "label_flip_envelopes": label_flip_block(),
        "cluster_correlated_label_error": rater_block,
        "decision_risk_envelopes": decision_risk_block(data, edges),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=HERE / "data" / "plre_test_100.confirmed.jsonl")
    ap.add_argument("--edges", type=Path, default=HERE / "data" / "authority_graph_edges.csv")
    ap.add_argument("--rater", type=Path, default=RATER_RESPONSES)
    ap.add_argument("--out", type=Path, default=HERE / "data" / "decision_risk_audit.json")
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(args.edges.open(encoding="utf-8")))
    res = compute(data, edges, args.rater)
    args.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    sb = res["exact_sign_flip"]
    print(json.dumps({
        "f1_matches_printed": res["reported_confusions"]["f1_recompute_matches_printed"],
        "critical_k_D6_D27": [sb["critical_k_by_D"]["6"], sb["critical_k_by_D"]["27"]],
        "mde80_D27_D54_D108": [next(x for x in sb["mde_80pct_by_D"] if x["D"] == d)["delta_mde_80pct"]
                               for d in (27, 54, 108)],
        "matched_first_k_positive": res["label_flip_envelopes"]["matched_vs_no_gate"]["first_k_with_max_delta_positive"],
        "gate_first_k_nonpositive": res["label_flip_envelopes"]["gate_only_vs_no_gate"]["first_k_with_min_delta_nonpositive"],
        "tau_star": {k: v["break_even_tau_star"] for k, v in res["decision_risk_envelopes"]["break_even_tau_star"].items()},
        "agreement_icc": res["cluster_correlated_label_error"]["agreement_cluster_design"]["icc"]
        if res["cluster_correlated_label_error"] else None,
        "cluster_zero_yes": res["cluster_correlated_label_error"]["minimal_cluster_set_for_csl_zero_gold_yes"]
        if res["cluster_correlated_label_error"] else None,
    }, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
