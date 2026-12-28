#!/usr/bin/env python3
"""Post hoc equivalence (TOST) analysis on the dispute-cluster bootstrap (offline).

Reviewers asked (Q4 / W1) whether the "gate-only gain is prompt wording" claim
can be backed by an equivalence test at the 27 dispute clusters (D = 8 / 7 for
the announced prompt and the GPT-4o label display).  No equivalence margin was
pre-registered, so this script does NOT turn the design into a confirmatory
equivalence test.  It reports an explicitly post hoc, exploratory TOST on the
same dispute-cluster bootstrap distribution that produces the primary interval
of Table 44 (27 disputes resampled with replacement, all pairs of a dispute
enter together, F1 recomputed for both conditions in every resample):

  * the dispute-cluster bootstrap distribution of dF1 = F1(A) - F1(B) for the
    four primary pooled contrasts of Table 44
    (removal matched; announced prompt; GPT-4o label display; Full vs no gate);
  * the 95% and 90% percentile intervals and the bootstrap SD;
  * for a declared grid of equivalence margins delta in {3, 5, 8, 10, 12, 15,
    20} F1 points, the two one-sided bootstrap p-values
        p1 = P*(dF1* <= -delta), p2 = P*(dF1* >= +delta),
    TOST p = max(p1, p2), with the (k+1)/(n_boot+1) correction; equivalence at
    alpha = 0.05 is supported iff TOST p < 0.05 (equivalently the 90% interval
    lies inside (-delta, +delta));
  * the smallest margin at which the post hoc TOST is supported (the larger in
    absolute value of the 5th and 95th bootstrap percentiles);
  * an approximate normal-theory TOST power at delta = 5 and 10 points using
    the observed cluster-bootstrap SD (power = 2*Phi(delta/SD - z_0.95) - 1).

Every number is a deterministic function of the confirmed 100-pair file and the
stored predictions under outputs/.  No API call, no new model run and no new
annotation are made.

Usage
  python scripts/analyze_equivalence_tost.py \
      --data data/plre_test_100.confirmed.jsonl --preds-dir outputs \
      --cross-dir outputs/crossmodel \
      --out outputs/equivalence_tost_summary.md \
      --out-csv outputs/equivalence_tost_summary.csv \
      --out-json outputs/equivalence_tost_summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

import analyze_dispute_clustered as adc

MARGINS = (0.03, 0.05, 0.08, 0.10, 0.12, 0.15, 0.20)
N_BOOT = 10000
SEED = 20261224
Z_95 = 1.6448536269514722

# Same four pooled contrasts and stratum keys as Table 44 / analyze_dispute_clustered.
CONTRASTS = (
    ("removal_matched", "Removal, matched prompt",
     "API pooled (GPT-4o s0, Gemini s0-s1, GPT-OSS-20B s0)",
     "gate_only_matched", "vigil_no_gate",
     ("gpt4o_s0", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0")),
    ("announced_prompt", "Announced prompt (gate only vs no gate)",
     "API pooled (GPT-4o s0, Gemini s0-s1)",
     "gate_only", "vigil_no_gate",
     ("gpt4o_s0", "gemini_s0", "gemini_s1")),
    ("label_display_gpt4o", "GPT-4o label display (Full vs gate only)",
     "API pooled (GPT-4o s0-s1)",
     "vigil_full", "gate_only",
     ("gpt4o_s0", "gpt4o_s1")),
    ("full_vs_nogate", "Full vs no gate",
     "API pooled (GPT-4o s0-s1)",
     "vigil_full", "vigil_no_gate",
     ("gpt4o_s0", "gpt4o_s1")),
)


def normal_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def tost_p(boot: np.ndarray, delta: float) -> tuple[float, float, float]:
    """Two one-sided bootstrap p-values and TOST p for margin ``delta``."""
    n = len(boot)
    k1 = int(np.sum(boot <= -delta))
    k2 = int(np.sum(boot >= delta))
    p1 = (k1 + 1) / (n + 1)
    p2 = (k2 + 1) / (n + 1)
    return float(p1), float(p2), float(max(p1, p2))


def tost_power(delta: float, sd: float) -> float:
    """Approximate normal-theory TOST power at a true difference of zero."""
    if sd <= 0:
        return 0.0
    return max(0.0, 2.0 * normal_cdf(delta / sd - Z_95) - 1.0)


def min_supported_margin(boot: np.ndarray) -> float:
    """Smallest delta whose 90% percentile interval lies inside (-delta, +delta)."""
    q05, q95 = np.percentile(boot, [5.0, 95.0])
    return float(max(abs(q05), abs(q95)))


def cluster_boot_samples(blobs, pairs: dict, n_boot: int = N_BOOT,
                         seed: int = SEED) -> np.ndarray:
    """Vectorised dispute-cluster bootstrap of pooled dF1 = F1(A) - F1(B).

    Mirrors analyze_dispute_clustered._boot(cluster=True): the disputes of every
    stratum are resampled with replacement (all pairs of a dispute enter
    together), the resampled strata are pooled, and F1 is recomputed for both
    conditions in each resample.
    """
    arr = adc._arrays(blobs, pairs)  # (y, pa, pb, dispute_codes) per stratum
    rng = np.random.default_rng(seed)
    n = n_boot
    # Per-stratum one-hot dispute membership and binary label/prediction arrays.
    parts = []
    for y, pa, pb, dis in arr:
        uniq, codes = np.unique(dis, return_inverse=True)
        d = len(uniq)
        m = np.zeros((d, len(y)), dtype=np.float32)
        m[codes, np.arange(len(y))] = 1.0
        parts.append((m, y.astype(np.float32), pa.astype(np.float32), pb.astype(np.float32), d))
    out = np.empty(n, dtype=np.float64)
    chunk = 500
    done = 0
    while done < n:
        k = min(chunk, n - done)
        # For every draw and stratum, draw D dispute indices with replacement.
        counts = []  # per-stratum draw counts over pairs (k, n_stratum)
        for m, y, pa, pb, d in parts:
            idx = rng.integers(0, d, size=(k, d))
            w = np.zeros((k, d), dtype=np.float32)
            rows = np.repeat(np.arange(k), d)
            np.add.at(w, (rows, idx.ravel()), 1.0)
            counts.append(w @ m)  # (k, n_stratum)
        tp_a = np.zeros(k); fp_a = np.zeros(k); fn_a = np.zeros(k)
        tp_b = np.zeros(k); fp_b = np.zeros(k); fn_b = np.zeros(k)
        for (m, y, pa, pb, d), cnt in zip(parts, counts):
            tp_a += cnt @ (y * pa); fp_a += cnt @ ((1 - y) * pa); fn_a += cnt @ (y * (1 - pa))
            tp_b += cnt @ (y * pb); fp_b += cnt @ ((1 - y) * pb); fn_b += cnt @ (y * (1 - pb))
        out[done:done + k] = (f1_vec(tp_a, fp_a, fn_a) - f1_vec(tp_b, fp_b, fn_b))
        done += k
    return out


def f1_vec(tp: np.ndarray, fp: np.ndarray, fn: np.ndarray) -> np.ndarray:
    prec = np.divide(tp, tp + fp, out=np.zeros_like(tp), where=(tp + fp) > 0)
    rec = np.divide(tp, tp + fn, out=np.zeros_like(tp), where=(tp + fn) > 0)
    denom = prec + rec
    return np.divide(2 * prec * rec, denom, out=np.zeros_like(tp), where=denom > 0)


def compute(data: list[dict], strata: dict, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    pairs = {r["pair_id"]: r for r in data}
    rows = []
    for cid, label, spec, cond_a, cond_b, keys in CONTRASTS:
        blobs = adc.blobs_for(strata, cond_a, cond_b, keys)
        ps = adc.point_stats(blobs, pairs)
        boot = cluster_boot_samples(blobs, pairs, n_boot=n_boot, seed=seed)
        lo95, hi95 = np.percentile(boot, [2.5, 97.5])
        lo90, hi90 = np.percentile(boot, [5.0, 95.0])
        sd = float(np.std(boot, ddof=1))
        tost = {}
        for delta in MARGINS:
            p1, p2, p = tost_p(boot, delta)
            tost[f"{delta:.2f}"] = {"p_lower": round(p1, 6), "p_upper": round(p2, 6),
                                    "p_tost": round(p, 6), "pass_alpha05": bool(p < 0.05)}
        pow_ = {"0.05": round(tost_power(0.05, sd), 4),
                "0.10": round(tost_power(0.10, sd), 4)}
        smallest = min_supported_margin(boot)
        # Also return the sign-flip p and D for context (same as Table 44).
        net = adc._dispute_net(blobs, pairs)
        vals = np.array(list(net.values()), dtype=int)
        p_sf, sf_method, d_inf = adc.signflip_p(vals)
        rows.append({
            "id": cid, "label": label, "spec": spec,
            "cond_a": cond_a, "cond_b": cond_b, "stratum_keys": list(keys),
            "n": ps["n"], "b": ps["b"], "c": ps["c"],
            "d_f1": round(float(ps["d_f1"]), 6),
            "pair_mcnemar_p": round(float(ps["p_mcnemar"]), 6),
            "dispute_signflip_p": round(float(p_sf), 6),
            "dispute_signflip_method": sf_method,
            "d_informative": int(d_inf),
            "cluster_boot_n": int(n_boot),
            "cluster_boot_seed": int(seed),
            "cluster_boot_mean": round(float(boot.mean()), 6),
            "cluster_boot_sd": round(sd, 6),
            "cluster_95ci": [round(float(lo95), 6), round(float(hi95), 6)],
            "cluster_90ci": [round(float(lo90), 6), round(float(hi90), 6)],
            "min_supported_margin": round(smallest, 6),
            "tost": tost,
            "tost_power_normal_approx": pow_,
        })
    return {
        "analysis": "post_hoc_dispute_cluster_tost",
        "note": ("Post hoc, exploratory equivalence analysis. No equivalence margin was pre-registered; "
                 "margins are declared here and the result is not a confirmatory equivalence claim. "
                 "Cluster bootstrap resamples the 27 disputes with replacement (all pairs of a dispute "
                 "enter together) and recomputes F1 for both conditions in every resample, pooled over "
                 "the strata of the contrast (same convention as Table 44 / analyze_dispute_clustered.py)."),
        "margins": list(MARGINS),
        "n_boot": int(n_boot), "seed": int(seed),
        "contrasts": rows,
    }


def render_md(res: dict) -> str:
    L = ["# Post hoc equivalence (TOST) analysis on the dispute-cluster bootstrap (offline)", ""]
    L.append("No equivalence margin was pre-registered. This is an explicitly post hoc, exploratory TOST on the "
             "same dispute-cluster bootstrap distribution as Table 44 (27 disputes resampled with replacement, "
             "all pairs of a dispute together, F1 recomputed per resample, pooled over the strata of the "
             "contrast). `TOST p` is the larger of the two one-sided bootstrap p-values "
             "P*(dF1* <= -delta) and P*(dF1* >= +delta), with the (k+1)/(n_boot+1) correction; equivalence at "
             "alpha = 0.05 is supported iff TOST p < 0.05 (equivalently the 90% interval lies inside (-delta, +delta)).")
    L.append("")
    L.append(f"- Bootstrap: {res['n_boot']:,} resamples, seed {res['seed']}; deterministic, from the committed 100-pair file and stored predictions. "
             "The 95% CI endpoints may differ from Table 44 in the third decimal because Table 44 uses 2,000 resamples.")
    L.append("")
    L.append("## 1. Contrasts: effect, intervals, smallest supported margin")
    L.append("")
    L.append("| Contrast | Spec | n | b/c | dF1 | cluster 95% CI | cluster 90% CI | boot SD | smallest supported margin | sign-flip p (D) |")
    L.append("|---|---|---:|---:|---:|---|---|---:|---:|---:|")
    for r in res["contrasts"]:
        ci95 = r["cluster_95ci"]; ci90 = r["cluster_90ci"]
        L.append(
            f"| {r['label']} | {r['spec']} | {r['n']} | {r['b']}/{r['c']} | {r['d_f1']:+.4f} | "
            f"[{ci95[0]:+.4f}, {ci95[1]:+.4f}] | [{ci90[0]:+.4f}, {ci90[1]:+.4f}] | {r['cluster_boot_sd']:.4f} | "
            f"{r['min_supported_margin']:.4f} | {r['dispute_signflip_p']:.4g} ({r['d_informative']}) |"
        )
    L.append("")
    L.append("## 2. TOST p by declared margin (post hoc; margins not pre-registered)")
    L.append("")
    header = "| Contrast | " + " | ".join(f"delta={m:.2f}" for m in res["margins"]) + " |"
    L.append(header)
    L.append("|---|" + "---:|" * len(res["margins"]))
    for r in res["contrasts"]:
        cells = []
        for m in res["margins"]:
            t = r["tost"][f"{m:.2f}"]
            mark = "*" if t["pass_alpha05"] else ""
            cells.append(f"{t['p_tost']:.4f}{mark}")
        L.append(f"| {r['label']} | " + " | ".join(cells) + " |")
    L.append("")
    L.append("`*` = TOST p < 0.05 at that margin (post hoc).")
    L.append("")
    L.append("## 3. Approximate TOST power (normal theory, observed cluster-bootstrap SD)")
    L.append("")
    L.append("| Contrast | SD | power at delta=0.05 | power at delta=0.10 |")
    L.append("|---|---:|---:|---:|")
    for r in res["contrasts"]:
        L.append(f"| {r['label']} | {r['cluster_boot_sd']:.4f} | "
                 f"{r['tost_power_normal_approx']['0.05']:.3f} | {r['tost_power_normal_approx']['0.10']:.3f} |")
    L.append("")
    parts = [f"{r['label']} +/-{r['min_supported_margin']*100:.1f}-point band" for r in res["contrasts"]]
    L.append("Reading (post hoc only): the smallest equivalence band supported at alpha = 0.05 is "
             + "; ".join(parts) + ". "
             "Equivalence at a margin says any true effect is smaller than that margin in magnitude; "
             "it does not say the effect is zero.")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    fields = ["id", "label", "spec", "cond_a", "cond_b", "n", "b", "c", "d_f1",
              "pair_mcnemar_p", "dispute_signflip_p", "d_informative",
              "cluster_boot_n", "cluster_boot_seed", "cluster_boot_mean", "cluster_boot_sd",
              "cluster_95ci_lo", "cluster_95ci_hi", "cluster_90ci_lo", "cluster_90ci_hi",
              "min_supported_margin", "tost_power_005", "tost_power_010"]
    for m in MARGINS:
        fields += [f"tost_p_{m:.2f}", f"tost_pass_{m:.2f}"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in res["contrasts"]:
            row = {k: r[k] for k in ["id", "label", "spec", "cond_a", "cond_b", "n", "b", "c", "d_f1",
                                     "pair_mcnemar_p", "dispute_signflip_p", "d_informative",
                                     "cluster_boot_n", "cluster_boot_seed", "cluster_boot_mean",
                                     "cluster_boot_sd", "min_supported_margin"]}
            row["cluster_95ci_lo"], row["cluster_95ci_hi"] = r["cluster_95ci"]
            row["cluster_90ci_lo"], row["cluster_90ci_hi"] = r["cluster_90ci"]
            row["tost_power_005"] = r["tost_power_normal_approx"]["0.05"]
            row["tost_power_010"] = r["tost_power_normal_approx"]["0.10"]
            for m in MARGINS:
                row[f"tost_p_{m:.2f}"] = r["tost"][f"{m:.2f}"]["p_tost"]
                row[f"tost_pass_{m:.2f}"] = r["tost"][f"{m:.2f}"]["pass_alpha05"]
            w.writerow(row)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=Path("outputs/crossmodel"))
    ap.add_argument("--n-boot", type=int, default=N_BOOT)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", type=Path, default=Path("outputs/equivalence_tost_summary.md"))
    ap.add_argument("--out-csv", type=Path, default=Path("outputs/equivalence_tost_summary.csv"))
    ap.add_argument("--out-json", type=Path, default=Path("outputs/equivalence_tost_summary.json"))
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    strata = adc.load_strata(args.preds_dir, args.cross_dir)
    res = compute(data, strata, n_boot=args.n_boot, seed=args.seed)
    args.out_json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.out_csv, res)
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
