#!/usr/bin/env python3
"""Power curve and required sample size for the 100-pair / 27-dispute design (offline).

Extends the conditional McNemar power calculation of
analyze_dispute_clustered.py (design_level_mde) to a sample-size question:
how many pairs / dispute clusters would an 80%-powered replication need to
detect an effect of a given size?

Design only -- no new data, no model call, no annotation.  Inputs are the
released confirmed 100-pair file (27 dispute clusters, cluster sizes 1--11)
and the stored predictions for the anchors.  The scaling model repeats the
observed 27-cluster allocation k times (N = 100k pairs, D = 27k disputes) and
places m = round(r N) discordant pairs uniformly at random (fixed seed, same
machinery as analyze_dispute_clustered.design_level_mde).  A discordant pair
favours condition A with probability 0.5 + e/2; the accuracy difference is
Delta_acc = e * r.  Power is the share of 600 simulated replicates rejecting
at two-sided alpha = 0.05 by (i) the exact pair-level McNemar test and (ii)
the dispute-level sign-flip test (500 random sign flips over the D clusters).

The exact unconditional pair-level power (Binomial(m, 0.5 + e/2) over the
exact-McNemar rejection region) is also computed analytically without
simulation, giving the required discordant count m_req and the implied
N = m_req / r.

Usage
  python scripts/analyze_power_curve.py \
      --data data/plre_test_100.confirmed.jsonl \
      --out outputs/power_curve_summary.md \
      --csv outputs/power_curve_summary.csv \
      --json outputs/power_curve_summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

import analyze_inference as ai

RATES = [0.10, 0.20, 0.30]
# Effect sizes in accuracy points (Delta_acc = e * r).
EFFECT_POINTS = [3, 5, 8, 10, 15]
# Scaling grid (multiples of the 100-pair benchmark).
N_GRID = [100, 200, 400, 700, 1000, 1500, 2000, 3000]
N_SIM = 600
N_SIGN = 400


def _log_binom_pmf(n: int, p: float) -> np.ndarray:
    """Binomial(n, p) pmf computed in log space (numpy only, no scipy)."""
    k = np.arange(n + 1, dtype=float)
    log_c = np.array([math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                      for i in range(n + 1)])
    if p <= 0.0:
        out = np.zeros(n + 1); out[0] = 1.0; return out
    if p >= 1.0:
        out = np.zeros(n + 1); out[n] = 1.0; return out
    return np.exp(log_c + k * math.log(p) + (n - k) * math.log1p(-p))


_MCNEMAR_CACHE: dict[int, np.ndarray] = {}


def _mcnemar_p_lookup(m: int, alpha: float = 0.05) -> np.ndarray:
    """Vectorised exact two-sided McNemar p for b = 0..m (same formula as analyze_inference)."""
    key = (m, alpha)
    if key in _MCNEMAR_CACHE:
        return _MCNEMAR_CACHE[key]
    pmf = _log_binom_pmf(m, 0.5)
    cdf = np.cumsum(pmf)
    idx = np.minimum(np.arange(m + 1), m - np.arange(m + 1))
    p = np.minimum(1.0, 2.0 * cdf[idx])
    _MCNEMAR_CACHE[key] = p
    return p


def _mcnemar_exact_p(b: int, m: int) -> float:
    return ai.mcnemar_exact(int(b), int(m - b))


def exact_pair_power(m: int, e: float, alpha: float = 0.05) -> float:
    """Unconditional power of the exact two-sided pair-level McNemar test."""
    if m <= 0:
        return 0.0
    p = _mcnemar_p_lookup(m, alpha)
    pmf = _log_binom_pmf(m, 0.5 + e / 2.0)
    return float(pmf[p < alpha].sum())


def required_discordant(e: float, target: float = 0.80, hi: int = 4000) -> int | None:
    """Smallest discordant count m with exact pair power >= target (bisection)."""
    if e > 1.0 or e <= 0.0:
        return None
    lo, hi_ = 2, hi
    if exact_pair_power(hi_, e) < target:
        return None
    while lo < hi_:
        mid = (lo + hi_) // 2
        if exact_pair_power(mid, e) >= target:
            hi_ = mid
        else:
            lo = mid + 1
    return lo


def simulate_design(dispute_sizes: list[int], N: int, r: float, e: float,
                    n_sim: int = N_SIM, n_sign: int = N_SIGN, seed: int = 20261225) -> dict:
    """Conditional McNemar / dispute sign-flip power at sample size N (replicated clusters)."""
    k = N // 100
    D = len(dispute_sizes) * k
    sizes = np.array(dispute_sizes * k, dtype=int)
    codes = np.repeat(np.arange(D), sizes)  # pair -> dispute cluster index
    m = int(round(r * N))
    rng = np.random.default_rng(seed + N * 7 + int(round(r * 1000)))
    chosen = rng.choice(N, size=m, replace=False)
    m_c = np.zeros(D, dtype=int)
    np.add.at(m_c, codes[chosen], 1)
    p_a = 0.5 + e / 2.0
    f_c = rng.binomial(m_c, p_a, size=(n_sim, D))
    btot = f_c.sum(axis=1)
    pair_p = _mcnemar_p_lookup(m)[btot]
    d_c = 2 * f_c - m_c[None, :]
    total = d_c.sum(axis=1)
    signs = rng.integers(0, 2, size=(n_sign, D)) * 2 - 1
    perm = np.abs(signs.astype(np.int32) @ d_c.T.astype(np.int32))
    cluster_p = np.mean(perm >= np.abs(total)[None, :], axis=0)
    return {"N": N, "D": D, "m": m,
            "power_pair": round(float(np.mean(pair_p < 0.05)), 3),
            "power_cluster": round(float(np.mean(cluster_p < 0.05)), 3)}


def compute(data: list[dict]) -> dict:
    pairs = {r["pair_id"]: r for r in data}
    counts = Counter(p["dispute_id"] for p in pairs.values())
    dispute_sizes = sorted(counts.values())
    n_pairs = len(pairs)
    n_disputes = len(counts)

    rows = []
    for r in RATES:
        for g in EFFECT_POINTS:
            e = g / (100.0 * r)
            if e > 1.0:
                continue
            m_req = required_discordant(e)
            if m_req is None:
                n_req_pair = None
                disputes_req = None
            else:
                n_req_pair = int(math.ceil(m_req / r / 100.0) * 100)
                disputes_req = int(round(n_req_pair * n_disputes / n_pairs))
            # cluster-level required N from the simulation grid (first N with power >= 0.80)
            n_req_cluster = None
            grid = []
            for N in N_GRID:
                sim = simulate_design(dispute_sizes, N, r, e)
                grid.append(sim)
                if n_req_cluster is None and sim["power_cluster"] >= 0.80:
                    n_req_cluster = N
            # pair-level simulated check at the analytic N
            sim_pair_at = None
            if n_req_pair is not None:
                sim_pair_at = simulate_design(dispute_sizes, n_req_pair, r, e)
            rows.append({
                "rate": r, "effect_acc_points": g, "e": round(e, 3),
                "m_req": m_req, "N_req_pair": n_req_pair,
                "disputes_req_pair": disputes_req,
                "N_req_cluster": n_req_cluster,
                "disputes_req_cluster": None if n_req_cluster is None
                else int(round(n_req_cluster * n_disputes / n_pairs)),
                "power_pair_at_N_req_pair": None if sim_pair_at is None else sim_pair_at["power_pair"],
                "power_cluster_at_N_req_pair": None if sim_pair_at is None else sim_pair_at["power_cluster"],
                "grid": grid,
            })

    # Anchors: current design (N=100 at 20% discordance) reproduces the MDE range.
    anchors = []
    for g in (9, 15, 18):
        anchors.append({"effect_acc_points": g, "e_at_r020": round(g / 20.0, 3),
                        "exact_power_at_m20": round(exact_pair_power(20, g / 20.0), 3)})

    return {
        "protocol": "Power curve / required sample size (offline, design calculation on the released 100-pair file)",
        "design": {"pairs": n_pairs, "disputes": n_disputes, "dispute_sizes": dispute_sizes,
                   "pairs_per_dispute": round(n_pairs / n_disputes, 3)},
        "simulation": {"n_sim": N_SIM, "n_sign": N_SIGN, "seed": 20261225,
                       "rates": RATES, "effects_acc_points": EFFECT_POINTS, "N_grid": N_GRID},
        "rows": rows,
        "anchors_m20": anchors,
    }


def render_md(res: dict) -> str:
    d = res["design"]
    L = ["# Power curve and required sample size (offline design calculation)", ""]
    L.append(f"Base design: {d['pairs']} pairs, {d['disputes']} dispute clusters "
             f"({d['pairs_per_dispute']} pairs/dispute; sizes {d['dispute_sizes']}). "
             f"Scaling: N = 100k pairs, D = 27k disputes. "
             f"{res['simulation']['n_sim']} simulated replicates, {res['simulation']['n_sign']} sign flips, "
             "two-sided alpha=0.05, 80% power. No new data or model call.")
    L.append("")
    L.append("## 1. Required sample size by effect size and discordance rate")
    L.append("")
    L.append("| discordance r | Delta_acc (pts) | e | m_req | N_req (pair exact) | disputes | N_req (cluster sim) | disputes |")
    L.append("|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in res["rows"]:
        L.append(f"| {r['rate']:.2f} | {r['effect_acc_points']} | {r['e']:.3f} | {r['m_req']} | "
                 f"{r['N_req_pair']} | {r['disputes_req_pair']} | {r['N_req_cluster']} | {r['disputes_req_cluster']} |")
    L.append("")
    L.append("## 2. Power along the scaling grid at 20% discordance")
    L.append("")
    for r in res["rows"]:
        if r["rate"] != 0.20:
            continue
        L.append(f"### Delta_acc = {r['effect_acc_points']} points (e={r['e']:.3f})")
        L.append("")
        L.append("| N pairs | D disputes | m | power pair | power cluster |")
        L.append("|---:|---:|---:|---:|---:|")
        for g in r["grid"]:
            L.append(f"| {g['N']} | {g['D']} | {g['m']} | {g['power_pair']:.3f} | {g['power_cluster']:.3f} |")
        L.append("")
    L.append("## 3. Current-design anchor (N=100, m=20)")
    L.append("")
    L.append("| effect (pts) | e | exact pair power |")
    L.append("|---:|---:|---:|")
    for a in res["anchors_m20"]:
        L.append(f"| {a['effect_acc_points']} | {a['e_at_r020']:.3f} | {a['exact_power_at_m20']:.3f} |")
    L.append("")
    return "\n".join(L)


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["rate", "effect_acc_points", "e", "m_req", "N_req_pair", "disputes_req_pair",
                    "N_req_cluster", "disputes_req_cluster", "power_pair_at_N_req_pair",
                    "power_cluster_at_N_req_pair"])
        for r in res["rows"]:
            w.writerow([r["rate"], r["effect_acc_points"], r["e"], r["m_req"], r["N_req_pair"],
                        r["disputes_req_pair"], r["N_req_cluster"], r["disputes_req_cluster"],
                        r["power_pair_at_N_req_pair"], r["power_cluster_at_N_req_pair"]])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--out", type=Path, default=Path("outputs/power_curve_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/power_curve_summary.csv"))
    ap.add_argument("--json", type=Path, default=Path("outputs/power_curve_summary.json"))
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = compute(data)
    args.json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.csv, res)
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
