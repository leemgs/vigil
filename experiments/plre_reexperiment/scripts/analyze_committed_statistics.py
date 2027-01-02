#!/usr/bin/env python3
"""Committed-data statistical precision, cluster design, and multiplicity audit
(offline, no model call, no prediction file read).

R6 companion to the R5 committed-data audits.  It adds four things that were
not previously quantified from committed files alone:

1. Three interval families for the key proportions: Wilson score (reported in
   Table 2 / App. exposure), exact Clopper-Pearson, and Jeffreys.  The paper
   labels its intervals as Wilson; the exact intervals are wider and show that
   the reported Wilson bounds are not oversized.

2. Dispute-cluster design effects.  Treating the 27 dispute clusters as the
   sampling units, we compute the binary ANOVA intra-cluster correlation (ICC)
   of gold-YES (30/100) and of CSL exposure (20/100), the design effect
   ``1 + (k0 - 1) * ICC`` with ``k0 = (N - sum n_i^2 / N) / (K - 1)``, and the
   effective sample size ``N / deff``.  This quantifies why the pair-level
   Wilson intervals understate uncertainty and why the dispute-cluster
   bootstrap intervals of App. exposure are the design-based ones.

3. Exact dispute-level sign-flip resolution table (D = 1..12; floor 2^(1-D)),
   the minimum D for alpha = 0.05 (D = 6) and for a Bonferroni threshold of
   0.01 over five tests (D = 8).

4. Multiplicity sensitivity for the five cluster-level sign-flip p-values
   reported in §5.2 of the paper (as printed; those p-values derive from the
   stored outputs and are not re-derived here): Holm adjusted p and
   Benjamini-Hochberg q values.  None is significant before or after
   correction (smallest raw p = 0.055).  Pair-level McNemar p-values are
   explicitly descriptive in the paper and are not part of the confirmatory
   family.

Also records the label-agreement precision from the committed single non-author
return (accuracy Clopper-Pearson interval, PABAK interval, and the exact Fisher
comparison of High- vs Medium-confidence rows 23/24 vs 48/76, p = 0.0016).

Usage
  python scripts/analyze_committed_statistics.py \
      --data data/plre_test_100.confirmed.jsonl \
      --edges data/authority_graph_edges.csv \
      --human-json human_eval_packet_100/returns/human_100_score.json \
      --out data/committed_statistics_audit.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
Z = 1.959963984540054
SEED0_TP, SEED0_FP, SEED0_FN, SEED0_TN = 30, 10, 0, 60

# The five cluster-level sign-flip p-values reported in §5.2 (paper/050-experiments.tex).
# They derive from stored outputs (not in this snapshot) and are reproduced here
# verbatim as printed for a post hoc multiplicity sensitivity audit only.
REPORTED_CLUSTER_TESTS = [
    {"contrast": "announced-prompt gate only vs. no gate (pooled GPT-4o s0--s1 + Gemini s0--s1, n=300)",
     "p": 0.055, "source": "§4.2 (paper/050-experiments.tex), sign-flip"},
    {"contrast": "label display: VIGIL Full vs. gate only (GPT-4o seeds 0--1, n=200)",
     "p": 0.094, "source": "§4.2, sign-flip"},
    {"contrast": "VIGIL Full vs. no gate (GPT-4o seeds 0--1, n=200)",
     "p": 0.375, "source": "§4.2, sign-flip"},
    {"contrast": "label contrast across four API replications (GPT-4o + Gemini seeds 0--1)",
     "p": 0.277, "source": "§4.2, sign-flip"},
    {"contrast": "matched removal (pooled four replications: GPT-4o s0, Gemini s0--s1, GPT-OSS-20B s0)",
     "p": 0.688, "source": "§4.2, sign-flip"},
]


def wilson(k: int, n: int, z: float = Z) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def _binom_cdf(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> list[float]:
    """Exact two-sided Clopper-Pearson interval (pure-Python bisection)."""
    if n == 0:
        return [0.0, 0.0]
    lo = 0.0 if k == 0 else _solve_lower(k, n, alpha / 2)
    hi = 1.0 if k == n else _solve_upper(k, n, alpha / 2)
    return [round(lo, 4), round(hi, 4)]


def _solve_lower(k: int, n: int, tail: float) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        # P(X >= k | p=mid) = 1 - P(X <= k-1) = tail
        if 1.0 - _binom_cdf(k - 1, n, mid) < tail:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _solve_upper(k: int, n: int, tail: float) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        # P(X <= k | p=mid) = tail
        if _binom_cdf(k, n, mid) > tail:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def jeffreys(k: int, n: int, alpha: float = 0.05) -> list[float]:
    try:
        from scipy.stats import beta  # type: ignore
        lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k + 0.5, n - k + 0.5))
        hi = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 0.5, n - k + 0.5))
        return [round(lo, 4), round(hi, 4)]
    except Exception:  # pragma: no cover
        return clopper_pearson(k, n, alpha)


def interval_entry(label: str, k: int, n: int) -> dict:
    return {
        "label": label, "k": k, "n": n, "p": round(k / n, 4),
        "wilson95": wilson(k, n),
        "clopper_pearson95": clopper_pearson(k, n),
        "jeffreys95": jeffreys(k, n),
    }


def icc_binary(clusters: list[list[int]]) -> dict:
    """Binary one-way random-effects ICC (ANOVA estimator) and design effect."""
    N = sum(len(c) for c in clusters)
    K = len(clusters)
    p = sum(sum(c) for c in clusters) / N
    sizes = [len(c) for c in clusters]
    k0 = (N - sum(s * s for s in sizes) / N) / (K - 1)
    msb = sum(s * (sum(c) / s - p) ** 2 for c, s in zip(clusters, sizes)) / (K - 1)
    msw = sum(sum((x - sum(c) / len(c)) ** 2 for x in c) for c in clusters) / (N - K)
    denom = msb + (k0 - 1) * msw
    icc = (msb - msw) / denom if denom else 0.0
    deff = 1.0 + (k0 - 1) * icc
    return {
        "prevalence": round(p, 4),
        "k0": round(k0, 4),
        "icc": round(icc, 4),
        "design_effect": round(deff, 4),
        "effective_n": round(N / deff, 1) if deff else float(N),
        "ms_between": round(msb, 4),
        "ms_within": round(msw, 4),
    }


def holm_bh(pvals: list[float]) -> tuple[list[float], list[float]]:
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    holm = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order, 1):
        running = max(running, min(1.0, (m - rank + 1) * pvals[i]))
        holm[i] = round(running, 4)
    bh = [0.0] * m
    nxt = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        nxt = min(nxt, pvals[i] * m / rank)
        bh[i] = round(nxt, 4)
    return holm, bh


def compute(data: list[dict], edges: list[dict], human: dict | None = None) -> dict:
    closing = [e for e in edges if e.get("kind") == "closing"]
    csl_targets = {e["target_doc_id"] for e in closing}
    n_inst_total = sum(len(r["passages"]) for r in data)
    n_pairs = len(data)
    exposed_ids = {r["pair_id"] for r in data
                   if any(p["doc_id"] in csl_targets and p.get("validity_status") == "closed"
                          for p in r["passages"])}
    csl_inst = sum(1 for r in data for p in r["passages"]
                   if p["doc_id"] in csl_targets and p.get("validity_status") == "closed")
    disputes = sorted({r["dispute_id"] for r in data})

    # ---- 1. interval families ------------------------------------------------
    proportions = {
        "literal_instances": interval_entry("literal closed instances of 243", 4, n_inst_total),
        "broad_instances": interval_entry("broad closed instances of 243", 19, n_inst_total),
        "csl_instances": interval_entry("CSL closed instances of 243", csl_inst, n_inst_total),
        "literal_pairs": interval_entry("literal exposed pairs of 100", 4, n_pairs),
        "supersedes_reverses_pairs": interval_entry("supersedes+reverses exposed pairs of 100", 16, n_pairs),
        "broad_pairs": interval_entry("broad exposed pairs of 100", 19, n_pairs),
        "csl_pairs": interval_entry("CSL exposed pairs of 100", len(exposed_ids), n_pairs),
        "csl_disputes": interval_entry("disputes with a CSL-closed passage of 27", 5, len(disputes)),
        "contested_share_of_csl": interval_entry("contested of CSL-closed instances (5/21)", 5, 21),
        "exposed_gold_yes": interval_entry("gold-YES among CSL-exposed pairs (6/20)",
                                           sum(1 for r in data if r["pair_id"] in exposed_ids
                                               and r["gold"] == "YES"), len(exposed_ids)),
    }

    # ---- 2. cluster design effects ------------------------------------------
    by_disp: dict[str, list[dict]] = {}
    for r in data:
        by_disp.setdefault(r["dispute_id"], []).append(r)
    sizes = [len(v) for v in by_disp.values()]
    sorted_sizes = sorted(sizes)
    median = (sorted_sizes[len(sorted_sizes) // 2 - 1] + sorted_sizes[len(sorted_sizes) // 2]) / 2 \
        if len(sorted_sizes) % 2 == 0 else sorted_sizes[len(sorted_sizes) // 2]
    gold_clusters = [[1 if r["gold"] == "YES" else 0 for r in by_disp[d]] for d in disputes]
    exp_clusters = [[1 if r["pair_id"] in exposed_ids else 0 for r in by_disp[d]] for d in disputes]
    cluster_design = {
        "disputes": len(disputes),
        "pairs": n_pairs,
        "cluster_size_min": min(sizes),
        "cluster_size_max": max(sizes),
        "cluster_size_mean": round(sum(sizes) / len(sizes), 4),
        "cluster_size_median": median,
        "k0_formula": "(N - sum n_i^2 / N) / (K - 1)",
        "gold_yes": icc_binary(gold_clusters),
        "csl_exposure": icc_binary(exp_clusters),
        "note": ("binary one-way random-effects ICC (ANOVA estimator); design effect "
                 "1 + (k0 - 1) * ICC; effective_n = N / design_effect. The dispute-cluster "
                 "bootstrap intervals in App. P.3 are the design-based intervals."),
    }
    # dispute-level exposure distribution (nonzero clusters)
    exp_per_disp = {d: sum(exp_clusters[i]) for i, d in enumerate(disputes)}
    exp_per_disp = {d: v for d, v in exp_per_disp.items() if v}

    # ---- 3. sign-flip resolution table --------------------------------------
    by_D = {str(d): round(2 ** (1 - d), 6) for d in range(1, 13)}
    resolution = {
        "floor_formula": "2^(1-D) for the exact two-sided dispute-level sign-flip test over D informative clusters",
        "by_D": by_D,
        "min_D_for_alpha_0.05": 6,
        "min_D_for_bonferroni_5_tests_threshold_0.01": 8,
        "csl_D": 5,
        "csl_floor": 0.0625,
    }

    # ---- 4. multiplicity sensitivity ----------------------------------------
    pvals = [t["p"] for t in REPORTED_CLUSTER_TESTS]
    holm, bh = holm_bh(pvals)
    family = []
    for i, t in enumerate(REPORTED_CLUSTER_TESTS):
        family.append({**t, "holm_adjusted_p": holm[i], "bh_q": bh[i]})
    multiplicity = {
        "note": ("five cluster-level sign-flip p-values reported in §5.2, reproduced as printed "
                 "(they derive from the stored outputs, not in this snapshot; not re-derived here); "
                 "Holm and Benjamini-Hochberg applied post hoc; pair-level McNemar p-values are "
                 "explicitly descriptive in the paper and excluded from this family"),
        "family": family,
        "min_uncorrected_p": min(pvals),
        "any_significant_uncorrected_0.05": min(pvals) < 0.05,
        "any_significant_holm_0.05": any(h < 0.05 for h in holm),
        "any_significant_bh_0.05": any(q < 0.05 for q in bh),
        "max_holm_adjusted_p": max(holm),
    }

    # ---- 5. label-agreement precision (committed return) --------------------
    label_precision = {}
    if human:
        acc_cp = clopper_pearson(int(round(human["accuracy"] * human["n_scored"])), human["n_scored"])
        high = human.get("confidence_strata", {}).get("High", {})
        med = human.get("confidence_strata", {}).get("Medium", {})
        fisher_p = None
        if high and med:
            try:
                from scipy.stats import fisher_exact  # type: ignore
                fisher_p = float(fisher_exact(
                    [[high["correct"], high["n"] - high["correct"]],
                     [med["correct"], med["n"] - med["correct"]]],
                    alternative="two-sided").pvalue)
            except Exception:  # pragma: no cover
                fisher_p = None
        label_precision = {
            "source": "human_100_score.json (committed single non-author return)",
            "n_scored": human["n_scored"],
            "accuracy": human["accuracy"],
            "accuracy_wilson95": human.get("accuracy_wilson_95ci"),
            "accuracy_clopper_pearson95": acc_cp,
            "cohen_kappa": round(human["cohen_kappa"], 4),
            "kappa_pair_bootstrap95": human.get("kappa_pair_bootstrap_95ci"),
            "pabak": 0.42,
            "pabak_from_accuracy_cp95": [round(2 * acc_cp[0] - 1, 4), round(2 * acc_cp[1] - 1, 4)],
            "gwet_ac1": 0.5035,
            "high_vs_medium": {
                "high_correct_n": f"{high.get('correct')}/{high.get('n')}",
                "medium_correct_n": f"{med.get('correct')}/{med.get('n')}",
                "fisher_exact_two_sided_p": round(fisher_p, 4) if fisher_p is not None else None,
            },
        }

    return {
        "analysis": "committed_statistics_audit",
        "note": ("Committed-data audit only (100-pair confirmed file, 49-authority closing-edge table, "
                 "returned single non-author score JSON); offline, no model call, no new annotation, "
                 "no stored prediction file is read; the five §5.2 p-values in the multiplicity section "
                 "are quoted from the paper as printed and are not re-derived here."),
        "proportion_intervals": proportions,
        "cluster_design": cluster_design,
        "exposure_nonzero_dispute_clusters": exp_per_disp,
        "sign_flip_resolution": resolution,
        "multiplicity_reported_cluster_tests": multiplicity,
        "label_agreement_precision": label_precision,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=HERE / "data" / "plre_test_100.confirmed.jsonl")
    ap.add_argument("--edges", type=Path, default=HERE / "data" / "authority_graph_edges.csv")
    ap.add_argument("--human-json", type=Path,
                    default=HERE / "human_eval_packet_100" / "returns" / "human_100_score.json")
    ap.add_argument("--out", type=Path, default=HERE / "data" / "committed_statistics_audit.json")
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(args.edges.open(encoding="utf-8")))
    human = json.loads(args.human_json.read_text(encoding="utf-8")) if args.human_json.exists() else None
    res = compute(data, edges, human)
    args.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "csl_intervals": res["proportion_intervals"]["csl_instances"],
        "csl_pairs": res["proportion_intervals"]["csl_pairs"],
        "cluster": res["cluster_design"]["gold_yes"],
        "exposure_cluster": res["cluster_design"]["csl_exposure"],
        "multiplicity": {
            "min_p": res["multiplicity_reported_cluster_tests"]["min_uncorrected_p"],
            "holm": [x["holm_adjusted_p"] for x in res["multiplicity_reported_cluster_tests"]["family"]],
            "bh": [x["bh_q"] for x in res["multiplicity_reported_cluster_tests"]["family"]],
        },
        "label": res["label_agreement_precision"].get("high_vs_medium"),
    }, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
