#!/usr/bin/env python3
"""Retrospective cross-validation of the frozen support gate (offline).

The support gate (Eq. 5 of the paper) is a parameter-free, one-directional
decision rule: a YES answer is abstained to NO when the model's non-empty
cited support contains no open authority.  This script re-evaluates the frozen
rule on held-out folds of the *existing stored runs* -- it is retrospective
cross-validation on stored predictions, not a prospective evaluation, a new
model run or a new annotation:

  * leave-one-archetype-out (LOAO, 5 folds);
  * leave-one-dispute-out (LODO, 27 folds);
  * reproducibility-corrected dispute-cluster bootstrap and dispute-blocked
    2-fold checks (each run is identified by family + condition + seed + file,
    so the identical file names of the open-weight and API runs never merge);
  * gold-YES weakened-authority risk: how many gold-YES answers rest on a
    single cited open authority, what happens if the sole open authority of
    the three single-open gold-YES pairs is reclassified weakened, and how many
    gold-YES losses would erase the gate's gain (break-even).

Input: data/plre_test_100.confirmed.jsonl and the stored predictions under
outputs/ (66 runs: 61 full 100-pair runs and 5 partial runs; GPT-4o seeds
0--1, Gemini 3.5 Flash-Lite seeds 0--1, Qwen2.5-7B-Instruct seeds 0--4,
Mistral-7B-Instruct-v0.3 seeds 0--4, GPT-OSS-20B, GPT-OSS-120B, Qwen 3.8-27B).
No API call, no new model output and no new legal judgement are made.

Usage
  python scripts/analyze_support_gate_cv.py \
      --data data/plre_test_100.confirmed.jsonl --preds-dir outputs \
      --out outputs/support_gate_cv_summary.md \
      --csv outputs/support_gate_cv_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

import analyze_error_anatomy as aea
import analyze_support_gate as sg
import analyze_validity_algebra as ava

SEED = 20261221
N_BOOT = 2000
CV_SPLITS = 200


def f1_of(recs: list[dict], key: str) -> float:
    tp = sum(1 for r in recs if r["gold"] == "YES" and r[key] == "YES")
    fp = sum(1 for r in recs if r["gold"] == "NO" and r[key] == "YES")
    fn = sum(1 for r in recs if r["gold"] == "YES" and r[key] == "NO")
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * rc / (p + rc) if p + rc else 0.0


def load_records(data: list[dict], preds_dir: Path) -> dict:
    pairs = {r["pair_id"]: r for r in data}
    runs = ava.load_all_runs(preds_dir)
    recs: list[dict] = []
    run_meta: list[dict] = []
    for i, run in enumerate(runs):
        fam = sg.family_of(run.get("model") or "", run["source"])
        full = len(run["rows"]) == 100
        run_meta.append({"run_id": i, "family": fam, "cond": run["cond"],
                         "seed": run["seed"], "full": full, "source": run["source"],
                         "model": run.get("model") or ""})
        for pid, row in run["rows"].items():
            if pid not in pairs:
                continue
            gated, flipped = sg.apply_support_gate(pairs[pid], row)
            recs.append({
                "run_id": i, "family": fam, "cond": run["cond"], "seed": run["seed"],
                "full": full, "pair_id": pid, "dispute": pairs[pid]["dispute_id"],
                "archetype": pairs[pid]["product_archetype"],
                "gold": pairs[pid]["gold"], "base": row["pred"], "gated": gated,
                "flipped": flipped,
            })
    return {"records": recs, "runs": run_meta, "pairs": pairs, "runs_raw": runs}


def full_run_delta(recs: list[dict], full_ids: set[int], keep=None) -> tuple[float, int, int, int]:
    """Mean over full 100-pair runs of F1(gated) - F1(base) on kept pairs.

    Returns (mean dF1, flips, gold-YES flips, number of runs with records).
    """
    per: dict[int, list[dict]] = defaultdict(list)
    for r in recs:
        if r["run_id"] in full_ids and (keep is None or keep(r)):
            per[r["run_id"]].append(r)
    dfs = [f1_of(v, "gated") - f1_of(v, "base") for v in per.values() if v]
    flips = sum(1 for r in recs if r["run_id"] in full_ids and (keep is None or keep(r)) and r["flipped"])
    gy = sum(1 for r in recs if r["run_id"] in full_ids and (keep is None or keep(r))
             and r["flipped"] and r["gold"] == "YES")
    return (sum(dfs) / len(dfs) if dfs else 0.0), flips, gy, len(dfs)


def f1_counts(tp: int, fp: int, fn: int) -> float:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def break_even_k(tp_b: int, fp_b: int, fn_b: int, tp_g: int, fp_g: int, fn_g: int) -> int:
    """Smallest k >= 1 wrong gold-YES abstentions erasing the gate's F1 gain.

    Counts only: abstaining a correct gold-YES answer turns TP into FN.  Returns
    0 if the gated F1 does not exceed the base F1.
    """
    f1b = f1_counts(tp_b, fp_b, fn_b)
    f1g = f1_counts(tp_g, fp_g, fn_g)
    if f1g <= f1b:
        return 0
    for k in range(1, tp_g + 1):
        if f1_counts(tp_g - k, fp_g, fn_g + k) <= f1b:
            return k
    return tp_g + 1


def compute_all(data: list[dict], preds_dir: Path) -> dict:
    pairs = {r["pair_id"]: r for r in data}
    loaded = load_records(data, preds_dir)
    recs = loaded["records"]
    runs = loaded["runs"]
    runs_raw = loaded["runs_raw"]
    full_ids = {r["run_id"] for r in runs if r["full"]}

    # --- frozen-rule totals over all stored runs ---------------------------
    runs_with_flip = len({r["run_id"] for r in recs if r["flipped"]})
    pairs_flip = Counter(r["pair_id"] for r in recs if r["flipped"])
    totals = {
        "n_runs": len(runs), "n_full_runs": len(full_ids),
        "flips": sum(1 for r in recs if r["flipped"]),
        "gold_yes_flips": sum(1 for r in recs if r["flipped"] and r["gold"] == "YES"),
        "runs_with_flip": runs_with_flip,
        "pairs_flipped": len(pairs_flip),
        "flip_pairs": dict(sorted(pairs_flip.items())),
    }

    # --- baseline (all full runs, all pairs) --------------------------------
    base_df1, base_flips, base_gy, _ = full_run_delta(recs, full_ids)

    # --- LOAO: leave one archetype out -------------------------------------
    archs = sorted({r["archetype"] for r in recs})
    loao = []
    for a in archs:
        ids_a = {r["pair_id"] for r in data if r["product_archetype"] == a}
        df1_in, fl_in, gy_in, nrun_in = full_run_delta(
            recs, full_ids, keep=lambda r, a=a: r["archetype"] == a)
        df1_out, fl_out, gy_out, _ = full_run_delta(
            recs, full_ids, keep=lambda r, a=a: r["archetype"] != a)
        n_pairs = sum(1 for r in data if r["product_archetype"] == a)
        n_disputes = len({r["dispute_id"] for r in data if r["product_archetype"] == a})
        n_yes = sum(1 for r in data if r["product_archetype"] == a and r["gold"] == "YES")
        loao.append({"archetype": a, "n_pairs": n_pairs, "n_disputes": n_disputes,
                     "n_gold_yes": n_yes, "fold_df1": df1_in, "fold_flips": fl_in,
                     "fold_gold_yes_flips": gy_in, "complement_df1": df1_out,
                     "complement_flips": fl_out, "complement_gold_yes_flips": gy_out})

    # --- LODO: leave one dispute out ---------------------------------------
    disputes = sorted({r["dispute_id"] for r in data})
    lodo = []
    for d in disputes:
        ids_d = {r["pair_id"] for r in data if r["dispute_id"] == d}
        df1, fl, gy, _ = full_run_delta(
            recs, full_ids, keep=lambda r, d=d: r["dispute"] != d)
        lodo.append({"dispute": d, "n_pairs": len(ids_d), "df1": df1, "flips": fl,
                     "gold_yes_flips": gy,
                     "influence": base_df1 - df1})
    lodo_sorted = sorted(lodo, key=lambda x: x["df1"])
    lodo_summary = {
        "n_folds": len(lodo),
        "df1_min": lodo_sorted[0]["df1"], "df1_max": lodo_sorted[-1]["df1"],
        "df1_min_dispute": lodo_sorted[0]["dispute"], "df1_max_dispute": lodo_sorted[-1]["dispute"],
        "flips_min": min(x["flips"] for x in lodo), "flips_max": max(x["flips"] for x in lodo),
        "folds_gold_yes_flip": sum(1 for x in lodo if x["gold_yes_flips"] > 0),
        "flips_by_dispute": dict(Counter(r["dispute"] for r in recs if r["flipped"])),
        "top_influence": sorted(lodo, key=lambda x: -abs(x["influence"]))[:6],
    }

    # --- corrected dispute-cluster bootstrap & dispute-blocked 2-fold -------
    by_d: dict[str, list[dict]] = defaultdict(list)
    for r in recs:
        by_d[r["dispute"]].append(r)

    def delta_subset(sub: list[dict]):
        per: dict[int, list[dict]] = defaultdict(list)
        for r in sub:
            if r["run_id"] in full_ids:
                per[r["run_id"]].append(r)
        dfs = [f1_of(v, "gated") - f1_of(v, "base") for v in per.values() if v]
        fl = sum(1 for r in sub if r["flipped"])
        gy = sum(1 for r in sub if r["flipped"] and r["gold"] == "YES")
        return (sum(dfs) / len(dfs) if dfs else 0.0), fl, gy

    rng = random.Random(SEED)
    boots = []
    for _ in range(N_BOOT):
        sample = []
        for _d in range(len(disputes)):
            sample.extend(by_d[rng.choice(disputes)])
        boots.append(delta_subset(sample)[0])
    boots.sort()
    cluster_boot = {
        "n_disputes": len(disputes), "resamples": N_BOOT, "seed": SEED,
        "observed_mean_df1": round(base_df1, 4),
        "bootstrap_mean": round(sum(boots) / len(boots), 4),
        "ci95": [round(boots[int(0.025 * len(boots))], 4),
                 round(boots[int(0.975 * len(boots)) - 1], 4)],
        "share_positive": round(sum(1 for b in boots if b > 0) / len(boots), 3),
    }
    rng = random.Random(SEED)
    held = []
    held_flips = []
    gy_held = gy_disc = 0
    splits_any = 0
    for _ in range(CV_SPLITS):
        d = disputes[:]
        rng.shuffle(d)
        cut = len(d) // 2
        tr, te = set(d[:cut]), set(d[cut:])
        test = [r for r in recs if r["dispute"] in te]
        train = [r for r in recs if r["dispute"] in tr]
        a = delta_subset(test)
        b = delta_subset(train)
        held.append(a[0])
        held_flips.append(a[1])
        gy_held += a[2]
        gy_disc += b[2]
        if a[1] > 0:
            splits_any += 1
    cv = {
        "splits": CV_SPLITS, "seed": SEED,
        "held_out_mean_df1": round(sum(held) / len(held), 4),
        "held_out_min": round(min(held), 4), "held_out_max": round(max(held), 4),
        "held_out_flips_mean": round(sum(held_flips) / len(held_flips), 2),
        "held_out_flips_max": max(held_flips),
        "gold_yes_flips_held_out": gy_held, "gold_yes_flips_discovery": gy_disc,
        "splits_with_any_held_out_flip": splits_any,
    }
    # one-sided 95% Clopper-Pearson lower bound on the flip purity (gold-NO / total)
    n_tot = totals["flips"]
    k_ok = totals["flips"] - totals["gold_yes_flips"]

    def _cdf(k: int, n: int, p: float) -> float:
        if k >= n:
            return 1.0
        if p <= 0.0:
            return 1.0
        if p >= 1.0:
            return 0.0
        return sum(math.comb(n, i) * (p ** i) * ((1 - p) ** (n - i)) for i in range(0, k + 1))

    lo, hi = 0.0, 1.0
    for _ in range(120):
        mid = (lo + hi) / 2
        if _cdf(k_ok - 1, n_tot, mid) > 0.95:
            lo = mid
        else:
            hi = mid
    purity_lower = round((lo + hi) / 2, 4)

    # --- gold-YES weakened-authority risk -----------------------------------
    gold_yes = sorted(pid for pid, r in pairs.items() if r["gold"] == "YES")
    open_counts_pairs = {}
    for pid in gold_yes:
        open_counts_pairs[pid] = sum(1 for p in pairs[pid]["passages"]
                                     if p["validity_status"] == "open")
    single_open_pairs = sorted(pid for pid, n in open_counts_pairs.items() if n == 1)
    sole_doc = {pid: next(p["doc_id"] for p in pairs[pid]["passages"]
                          if p["validity_status"] == "open") for pid in single_open_pairs}

    sole_authority = Counter()
    single_open_per_run = defaultdict(int)
    # cited ids are read from the stored rows (response field supporting_doc_ids)
    cited_open_hist_full = Counter()
    cited_open_hist_all = Counter()
    zero_full = Counter()
    zero_all = Counter()
    sole_auth_full = Counter()
    for i, run in enumerate(runs_raw):
        full = len(run["rows"]) == 100
        for pid, row in run["rows"].items():
            if pid not in pairs or pairs[pid]["gold"] != "YES" or row["pred"] != "YES":
                continue
            sm = {p["doc_id"]: p["validity_status"] for p in pairs[pid]["passages"]}
            cited = [str(x) for x in (row.get("supporting_doc_ids") or [])]
            if not cited:
                zero_all["empty_citation"] += 1
                if full:
                    zero_full["empty_citation"] += 1
                cited_open_hist_all[0] += 1
                if full:
                    cited_open_hist_full[0] += 1
                continue
            sts = [sm[x] for x in cited if x in sm]
            if not sts:
                zero_all["citation_not_in_pair_passages"] += 1
                if full:
                    zero_full["citation_not_in_pair_passages"] += 1
                cited_open_hist_all[0] += 1
                if full:
                    cited_open_hist_full[0] += 1
                continue
            nopen = sum(1 for s in sts if s == "open")
            cited_open_hist_all[nopen] += 1
            if full:
                cited_open_hist_full[nopen] += 1
            if nopen == 1:
                sole = next(x for x in cited if x in sm and sm[x] == "open")
                sole_authority[sole] += 1
                if full:
                    sole_auth_full[sole] += 1
                    single_open_per_run[i] += 1

    # counterfactual: reclassify the sole open authority of the single-open
    # gold-YES pairs (d_garcia_2025) as narrowed, pair-restricted and global
    def gate_override(pair: dict, row: dict, override: dict):
        if row["pred"] != "YES":
            return row["pred"], False
        cited = [str(x) for x in (row.get("supporting_doc_ids") or [])]
        if not cited:
            return row["pred"], False
        sm = {p["doc_id"]: p["validity_status"] for p in pair["passages"]}
        sm.update(override)
        sts = [sm[x] for x in cited if x in sm]
        if not sts or any(s == "open" for s in sts):
            return row["pred"], False
        return "NO", True

    cf = {}
    for label, only_pairs in (("pair_restricted_single_open", True), ("global_authority", False)):
        dfs = []
        flips_all = 0
        flips_gy = 0
        runs_neg = 0
        per_run_gy = []
        for i, run in enumerate(runs_raw):
            if len(run["rows"]) != 100:
                continue
            base = []
            gated = []
            gy_n = 0
            for pid, row in run["rows"].items():
                if pid not in pairs:
                    continue
                base.append((pairs[pid]["gold"], row["pred"]))
                ov = {}
                for sd in single_open_pairs:
                    if sd == pid or (not only_pairs and any(
                            p["doc_id"] == sole_doc[sd] for p in pairs[pid]["passages"])):
                        ov[sole_doc[sd]] = "narrowed"
                pred, fl = gate_override(pairs[pid], row, ov)
                gated.append((pairs[pid]["gold"], pred))
                if fl:
                    flips_all += 1
                    if pairs[pid]["gold"] == "YES":
                        flips_gy += 1
                        gy_n += 1
            dfs.append(f1_of([{"gold": g, "p": p} for g, p in gated], "p") -
                       f1_of([{"gold": g, "p": p} for g, p in base], "p"))
            per_run_gy.append(gy_n)
            if dfs[-1] < 0:
                runs_neg += 1
        cf[label] = {"flips": flips_all, "gold_yes_flips": flips_gy,
                     "mean_df1": sum(dfs) / len(dfs) if dfs else 0.0,
                     "min_df1": min(dfs), "max_df1": max(dfs),
                     "runs_negative": runs_neg, "runs": len(dfs)}

    # break-even: how many currently-correct gold-YES answers turned to FN erase
    # the gate's F1 gain in each full run (counts only, independent of which pair)
    be_dist = Counter()
    be_vals = []
    expo_vals = []
    for i, run in enumerate(runs_raw):
        if len(run["rows"]) != 100:
            continue
        recs_run = [r for r in recs if r["run_id"] == i]
        tp_b = sum(1 for r in recs_run if r["gold"] == "YES" and r["base"] == "YES")
        fp_b = sum(1 for r in recs_run if r["gold"] == "NO" and r["base"] == "YES")
        fn_b = sum(1 for r in recs_run if r["gold"] == "YES" and r["base"] == "NO")
        tp_g = sum(1 for r in recs_run if r["gold"] == "YES" and r["gated"] == "YES")
        fp_g = sum(1 for r in recs_run if r["gold"] == "NO" and r["gated"] == "YES")
        fn_g = sum(1 for r in recs_run if r["gold"] == "YES" and r["gated"] == "NO")
        k = break_even_k(tp_b, fp_b, fn_b, tp_g, fp_g, fn_g)
        be_vals.append(k)
        be_dist[k] += 1
        expo_vals.append(single_open_per_run[i])

    gold_yes_risk = {
        "n_gold_yes": len(gold_yes),
        "gold_yes_open_counts": dict(Counter(open_counts_pairs.values())),
        "single_open_gold_yes_pairs": single_open_pairs,
        "sole_doc": sole_doc,
        "cited_open_hist_all66": dict(sorted(cited_open_hist_all.items())),
        "cited_open_hist_full61": dict(sorted(cited_open_hist_full.items())),
        "zero_reasons_all66": dict(zero_all),
        "zero_reasons_full61": dict(zero_full),
        "sole_authority_all66": dict(sole_authority.most_common()),
        "sole_authority_full61": dict(sole_auth_full.most_common()),
        "single_open_per_full_run": {"min": min(expo_vals), "median": sorted(expo_vals)[len(expo_vals) // 2],
                                     "max": max(expo_vals)},
        "counterfactual": cf,
        "break_even_dist": {str(k): v for k, v in sorted(be_dist.items())},
        "break_even_min": min(k for k in be_vals if k > 0) if any(k > 0 for k in be_vals) else None,
        "break_even_median": sorted([k for k in be_vals if k > 0])[len([k for k in be_vals if k > 0]) // 2]
        if any(k > 0 for k in be_vals) else None,
        "break_even_max": max(be_vals),
    }

    return {
        "totals": totals,
        "baseline": {"mean_df1": base_df1, "flips": base_flips, "gold_yes_flips": base_gy},
        "loao": loao,
        "lodo": {"rows": lodo, "summary": lodo_summary},
        "cluster_bootstrap": cluster_boot,
        "dispute_blocked_cv": cv,
        "flip_purity": {"gold_no": k_ok, "total": n_tot, "cp95_lower": purity_lower},
        "gold_yes_risk": gold_yes_risk,
    }


def fmt(x: float, d: int = 4) -> str:
    return f"{x:+.{d}f}"


def render_md(res: dict) -> str:
    L: list[str] = []
    add = L.append
    tot = res["totals"]
    add("# Retrospective cross-validation of the frozen support gate (Eq. 5)")
    add("")
    add("Offline re-evaluation of the parameter-free support-gate rule on held-out folds of the *stored* runs "
        "(66 runs: 61 full 100-pair runs and 5 partial runs). No model call, no new label, no new legal judgement. "
        "This is retrospective cross-validation of a rule that was formulated after viewing the label-effect records; "
        "it is not a prospective evaluation. Each run is identified by family + condition + seed + file so that the "
        "identical file names of the API and open-weight runs never merge in the per-run statistics.")
    add("")
    add("## 1. Frozen-rule totals (all stored runs)")
    add("")
    add(f"- Runs: {tot['n_runs']} ({tot['n_full_runs']} full 100-pair runs + {tot['n_runs'] - tot['n_full_runs']} partial); "
        f"runs with at least one flip: {tot['runs_with_flip']}.")
    add(f"- Decisions changed: **{tot['flips']}**; gold-YES decisions changed: **{tot['gold_yes_flips']}**; "
        f"distinct pairs flipped: {tot['pairs_flipped']}.")
    add(f"- Baseline mean ΔF1 over the 61 full runs: {fmt(res['baseline']['mean_df1'])} "
        f"(flips {res['baseline']['flips']}, gold-YES flips {res['baseline']['gold_yes_flips']}).")
    fp = res["flip_purity"]
    add(f"- Flip purity: {fp['gold_no']}/{fp['total']} flips are gold NO (one-sided 95% Clopper-Pearson lower bound {fp['cp95_lower']:.4f}).")
    add("")
    add("## 2. Leave-one-archetype-out (LOAO, 5 folds)")
    add("")
    add("Each fold evaluates the frozen rule on the held-out archetype alone (fold) and on its complement. "
        "Values are means over the 61 full runs.")
    add("")
    add("| held-out archetype | pairs (gold YES) | disputes | fold flips | fold gold-YES flips | fold ΔF1 | complement flips | complement ΔF1 |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in res["loao"]:
        add(f"| {r['archetype']} | {r['n_pairs']} ({r['n_gold_yes']}) | {r['n_disputes']} | "
            f"{r['fold_flips']} | {r['fold_gold_yes_flips']} | {fmt(r['fold_df1'])} | "
            f"{r['complement_flips']} | {fmt(r['complement_df1'])} |")
    add("")
    add("The rule fires only in archetypes whose pairs cite narrowed or cautionary authorities; the two archetypes "
        "with zero flips (model-weight release and privacy/publicity) have no stale-authority distractors and no "
        "weakened-authority citations in this set.")
    add("")
    add("## 3. Leave-one-dispute-out (LODO, 27 folds)")
    add("")
    ls = res["lodo"]["summary"]
    add(f"- Folds: {ls['n_folds']}; folds with any gold-YES flip: {ls['folds_gold_yes_flip']}; "
        f"ΔF1 range {fmt(ls['df1_min'])} ({ls['df1_min_dispute']}) to {fmt(ls['df1_max'])} ({ls['df1_max_dispute']}).")
    add(f"- Flips per fold range {ls['flips_min']}--{ls['flips_max']}.")
    add(f"- Disputes carrying flips (across all 66 runs): " +
        ", ".join(f"{k} ({v})" for k, v in ls["flips_by_dispute"].items()) + ".")
    add("")
    add("| dispute | pairs | flips with dispute excluded (full runs) | ΔF1 excluding dispute | influence (full − excl.) |")
    add("|---|---:|---:|---:|---:|")
    for r in ls["top_influence"]:
        add(f"| {r['dispute']} | {r['n_pairs']} | {r['flips']} | {fmt(r['df1'])} | {fmt(r['influence'])} |")
    add("")
    add("(The six folds with the largest influence are shown; all 27 folds are in the CSV.)")
    add("")
    add("## 4. Corrected dispute-cluster bootstrap and dispute-blocked 2-fold")
    add("")
    cb = res["cluster_bootstrap"]
    add(f"- Dispute-cluster bootstrap ({cb['resamples']} resamples of the 27 disputes, seed {cb['seed']}): "
        f"observed mean ΔF1 {fmt(cb['observed_mean_df1'])}; bootstrap mean {fmt(cb['bootstrap_mean'])}; "
        f"95% CI [{fmt(cb['ci95'][0])}, {fmt(cb['ci95'][1])}]; positive in {100 * cb['share_positive']:.1f}% of resamples.")
    cv = res["dispute_blocked_cv"]
    add(f"- Dispute-blocked 2-fold ({cv['splits']} random dispute splits, seed {cv['seed']}): held-out mean ΔF1 "
        f"{fmt(cv['held_out_mean_df1'])} (range {fmt(cv['held_out_min'])} to {fmt(cv['held_out_max'])}), "
        f"mean held-out flips {cv['held_out_flips_mean']:.2f} (max {cv['held_out_flips_max']}), "
        f"gold-YES flips held-out {cv['gold_yes_flips_held_out']} / discovery {cv['gold_yes_flips_discovery']}, "
        f"splits with any held-out flip {cv['splits_with_any_held_out_flip']}/{cv['splits']}.")
    add("")
    add("These two rows replace the earlier numbers in `support_gate_summary.md`, which grouped records by the "
        "prediction file name; the open-weight and API runs share file names, so that grouping merged distinct runs. "
        "The frozen-rule totals (258 flips, all gold NO) do not change.")
    add("")
    gr = res["gold_yes_risk"]
    add("## 5. Gold-YES weakened-authority risk (sensitivity on registry and pair data)")
    add("")
    add(f"- Gold-YES pairs: {gr['n_gold_yes']}; open authorities in their passages: "
        + ", ".join(f"{k} open × {v}" for k, v in sorted(gr["gold_yes_open_counts"].items())) + ".")
    add(f"- Pairs with exactly one open authority: {', '.join(gr['single_open_gold_yes_pairs'])}; their sole "
        f"open authority is `{next(iter(gr['sole_doc'].values()))}`.")
    h66 = gr["cited_open_hist_all66"]
    add(f"- Across the 66 stored runs, gold-YES YES answers by cited open-authority count: "
        + ", ".join(f"{k}: {v}" for k, v in sorted(h66.items())) +
        f" (zero-open answers are left unchanged: {gr['zero_reasons_all66']}).")
    expo = gr["single_open_per_full_run"]
    add(f"- Single-open-support exposure: across the 61 full runs {gr['cited_open_hist_full61'].get(1, 0)} of "
        f"{sum(gr['cited_open_hist_full61'].values())} gold-YES YES answers cite exactly one open authority; "
        f"per full run this is {expo['min']}--{expo['max']} answers (median {expo['median']}).")
    add("- Authorities most often cited as the sole open support of a gold-YES answer (all 66 runs): " +
        ", ".join(f"`{k}` ({v})" for k, v in list(gr["sole_authority_all66"].items())[:10]) +
        f"; {len(gr['sole_authority_all66'])} authorities in total.")
    cf = gr["counterfactual"]
    a = cf["pair_restricted_single_open"]
    add(f"- Counterfactual (the sole open authority of the three single-open gold-YES pairs reclassified narrowed, "
        f"pair-restricted): {a['flips']} flips in the 61 full runs, of which {a['gold_yes_flips']} are gold-YES "
        f"answers and {a['flips'] - a['gold_yes_flips']} are the usual gold-NO flips; mean ΔF1 over the 61 full runs "
        f"falls from {fmt(res['baseline']['mean_df1'])} to {fmt(a['mean_df1'])} (range {fmt(a['min_df1'])} to "
        f"{fmt(a['max_df1'])}; {a['runs_negative']}/{a['runs']} runs negative).")
    add("")
    add(f"- Counterfactual (same authority weakened wherever it appears, 8 pairs: 3 gold YES, 5 gold NO): flips "
        f"{cf['global_authority']['flips']}, gold-YES flips {cf['global_authority']['gold_yes_flips']}, mean ΔF1 "
        f"{fmt(cf['global_authority']['mean_df1'])} (range {fmt(cf['global_authority']['min_df1'])} to "
        f"{fmt(cf['global_authority']['max_df1'])}; {cf['global_authority']['runs_negative']}/{cf['global_authority']['runs']} runs negative).")
    add("")
    add(f"- Break-even: in the 61 full runs, wrongly abstaining k currently-correct gold-YES answers erases the gate's "
        f"F1 gain at k = " + ", ".join(f"{k}: {v} runs" for k, v in gr["break_even_dist"].items()) +
        f" (minimum {gr['break_even_min']}, median {gr['break_even_median']}, maximum {gr['break_even_max']}).")
    add("")
    add("Reading: the support gate's gain is fragile to gold-YES false abstentions: a typical full run has "
        f"{expo['median']} gold-YES answers resting on a single cited open authority, while losing "
        f"{gr['break_even_median']} gold-YES answers would already erase the gain. No gold-YES is abstained on the "
        "released 100 pairs, but the 3 single-open gold-YES pairs and the 1,104 single-open cited gold-YES answers "
        "(66 runs; 1,064 in the 61 full runs) "
        "show that a single registry error (e.g. one authority reclassified weakened) could flip the sign of the gate's "
        "net effect.")
    add("")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "n_pairs", "n_disputes", "flips", "gold_yes_flips",
                    "df1", "complement_df1", "influence"])
        for r in res["loao"]:
            w.writerow(["loao", r["archetype"], r["n_pairs"], r["n_disputes"], r["fold_flips"],
                        r["fold_gold_yes_flips"], round(r["fold_df1"], 4),
                        round(r["complement_df1"], 4), ""])
        for r in res["lodo"]["rows"]:
            w.writerow(["lodo", r["dispute"], r["n_pairs"], "", r["flips"], r["gold_yes_flips"],
                        round(r["df1"], 4), "", round(r["influence"], 4)])
        cb = res["cluster_bootstrap"]
        w.writerow(["cluster_bootstrap", f"{cb['resamples']}_resamples", "", cb["n_disputes"],
                    "", "", round(cb["observed_mean_df1"], 4), round(cb["bootstrap_mean"], 4),
                    f"[{cb['ci95'][0]},{cb['ci95'][1]}]"])
        cv = res["dispute_blocked_cv"]
        w.writerow(["dispute_blocked_2fold", f"{cv['splits']}_splits", "", "", "", "",
                    round(cv["held_out_mean_df1"], 4),
                    round(cv["held_out_min"], 4), round(cv["held_out_max"], 4)])
        gr = res["gold_yes_risk"]
        w.writerow(["gold_yes_structure", "n_gold_yes", gr["n_gold_yes"], "", "", "", "", "", ""])
        for k, v in gr["cited_open_hist_all66"].items():
            w.writerow(["gold_yes_cited_open_hist_all66", str(k), v, "", "", "", "", "", ""])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--out", type=Path, default=Path("outputs/support_gate_cv_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/support_gate_cv_summary.csv"))
    args = ap.parse_args()
    data = aea.load_jsonl(args.data)
    res = compute_all(data, args.preds_dir)
    md = render_md(res)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    write_csv(args.csv, res)
    print(md)


if __name__ == "__main__":
    main()
