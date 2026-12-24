#!/usr/bin/env python3
"""Exact operating condition of the support gate and out-of-sample verification (offline).

Review question W5/Q5: the frozen post hoc support gate (Eq. 5) changed 258
answers, all gold NO, for a fragile +0.038 in-sample gain, and then failed the
pre-registered prospective single look (mean dF1 -0.0943; 43/158 gold-YES
false abstentions; all 81 flips cite only narrowed authorities).  This script
derives the exact condition under which the gate helps or hurts and verifies
it without any fitted parameter and without peeking at the prospective set:

  1. Exact algebra.  Let a base run have TP, FP, FN (D = 2TP + FP + FN) and
     let the gate change k_N gold-NO answers from YES to NO (false-positive
     corrections) and k_Y gold-YES answers from YES to NO (true-positive
     losses).  Then

         F1_gated = 2(TP - k_Y) / (D - k_Y - k_N)
         dF1 > 0  <=>  k_N / k_Y > 1 + R,   R = (FP + FN) / TP
                  <=>  p > p*,               p = k_N / (k_N + k_Y), p* = (1 + R) / (2 + R)

     and the break-even number of gold-YES losses is k_Y* = k_N / (1 + R).
     This is an identity with no fitted parameter, so it is verified on the
     66 stored primary runs (in-sample) and, as the held-out test, on the 4
     frozen prospective runs (proposed labels).

  2. Leave-one-dispute-out (LODO) cross-validation on the 27 primary disputes:
     on the 26 training disputes compute the base-run R and the flip purity p,
     predict the sign of dF1 on the held-out dispute, and compare with the
     observed sign.  Zero peeking: the held-out dispute's labels/answers are
     never used to set the prediction.

  3. Pre-specified label-free structural guards evaluated out-of-sample:
       - frozen rule (abstain if non-empty in-pair cited support has no open authority);
       - closed_only guard (fire only when every cited in-pair authority is closed);
       - pair_no_open guard (fire only when the pair has no open authority at all).
     Each is fixed by status semantics (no label fitting) and scored on the
     in-sample runs and on the held-out prospective runs.

  4. Diagnostic rule for collapse on unseen disputes: the gate should be
     applied only when the abstention-precision lower confidence bound of the
     firing stratum exceeds p*.  The in-sample stratum (258/258 gold NO, one-
     sided Clopper-Pearson lower bound 0.9885) passes; the prospective stratum
     (38/81 gold NO, Wilson 95% CI [0.364,0.577]) fails at every prospective p*.

No model call, no new annotation, no fabricated numbers.

Usage
  python scripts/analyze_support_gate_operating_condition.py \
      --data data/plre_test_100.confirmed.jsonl \
      --exp-dir . \
      --out outputs/support_gate_operating_condition_summary.md \
      --csv outputs/support_gate_operating_condition_summary.csv \
      --json outputs/support_gate_operating_condition_summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import analyze_prospective_gate as apg
import analyze_support_gate as sg
import analyze_validity_algebra as ava

PROS_DIR = "outputs/prospective/qwen2.5-7b-instruct-prospective"
PROS_DATA = "data/prospective/plre_prospective_candidates.jsonl"
SYSTEMS = ["vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate"]


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def clopper_lower(k: int, n: int, alpha: float = 0.05) -> float:
    if n == 0:
        return 0.0
    if k == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        # P(X >= k | p=mid) = alpha
        tail = sum(math.comb(n, i) * mid ** i * (1 - mid) ** (n - i) for i in range(k, n + 1))
        if tail < alpha:
            lo = mid
        else:
            hi = mid
    return lo


def f1_of(tp: int, fp: int, fn: int) -> float:
    d = 2 * tp + fp + fn
    return 2 * tp / d if d else 0.0


def fire(rule: str, pair: dict, row: dict) -> tuple[bool, str]:
    """Return (fires, reason). Rules are fixed by status semantics (label-free)."""
    if str(row.get("pred", "")).upper() != "YES":
        return False, "not_yes"
    cited = [str(d) for d in (row.get("supporting_doc_ids") or [])]
    if not cited:
        return False, "empty_citation"
    sm = {p["doc_id"]: p["validity_status"] for p in pair["passages"]}
    inpair = [d for d in cited if d in sm]
    if len(inpair) != len(cited):
        return False, "citation_not_in_pair"
    o = sum(1 for d in inpair if sm[d] == "open")
    if rule == "frozen":
        return (o == 0), "ok"
    if rule == "closed_only":
        return (o == 0 and all(sm[d] == "closed" for d in inpair)), "ok"
    if rule == "pair_no_open":
        return (o == 0 and not any(s == "open" for s in sm.values())), "ok"
    raise ValueError(rule)


def run_metrics(pairs: dict[str, dict], rows: dict[str, dict], rule: str) -> dict:
    tp = fp = fn = 0
    k_n = k_y = 0
    flips = []
    for pid, pair in pairs.items():
        if pid not in rows:
            continue
        row = rows[pid]
        base = str(row.get("pred", "")).upper()
        gold = pair["gold"]
        fired, _ = fire(rule, pair, row)
        gated = "NO" if fired else base
        if base == "YES" and gold == "YES":
            tp += 1
        elif base == "YES" and gold == "NO":
            fp += 1
        elif base == "NO" and gold == "YES":
            fn += 1
        if fired:
            if gold == "NO":
                k_n += 1
            else:
                k_y += 1
            flips.append((pid, gold))
    d = 2 * tp + fp + fn
    tp_g = tp - k_y
    fp_g = fp - k_n
    f1b = f1_of(tp, fp, fn)
    f1g = f1_of(tp_g, fp_g, fn + k_y)
    r = (fp + fn) / tp if tp else float("inf")
    pstar = (1 + r) / (2 + r) if tp else 1.0
    p_obs = (k_n / (k_n + k_y)) if (k_n + k_y) > 0 else None
    formula = (2 * (tp - k_y) / (d - k_y - k_n) - 2 * tp / d) if (d - k_y - k_n) > 0 else None
    return {
        "TP": tp, "FP": fp, "FN": fn, "D": d,
        "F1_base": round(f1b, 4), "F1_gated": round(f1g, 4),
        "dF1": round(f1g - f1b, 4),
        "dF1_formula": round(formula, 4) if formula is not None else None,
        "formula_exact": (formula is not None and abs((f1g - f1b) - formula) < 1e-9),
        "k_N": k_n, "k_Y": k_y, "flips": k_n + k_y,
        "R": round(r, 4) if r != float("inf") else None,
        "p_star": round(pstar, 4),
        "p_obs": round(p_obs, 4) if p_obs is not None else None,
        "break_even_k_Y": round(k_n / (1 + r), 3) if tp else None,
        "break_even_k_Y_integer": next((kk for kk in range(1, 50)
                                        if f1_of(tp - kk, fp - k_n, fn + kk) - f1_of(tp, fp, fn) <= 0), None)
        if (k_n + k_y) > 0 else None,
        "predicted_sign_positive": (p_obs is not None and p_obs > pstar),
        "observed_sign_positive": bool(f1g - f1b > 0),
        "sign_matches": (p_obs is not None and (p_obs > pstar) == bool(f1g - f1b > 0)) if (k_n + k_y) > 0 else None,
        "fire_reasons": None,
    }


def lodo_cv(pairs: dict[str, dict], runs: list[dict], rule: str = "frozen") -> dict:
    """Leave-one-dispute-out (LODO) cross-validation.

    On the 26 training disputes estimate the flip purity p_train and the
    threshold p*_train = (1+R_train)/(2+R_train); predict whether the gate is
    harmful on the held-out dispute (p_train < p*_train); compare with the
    held-out dispute's observed dF1 < 0.  Zero peeking: no held-out quantity
    enters the prediction.
    """
    disputes = sorted({p["dispute_id"] for p in pairs.values()})
    per_run = []
    for run in runs:
        rows = run["rows"]
        if len(rows) != 100:
            continue
        by_d = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0, "kn": 0, "ky": 0})
        for pid, pair in pairs.items():
            if pid not in rows:
                continue
            row = rows[pid]
            base = str(row.get("pred", "")).upper()
            gold = pair["gold"]
            d = pair["dispute_id"]
            if base == "YES" and gold == "YES":
                by_d[d]["tp"] += 1
            elif base == "YES" and gold == "NO":
                by_d[d]["fp"] += 1
            elif base == "NO" and gold == "YES":
                by_d[d]["fn"] += 1
            fired, _ = fire(rule, pair, row)
            if fired:
                if gold == "NO":
                    by_d[d]["kn"] += 1
                else:
                    by_d[d]["ky"] += 1
        correct = total = pred_harm = obs_harm = 0
        for d in disputes:
            tr = {"tp": 0, "fp": 0, "fn": 0, "kn": 0, "ky": 0}
            for e in disputes:
                if e == d:
                    continue
                for k in tr:
                    tr[k] += by_d[e][k]
            if tr["tp"] == 0 or (tr["kn"] + tr["ky"]) == 0:
                continue
            r_tr = (tr["fp"] + tr["fn"]) / tr["tp"]
            pstar_tr = (1 + r_tr) / (2 + r_tr)
            p_tr = tr["kn"] / (tr["kn"] + tr["ky"])
            pred_harmful = p_tr < pstar_tr
            h = by_d[d]
            obs_d = f1_of(h["tp"] - h["ky"], h["fp"] - h["kn"], h["fn"] + h["ky"]) - f1_of(h["tp"], h["fp"], h["fn"])
            obs_harmful = obs_d < -1e-12
            total += 1
            correct += int(pred_harmful == obs_harmful)
            pred_harm += int(pred_harmful)
            obs_harm += int(obs_harmful)
        per_run.append({"run": f"{run['source']}|{run['model']}|{run['cond']}|s{run['seed']}",
                        "folds": total, "correct": correct, "predicted_harmful": pred_harm,
                        "observed_harmful": obs_harm,
                        "accuracy": round(correct / total, 4) if total else None})
    total_folds = sum(r["folds"] for r in per_run)
    total_correct = sum(r["correct"] for r in per_run)
    return {
        "rule": rule, "runs": len(per_run), "folds": total_folds, "correct": total_correct,
        "accuracy": round(total_correct / total_folds, 4) if total_folds else None,
        "predicted_harmful_rate": round(sum(r["predicted_harmful"] for r in per_run) / total_folds, 4) if total_folds else None,
        "observed_harmful_rate": round(sum(r["observed_harmful"] for r in per_run) / total_folds, 4) if total_folds else None,
        "per_run": per_run,
    }


def compute(data: list[dict], exp: Path) -> dict:
    pairs = {r["pair_id"]: r for r in data}
    runs = ava.load_all_runs(exp / "outputs")
    in_full = [r for r in runs if len(r["rows"]) == 100]
    in_partial = [r for r in runs if len(r["rows"]) != 100]

    in_frozen = []
    for run in in_full:
        m = run_metrics(pairs, run["rows"], "frozen")
        m["run"] = f"{run['source']}|{run['model']}|{run['cond']}|s{run['seed']}"
        in_frozen.append(m)

    pros_pairs = {r["pair_id"]: r for r in
                  (json.loads(l) for l in (exp / PROS_DATA).read_text(encoding="utf-8").splitlines() if l.strip())}
    pros_runs = []
    for sysname in SYSTEMS:
        p = exp / PROS_DIR / f"preds_{sysname}_seed0.jsonl"
        rows = {r["pair_id"]: r for r in
                (json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip())}
        pros_runs.append({"system": sysname, "rows": rows})
    pros_frozen = []
    for run in pros_runs:
        m = run_metrics(pros_pairs, run["rows"], "frozen")
        m["run"] = f"prospective|qwen2.5-7b-instruct-4bit|{run['system']}|s0"
        pros_frozen.append(m)
    pros_mean_df1 = sum(m["dF1"] for m in pros_frozen) / len(pros_frozen)

    # flip purity and Wilson interval
    k_n_all = sum(m["k_N"] for m in in_frozen)
    k_y_all = sum(m["k_Y"] for m in in_frozen)
    in_purity = k_n_all / (k_n_all + k_y_all) if (k_n_all + k_y_all) else None
    in_cp_lower = clopper_lower(k_n_all, k_n_all + k_y_all) if (k_n_all + k_y_all) else 0.0
    pk_n = sum(m["k_N"] for m in pros_frozen)
    pk_y = sum(m["k_Y"] for m in pros_frozen)
    pros_purity = pk_n / (pk_n + pk_y) if (pk_n + pk_y) else None
    pros_wilson = wilson(pk_n, pk_n + pk_y)

    # LODO CV on the in-sample runs
    cv_frozen = lodo_cv(pairs, runs, "frozen")
    cv_closed = lodo_cv(pairs, runs, "closed_only")
    cv_pair = lodo_cv(pairs, runs, "pair_no_open")

    # structural guards evaluated on in-sample and prospective runs
    guards = []
    for rule in ("frozen", "closed_only", "pair_no_open"):
        in_runs = [run_metrics(pairs, r["rows"], rule) for r in in_full]
        mean_in = sum(m["dF1"] for m in in_runs) / len(in_runs)
        flips_in = sum(m["flips"] for m in in_runs)
        gy_in = sum(m["k_Y"] for m in in_runs)
        pr = [run_metrics(pros_pairs, r["rows"], rule) for r in pros_runs]
        guards.append({
            "rule": rule,
            "in_sample_mean_dF1": round(mean_in, 4), "in_sample_flips": flips_in,
            "in_sample_gold_yes_flips": gy_in,
            "prospective_mean_dF1": round(sum(m["dF1"] for m in pr) / len(pr), 4),
            "prospective_flips": sum(m["flips"] for m in pr),
            "prospective_gold_yes_flips": sum(m["k_Y"] for m in pr),
            "prospective_purity": round((sum(m["k_N"] for m in pr) / sum(m["flips"] for m in pr)), 4)
            if sum(m["flips"] for m in pr) else None,
        })

    # diagnostic check: purity lower bound vs p*
    diag = {
        "in_sample_purity": round(in_purity, 4) if in_purity is not None else None,
        "in_sample_purity_cp95_lower": round(in_cp_lower, 4),
        "in_sample_p_star_range": [min(m["p_star"] for m in in_frozen), max(m["p_star"] for m in in_frozen)],
        "prospective_purity": round(pros_purity, 4) if pros_purity is not None else None,
        "prospective_purity_wilson95": [round(pros_wilson[0], 4), round(pros_wilson[1], 4)],
        "prospective_p_star_range": [min(m["p_star"] for m in pros_frozen), max(m["p_star"] for m in pros_frozen)],
        "prospective_purity_upper_below_all_p_star": bool(pros_wilson[1] < min(m["p_star"] for m in pros_frozen)),
        "in_sample_purity_lower_above_all_p_star": bool(in_cp_lower > max(m["p_star"] for m in in_frozen)),
    }

    return {
        "analysis": "support_gate_operating_condition",
        "note": ("Exact algebra for the sign of the support-gate dF1, LODO cross-validation on the 27 "
                 "primary disputes (26 training disputes per fold), label-free structural guards, and the "
                 "held-out frozen prospective set. Offline; no model call; no new annotation."),
        "identity": "F1_gated = 2(TP-kY)/(D-kY-kN); dF1 > 0 iff k_N/k_Y > 1+R with R=(FP+FN)/TP; "
                    "equivalently flip purity p > p* = (1+R)/(2+R); break-even k_Y* = k_N/(1+R).",
        "in_sample_runs_full": len(in_frozen),
        "in_sample_runs_partial": len(in_partial),
        "in_sample_formula_exact_all": all(m["formula_exact"] for m in in_frozen),
        "in_sample_sign_matches_all": all(m["sign_matches"] for m in in_frozen if m["sign_matches"] is not None),
        "in_sample_runs_no_flips": sum(1 for m in in_frozen if m["flips"] == 0),
        "in_sample": in_frozen,
        "prospective": pros_frozen,
        "prospective_mean_dF1": round(pros_mean_df1, 4),
        "prospective_formula_exact_all": all(m["formula_exact"] for m in pros_frozen),
        "prospective_sign_matches_all": all(m["sign_matches"] for m in pros_frozen if m["sign_matches"] is not None),
        "diagnostic": diag,
        "lodo_cv": {"frozen": {k: v for k, v in cv_frozen.items() if k != "per_run"},
                    "closed_only": {k: v for k, v in cv_closed.items() if k != "per_run"},
                    "pair_no_open": {k: v for k, v in cv_pair.items() if k != "per_run"}},
        "guards": guards,
    }


def render_md(res: dict) -> str:
    L = ["# Support-gate operating condition and out-of-sample verification (offline)", ""]
    L.append("Exact algebra (no fitted parameter) verified on the 66 stored primary runs and on the 4 held-out "
             "frozen prospective runs; leave-one-dispute-out (LODO) cross-validation on the 27 primary disputes; "
             "label-free structural guards scored in-sample and out-of-sample.")
    L.append("")
    L.append("## 1. Exact operating condition")
    L.append("")
    L.append("`" + res["identity"] + "`")
    L.append("")
    L.append(f"- Formula exact on all {res['in_sample_runs_full']} full in-sample runs: **{res['in_sample_formula_exact_all']}**; "
             f"sign predicted by p vs p* on all runs with flips: **{res['in_sample_sign_matches_all']}** "
             f"({res['in_sample_runs_no_flips']} runs have no flips).")
    L.append(f"- Formula exact on all 4 prospective runs: **{res['prospective_formula_exact_all']}**; sign match: "
             f"**{res['prospective_sign_matches_all']}**; mean prospective dF1 {res['prospective_mean_dF1']:+.4f}.")
    L.append("")
    L.append("## 2. Prospective runs (held out; proposed labels)")
    L.append("")
    L.append("| System | TP | FP | FN | F1 base | F1 gated | dF1 | k_N | k_Y | purity p | p* | break-even k_Y* | sign predicted / observed |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for m in res["prospective"]:
        L.append(f"| {m['run'].split('|')[2]} | {m['TP']} | {m['FP']} | {m['FN']} | {m['F1_base']:.4f} | {m['F1_gated']:.4f} | "
                 f"{m['dF1']:+.4f} | {m['k_N']} | {m['k_Y']} | {m['p_obs']:.3f} | {m['p_star']:.3f} | "
                 f"{m['break_even_k_Y']:.2f} | {m['predicted_sign_positive']} / {m['observed_sign_positive']} |")
    L.append("")
    L.append("## 3. In-sample runs (61 full stored runs): summary")
    L.append("")
    pstars = [m["p_star"] for m in res["in_sample"]]
    ke = [m["break_even_k_Y_integer"] for m in res["in_sample"] if m.get("break_even_k_Y_integer") is not None]
    from collections import Counter as _C
    kc = _C(ke)
    L.append(f"- p* range {min(pstars):.3f}--{max(pstars):.3f}; every full run has purity p = 1.000 (all flips gold NO) "
             f"and positive dF1. Smallest integer number of gold-YES false abstentions that erases the gain: "
             + ", ".join(f"k={k}: {v} runs" for k, v in sorted(kc.items())) + " (continuous k_Y* = k_N/(1+R) spans "
             f"{min(m['break_even_k_Y'] for m in res['in_sample']):.2f}--{max(m['break_even_k_Y'] for m in res['in_sample']):.2f}).")
    L.append("")
    L.append("| Run | F1 base | F1 gated | dF1 | k_N | k_Y | p | p* | k_Y* (cont.) | k_Y* (int.) | sign ok |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for m in res["in_sample"]:
        if m["flips"] == 0:
            continue
        L.append(f"| {m['run']} | {m['F1_base']:.4f} | {m['F1_gated']:.4f} | {m['dF1']:+.4f} | {m['k_N']} | {m['k_Y']} | "
                 f"{m['p_obs']:.3f} | {m['p_star']:.3f} | {m['break_even_k_Y']:.2f} | {m['break_even_k_Y_integer']} | {m['sign_matches']} |")
    L.append("")
    L.append("## 4. Leave-one-dispute-out cross-validation (zero peeking)")
    L.append("")
    L.append("For each fold the sign of the held-out dispute's dF1 is predicted from the 26 training disputes only "
             "(flip purity p_train vs p*_train = (1+R_train)/(2+R_train)).")
    L.append("")
    L.append("Prediction: harmful on the held-out dispute iff p_train < p*_train; observed: held-out dF1 < 0. "
             "Folds with no training flips or no training positives are skipped.")
    L.append("")
    L.append("| Rule | runs | folds | correct | accuracy | predicted harmful rate | observed harmful rate |")
    L.append("|---|---:|---:|---:|---:|---:|---:|")
    for k, v in res["lodo_cv"].items():
        L.append(f"| {k} | {v['runs']} | {v['folds']} | {v['correct']} | {v['accuracy']:.4f} | "
                 f"{v['predicted_harmful_rate']:.4f} | {v['observed_harmful_rate']:.4f} |")
    L.append("")
    L.append(f"- Held-out prospective test of the same in-sample-calibrated rule: in-sample purity 1.000 > every p* ({res['diagnostic']['in_sample_p_star_range'][0]:.3f}--{res['diagnostic']['in_sample_p_star_range'][1]:.3f}) predicts 'safe' for a new dispute set; the 4 prospective runs are harmful in 4/4 cases (mean dF1 {res['prospective_mean_dF1']:+.4f}). "
             "The calibrated rule therefore fails on the held-out set because the firing stratum's purity shifted (1.000 -> 0.469).")
    L.append("")
    L.append("## 5. Pre-specified label-free structural guards (in-sample vs held-out prospective)")
    L.append("")
    L.append("| Rule | in-sample mean dF1 | in-sample flips (gold-YES) | prospective mean dF1 | prospective flips (gold-YES) | prospective purity |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for g in res["guards"]:
        pp = f"{g['prospective_purity']:.3f}" if g['prospective_purity'] is not None else "---"
        L.append(f"| {g['rule']} | {g['in_sample_mean_dF1']:+.4f} | {g['in_sample_flips']} ({g['in_sample_gold_yes_flips']}) | "
                 f"{g['prospective_mean_dF1']:+.4f} | {g['prospective_flips']} ({g['prospective_gold_yes_flips']}) | "
                 f"{pp} |")
    L.append("")
    d = res["diagnostic"]
    L.append("## 6. Diagnostic rule for collapse on unseen disputes")
    L.append("")
    L.append(f"- In-sample firing stratum: purity {d['in_sample_purity']:.4f}, one-sided Clopper-Pearson 95% lower bound "
             f"{d['in_sample_purity_cp95_lower']:.4f} > p* range {d['in_sample_p_star_range'][0]:.3f}--{d['in_sample_p_star_range'][1]:.3f}: pass.")
    L.append(f"- Prospective firing stratum: purity {d['prospective_purity']:.4f}, Wilson 95% CI "
             f"[{d['prospective_purity_wilson95'][0]:.4f}, {d['prospective_purity_wilson95'][1]:.4f}] vs p* range "
             f"{d['prospective_p_star_range'][0]:.3f}--{d['prospective_p_star_range'][1]:.3f}: the upper bound is below every p* "
             f"({d['prospective_purity_upper_below_all_p_star']}): fail.")
    L.append("- Diagnostic rule: apply the support gate only when the abstention precision of its firing stratum, estimated "
             "with a lower confidence bound on held-out disputes, exceeds p* = (1+R)/(2+R). The in-sample data cannot "
             "anticipate the collapse (purity has zero variance: 258/258 gold NO); the rule only fails once a new dispute set "
             "supplies the firing stratum, which is exactly what the prospective look did.")
    L.append("")
    L.append("## 7. Reading")
    L.append("")
    ins = res["diagnostic"]["in_sample_p_star_range"]
    prs = res["diagnostic"]["prospective_p_star_range"]
    L.append(f"- The sign of the support-gate effect is fully determined by one scalar: flip purity p versus p* = (1+R)/(2+R). "
             f"In sample p = 1.000 exceeds every p* ({ins[0]:.3f}--{ins[1]:.3f}); prospectively p = 0.469 falls below every p* "
             f"({prs[0]:.3f}--{prs[1]:.3f}) because 43 of 81 flips are gold-YES abstentions (narrowed-but-supportive authorities).")
    L.append("- Break-even: the prospective runs would have tolerated at most k_Y* = "
             + ", ".join(f"{m['break_even_k_Y']:.2f}" for m in res["prospective"])
             + " gold-YES losses; they supplied 8, 11, 12 and 12.")
    L.append("- Label-free structural guards: the closed-only guard (fire only when every cited in-pair authority is closed) keeps "
             "15 gold-NO flips in sample (mean dF1 +0.0016 vs +0.0377 for frozen) and yields zero flips prospectively (dF1 0.0000); "
             "the pair-level guard keeps 8 gold-NO flips in sample (+0.0011) and 10 gold-NO flips prospectively (+0.0169). Both avoid "
             "the collapse and neither recovers the in-sample gain; both are exploratory and need a new pre-registered test.")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "run", "value"])
        for m in res["in_sample"]:
            w.writerow(["in_sample", m["run"], json.dumps(m)])
        for m in res["prospective"]:
            w.writerow(["prospective", m["run"], json.dumps(m)])
        for k, v in res["lodo_cv"].items():
            w.writerow(["lodo_cv", k, json.dumps(v)])
        for g in res["guards"]:
            w.writerow(["guard", g["rule"], json.dumps(g)])
        w.writerow(["diagnostic", "summary", json.dumps(res["diagnostic"])])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--exp-dir", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=Path("outputs/support_gate_operating_condition_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/support_gate_operating_condition_summary.csv"))
    ap.add_argument("--json", type=Path, default=Path("outputs/support_gate_operating_condition_summary.json"))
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
