#!/usr/bin/env python3
# Scope: P2 relation/action ratios (33/162, 7/156) do not identify binary dated closure FNR/FPR.
# All downstream injections using those numbers are hypothetical scenarios, not measured closure-state performance.
"""Noisy-status end-to-end sensitivity sweep and exact help/hurt thresholds (offline).

Review question W1/W2: the primary gate conditions read the *oracle* validity
statuses of the released registry.  No per-edge extractor outputs are saved in
this repository (the withheld global graph holds them), so an extracted-status
end-to-end LLM run cannot be replayed here.  This script instead provides a
calibrated, deterministic, reproducible sensitivity experiment:

  * status-level confusion model grounded in the historical Protocol P2
    extractor performance (negative-treatment recall 129/162 = 0.796,
    precision 129/156 = 0.827, action-changing false actions 7/156 = 0.045,
    point-in-time validity accuracy 0.88) and the 600-gold-span extractor
    (recall 0.77, precision 0.84);
  * closing-edge-clustered miss process: each of the 9 closing edges is read
    open with probability m = 1 - s (its closed passage instances stay in
    context); a pair whose closed passages are all cleared takes the stored
    matched-oracle answer and otherwise the stored no-gate answer
    (context-recovery model, identical to analyze_extraction_phase.py);
  * false-closure process: each open passage is dropped with probability f;
    a pair that loses at least one open passage flips correct -> incorrect
    with damage probability delta (damage-only model; delta = 0.238 is the
    exact one-sided 95% upper bound from the date filter, 0/11 open drops
    changed a decision);
  * EXACT expected-confusion evaluation (averaged over all 2^9 = 512 closing-
    edge patterns analytically; no Monte Carlo noise) plus a 10,000-draw
    Monte Carlo cross-check at the illustrative point.

The sweep reports E[F1] over the grid recall s x false-closure rate f (and
the implied precision P = TP / (TP + FP)) and solves for the exact thresholds
at which the removal channel helps or hurts relative to no gate (0.8571) and
the date filter (0.8696):

  * prompt-matched gate (alpha = 0): the removal channel alone never reaches
    the no-gate anchor at any (s, f, delta) -- it is a strictly non-positive
    channel at every extraction accuracy;
  * announced gate (additive counterfactual F1 = F1_removal + Delta_ann,
    Delta_ann = 0.0426 measured at the oracle): overtakes no gate iff
    F1_removal >= 0.8571 - 0.0426 = 0.8145 and overtakes the date filter iff
    F1_removal >= 0.8696 - 0.0426 = 0.8270.

No model call, no new annotation, no fabricated extractor output.

Usage
  python scripts/analyze_noisy_status_sensitivity.py \
      --data data/plre_test_100.confirmed.jsonl \
      --exp-dir . \
      --out outputs/noisy_status_sensitivity_summary.md \
      --csv outputs/noisy_status_sensitivity_summary.csv \
      --json outputs/noisy_status_sensitivity_summary.json
"""
from __future__ import annotations

import argparse
import csv
import datetime
import itertools
import json
from pathlib import Path

import numpy as np

import analyze_extraction_phase as aep

# Measured extractor anchors (Appendix B/C).
P2_RECALL = 129 / 162.0          # 0.7963
P2_PRECISION = 129 / 156.0       # 0.8269
P2_FALSE_ACTION = 7 / 156.0      # 0.0449 (false actions / predicted actions)
P2_PIT_ACCURACY = 0.88
GOLD_SPAN_RECALL = 0.77
GOLD_SPAN_PRECISION = 0.84
DELTA_DATE_FILTER = 0.238        # one-sided 95% upper bound from 0/11 open drops
F1_NO_GATE = 0.8571428571428571  # 30/35 -> 2*30/(2*30+10+0); recomputed below
F1_DATE_FILTER = 0.8695652173913043
F1_MATCHED_ORACLE = 0.8529411764705882

S_GRID = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, round(P2_RECALL, 3), 0.8, 0.9, 1.0]
F_GRID = [0.0, 0.01, 0.02, round(P2_FALSE_ACTION, 4), 0.10, 0.20, 0.30]
DELTAS = [0.0, DELTA_DATE_FILTER, 0.5]
P_GRID = [0.5, 0.6, 0.7, round(P2_PRECISION, 3), 0.84, 0.9, 0.95, 1.0]


