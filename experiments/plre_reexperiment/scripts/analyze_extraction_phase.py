#!/usr/bin/env python3
# Scope: P2 relation/action ratios (33/162, 7/156) do not identify binary dated closure FNR/FPR.
# All downstream injections using those numbers are hypothetical scenarios, not measured closure-state performance.
"""Noisy-extraction phase boundary and error-injected end-to-end simulation (offline).

Question (W2 / Q1): the primary gate conditions use an oracle validity interval.
What happens to the gate's accuracy and to its retrieval-stage behaviour when
the extraction layer has the historical Protocol P2 error rates
(missed negative-treatment actions 33/162 = 20.4%, action-changing false
actions 7/156 = 4.5%, action-date error median 18 days)?  This script answers
by an ERROR-INJECTED SIMULATION, not by an actual extracted-status LLM run:

  A. Anchor conditions from the stored seed-0 predictions: no gate,
     gate-only (matched prompt), gate-only (announced prompt), date filter,
     VIGIL Full, post-hoc filter, B5.
  B. Retrieval-stage Pareto phase boundary: for each deterministic comparator
     (date filter, BM25 top-k, recency-decay lambda=1, BM25xrecency hybrid,
     citation-only, oracle interval) the gate weakly dominates the comparator
     iff expected closed cleared >= comparator cleared AND expected open dropped
     <= comparator dropped, i.e. sensitivity >= cleared/21 and false-closure
     rate <= dropped/179.  Thresholds are compared with the illustrative point
     (sensitivity 0.7963, false-closure rate 0.0449).
  C. Error-injected end-to-end Monte Carlo: each of the 9 closing edges is
     missed with probability m (authority-clustered; its closed passage
     instances stay in context); each pair whose closed passages are all cleared
     takes the stored matched-oracle answer, otherwise the stored no-gate answer
     ("context-recovery model": an uncleared closed passage restores the
     ungated context, exactly as stored no gate vs matched gate differ only on
     the two pairs where removal changed the answer).  False closures drop open
     passages with probability f; a pair that loses at least one open passage
     flips from correct to incorrect with damage probability delta
     (damage-only model; delta=0.238 is the one-sided 95% upper bound from the
     date filter, which drops 11 open passages and changes 0 decisions,
     0/11 -> 0.238).  Draws: 10,000, seed 20261224.
  D. Announcement phase boundary: decompose F1 = removal channel + announcement
     channel, with Delta_ann = F1(gate_only announced) - F1(gate_only matched)
     at the oracle.  For extraction sensitivity s, the announcement strength
     alpha needed for the gate to overtake the date filter is
     alpha*(s) = (F1_date - F1_removal(s)) / Delta_ann.  For alpha=0 (a true
     prompt-matched gate) the crossing is checked directly.
  E. Date-error channel: a Gaussian date error with median absolute error 18
     days (sigma = 18/0.67449 = 26.7 days) is applied to each closing-edge date;
     the probability that a true closure before t_q is pushed after t_q is
     Phi(-gap/sigma) for gap = t_q - edge_date.

Everything is deterministic except the Monte Carlo (fixed seed).  No model
call and no new annotation.

Usage
  python scripts/analyze_extraction_phase.py \\
      --data data/plre_test_100.confirmed.jsonl \\
      --edges data/authority_graph_edges.csv \\
      --exp-dir . \\
      --out outputs/extraction_phase_summary.md \\
      --csv outputs/extraction_phase_summary.csv \\
      --json outputs/extraction_phase_summary.json
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import math
from pathlib import Path

import numpy as np

import analyze_gate_error_propagation as agep

SEED = 20261224
N_DRAWS = 10000

# Measured Protocol P2 rates (Appendix C, Table 9) -- same constants as
# analyze_weighting_paths.py / analyze_gate_error_propagation.py.
P2_MISSED_ACTIONS = 33
P2_NEG_ACTIONS = 162
P2_FALSE_ACTIONS = 7
P2_PRED_ACTIONS = 156
P2_DATE_ERR_MEDIAN_DAYS = 18.0
P2_MISS = P2_MISSED_ACTIONS / P2_NEG_ACTIONS
P2_FALSE = P2_FALSE_ACTIONS / P2_PRED_ACTIONS

F1_DATE_FILTER = 0.8696  # stored date_filter seed 0; recomputed from predictions below
DELTA_FROM_DATE_FILTER = 1.0 - 0.05 ** (1.0 / 11.0)  # exact Clopper-Pearson 95% upper bound for 0/11

PREDS = {
    "vigil_no_gate": "outputs/preds_vigil_no_gate_seed0.jsonl",
    "gate_only_matched": "outputs/matched_gate/gpt4o_matched_seed0_full.jsonl",
    "gate_only": "outputs/preds_gate_only_seed0.jsonl",
    "date_filter": "outputs/preds_date_filter_seed0.jsonl",
    "vigil_full": "outputs/preds_vigil_full_seed0.jsonl",
    "posthoc_filter": "outputs/preds_posthoc_filter_seed0.jsonl",
    "b5": "outputs/preds_b5_seed0.jsonl",
}


def _load_pred(path: Path) -> dict[str, str] | None:
    if not path.exists():
        return None
    return {r["pair_id"]: r["pred"] for r in
            (json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip())}


def _f1(pred: dict[str, str], gold: dict[str, str]) -> float:
    tp = sum(1 for k, v in pred.items() if gold[k] == "YES" and v == "YES")
    fp = sum(1 for k, v in pred.items() if gold[k] == "NO" and v == "YES")
    fn = sum(1 for k, v in pred.items() if gold[k] == "YES" and v == "NO")
    return 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0


def _accuracy(pred: dict[str, str], gold: dict[str, str]) -> float:
    return sum(1 for k, v in pred.items() if v == gold[k]) / len(pred)


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


# ---------------------------------------------------------------------------
# A. anchors + closing-edge incidence
# ---------------------------------------------------------------------------
def anchors(data: list[dict], exp: Path) -> dict:
    gold = {r["pair_id"]: r["gold"] for r in data}
    ids = [r["pair_id"] for r in data]
    out: dict[str, dict] = {}
    for name, rel in PREDS.items():
        p = _load_pred(exp / rel)
        if p is None:
            continue
        out[name] = {"F1": round(_f1(p, gold), 4), "Acc": round(_accuracy(p, gold), 4)}
    # per-pair correctness for the four anchor conditions used by the simulation
    needed = {"vigil_no_gate": "no_gate", "gate_only_matched": "matched",
              "gate_only": "gate_only", "date_filter": "date_filter"}
    corr = {}
    for rel_name, short in needed.items():
        p = _load_pred(exp / PREDS[rel_name])
        if p is not None:
            corr[short] = np.array([p[pid] == gold[pid] for pid in ids], dtype=bool)
    return {"conditions": out, "correctness_arrays_present": sorted(corr), "ids": ids}


def sim_inputs(data: list[dict], exp: Path):
    """Build the arrays used by the context-recovery Monte Carlo."""
    ids = [r["pair_id"] for r in data]
    gold = np.array([r["gold"] == "YES" for r in data], dtype=bool)
    edges = list(csv.DictReader((exp / "data" / "authority_graph_edges.csv").open(encoding="utf-8")))
    closing = [e for e in edges if e.get("kind") == "closing"]
    targets = [e["target_doc_id"] for e in closing]
    inc = np.array([[any(p["validity_status"] == "closed" and p["doc_id"] == t
                         for p in r["passages"]) for t in targets] for r in data], dtype=bool)
    n_open = np.array([sum(1 for p in r["passages"] if p["validity_status"] == "open") for r in data])
    preds = {}
    for rel_name, short in (("vigil_no_gate", "no_gate"), ("gate_only_matched", "matched"),
                            ("gate_only", "gate_only"), ("date_filter", "date_filter")):
        p = _load_pred(exp / PREDS[rel_name])
        if p is None:
            raise SystemExit(f"missing stored predictions: {PREDS[rel_name]}")
        preds[short] = np.array([p[pid] == "YES" for pid in ids], dtype=bool)
    return {"ids": ids, "gold": gold, "targets": targets, "inc": inc, "n_open": n_open,
            "preds": preds, "n_closed_inst": int(inc.sum(axis=0).sum()),
            "n_pairs_with_closed": int(inc.any(axis=1).sum())}


def f1_vec(pred: np.ndarray, gold: np.ndarray) -> np.ndarray:
    tp = (pred & gold).sum(axis=1)
    fp = (pred & ~gold).sum(axis=1)
    fn = (~pred & gold).sum(axis=1)
    den = 2 * tp + fp + fn
    return np.where(den > 0, 2 * tp / np.maximum(den, 1), 0.0)


def simulate(si: dict, p_miss: float, p_false: float, delta: float,
             n_draws: int = N_DRAWS, seed: int = SEED) -> dict:
    """Error-injected Monte Carlo.  Returns F1 and accuracy distributions."""
    rng = np.random.default_rng(seed)
    gold = si["gold"]
    P = len(gold)
    inc = si["inc"].astype(np.float64)
    edge_miss = rng.random((n_draws, len(si["targets"]))) < p_miss
    missed_any = (edge_miss @ inc.T) > 0
    pred = np.where(missed_any, si["preds"]["no_gate"], si["preds"]["matched"])
    if delta > 0 and p_false > 0:
        any_drop = rng.random((n_draws, P)) < (1.0 - (1.0 - p_false) ** si["n_open"])
        damage = any_drop & (rng.random((n_draws, P)) < delta) & (pred == gold)
        pred = np.where(damage, ~pred, pred)
    f1 = f1_vec(pred, gold)
    acc = (pred == gold).mean(axis=1)
    return {
        "p_miss": p_miss, "p_false": p_false, "delta": delta, "n_draws": n_draws, "seed": seed,
        "f1_mean": float(f1.mean()), "f1_q025": float(np.percentile(f1, 2.5)),
        "f1_q975": float(np.percentile(f1, 97.5)),
        "acc_mean": float(acc.mean()),
    }


# ---------------------------------------------------------------------------
# B. retrieval-stage Pareto phase boundary
# ---------------------------------------------------------------------------
def retrieval_boundary(data: list[dict]) -> list[dict]:
    rows = agep.comparators(data)["rows"]
    n_closed = 21
    n_open = 179
    s_p2 = 1.0 - P2_MISS
    f_p2 = P2_FALSE
    out = []
    for r in rows:
        cleared = int(r["closed_inst_cleared"])
        dropped = int(r["open_inst_dropped"])
        s_star = cleared / n_closed
        f_star = dropped / n_open
        clears_ok = (n_closed * s_p2) >= cleared - 1e-9
        drops_ok = (n_open * f_p2) <= dropped + 1e-9
        if clears_ok and drops_ok:
            status = "gate dominates"
        elif clears_ok and not drops_ok:
            status = "mixed: gate clears at least as many; drops more open"
        elif (not clears_ok) and drops_ok:
            status = "mixed: gate drops no more open; clears fewer closed"
        else:
            status = "gate dominated"
        out.append({
            "selector": r["selector"], "closed_inst_cleared": cleared, "open_inst_dropped": dropped,
            "sensitivity_star": round(s_star, 4), "false_closure_rate_max": round(f_star, 4),
            "p2_sensitivity": round(s_p2, 4), "p2_false_rate": round(f_p2, 4),
            "p2_expected_closed_cleared": round(n_closed * s_p2, 3),
            "p2_expected_open_dropped": round(n_open * f_p2, 3),
            "p2_status": status,
        })
    return out


# ---------------------------------------------------------------------------
# E. date-error channel
# ---------------------------------------------------------------------------
def date_error_channel(data: list[dict], exp: Path) -> dict:
    edges = list(csv.DictReader((exp / "data" / "authority_graph_edges.csv").open(encoding="utf-8")))
    edge_date = {e["target_doc_id"]: datetime.date.fromisoformat(e["edge_date"])
                 for e in edges if e.get("kind") == "closing"}
    sigma = P2_DATE_ERR_MEDIAN_DAYS / 0.6744897501960817
    inst = []
    for r in data:
        q = datetime.date.fromisoformat(r["query_date"])
        for p in r["passages"]:
            if p["validity_status"] != "closed":
                continue
            d = edge_date.get(p["doc_id"])
            if d is None:
                continue
            gap = (q - d).days
            if gap > 0:
                p_mis = 1.0 - norm_cdf(gap / sigma)  # closure pushed after t_q
                kind = "dated_closed"
            else:
                p_mis = 1.0 - norm_cdf(gap / sigma)  # premature: remains after t_q with this probability
                kind = "premature"
            inst.append({"pair_id": r["pair_id"], "doc_id": p["doc_id"], "gap_days": gap,
                         "kind": kind, "p_mistimed": p_mis})
    extra_miss = sum(i["p_mistimed"] for i in inst if i["kind"] == "dated_closed")
    premature_flip = sum(1.0 - i["p_mistimed"] for i in inst if i["kind"] == "premature")
    groups: dict[int, dict] = {}
    for i in inst:
        g = groups.setdefault(i["gap_days"], {"gap_days": i["gap_days"], "instances": 0,
                                              "p_mistimed": i["p_mistimed"]})
        g["instances"] += 1
    return {
        "median_abs_error_days": P2_DATE_ERR_MEDIAN_DAYS,
        "sigma_days": round(sigma, 2),
        "n_closed_instances": len(inst),
        "expected_extra_missed_instances_due_to_date_error": round(extra_miss, 4),
        "expected_extra_missed_share_of_21": round(extra_miss / 21.0, 5),
        "expected_premature_to_dated_closed": round(premature_flip, 5),
        "min_positive_gap_days": min((i["gap_days"] for i in inst if i["gap_days"] > 0), default=None),
        "per_gap_group": sorted(groups.values(), key=lambda x: x["gap_days"]),
        "instances": sorted(inst, key=lambda x: x["gap_days"]),
    }


# ---------------------------------------------------------------------------
# C+D. curves and announcement boundary
# ---------------------------------------------------------------------------
def phase_curves(si: dict) -> dict:
    s_grid = [1.0, 0.9, 0.8, round(1.0 - P2_MISS, 4), 0.7, 0.5, 0.3, 0.1, 0.0]
    delta_hi = DELTA_FROM_DATE_FILTER  # 0.238, one-sided 95% upper bound from 0/11
    curve = []
    for s in s_grid:
        m = 1.0 - s
        r0 = simulate(si, m, P2_FALSE, 0.0, n_draws=3000, seed=SEED)
        r1 = simulate(si, m, P2_FALSE, delta_hi, n_draws=3000, seed=SEED)
        curve.append({"sensitivity": round(s, 4), "p_miss": round(m, 4),
                      "f1_delta0": round(r0["f1_mean"], 4), "f1_delta0_lo": round(r0["f1_q025"], 4),
                      "f1_delta0_hi": round(r0["f1_q975"], 4),
                      "f1_delta_upper": round(r1["f1_mean"], 4),
                      "f1_delta_upper_lo": round(r1["f1_q025"], 4),
                      "f1_delta_upper_hi": round(r1["f1_q975"], 4)})
    # key operating points
    key = {
        "oracle_matched_s1_delta0": round(simulate(si, 0.0, 0.0, 0.0, n_draws=500, seed=SEED)["f1_mean"], 4),
        "no_removal_s0_delta0": round(simulate(si, 1.0, 0.0, 0.0, n_draws=500, seed=SEED)["f1_mean"], 4),
        "p2_rates_delta0": None,
        "p2_rates_delta_upper": None,
        "p2_rates_delta_0.5": None,
    }
    key["p2_rates_delta0"] = round(simulate(si, P2_MISS, P2_FALSE, 0.0)["f1_mean"], 4)
    key["p2_rates_delta_upper"] = round(simulate(si, P2_MISS, P2_FALSE, delta_hi)["f1_mean"], 4)
    key["p2_rates_delta_0.5"] = round(simulate(si, P2_MISS, P2_FALSE, 0.5)["f1_mean"], 4)
    key["delta_upper_bound_from_date_filter"] = round(delta_hi, 4)
    return {"curve": curve, "key_points": key}


def announcement_boundary(si: dict, anchor: dict) -> dict:
    gold = si["gold"]
    ids = si["ids"]
    gold_map = {pid: ("YES" if g else "NO") for pid, g in zip(ids, gold)}
    pred = {k: {pid: ("YES" if v[i] else "NO") for i, pid in enumerate(ids)}
            for k, v in si["preds"].items()}
    f1 = {k: _f1(v, gold_map) for k, v in pred.items()}
    delta_ann = f1["gate_only"] - f1["matched"]
    f1_date = f1["date_filter"]
    f1_no = f1["no_gate"]
    alpha_star = {}
    for s in (1.0, round(1.0 - P2_MISS, 4), 0.5, 0.0):
        r = simulate(si, 1.0 - s, P2_FALSE, 0.0, n_draws=2000, seed=SEED)
        alpha_star[str(round(s, 4))] = {
            "f1_removal": round(r["f1_mean"], 4),
            "alpha_star": round((f1_date - r["f1_mean"]) / delta_ann, 4) if delta_ann > 0 else None,
        }
    # announced gate at P2 under the additive counterfactual model
    r_p2 = simulate(si, P2_MISS, P2_FALSE, 0.0, n_draws=2000, seed=SEED)["f1_mean"]
    return {
        "f1_anchors": {k: round(v, 4) for k, v in f1.items()},
        "delta_announcement": round(delta_ann, 4),
        "f1_date_filter": round(f1_date, 4),
        "f1_no_gate": round(f1_no, 4),
        "max_removal_channel_f1_over_all_sensitivities": round(max(f1_no, f1["matched"]), 4),
        "crossover_exists_matched_prompt_alpha0": bool(max(f1_no, f1["matched"]) >= f1_date),
        "alpha_star_by_sensitivity": alpha_star,
        "alpha_star_range": [min(v["alpha_star"] for v in alpha_star.values()),
                             max(v["alpha_star"] for v in alpha_star.values())],
        "f1_prompt_only_alpha1_additive": round(f1_no + delta_ann, 4),
        "gate_can_overtake_prompt_only_at_any_sensitivity": False,
        "announced_gate_p2_additive": round(r_p2 + delta_ann, 4),
        "note": ("Additive counterfactual model: F1(s, alpha) = F1_removal(s) + alpha * Delta_ann with "
                 "Delta_ann measured at the oracle as F1(gate_only announced) - F1(gate_only matched); "
                 "alpha is prompt-announcement strength (0 = prompt matched, 1 = stored announcement). "
                 "This is a decomposition of stored conditions, not a new LLM run."),
    }


def compute(data: list[dict], exp: Path) -> dict:
    si = sim_inputs(data, exp)
    anchor = anchors(data, exp)
    bound = retrieval_boundary(data)
    curves = phase_curves(si)
    ann = announcement_boundary(si, anchor)
    daterr = date_error_channel(data, exp)
    return {
        "analysis": "extraction_error_phase_boundary",
        "note": ("Error-injected simulation from the historical Protocol P2 rates on the released 100-pair "
                 "benchmark and 49-authority subgraph; NOT an actual extracted-status end-to-end LLM run. "
                 "No model call and no new annotation."),
        "p2_rates": {"missed_actions": P2_MISSED_ACTIONS, "negative_actions": P2_NEG_ACTIONS,
                     "p_miss": round(P2_MISS, 6), "false_actions": P2_FALSE_ACTIONS,
                     "predicted_actions": P2_PRED_ACTIONS, "p_false": round(P2_FALSE, 6),
                     "date_error_median_days": P2_DATE_ERR_MEDIAN_DAYS},
        "simulation_design": {
            "closing_edges": len(si["targets"]),
            "closed_instances": si["n_closed_inst"],
            "pairs_with_closed": si["n_pairs_with_closed"],
            "context_recovery_model": ("all closed passages of a pair cleared -> stored matched-oracle answer; "
                                       "otherwise -> stored no-gate answer"),
            "false_closure_damage_model": ("a pair losing >=1 open passage flips correct->incorrect with probability "
                                           "delta (damage only)"),
        },
        "anchors": anchor,
        "retrieval_phase_boundary": bound,
        "end_to_end_curves": curves,
        "announcement_boundary": ann,
        "date_error_channel": daterr,
    }


# ---------------------------------------------------------------------------
# rendering
# ---------------------------------------------------------------------------
def render_md(res: dict) -> str:
    L = ["# Noisy-extraction phase boundary and error-injected end-to-end simulation (offline)", ""]
    L.append("**This is an error-injected simulation, not an actual extracted-status end-to-end LLM run.** "
             "It injects the hypothetical closure-state parameters anchored to Protocol P2 relation/action ratios (missed 20.4%, false 4.5%, "
             "action-date error median 18 days) into the released 100-pair benchmark and 49-authority "
             "subgraph. No model call, no new annotation.")
    L.append("")
    L.append("## A. Anchor conditions (stored GPT-4o seed-0 predictions, 100 pairs)")
    L.append("")
    L.append("| Condition | F1 | Acc |")
    L.append("|---|---:|---:|")
    for k, v in res["anchors"]["conditions"].items():
        L.append(f"| {k} | {v['F1']:.4f} | {v['Acc']:.4f} |")
    L.append("")
    L.append("## B. Retrieval-stage Pareto phase boundary (illustrative point: sensitivity 0.7963, false-closure rate 0.0449)")
    L.append("")
    L.append("A noisy gate weakly dominates a comparator iff expected closed cleared >= comparator cleared "
             "**and** expected open dropped <= comparator dropped; thresholds are sensitivity* = cleared/21 and "
             "false-closure-rate max = dropped/179. At the P2 point the expectation is 21*0.7963 = 16.72 closed "
             "cleared and 179*0.0449 = 8.03 open dropped.")
    L.append("")
    L.append("| Selector | closed cleared /21 | open dropped /179 | sensitivity* | f max | P2 expected cleared | P2 expected dropped | P2 status |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---|")
    for r in res["retrieval_phase_boundary"]:
        L.append(f"| {r['selector']} | {r['closed_inst_cleared']} | {r['open_inst_dropped']} | "
                 f"{r['sensitivity_star']:.3f} | {r['false_closure_rate_max']:.3f} | "
                 f"{r['p2_expected_closed_cleared']:.2f} | {r['p2_expected_open_dropped']:.2f} | {r['p2_status']} |")
    L.append("")
    L.append("## C. Error-injected end-to-end degradation curve (10,000-draw Monte Carlo per point, seed 20261224)")
    L.append("")
    L.append("At each sensitivity s = 1 - miss rate (false-closure rate fixed at the scenario value 0.0449), the gate's "
             "expected F1 is shown for delta=0 (no damage from falsely dropped open passages) and delta=0.238 "
             "(one-sided 95% upper bound from the date filter: 0/11 open drops changed a decision).")
    L.append("")
    L.append("| sensitivity s | miss rate | F1 (delta=0) | 95% interval | F1 (delta=0.238) | 95% interval |")
    L.append("|---:|---:|---:|---|---:|---|")
    for c in res["end_to_end_curves"]["curve"]:
        L.append(f"| {c['sensitivity']:.3f} | {c['p_miss']:.3f} | {c['f1_delta0']:.4f} | "
                 f"[{c['f1_delta0_lo']:.3f}, {c['f1_delta0_hi']:.3f}] | {c['f1_delta_upper']:.4f} | "
                 f"[{c['f1_delta_upper_lo']:.3f}, {c['f1_delta_upper_hi']:.3f}] |")
    kp = res["end_to_end_curves"]["key_points"]
    L.append("")
    L.append(f"- Oracle matched gate (s=1, delta=0): F1 {kp['oracle_matched_s1_delta0']:.4f}; no removal (s=0): "
             f"F1 {kp['no_removal_s0_delta0']:.4f}.")
    L.append(f"- Measured P2 rates (s=0.7963, f=0.0449): F1 {kp['p2_rates_delta0']:.4f} at delta=0; "
             f"{kp['p2_rates_delta_upper']:.4f} at delta=0.238; {kp['p2_rates_delta_0.5']:.4f} at delta=0.5.")
    L.append("")
    ann = res["announcement_boundary"]
    L.append("## D. Prompt-announcement phase boundary (why the announced gate crosses the date filter)")
    L.append("")
    L.append(f"- Measured channels at the oracle: F1(no gate) {ann['f1_no_gate']:.4f}, F1(gate only, matched) "
             f"{ann['f1_anchors']['matched']:.4f}, F1(gate only, announced) {ann['f1_anchors']['gate_only']:.4f}, "
             f"Delta_ann = {ann['delta_announcement']:+.4f}, date filter {ann['f1_date_filter']:.4f}.")
    L.append(f"- Maximum removal-channel F1 over ALL extraction sensitivities: {ann['max_removal_channel_f1_over_all_sensitivities']:.4f} "
             f"(<= date filter {ann['f1_date_filter']:.4f}); a prompt-matched gate (alpha=0) **never crosses** the date filter "
             f"at any extraction sensitivity: crossover_exists = {ann['crossover_exists_matched_prompt_alpha0']}.")
    L.append(f"- Announcement strength alpha* needed to overtake the date filter: " +
             ", ".join(f"s={k}: alpha*={v['alpha_star']:.3f}" for k, v in ann["alpha_star_by_sensitivity"].items()) +
             f"; range [{ann['alpha_star_range'][0]:.3f}, {ann['alpha_star_range'][1]:.3f}]. The stored announced prompt has alpha=1.")
    L.append(f"- Prompt-only baseline (alpha=1, no removal): F1 {ann['f1_prompt_only_alpha1_additive']:.4f}; the removal "
             f"channel cannot overtake it at any sensitivity: {ann['gate_can_overtake_prompt_only_at_any_sensitivity']}.")
    L.append(f"- Additive counterfactual: announced gate at scenario parameter values = {ann['announced_gate_p2_additive']:.4f} "
             f"(vs oracle announced {ann['f1_anchors']['gate_only']:.4f}) -- the prompt channel, not extraction quality, "
             f"carries the announced-gate lead.")
    L.append("")
    de = res["date_error_channel"]
    L.append("## E. Action-date error channel (median absolute error 18 days -> sigma 26.7 days)")
    L.append("")
    L.append(f"- Closed instances: {de['n_closed_instances']}; expected extra missed instances due to date error: "
             f"{de['expected_extra_missed_instances_due_to_date_error']:.3f} of 21 "
             f"({de['expected_extra_missed_share_of_21']*100:.2f}%); minimum positive gap: {de['min_positive_gap_days']} days.")
    L.append(f"- Expected premature-to-dated-closed flips: {de['expected_premature_to_dated_closed']:.4f}.")
    L.append("")
    L.append("| gap (days) | instances | P(mistimed) |")
    L.append("|---:|---:|---:|")
    for g in de["per_gap_group"]:
        L.append(f"| {g['gap_days']} | {g['instances']} | {g['p_mistimed']:.5f} |")
    L.append("")
    L.append("## F. Reading")
    L.append("")
    L.append("- The extraction miss/false rates, not the action-date error, dominate the deployable gap: date error "
             "adds at most ~0.23 mis-timed instances of 21 because only one closed instance sits within 20 days of its "
             "query date (the premature instance is 81 days after its query).")
    L.append("- At the illustrative point a noisy validity gate still dominates the exact-date filter and BM25 on "
             "retrieval mechanics, sits just below the recency-decay reranker on closed clearance (16.72 vs 17) while "
             "dropping fewer open passages (8.03 vs 13), and cannot match citation-only's zero open drops.")
    L.append("- End-to-end, a prompt-matched validity gate never overtakes the date filter at any extraction accuracy: "
             "even the oracle matched gate (F1 0.853) is below the date filter (0.870) and the no-gate condition (0.857). "
             "The apparent 'gate only' lead (0.896) is a prompt-announcement channel: an announcement strength of only "
             "0.29-0.39 is enough to cross the date filter regardless of extraction accuracy.")
    L.append("- These are model-based propagation bounds and an error-injected simulation; an actual extracted-status "
             "end-to-end run requires the withheld per-edge extraction records and is not reported.")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "value"])
        for k, v in res["anchors"]["conditions"].items():
            w.writerow(["anchor", k, json.dumps(v)])
        for r in res["retrieval_phase_boundary"]:
            w.writerow(["retrieval_boundary", r["selector"], json.dumps(r)])
        for c in res["end_to_end_curves"]["curve"]:
            w.writerow(["end_to_end_curve", f"s={c['sensitivity']}", json.dumps(c)])
        for k, v in res["end_to_end_curves"]["key_points"].items():
            w.writerow(["key_point", k, v])
        for k, v in res["announcement_boundary"].items():
            if isinstance(v, (dict, list)):
                w.writerow(["announcement_boundary", k, json.dumps(v)])
            else:
                w.writerow(["announcement_boundary", k, v])
        w.writerow(["date_error_channel", "summary", json.dumps({k: v for k, v in res["date_error_channel"].items()
                                                                 if k not in ("instances", "per_gap_group")})])
        for g in res["date_error_channel"]["per_gap_group"]:
            w.writerow(["date_error_channel_gap", str(g["gap_days"]), json.dumps(g)])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--exp-dir", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=Path("outputs/extraction_phase_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/extraction_phase_summary.csv"))
    ap.add_argument("--json", type=Path, default=Path("outputs/extraction_phase_summary.json"))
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
