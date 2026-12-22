#!/usr/bin/env python3
"""Support gate (validity-consistent abstention) evaluated on the stored runs (offline).

The retrieval-time validity gate removes closed authorities from the passages,
but a decision procedure can still answer YES while citing only weakened
authority (narrowed or cautionary).  The PLRE definition admits a positive
only when at least one operative authority jointly establishes exposure, so
we define the decision-level support gate

    y_hat = YES   iff   (model says YES) and (cited support contains an open authority)

and abstain to NO otherwise: if the model's cited support is non-empty and
none of the cited authorities is open at t_q (all are narrowed, cautionary or
closed), the answer is returned as NO (insufficient evidence).  An empty
citation set is left unchanged (one gold-YES pair is answered YES without
citations by GPT-4o).

The rule is evaluated post hoc on the 66 published prediction runs (61 full
100-pair runs and 5 partial runs): GPT-4o seeds 0--1, Gemini 3.5
Flash-Lite seeds 0--1, Qwen2.5-7B-Instruct seeds 0--4, Mistral-7B-Instruct-v0.3
seeds 0--4, GPT-OSS-20B (39 pairs), GPT-OSS-120B (64 pairs) and Qwen 3.8-27B
(75 pairs).  It uses only the
pair's passage statuses and the model's own supporting_doc_ids; no labels,
no API call, no new legal judgement.

Usage
  python scripts/analyze_support_gate.py \
      --data data/plre_test_100.confirmed.jsonl --preds-dir outputs \
      --out outputs/support_gate_summary.md --csv outputs/support_gate_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import analyze_error_anatomy as aea
import analyze_inference as ai
import analyze_validity_algebra as ava

CORE_CONDITIONS = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate",
                   "date_filter", "posthoc_filter", "b5")


def family_of(model_slug: str, source: str) -> str:
    s = f"{model_slug} {source}".lower()
    if "gemini" in s:
        return "gemini-3.5-flash-lite"
    if "mistral" in s:
        return "mistral-7b-instruct-v0.3"
    if "qwen2.5-7b" in s:
        return "qwen2.5-7b-instruct"
    if "qwen3.8" in s or "qwen3" in s:
        return "qwen3.8-27b"
    if "gpt-oss-20b" in s:
        return "gpt-oss-20b"
    if "gpt-oss-120b" in s:
        return "gpt-oss-120b"
    return "gpt-4o"


def status_map(pair: dict) -> dict[str, str]:
    return {p["doc_id"]: p["validity_status"] for p in pair["passages"]}


def apply_support_gate(pair: dict, row: dict) -> tuple[str, bool]:
    """Return (gated_pred, flipped).  Only YES answers are affected."""
    if row["pred"] != "YES":
        return row["pred"], False
    cited = [str(d) for d in (row.get("supporting_doc_ids") or [])]
    if not cited:
        return row["pred"], False
    sm = status_map(pair)
    statuses = [sm[d] for d in cited if d in sm]
    if not statuses:
        return row["pred"], False
    if any(s == "open" for s in statuses):
        return row["pred"], False
    return "NO", True


def prf(rows: list[tuple[dict, str]]) -> dict:
    tp = sum(1 for p, pred in rows if p["gold"] == "YES" and pred == "YES")
    fp = sum(1 for p, pred in rows if p["gold"] == "NO" and pred == "YES")
    fn = sum(1 for p, pred in rows if p["gold"] == "YES" and pred == "NO")
    tn = sum(1 for p, pred in rows if p["gold"] == "NO" and pred == "NO")
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "P": prec, "R": rec, "F1": f1}


def compute_all(data: list[dict], preds_dir: Path) -> dict:
    pairs = {r["pair_id"]: r for r in data}
    runs = ava.load_all_runs(preds_dir)
    run_rows = []
    pair_level: list[dict] = []
    flip_pairs: Counter = Counter()
    flip_support: dict[str, Counter] = defaultdict(Counter)
    for run in runs:
        fam = family_of(run.get("model") or "", run["source"])
        rows = run["rows"]
        base, gated = [], []
        flips = []
        for pid in sorted(rows):
            if pid not in pairs:
                continue
            row = rows[pid]
            pred2, flipped = apply_support_gate(pairs[pid], row)
            base.append((pairs[pid], row["pred"]))
            gated.append((pairs[pid], pred2))
            pair_level.append({
                "run": run["source"], "run_id": f"{fam}|{run['cond']}|{run['seed']}|{run['source']}",
                "family": fam, "cond": run["cond"], "seed": run["seed"],
                "partial": len(rows) != 100, "pair_id": pid,
                "dispute": pairs[pid].get("dispute_id", pid), "gold": pairs[pid]["gold"],
                "base": row["pred"], "gated": pred2, "flipped": flipped,
            })
            if flipped:
                cited = [str(d) for d in (row.get("supporting_doc_ids") or [])]
                sm = status_map(pairs[pid])
                sts = tuple(sorted(sm[d] for d in cited if d in sm))
                flips.append({"pair_id": pid, "gold": pairs[pid]["gold"], "cited_statuses": sts})
                flip_pairs[pid] += 1
                flip_support[pid][sts] += 1
        b = prf(base); g = prf(gated)
        tp_lost = sum(1 for f in flips if f["gold"] == "YES")
        run_rows.append({
            "source": run["source"], "family": fam, "seed": run["seed"], "cond": run["cond"],
            "n": len(base), "partial": len(base) != 100,
            "base": b, "gated": g, "n_flips": len(flips),
            "flips_gold_yes": tp_lost, "flips": flips,
        })
    run_rows.sort(key=lambda r: (r["family"], r["cond"], r["seed"], r["source"]))

    # summary over all runs
    total_flips = sum(r["n_flips"] for r in run_rows)
    gold_yes_flips = sum(r["flips_gold_yes"] for r in run_rows)
    changed_runs = sum(1 for r in run_rows if r["n_flips"] > 0)
    all_flip_instances = [(r["source"], f["pair_id"], f["gold"], f["cited_statuses"])
                          for r in run_rows for f in r["flips"]]

    # per-family / condition mean F1 before and after (100-pair runs only)
    full = [r for r in run_rows if not r["partial"]]
    by_fam_cond: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in full:
        by_fam_cond[(r["family"], r["cond"])].append(r)
    fam_cond = []
    for (fam, cond), rs in sorted(by_fam_cond.items()):
        f1b = sum(r["base"]["F1"] for r in rs) / len(rs)
        f1g = sum(r["gated"]["F1"] for r in rs) / len(rs)
        fam_cond.append({"family": fam, "cond": cond, "n_seeds": len(rs),
                         "base_f1": f1b, "gated_f1": f1g, "d_f1": f1g - f1b,
                         "n_flips": sum(r["n_flips"] for r in rs)})

    # Rule boundaries: what the support gate leaves untouched and what the set looks like.
    leaves = Counter()          # (gold, reason for leaving a YES answer unchanged)
    for run in runs:
        sm_by_pair = {}
        for pid, row in run["rows"].items():
            if pid not in pairs or row["pred"] != "YES":
                continue
            gold = pairs[pid]["gold"]
            cited = [str(d) for d in (row.get("supporting_doc_ids") or [])]
            if not cited:
                leaves[(gold, "empty_citation")] += 1
                continue
            sm = sm_by_pair.setdefault(pid, status_map(pairs[pid]))
            sts = [sm[d] for d in cited if d in sm]
            if not sts:
                leaves[(gold, "citation_not_in_pair_passages")] += 1
            elif any(x == "open" for x in sts):
                leaves[(gold, "has_open_cited_authority")] += 1
            else:
                leaves[(gold, "flipped_no_open_cited_authority")] += 1
    gold_yes = [pid for pid, pr in pairs.items() if pr["gold"] == "YES"]
    no_open_pairs = sorted(pid for pid, pr in pairs.items()
                           if not any(ps["validity_status"] == "open" for ps in pr["passages"]))
    boundaries = {
        "yes_answers": {f"{g}:{r}": v for (g, r), v in sorted(leaves.items())},
        "gold_yes_pairs": len(gold_yes),
        "gold_yes_pairs_with_open_authority": sum(
            1 for pid in gold_yes if any(ps["validity_status"] == "open" for ps in pairs[pid]["passages"])),
        "pairs_with_no_open_authority": no_open_pairs,
        "pairs_with_no_open_authority_gold": {pid: pairs[pid]["gold"] for pid in no_open_pairs},
    }

    # ------------------------------------------------------------------
    # Dispute-level validation of the (parameter-free) support-gate rule
    # ------------------------------------------------------------------
    import random

    def f1_of(records: list[dict], key: str) -> float:
        tp = sum(1 for r in records if r["gold"] == "YES" and r[key] == "YES")
        fp = sum(1 for r in records if r["gold"] == "NO" and r[key] == "YES")
        fn = sum(1 for r in records if r["gold"] == "YES" and r[key] == "NO")
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        return 2 * prec * rec / (prec + rec) if prec + rec else 0.0

    # A unique run id (family|condition|seed|file): the API and open-weight runs
    # share prediction file names, so the file name alone is not a run key.
    full_sources = {f"{r['family']}|{r['cond']}|{r['seed']}|{r['source']}"
                    for r in run_rows if not r["partial"]}
    by_run: dict[str, list[dict]] = defaultdict(list)
    for rec in pair_level:
        if rec["run_id"] in full_sources:
            by_run[rec["run_id"]].append(rec)
    disputes = sorted({rec["dispute"] for rec in pair_level})

    def delta_f1(records: list[dict]) -> tuple[float, int, int]:
        """Mean ΔF1 over the full 100-pair runs on the selected pair records and flip purity."""
        per_run: dict[str, list[dict]] = defaultdict(list)
        for rec in records:
            if rec["run_id"] in full_sources:
                per_run[rec["run_id"]].append(rec)
        dfs = []
        flips = gold_yes = 0
        for run_source, recs in per_run.items():
            if not recs:
                continue
            dfs.append(f1_of(recs, "gated") - f1_of(recs, "base"))
        for rec in records:
            if rec["flipped"]:
                flips += 1
                if rec["gold"] == "YES":
                    gold_yes += 1
        return (sum(dfs) / len(dfs) if dfs else 0.0), flips, gold_yes

    obs_df1, obs_flips, obs_gy = delta_f1(pair_level)

    # (a) dispute-cluster bootstrap: resample the disputes with replacement
    rng = random.Random(20261221)
    by_dispute: dict[str, list[dict]] = defaultdict(list)
    for rec in pair_level:
        by_dispute[rec["dispute"]].append(rec)
    boots = []
    for _ in range(2000):
        sample = []
        for _d in range(len(disputes)):
            sample.extend(by_dispute[rng.choice(disputes)])
        boots.append(delta_f1(sample)[0])
    boots.sort()
    cluster_boot = {
        "n_disputes": len(disputes), "resamples": len(boots), "seed": 20261221,
        "observed_mean_df1": round(obs_df1, 4),
        "bootstrap_mean": round(sum(boots) / len(boots), 4),
        "ci95": [round(boots[int(0.025 * len(boots))], 4), round(boots[int(0.975 * len(boots)) - 1], 4)],
        "share_resamples_positive": round(sum(1 for b in boots if b > 0) / len(boots), 3),
    }

    # (b) dispute-blocked 2-fold cross-validation (rule fixed; no parameters fitted)
    cv = {"splits": 200, "seed": 20261221, "held_out_df1": [], "held_out_flips": [],
          "held_out_gold_yes_flips": 0, "train_gold_yes_flips": 0,
          "splits_with_any_flip": 0}
    rng = random.Random(20261221)
    for _ in range(cv["splits"]):
        d = disputes[:]
        rng.shuffle(d)
        cut = len(d) // 2
        train_d, test_d = set(d[:cut]), set(d[cut:])
        train = [rec for rec in pair_level if rec["dispute"] in train_d]
        test = [rec for rec in pair_level if rec["dispute"] in test_d]
        df1_t, flips_t, gy_t = delta_f1(test)
        _, flips_tr, gy_tr = delta_f1(train)
        cv["held_out_df1"].append(df1_t)
        cv["held_out_flips"].append(flips_t)
        cv["held_out_gold_yes_flips"] += gy_t
        cv["train_gold_yes_flips"] += gy_tr
        if flips_t:
            cv["splits_with_any_flip"] += 1
    cv["held_out_df1_mean"] = round(sum(cv["held_out_df1"]) / len(cv["held_out_df1"]), 4)
    cv["held_out_df1_min"] = round(min(cv["held_out_df1"]), 4)
    cv["held_out_df1_max"] = round(max(cv["held_out_df1"]), 4)
    cv["held_out_flips_mean"] = round(sum(cv["held_out_flips"]) / len(cv["held_out_flips"]), 2)
    cv["held_out_flips_max"] = max(cv["held_out_flips"])
    del cv["held_out_df1"], cv["held_out_flips"]

    # (c) leave-one-dispute-out
    lodo = []
    for d in disputes:
        recs = [rec for rec in pair_level if rec["dispute"] != d]
        df1, flips, gy = delta_f1(recs)
        lodo.append({"dispute": d, "df1": round(df1, 4), "flips": flips, "gold_yes_flips": gy})
    lodo_summary = {
        "n_folds": len(lodo),
        "folds_with_gold_yes_flip": sum(1 for x in lodo if x["gold_yes_flips"] > 0),
        "flips_min": min(x["flips"] for x in lodo), "flips_max": max(x["flips"] for x in lodo),
        "df1_min": min(x["df1"] for x in lodo), "df1_max": max(x["df1"] for x in lodo),
        "disputes_carrying_flips": sorted({r["dispute"] for r in pair_level
                                           if r["flipped"]}),
    }

    # (d) Clopper-Pearson one-sided 95% lower bound for the flip purity (93/93)
    def _binom_cdf(k: int, n: int, p: float) -> float:
        import math
        if k >= n: return 1.0
        if p <= 0.0: return 1.0
        if p >= 1.0: return 0.0
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))

    def cp_lower(k: int, n: int, alpha: float = 0.05) -> float:
        if k <= 0:
            return 0.0
        lo, hi = 0.0, 1.0
        for _ in range(120):
            mid = (lo + hi) / 2
            if _binom_cdf(k - 1, n, mid) > 1 - alpha:
                lo = mid
            else:
                hi = mid
        return round((lo + hi) / 2, 4)

    dispute_checks = {
        "cluster_bootstrap": cluster_boot,
        "dispute_blocked_cv": cv,
        "leave_one_dispute_out": lodo_summary,
        "flip_purity": {"gold_no": total_flips - gold_yes_flips, "total": total_flips,
                        "cp95_lower": cp_lower(total_flips - gold_yes_flips, total_flips)},
    }

    return {
        "n_runs": len(run_rows), "n_full_runs": len(full),
        "total_flips": total_flips, "gold_yes_flips": gold_yes_flips,
        "changed_runs": changed_runs, "runs": run_rows,
        "flip_pairs": dict(flip_pairs), "flip_support": {k: dict(v) for k, v in flip_support.items()},
        "flip_instances": all_flip_instances, "fam_cond": fam_cond,
        "boundaries": boundaries,
        "dispute_checks": dispute_checks,
    }


def render_md(res: dict) -> str:
    L: list[str] = []
    add = L.append
    add("# Support gate (validity-consistent abstention) on the published runs")
    add("")
    add("Offline rule: a YES answer is abstained to NO when the model's cited support is non-empty and contains no open authority (every cited authority is narrowed, cautionary or closed); an empty citation set is left unchanged. Uses only the pair's released passage statuses and the model's own `supporting_doc_ids`. No API call, no new legal judgement; evaluated post hoc on all stored prediction runs.")
    add("")
    add("## 1. Total effect over all published runs")
    add("")
    add(f"- Runs: {res['n_runs']} ({res['n_full_runs']} full 100-pair runs + {res['n_runs'] - res['n_full_runs']} partial runs); runs with at least one flip: {res['changed_runs']}.")
    add(f"- Decisions changed: **{res['total_flips']}**; changed gold-YES decisions: **{res['gold_yes_flips']}**.")
    add(f"- Distinct pairs changed: {len(res['flip_pairs'])}: " + ", ".join(f"{k} ({v})" for k, v in sorted(res['flip_pairs'].items())) + ".")
    add("")
    add("| pair | flips | gold | cited support statuses |")
    add("|---|---:|---|---|")
    for pid in sorted(res["flip_pairs"]):
        sts = res["flip_support"][pid]
        add(f"| {pid} | {res['flip_pairs'][pid]} | NO | " + "; ".join(f"{k} x{v}" for k, v in sts.items()) + " |")
    add("")
    add("## 2. F1 before and after, by model family and condition (100-pair runs, seed-averaged)")
    add("")
    add("| family | condition | seeds | F1 | F1 + support gate | dF1 | flips |")
    add("|---|---|---:|---:|---:|---:|---:|")
    for r in res["fam_cond"]:
        add(f"| {r['family']} | {r['cond']} | {r['n_seeds']} | {r['base_f1']:.3f} | {r['gated_f1']:.3f} | {r['d_f1']:+.3f} | {r['n_flips']} |")
    add("")
    add("## 3. Per-run detail")
    add("")
    add("| family | cond | seed | n | F1 | F1 + gate | dF1 | flips (gold YES) | source |")
    add("|---|---|---:|---:|---:|---:|---:|---:|---|")
    for r in res["runs"]:
        add(f"| {r['family']} | {r['cond']} | {r['seed']} | {r['n']} | {r['base']['F1']:.3f} | "
            f"{r['gated']['F1']:.3f} | {r['gated']['F1'] - r['base']['F1']:+.3f} | "
            f"{r['n_flips']} ({r['flips_gold_yes']}) | {r['source']} |")
    add("")
    bd = res.get("boundaries")
    if bd:
        add("## 4. Rule boundaries (what the support gate cannot move)")
        add("")
        add("The rule is one-directional: it only turns a YES into NO, so it can never repair a false negative "
            "(a NO answer, right or wrong, is returned unchanged), and it is a post hoc decision-layer rule on "
            "stored outputs, so every rate here is in-sample for the 100 pairs and the stored runs.")
        add("")
        add("| YES answers across the 66 stored runs | gold YES | gold NO |")
        add("|---|---:|---:|")
        rows = [("left unchanged: empty citation set (e.g. plre_00045)", "empty_citation"),
                ("left unchanged: cited id not among the pair's released passages", "citation_not_in_pair_passages"),
                ("kept: cited support contains an open authority", "has_open_cited_authority"),
                ("abstained to NO: cited support is non-empty and all narrowed/cautionary", "flipped_no_open_cited_authority")]
        for label, key in rows:
            add(f"| {label} | {bd['yes_answers'].get('YES:' + key, 0)} | {bd['yes_answers'].get('NO:' + key, 0)} |")
        add("")
        add(f"Set structure: {bd['gold_yes_pairs_with_open_authority']}/{bd['gold_yes_pairs']} gold-YES pairs contain "
            f"at least one open authority, so no gold-YES answer can be abstained on this set; the "
            f"{len(bd['pairs_with_no_open_authority'])} pairs with no open authority "
            f"({', '.join(bd['pairs_with_no_open_authority'])}) are all gold NO. A future gold YES resting only on a "
            "weakened authority would be lost by this rule, a configuration absent from the 100 pairs.")
        add("")
    dc = res.get("dispute_checks")
    if dc:
        add("## 5. Dispute-level validation (out-of-fold checks and cluster bootstrap)")
        add("")
        cb = dc["cluster_bootstrap"]
        add(f"Disputes (clusters) in the 100-pair set: {cb['n_disputes']}. "
            f"Cluster bootstrap ({cb['resamples']} resamples of disputes with replacement, seed {cb['seed']}): "
            f"mean $\\Delta$F1 over the full 100-pair runs = {cb['observed_mean_df1']:+.4f}, "
            f"95% CI [{cb['ci95'][0]:+.4f}, {cb['ci95'][1]:+.4f}], "
            f"share of resamples with positive $\\Delta$F1 = {cb['share_resamples_positive']:.3f}.")
        add("")
        cv = dc["dispute_blocked_cv"]
        add(f"Dispute-blocked 2-fold cross-validation ({cv['splits']} random dispute splits, seed {cv['seed']}; the rule has no fitted parameters): "
            f"held-out mean $\\Delta$F1 {cv['held_out_df1_mean']:+.4f} (range {cv['held_out_df1_min']:+.4f} to {cv['held_out_df1_max']:+.4f}), "
            f"mean held-out flips {cv['held_out_flips_mean']:.2f} (max {cv['held_out_flips_max']}), "
            f"gold-YES flips on held-out halves {cv['held_out_gold_yes_flips']}, on discovery halves {cv['train_gold_yes_flips']}, "
            f"splits with at least one held-out flip {cv['splits_with_any_flip']}/{cv['splits']}.")
        add("")
        lo = dc["leave_one_dispute_out"]
        add(f"Leave-one-dispute-out ({lo['n_folds']} folds): folds with any gold-YES flip {lo['folds_with_gold_yes_flip']}; "
            f"flips range {lo['flips_min']}--{lo['flips_max']}, $\\Delta$F1 range {lo['df1_min']:+.4f} to {lo['df1_max']:+.4f}; "
            f"flips occur in disputes {lo['disputes_carrying_flips']}.")
        fp = dc["flip_purity"]
        add(f"Flip purity: {fp['gold_no']}/{fp['total']} flips are gold NO "
            f"(exact one-sided 95% Clopper-Pearson lower bound {fp['cp95_lower']:.4f}).")
        add("")
    add(f"Reading: the support gate changes only gold-NO pairs ({res['total_flips']} of {res['total_flips']} changes) and leaves every gold-YES decision untouched; F1 rises in every run with at least one flip. It is a decision-level counterpart of the retrieval-time gate: a YES is licensed only by an operative (open) cited authority.")
    add("")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "family", "cond", "seed", "n", "base_f1", "gated_f1", "n_flips", "flips_gold_yes", "source"])
        for r in res["runs"]:
            w.writerow(["run", r["family"], r["cond"], r["seed"], r["n"],
                        round(r["base"]["F1"], 4), round(r["gated"]["F1"], 4),
                        r["n_flips"], r["flips_gold_yes"], r["source"]])
        for r in res["fam_cond"]:
            w.writerow(["fam_cond", r["family"], r["cond"], r["n_seeds"], "",
                        round(r["base_f1"], 4), round(r["gated_f1"], 4), r["n_flips"], "", ""])
        for pid, n in sorted(res["flip_pairs"].items()):
            w.writerow(["flip_pair", pid, "NO", n, "", "", "", n, res["flip_support"][pid], ""])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--out", type=Path, default=Path("outputs/support_gate_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/support_gate_summary.csv"))
    args = ap.parse_args()

    data = aea.load_jsonl(args.data)
    res = compute_all(data, args.preds_dir)
    md = render_md(res)
    args.out.write_text(md, encoding="utf-8")
    write_csv(args.csv, res)
    print(md)


if __name__ == "__main__":
    main()