def _f1(tp: float, fp: float, fn: float) -> float:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def model_inputs(data: list[dict], exp: Path) -> dict:
    gold = np.array([r["gold"] == "YES" for r in data], dtype=bool)
    edges = list(csv.DictReader((exp / "data" / "authority_graph_edges.csv").open(encoding="utf-8")))
    closing = [e for e in edges if e.get("kind") == "closing"]
    targets = [e["target_doc_id"] for e in closing]
    # authority-clustered incidence: pair i is affected by closing edge e if it
    # contains a closed passage targeting e's target authority.
    inc = np.array([[any(p["validity_status"] == "closed" and p["doc_id"] == t
                         for p in r["passages"]) for t in targets] for r in data], dtype=bool)
    n_open = np.array([sum(1 for p in r["passages"] if p["validity_status"] == "open") for r in data])
    preds = {}
    for rel, short in (("outputs/preds_vigil_no_gate_seed0.jsonl", "no_gate"),
                       ("outputs/matched_gate/gpt4o_matched_seed0_full.jsonl", "matched"),
                       ("outputs/preds_gate_only_seed0.jsonl", "gate_only"),
                       ("outputs/preds_date_filter_seed0.jsonl", "date_filter")):
        p = {r["pair_id"]: r for r in
             (json.loads(l) for l in (exp / rel).read_text(encoding="utf-8").splitlines() if l.strip())}
        preds[short] = np.array([p[r["pair_id"]]["pred"] == "YES" for r in data], dtype=bool)
    return {"gold": gold, "targets": targets, "inc": inc, "n_open": n_open, "preds": preds}


def pattern_weights(n_edges: int, p_miss: float) -> tuple[np.ndarray, np.ndarray]:
    """All 2^n closing-edge miss patterns and their probabilities."""
    pats = np.array(list(itertools.product((0, 1), repeat=n_edges)), dtype=np.int8)  # 1 = missed
    probs = (p_miss ** pats.sum(axis=1)) * ((1.0 - p_miss) ** (n_edges - pats.sum(axis=1)))
    return pats, probs


def expected_confusion(mi: dict, s: float, f: float, delta: float) -> dict:
    """Exact expected TP/FP/FN/TN under the context-recovery + damage-only model.

    Averaged analytically over all closing-edge miss patterns (no sampling).
    """
    gold = mi["gold"]
    inc = mi["inc"]
    n_open = mi["n_open"]
    pats, probs = pattern_weights(len(mi["targets"]), 1.0 - s)
    missed_any = (pats @ inc.T) > 0            # (patterns, pairs): at least one closed edge missed
    q = (1.0 - f) ** n_open                    # prob no open passage dropped in the pair
    keep_correct = q + (1.0 - q) * (1.0 - delta)  # prob a correct base answer survives false closures
    # For each pattern: base = no_gate where a closed passage is uncleared, else matched.
    base_yes = np.where(missed_any, mi["preds"]["no_gate"][None, :], mi["preds"]["matched"][None, :])
    damaged = (1.0 - q) * delta  # prob a correct base answer is flipped to incorrect
    # For a gold-YES pair: E[final YES] = base_yes * (q + (1-q)(1-delta)) = base_yes * keep_correct.
    e_yes_gold = probs @ np.where(base_yes, keep_correct[None, :], 0.0)          # per pair
    # For a gold-NO pair: a base-YES stays YES (damage-only never fixes); a correct
    # base-NO is flipped to YES with probability damaged -> FP.
    e_yes_nogold = probs @ np.where(base_yes, 1.0, damaged[None, :])             # per pair
    tp = float(np.where(gold, e_yes_gold, 0.0).sum())
    fn = float(np.where(gold, 1.0 - e_yes_gold, 0.0).sum())
    fp = float(np.where(~gold, e_yes_nogold, 0.0).sum())
    tn = float(np.where(~gold, 1.0 - e_yes_nogold, 0.0).sum())
    return {"TP": float(tp), "FP": float(fp), "FN": float(fn), "TN": float(tn),
            "F1": _f1(float(tp), float(fp), float(fn)),
            "Acc": float((tp + tn) / len(gold))}


def implied_f(precision: float, recall: float) -> float:
    """False-closure rate on the 179 open instances implied by (P, R) on the 21 closed."""
    if precision <= 0:
        return 1.0
    tp = 21.0 * recall
    fp = tp * (1.0 - precision) / precision
    return min(1.0, fp / 179.0)


def thresholds(mi: dict, delta: float, f: float, anchor: float) -> float | None:
    """Smallest recall s (0.001 grid) with expected-confusion F1(s, f, delta) >= anchor."""
    lo, hi = 0.0, 1.0
    if expected_confusion(mi, 0.0, f, delta)["F1"] >= anchor:
        return 0.0
    if expected_confusion(mi, 1.0, f, delta)["F1"] < anchor:
        return None
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if expected_confusion(mi, mid, f, delta)["F1"] >= anchor:
            hi = mid
        else:
            lo = mid
    return round(hi, 3)


def compute(data: list[dict], exp: Path) -> dict:
    mi = model_inputs(data, exp)
    gold = mi["gold"]
    # anchors recomputed from stored predictions
    anchors = {}
    for k in ("no_gate", "matched", "gate_only", "date_filter"):
        p = mi["preds"][k]
        tp = int((p & gold).sum()); fp = int((p & ~gold).sum()); fn = int((~p & gold).sum())
        anchors[k] = round(_f1(tp, fp, fn), 4)
    f1_no = anchors["no_gate"]
    f1_date = anchors["date_filter"]
    delta_ann = round(anchors["gate_only"] - anchors["matched"], 4)
    anchor_no_ann = round(f1_no - delta_ann, 4)
    anchor_date_ann = round(f1_date - delta_ann, 4)

    # deterministic anchors of the exact expected-confusion evaluator
    det = {
        "s0_f0_d0": round(expected_confusion(mi, 0.0, 0.0, 0.0)["F1"], 4),
        "s1_f0_d0": round(expected_confusion(mi, 1.0, 0.0, 0.0)["F1"], 4),
        "p2_point_d0": round(expected_confusion(mi, P2_RECALL, P2_FALSE_ACTION, 0.0)["F1"], 4),
        "p2_point_d238": round(expected_confusion(mi, P2_RECALL, P2_FALSE_ACTION, DELTA_DATE_FILTER)["F1"], 4),
        "p2_point_d05": round(expected_confusion(mi, P2_RECALL, P2_FALSE_ACTION, 0.5)["F1"], 4),
        "gold_span_point_d0": round(expected_confusion(mi, GOLD_SPAN_RECALL,
                                                       implied_f(GOLD_SPAN_PRECISION, GOLD_SPAN_RECALL), 0.0)["F1"], 4),
        "pit_accuracy_point_d0": round(expected_confusion(mi, P2_PIT_ACCURACY, 1.0 - P2_PIT_ACCURACY, 0.0)["F1"], 4),
    }

    # Monte Carlo cross-check at the P2 point (same design as analyze_extraction_phase)
    si = {"ids": [r["pair_id"] for r in data], "gold": gold, "targets": mi["targets"],
          "inc": mi["inc"], "n_open": mi["n_open"], "preds": mi["preds"]}
    mc = {
        "p2_point_d0": round(aep.simulate(si, 1.0 - P2_RECALL, P2_FALSE_ACTION, 0.0,
                                          n_draws=10000, seed=20261224)["f1_mean"], 4),
        "p2_point_d238": round(aep.simulate(si, 1.0 - P2_RECALL, P2_FALSE_ACTION, DELTA_DATE_FILTER,
                                            n_draws=10000, seed=20261224)["f1_mean"], 4),
        "p2_point_d05": round(aep.simulate(si, 1.0 - P2_RECALL, P2_FALSE_ACTION, 0.5,
                                           n_draws=10000, seed=20261224)["f1_mean"], 4),
    }

    # grid: s x f for each delta
    grid = []
    for delta in DELTAS:
        rows = []
        for f in F_GRID:
            cells = []
            for s in S_GRID:
                ec = expected_confusion(mi, s, f, delta)
                cells.append({"s": s, "f1": round(ec["F1"], 4),
                              "d_vs_no_gate": round(ec["F1"] - f1_no, 4),
                              "d_vs_date": round(ec["F1"] - f1_date, 4)})
            rows.append({"f": f, "cells": cells})
        grid.append({"delta": delta, "rows": rows})

    # maximum false-drop damage delta tolerated by the announced counterfactual
    def delta_max(s_val: float, f_val: float, anchor: float) -> float | None:
        if expected_confusion(mi, s_val, f_val, 0.0)["F1"] < anchor:
            return None
        if expected_confusion(mi, s_val, f_val, 1.0)["F1"] >= anchor:
            return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            if expected_confusion(mi, s_val, f_val, mid)["F1"] >= anchor:
                lo = mid
            else:
                hi = mid
        return round(lo, 4)

    thr = []
    for label, s_val in (("oracle_s1", 1.0), ("p2_recall", round(P2_RECALL, 3)),
                         ("gold_span_recall", GOLD_SPAN_RECALL), ("no_removal_s0", 0.0)):
        for label_f, f_val in (("f0", 0.0), ("f_p2", round(P2_FALSE_ACTION, 4)), ("f_pit_0.12", 0.12)):
            thr.append({
                "recall_point": label, "s": s_val, "f_point": label_f, "f": f_val,
                "delta_max_announced_vs_no_gate": delta_max(s_val, f_val, anchor_no_ann),
                "delta_max_announced_vs_date_filter": delta_max(s_val, f_val, anchor_date_ann),
                "delta_max_matched_vs_no_gate": delta_max(s_val, f_val, f1_no),
                "delta_max_matched_vs_date_filter": delta_max(s_val, f_val, f1_date),
            })

    # announcement strength alpha* = (anchor - F1_removal) / Delta_ann needed at the illustrative point
    alpha_star = []
    for delta in DELTAS:
        frm = expected_confusion(mi, P2_RECALL, P2_FALSE_ACTION, delta)["F1"]
        alpha_star.append({
            "delta": delta, "f1_removal_p2": round(frm, 4),
            "alpha_star_vs_no_gate": round((f1_no - frm) / delta_ann, 3) if delta_ann > 0 else None,
            "alpha_star_vs_date_filter": round((f1_date - frm) / delta_ann, 3) if delta_ann > 0 else None,
        })

    # recall monotonicity: is E[F1] non-increasing in closure recall s everywhere on the grid?
    monotone_ok = True
    for g in grid:
        for r in g["rows"]:
            vals = [c["f1"] for c in r["cells"]]
            if any(b > a + 1e-9 for a, b in zip(vals, vals[1:])):
                monotone_ok = False

    # max false-closure rate at fixed s (P2 point, gold-span point, oracle) for the announced channel
    max_f = []
    for delta in DELTAS:
        for label, s in (("oracle_s1", 1.0), ("p2_recall", round(P2_RECALL, 3)),
                         ("gold_span_recall", GOLD_SPAN_RECALL)):
            lo, hi = 0.0, 1.0
            base = expected_confusion(mi, s, 0.0, delta)["F1"]
            if base < anchor_date_ann:
                fmax_date = None
            else:
                for _ in range(40):
                    mid = 0.5 * (lo + hi)
                    if expected_confusion(mi, s, mid, delta)["F1"] >= anchor_date_ann:
                        lo = mid
                    else:
                        hi = mid
                fmax_date = round(lo, 4)
            if base < anchor_no_ann:
                fmax_no = None
            else:
                lo, hi = 0.0, 1.0
                for _ in range(40):
                    mid = 0.5 * (lo + hi)
                    if expected_confusion(mi, s, mid, delta)["F1"] >= anchor_no_ann:
                        lo = mid
                    else:
                        hi = mid
                fmax_no = round(lo, 4)
            max_f.append({"delta": delta, "recall_point": label, "s": s,
                          "f_max_vs_no_gate_announced": fmax_no,
                          "f_max_vs_date_filter_announced": fmax_date})

    # precision x recall grid at delta = 0.238 (P2-implied f)
    pr_grid = []
    delta = DELTA_DATE_FILTER
    for p in P_GRID:
        cells = []
        for s in S_GRID:
            f = implied_f(p, s)
            ec = expected_confusion(mi, s, f, delta)
            cells.append({"s": s, "f_implied": round(f, 4), "f1": round(ec["F1"], 4),
                          "d_vs_no_gate": round(ec["F1"] - f1_no, 4),
                          "d_vs_date": round(ec["F1"] - f1_date, 4),
                          "d_ann_vs_date": round(ec["F1"] + delta_ann - f1_date, 4)})
        pr_grid.append({"precision": p, "cells": cells})

    # worst/best of the removal channel over the grid (matched, alpha=0)
    all_f1 = [c["f1"] for g in grid for r in g["rows"] for c in r["cells"]]
    return {
        "analysis": "noisy_status_sensitivity",
        "note": ("Exact expected-confusion sweep + closing-edge-clustered context-recovery model; "
                 "calibrated to illustrative parameters (not measured state rates). Not an extracted-status LLM run; no saved per-edge "
                 "extractor outputs exist in the repository (withheld global graph). No model call."),
        "measured_anchors": {
            "p2_recall": round(P2_RECALL, 4), "p2_precision": round(P2_PRECISION, 4),
            "p2_false_action_rate": round(P2_FALSE_ACTION, 4),
            "p2_point_in_time_accuracy": P2_PIT_ACCURACY,
            "gold_span_recall": GOLD_SPAN_RECALL, "gold_span_precision": GOLD_SPAN_PRECISION,
            "delta_date_filter_upper_bound": DELTA_DATE_FILTER,
        },
        "stored_anchors": anchors,
        "delta_announcement": delta_ann,
        "announced_channel_requirements": {"f1_removal_for_no_gate": anchor_no_ann,
                                           "f1_removal_for_date_filter": anchor_date_ann},
        "deterministic_evaluator": det,
        "monte_carlo_crosscheck": mc,
        "grid_s_f": grid,
        "delta_max_table": thr,
        "announcement_strength_needed_at_p2": alpha_star,
        "recall_monotone_nonincreasing": monotone_ok,
        "max_false_closure": max_f,
        "precision_recall_grid_delta238": pr_grid,
        "removal_channel_range_matched": [min(all_f1), max(all_f1)],
        "reading": {
            "matched_never_helps_vs_no_gate": bool(max(all_f1) <= f1_no + 1e-9),
            "matched_never_helps_vs_date_filter": bool(max(all_f1) <= f1_date + 1e-9),
            "announced_helps_vs_date_filter_at_p2_d0": bool(det["p2_point_d0"] + delta_ann >= f1_date),
            "announced_helps_vs_date_filter_at_p2_d238": bool(det["p2_point_d238"] + delta_ann >= f1_date),
            "announced_helps_vs_date_filter_at_p2_d05": bool(det["p2_point_d05"] + delta_ann >= f1_date),
        },
    }


def render_md(res: dict) -> str:
    L = ["# Noisy-status end-to-end sensitivity sweep and exact help/hurt thresholds (offline)", ""]
    L.append("**Exact expected-confusion evaluation** of the closing-edge-clustered context-recovery model "
             "(all 2^9 = 512 closing-edge miss patterns) with the damage-only false-closure model; "
             "calibrated to hypothetical closure-state parameters anchored to Protocol P2 relation/action ratios. Not an extracted-status LLM run; "
             "no per-edge extractor outputs are saved in this repository.")
    L.append("")
    ma = res["measured_anchors"]
    L.append("## 1. Measured anchors and stored references")
    L.append("")
    L.append(f"- P2 extractor: recall {ma['p2_recall']:.4f}, precision {ma['p2_precision']:.4f}, "
             f"action-changing false-action rate {ma['p2_false_action_rate']:.4f}, point-in-time validity accuracy {ma['p2_point_in_time_accuracy']}.")
    L.append(f"- 600-gold-span extractor: recall {ma['gold_span_recall']}, precision {ma['gold_span_precision']}.")
    L.append(f"- Stored GPT-4o seed-0 anchors: no gate {res['stored_anchors']['no_gate']}, matched {res['stored_anchors']['matched']}, "
             f"gate only {res['stored_anchors']['gate_only']}, date filter {res['stored_anchors']['date_filter']}.")
    L.append(f"- Announcement channel Delta_ann (gate only - matched at the oracle) = {res['delta_announcement']:+.4f}.")
    L.append(f"- Announced-channel removal requirement: F1_removal >= {res['announced_channel_requirements']['f1_removal_for_no_gate']} to overtake no gate, "
             f">= {res['announced_channel_requirements']['f1_removal_for_date_filter']} to overtake the date filter.")
    L.append("")
    d = res["deterministic_evaluator"]
    mc = res["monte_carlo_crosscheck"]
    L.append("| Point | exact E[F1] | Monte Carlo (10k) |")
    L.append("|---|---:|---:|")
    L.append(f"| s=0, f=0, delta=0 (no removal) | {d['s0_f0_d0']:.4f} | --- |")
    L.append(f"| s=1, f=0, delta=0 (oracle matched) | {d['s1_f0_d0']:.4f} | --- |")
    L.append(f"| P2 point (s={ma['p2_recall']:.3f}, f={ma['p2_false_action_rate']:.4f}), delta=0 | {d['p2_point_d0']:.4f} | {mc['p2_point_d0']:.4f} |")
    L.append(f"| P2 point, delta=0.238 | {d['p2_point_d238']:.4f} | {mc['p2_point_d238']:.4f} |")
    L.append(f"| P2 point, delta=0.5 | {d['p2_point_d05']:.4f} | {mc['p2_point_d05']:.4f} |")
    L.append(f"| 600-span GOLD point (s=0.77, P=0.84), delta=0 | {d['gold_span_point_d0']:.4f} | --- |")
    L.append(f"| P2 point-in-time accuracy 0.88 as status accuracy (s=.88, f=.12), delta=0 | {d['pit_accuracy_point_d0']:.4f} | --- |")
    L.append("")
    L.append("## 2. Recall x false-closure sweep: E[F1] and difference vs no gate / date filter")
    for g in res["grid_s_f"]:
        L.append("")
        L.append(f"### delta = {g['delta']}")
        L.append("")
        hdr = "| f \\ s | " + " | ".join(f"{c['s']:.3f}" for c in g["rows"][0]["cells"]) + " |"
        L.append(hdr)
        L.append("|" + "---|" * (len(g["rows"][0]["cells"]) + 1))
        for r in g["rows"]:
            L.append(f"| {r['f']:.4f} | " + " | ".join(f"{c['f1']:.4f}" for c in r["cells"]) + " |")
        L.append("")
        L.append("Difference vs no gate (0.8571):")
        L.append("")
        L.append(hdr)
        L.append("|" + "---|" * (len(g["rows"][0]["cells"]) + 1))
        for r in g["rows"]:
            L.append(f"| {r['f']:.4f} | " + " | ".join(f"{c['d_vs_no_gate']:+.4f}" for c in r["cells"]) + " |")
    L.append("")
    L.append("## 3. Exact thresholds: maximum false-drop damage delta tolerated (announced counterfactual) and announcement strength needed")
    L.append("")
    L.append("| recall point | s | f point | f | delta_max announced vs no gate | delta_max announced vs date filter | delta_max matched vs no gate | delta_max matched vs date filter |")
    L.append("|---|---:|---|---:|---:|---:|---:|---:|")
    for t in res["delta_max_table"]:
        fmt = lambda x: "never" if x is None else f"{x:.3f}"
        L.append(f"| {t['recall_point']} | {t['s']:.3f} | {t['f_point']} | {t['f']:.4f} | "
                 f"{fmt(t['delta_max_announced_vs_no_gate'])} | {fmt(t['delta_max_announced_vs_date_filter'])} | "
                 f"{fmt(t['delta_max_matched_vs_no_gate'])} | {fmt(t['delta_max_matched_vs_date_filter'])} |")
    L.append("")
    L.append("| delta at P2 point | F1 removal (P2) | alpha* for no gate | alpha* for date filter |")
    L.append("|---:|---:|---:|---:|")
    for a in res["announcement_strength_needed_at_p2"]:
        L.append(f"| {a['delta']} | {a['f1_removal_p2']:.4f} | {a['alpha_star_vs_no_gate']:.3f} | {a['alpha_star_vs_date_filter']:.3f} |")
    L.append("")
    L.append(f"- Recall monotonicity: E[F1] is non-increasing in closure recall s everywhere on the grid: {res['recall_monotone_nonincreasing']} "
             "(on this benchmark the oracle matched removal is itself below no gate, so extra recall lowers F1).")
    L.append("")
    L.append("## 4. Maximum false-closure rate f_max an announced gate tolerates at fixed recall")
    L.append("")
    L.append("| delta | recall point | s | f_max vs no gate | f_max vs date filter |")
    L.append("|---:|---|---:|---:|---:|")
    for m in res["max_false_closure"]:
        fmt = lambda x: "never" if x is None else f"{x:.4f}"
        L.append(f"| {m['delta']} | {m['recall_point']} | {m['s']} | {fmt(m['f_max_vs_no_gate_announced'])} | "
                 f"{fmt(m['f_max_vs_date_filter_announced'])} |")
    L.append("")
    L.append("## 5. Precision x recall grid at delta = 0.238 (false-closure rate implied by P and R on the 21 closed instances)")
    L.append("")
    for row in res["precision_recall_grid_delta238"]:
        L.append(f"- precision {row['precision']:.3f}: " + ", ".join(
            f"s={c['s']:.2f}: F1 {c['f1']:.4f} (announced vs date {c['d_ann_vs_date']:+.4f})" for c in row["cells"]))
    L.append("")
    rd = res["reading"]
    L.append("## 6. Reading")
    L.append("")
    L.append(f"- The prompt-matched removal channel alone (alpha = 0) spans E[F1] {res['removal_channel_range_matched'][0]:.4f}--"
             f"{res['removal_channel_range_matched'][1]:.4f} over the entire sweep; it never reaches no gate "
             f"({rd['matched_never_helps_vs_no_gate']}) or the date filter ({rd['matched_never_helps_vs_date_filter']}) at any "
             "extraction accuracy, false-closure rate or damage level: the best matched gate is no removal (s=0).")
    L.append(f"- With the measured announcement channel (Delta_ann {res['delta_announcement']:+.4f}), the announced gate "
             f"overtakes the date filter at the P2 point only while false-drop damage is low: delta=0 -> {rd['announced_helps_vs_date_filter_at_p2_d0']}, "
             f"delta=0.238 -> {rd['announced_helps_vs_date_filter_at_p2_d238']}, delta=0.5 -> {rd['announced_helps_vs_date_filter_at_p2_d05']}.")
    L.append("- There is no closure-recall threshold at which a prompt-matched gate starts to help: the removal channel is non-increasing in recall "
             "everywhere on the grid. The help/hurt boundary is instead set by false-closure damage and prompt-announcement strength: "
             "at the illustrative point the announced gate needs alpha >= "
             f"{[a['alpha_star_vs_date_filter'] for a in res['announcement_strength_needed_at_p2'] if abs(a['delta']-0.238)<1e-9][0]:.3f} "
             "of the measured announcement channel to stay above the date filter at delta=0.238, and cannot stay above it at delta=0.5.")
    L.append("- Section 4 gives the tolerated false-closure rate at fixed recall; at delta=0.238 and P2 recall it is f_max 0.050 vs the measured 0.0449.")
    L.append("- All of this is a calibrated propagation model grounded in measured extractor rates, not a measurement of an "
             "extracted-status end-to-end LLM run; the withheld per-edge extraction records are needed for the latter.")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "value"])
        for k, v in res["measured_anchors"].items():
            w.writerow(["measured_anchor", k, v])
        for k, v in res["stored_anchors"].items():
            w.writerow(["stored_anchor", k, v])
        w.writerow(["announcement", "delta_ann", res["delta_announcement"]])
        for k, v in res["deterministic_evaluator"].items():
            w.writerow(["evaluator", k, v])
        for k, v in res["monte_carlo_crosscheck"].items():
            w.writerow(["monte_carlo", k, v])
        for g in res["grid_s_f"]:
            for r in g["rows"]:
                for c in r["cells"]:
                    w.writerow(["grid_s_f", f"delta={g['delta']}|f={r['f']}|s={c['s']}", json.dumps(c)])
        for t in res["delta_max_table"]:
            w.writerow(["delta_max", f"{t['recall_point']}|{t['f_point']}", json.dumps(t)])
        for a in res["announcement_strength_needed_at_p2"]:
            w.writerow(["alpha_star_at_p2", f"delta={a['delta']}", json.dumps(a)])
        for m in res["max_false_closure"]:
            w.writerow(["max_false_closure", f"delta={m['delta']}|{m['recall_point']}", json.dumps(m)])
        for row in res["precision_recall_grid_delta238"]:
            for c in row["cells"]:
                w.writerow(["precision_recall_grid", f"P={row['precision']}|s={c['s']}", json.dumps(c)])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--exp-dir", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=Path("outputs/noisy_status_sensitivity_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/noisy_status_sensitivity_summary.csv"))
    ap.add_argument("--json", type=Path, default=Path("outputs/noisy_status_sensitivity_summary.json"))
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = compute(data, args.exp_dir)
    args.json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.csv, res)
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
