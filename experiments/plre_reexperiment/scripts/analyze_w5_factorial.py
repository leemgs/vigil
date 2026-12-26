"""VIGIL W5 2x2 factorial — pre-registered analysis (offline, deterministic).

Protocol: VIGIL-W5-2X2-FACTORIAL-v1 (w5-2x2-protocol.md, LOCK-W5.sha256)

Implements, on the 100-pair / 27-dispute confirmed file:
  * cell metrics (P, R, F1, accuracy, YES count);
  * paired 2-cell contrasts: answer-flip b/c, gold-relative fix/break, exact McNemar
    on pair-level correctness and on answer direction, dF1, dAcc;
  * dispute-cluster bootstrap 95% CI for dF1 and dAcc (10,000 resamples, seed 20261226);
  * dispute-level sign-flip test on correctness net discordance (exact when <= 16
    informative disputes, else Monte-Carlo 20,000, seed 20261226);
  * the 2x2 main effects and the difference-in-differences interaction (linear
    contrasts of the four primary cells), with cluster bootstrap CI and dispute
    sign-flip p;
  * Holm adjustment within the pre-registered families;
  * design-level minimum detectable effect (MDE) simulation on this exact 100-pair /
    27-dispute file (anchored on a supplied baseline prediction vector).

All functions are deterministic given (data, predictions, seed).
"""
from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import numpy as np

N_BOOT = 10000
BOOT_SEED = 20261226
SF_SEED = 20261226
SF_MC = 20000
ALPHA = 0.05

# ---------------------------------------------------------------------------
# Frozen contrast definitions
# ---------------------------------------------------------------------------
# Two-cell contrasts (A minus B): name -> (A key, B key, family)
SIMPLE_CONTRASTS = (
    ("S1_removal_at_B0", "A1B0", "A0B0", "secondary"),
    ("S2_removal_at_B1", "A1B1", "A0B1", "secondary"),
    ("S3_cue_at_A0", "A0B1", "A0B0", "secondary"),
    ("S4_cue_at_A1", "A1B1", "A1B0", "secondary"),
    ("E1_field_at_A0", "A0F", "A0B0", "exploratory"),
    ("E2_field_at_A1", "A1F", "A1B0", "exploratory"),
    ("E3_sentence_over_field_at_A0", "A0B1", "A0F", "exploratory"),
    ("E4_sentence_over_field_at_A1", "A1B1", "A1F", "exploratory"),
)

# Linear combinations of the four primary cells: name -> (coeffs, family)
COMBO_CONTRASTS = (
    ("P1_main_A_removal", {"A1B0": 0.5, "A0B0": -0.5, "A1B1": 0.5, "A0B1": -0.5}, "primary"),
    ("P2_main_B_cue", {"A0B1": 0.5, "A0B0": -0.5, "A1B1": 0.5, "A1B0": -0.5}, "primary"),
    ("P3_interaction_AxB", {"A1B1": 1.0, "A1B0": -1.0, "A0B1": -1.0, "A0B0": 1.0}, "primary"),
    ("X1_field_main_effect", {"A1F": 0.5, "A1B0": -0.5, "A0F": 0.5, "A0B0": -0.5}, "exploratory"),
    ("X2_sentence_increment_main_effect", {"A1B1": 0.5, "A1F": -0.5, "A0B1": 0.5, "A0F": -0.5}, "exploratory"),
)

PRIMARY_FAMILY = tuple(name for name, _, fam in COMBO_CONTRASTS if fam == "primary")
SECONDARY_FAMILY = tuple(name for name, _, _, fam in SIMPLE_CONTRASTS if fam == "secondary")


# ---------------------------------------------------------------------------
# I/O helpers
# ---------------------------------------------------------------------------
def load_jsonl(path: str | Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def pred_map_from_records(records: list[dict]) -> dict[str, str]:
    out = {}
    for r in records:
        pid = r["pair_id"]
        if pid in out:
            raise ValueError(f"duplicate pair_id {pid}")
        out[pid] = str(r["pred"]).upper()
    return out


def pred_map_from_file(path: str | Path) -> dict[str, str]:
    return pred_map_from_records(load_jsonl(path))


# ---------------------------------------------------------------------------
# Basic metrics
# ---------------------------------------------------------------------------
def f1_from_counts(tp: float, fp: float, fn: float) -> float:
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return 2 * prec * rec / (prec + rec) if prec + rec else 0.0


def arrays(rows: list[dict], pred_map: dict[str, str]) -> tuple[np.ndarray, np.ndarray]:
    y = np.array([str(r["gold"]).upper() == "YES" for r in rows], dtype=int)
    p = np.array([pred_map[r["pair_id"]] == "YES" for r in rows], dtype=int)
    return y, p


def cell_metrics(rows: list[dict], pred_map: dict[str, str]) -> dict:
    y, p = arrays(rows, pred_map)
    tp = int(np.sum((y == 1) & (p == 1)))
    fp = int(np.sum((y == 0) & (p == 1)))
    fn = int(np.sum((y == 1) & (p == 0)))
    tn = int(np.sum((y == 0) & (p == 0)))
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"n": int(len(y)), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": float(prec), "recall": float(rec), "f1": float(f1),
            "accuracy": float((tp + tn) / len(y)), "n_yes": int(p.sum()), "n_gold_yes": int(y.sum())}


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p (same formula as analyze_inference.mcnemar_exact)."""
    b, c = int(b), int(c)
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def two_cell_contrast(rows: list[dict], pred_a: dict[str, str], pred_b: dict[str, str]) -> dict:
    """Paired contrast A minus B on the 100 pairs."""
    ya, pa = arrays(rows, pred_a)
    yb, pb = arrays(rows, pred_b)
    if not np.array_equal(ya, yb):
        raise ValueError("gold labels differ between the two maps")
    y = ya
    ca, cb = (pa == y), (pb == y)
    b_answer = int(np.sum((pa == 1) & (pb == 0)))
    c_answer = int(np.sum((pa == 0) & (pb == 1)))
    fixed = int(np.sum(ca & ~cb))
    broken = int(np.sum(~ca & cb))
    d_f1 = f1_from_counts(float(np.sum((y == 1) & (pa == 1))), float(np.sum((y == 0) & (pa == 1))),
                          float(np.sum((y == 1) & (pa == 0)))) - \
        f1_from_counts(float(np.sum((y == 1) & (pb == 1))), float(np.sum((y == 0) & (pb == 1))),
                       float(np.sum((y == 1) & (pb == 0))))
    return {
        "b_answer": b_answer, "c_answer": c_answer,
        "n_answer_flips": b_answer + c_answer,
        "fixed": fixed, "broken": broken, "n_correct_discordant": fixed + broken,
        "p_mcnemar_correctness": mcnemar_exact(fixed, broken),
        "p_mcnemar_answer": mcnemar_exact(b_answer, c_answer),
        "d_f1": float(d_f1),
        "d_acc": float(np.mean(ca) - np.mean(cb)),
        "d_yes_rate": float(np.mean(pa) - np.mean(pb)),
    }


# ---------------------------------------------------------------------------
# Dispute-cluster bootstrap and dispute sign-flip
# ---------------------------------------------------------------------------
def _dispute_codes(rows: list[dict]) -> tuple[np.ndarray, int]:
    dis = np.array([r["dispute_id"] for r in rows])
    uniq, codes = np.unique(dis, return_inverse=True)
    return codes, int(len(uniq))


def cluster_bootstrap_contrasts(rows: list[dict], maps: dict[str, dict[str, str]],
                                contrasts: dict[str, dict[str, float]],
                                n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict:
    """Dispute-cluster bootstrap 95% CI for linear contrasts of dF1 and dAcc.

    Each resample draws the 27 dispute clusters with replacement; all pairs of a
    dispute enter together (multiplicities).  Returns per contrast:
      d_f1, f1_ci, d_acc, acc_ci (percentile 2.5/97.5 of the bootstrap distribution).
    """
    n = len(rows)
    y = np.array([str(r["gold"]).upper() == "YES" for r in rows], dtype=float)
    codes, D = _dispute_codes(rows)
    keys = sorted({k for co in contrasts.values() for k in co})
    tp_i, fp_i, fn_i = {}, {}, {}
    for k in keys:
        p = np.array([maps[k][r["pair_id"]] == "YES" for r in rows], dtype=float)
        tp_i[k] = y * p
        fp_i[k] = (1 - y) * p
        fn_i[k] = y * (1 - p)

    def stats_from_mult(mult_pair):
        # mult_pair: (B, n) multiplicities
        tp = {k: mult_pair @ tp_i[k] for k in keys}
        fp = {k: mult_pair @ fp_i[k] for k in keys}
        fn = {k: mult_pair @ fn_i[k] for k in keys}
        f1 = {k: np.where(2 * tp[k] + fp[k] + fn[k] > 0,
                          2 * tp[k] / np.maximum(2 * tp[k] + fp[k] + fn[k], 1e-12), 0.0) for k in keys}
        acc = {k: (tp[k] + (mult_pair.sum(axis=1) - tp[k] - fp[k] - fn[k])) / mult_pair.sum(axis=1)
               for k in keys}
        return f1, acc

    # point estimates
    tp = {k: float(tp_i[k].sum()) for k in keys}
    fp = {k: float(fp_i[k].sum()) for k in keys}
    fn = {k: float(fn_i[k].sum()) for k in keys}
    f1_pt = {k: f1_from_counts(tp[k], fp[k], fn[k]) for k in keys}
    acc_pt = {k: float((tp[k] + (n - tp[k] - fp[k] - fn[k])) / n) for k in keys}
    out = {}
    for name, co in contrasts.items():
        out[name] = {"d_f1": float(sum(w * f1_pt[k] for k, w in co.items())),
                     "d_acc": float(sum(w * acc_pt[k] for k, w in co.items()))}

    rng = np.random.default_rng(seed)
    boot_f1 = {name: np.empty(n_boot) for name in contrasts}
    boot_acc = {name: np.empty(n_boot) for name in contrasts}
    chunk = 1000
    done = 0
    while done < n_boot:
        m = min(chunk, n_boot - done)
        draws = rng.integers(0, D, size=(m, D))
        counts = np.zeros((m, D), dtype=np.int32)
        for b in range(m):
            counts[b] = np.bincount(draws[b], minlength=D)
        mult_pair = counts[:, codes].astype(np.float64)
        f1b, accb = stats_from_mult(mult_pair)
        for name, co in contrasts.items():
            boot_f1[name][done:done + m] = sum(w * f1b[k] for k, w in co.items())
            boot_acc[name][done:done + m] = sum(w * accb[k] for k, w in co.items())
        done += m
    for name in contrasts:
        for key, arr in (("f1", boot_f1[name]), ("acc", boot_acc[name])):
            lo, hi = np.percentile(arr, [2.5, 97.5])
            out[name][f"{key}_ci"] = (float(lo), float(hi))
    return out


def signflip_p(vals: np.ndarray, n_mc: int = SF_MC, seed: int = SF_SEED) -> tuple[float, str, int]:
    """Two-sided dispute-level sign-flip p for net contributions (paper convention)."""
    vals = np.asarray(vals, dtype=float)
    vals = vals[vals != 0]
    n = int(len(vals))
    if n == 0:
        return 1.0, "none", 0
    observed = abs(float(vals.sum()))
    if n <= 16:
        signs = np.array(list(itertools.product((1, -1), repeat=n)), dtype=float)
        ge = int(np.sum(np.abs(signs @ vals) >= observed - 1e-12))
        return ge / len(signs), "exact", n
    rng = np.random.default_rng(seed)
    ge = 0
    done = 0
    while done < n_mc:
        m = min(20000, n_mc - done)
        signs = rng.integers(0, 2, size=(m, n)) * 2 - 1
        ge += int(np.sum(np.abs(signs @ vals) >= observed - 1e-12))
        done += m
    return ge / n_mc, "monte-carlo", n


def dispute_net_correctness(rows: list[dict], maps: dict[str, dict[str, str]],
                            coeffs: dict[str, float]) -> np.ndarray:
    """Per-dispute net correctness contribution z_d = sum_i sum_c w_c * correct_c(i)."""
    z: dict[str, float] = {}
    for r in rows:
        y = str(r["gold"]).upper() == "YES"
        pid = r["pair_id"]
        zz = 0.0
        for k, w in coeffs.items():
            correct = (maps[k][pid] == "YES") == y
            zz += w * (1.0 if correct else 0.0)
        z[r["dispute_id"]] = z.get(r["dispute_id"], 0.0) + zz
    return np.array([v for v in z.values() if abs(v) > 1e-12], dtype=float)


def dispute_net_answer(rows: list[dict], pred_a: dict[str, str], pred_b: dict[str, str]) -> np.ndarray:
    """Per-dispute net answer-direction discordance: (#A YES/B NO) - (#A NO/B YES)."""
    d: dict[str, int] = {}
    for r in rows:
        pa = pred_a[r["pair_id"]] == "YES"
        pb = pred_b[r["pair_id"]] == "YES"
        if pa == pb:
            continue
        d[r["dispute_id"]] = d.get(r["dispute_id"], 0) + (1 if pa else -1)
    return np.array([v for v in d.values() if v != 0], dtype=int)


def holm(pvals: dict[str, float]) -> dict[str, float]:
    """Holm step-down adjusted p-values (same order as input keys sorted by p)."""
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    adj = {}
    running = 0.0
    for i, (k, p) in enumerate(items):
        val = min(1.0, max(running, (m - i) * p))
        adj[k] = val
        running = val
    return adj


# ---------------------------------------------------------------------------
# Full pre-registered contrast suite
# ---------------------------------------------------------------------------
def analyze_primary(rows: list[dict], maps: dict[str, dict[str, str]],
                    n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict:
    """Run the pre-registered 2x2 analysis on the four primary cells.

    ``maps`` must contain A0B0, A1B0, A0B1, A1B1 (keys are cell names).
    """
    cells = ["A0B0", "A1B0", "A0B1", "A1B1"]
    for c in cells:
        if c not in maps:
            raise KeyError(f"missing cell {c}")
    res: dict = {"cells": {}, "simple": {}, "combo": {}}
    for c in cells:
        res["cells"][c] = cell_metrics(rows, maps[c])

    combo_defs = {name: co for name, co, fam in COMBO_CONTRASTS if fam == "primary"}
    boot_combo = cluster_bootstrap_contrasts(rows, maps, combo_defs, n_boot=n_boot, seed=seed)
    for name, co in combo_defs.items():
        zv = dispute_net_correctness(rows, maps, co)
        p_sf, method, D = signflip_p(zv)
        res["combo"][name] = {**boot_combo[name], "p_signflip": float(p_sf),
                              "signflip_method": method, "d_informative": int(D),
                              "coeffs": co}
    adj = holm({k: res["combo"][k]["p_signflip"] for k in PRIMARY_FAMILY})
    for k in PRIMARY_FAMILY:
        res["combo"][k]["p_signflip_holm"] = float(adj[k])

    simple_defs = {name: (a, b) for name, a, b, fam in SIMPLE_CONTRASTS if fam == "secondary"}
    maps2 = dict(maps)
    boot_simple = cluster_bootstrap_contrasts(
        rows, maps2, {n_: {a: 1.0, b: -1.0} for n_, (a, b) in simple_defs.items()},
        n_boot=n_boot, seed=seed)
    for name, (a, b) in simple_defs.items():
        tc = two_cell_contrast(rows, maps[a], maps[b])
        zv = dispute_net_correctness(rows, maps, {a: 1.0, b: -1.0})
        p_sf, method, D = signflip_p(zv)
        ans = dispute_net_answer(rows, maps[a], maps[b])
        p_ans, method_ans, D_ans = signflip_p(ans)
        res["simple"][name] = {**tc, **boot_simple[name],
                               "p_signflip": float(p_sf), "signflip_method": method,
                               "d_informative": int(D),
                               "p_signflip_answer": float(p_ans),
                               "signflip_answer_method": method_ans,
                               "d_informative_answer": int(D_ans),
                               "pair": (a, b)}
    adj2 = holm({k: res["simple"][k]["p_signflip"] for k in SECONDARY_FAMILY})
    for k in SECONDARY_FAMILY:
        res["simple"][k]["p_signflip_holm"] = float(adj2[k])
    return res


def analyze_exploratory(rows: list[dict], maps: dict[str, dict[str, str]],
                        n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict:
    """Field-only arm (A0F, A1F) and the cue-sentence increment (exploratory)."""
    need = ["A0B0", "A1B0", "A0B1", "A1B1", "A0F", "A1F"]
    for c in need:
        if c not in maps:
            raise KeyError(f"missing cell {c}")
    res: dict = {"cells": {}, "simple": {}, "combo": {}}
    for c in ("A0F", "A1F"):
        res["cells"][c] = cell_metrics(rows, maps[c])
    combo_defs = {name: co for name, co, fam in COMBO_CONTRASTS if fam == "exploratory"}
    boot_combo = cluster_bootstrap_contrasts(rows, maps, combo_defs, n_boot=n_boot, seed=seed)
    for name, co in combo_defs.items():
        zv = dispute_net_correctness(rows, maps, co)
        p_sf, method, D = signflip_p(zv)
        res["combo"][name] = {**boot_combo[name], "p_signflip": float(p_sf),
                              "signflip_method": method, "d_informative": int(D), "coeffs": co}
    simple_defs = {name: (a, b) for name, a, b, fam in SIMPLE_CONTRASTS if fam == "exploratory"}
    boot_simple = cluster_bootstrap_contrasts(
        rows, maps, {n_: {a: 1.0, b: -1.0} for n_, (a, b) in simple_defs.items()},
        n_boot=n_boot, seed=seed)
    for name, (a, b) in simple_defs.items():
        tc = two_cell_contrast(rows, maps[a], maps[b])
        zv = dispute_net_correctness(rows, maps, {a: 1.0, b: -1.0})
        p_sf, method, D = signflip_p(zv)
        ans = dispute_net_answer(rows, maps[a], maps[b])
        p_ans, method_ans, D_ans = signflip_p(ans)
        res["simple"][name] = {**tc, **boot_simple[name],
                               "p_signflip": float(p_sf), "signflip_method": method,
                               "d_informative": int(D),
                               "p_signflip_answer": float(p_ans),
                               "signflip_answer_method": method_ans,
                               "d_informative_answer": int(D_ans),
                               "pair": (a, b)}
    return res


def analyze_noise_floor(rows: list[dict], maps: dict[str, dict[str, str]],
                        n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict:
    """Decoding-noise floor: A0B0 at T=0.2 seed 0 vs seed 1, and vs greedy A0B0.

    ``maps`` keys: "A0B0" (greedy), "A0B0_T0.2_s0", "A0B0_T0.2_s1".
    """
    out = {}
    for name, a, b in (("N1_T0.2_s0_vs_s1", "A0B0_T0.2_s0", "A0B0_T0.2_s1"),
                       ("N2_greedy_vs_T0.2_s0", "A0B0", "A0B0_T0.2_s0"),
                       ("N3_greedy_vs_T0.2_s1", "A0B0", "A0B0_T0.2_s1")):
        if a not in maps or b not in maps:
            continue
        tc = two_cell_contrast(rows, maps[a], maps[b])
        boot = cluster_bootstrap_contrasts(rows, maps, {name: {a: 1.0, b: -1.0}}, n_boot=n_boot, seed=seed)[name]
        zv = dispute_net_correctness(rows, maps, {a: 1.0, b: -1.0})
        p_sf, method, D = signflip_p(zv)
        out[name] = {**tc, **boot, "p_signflip": float(p_sf), "signflip_method": method,
                     "d_informative": int(D), "pair": (a, b),
                     "flip_rate": (tc["n_answer_flips"]) / float(len(rows))}
    return out


# ---------------------------------------------------------------------------
# Design-level MDE (pre-registered power statement)
# ---------------------------------------------------------------------------
def design_level_mde(rows: list[dict], baseline_pred: dict[str, str] | None,
                     rates: tuple[float, ...] = (0.10, 0.20, 0.30),
                     n_sim: int = 1000, seed: int = 20261226) -> dict:
    """Design-level 80%-power MDE on this exact 100-pair / 27-dispute file.

    For each discordance rate ``rate`` (share of the 100 pairs that disagree between
    the two conditions), ``m = round(rate*100)`` discordant pairs are placed uniformly
    at random (fixed seed).  A discordant pair favours A with probability
    0.5 + e/2 (A correct, B wrong) and B otherwise.  Power is the share of
    simulated replicates with two-sided exact McNemar p < .05 (pair) or dispute
    sign-flip p < .05 (cluster).  Implied dF1/dAcc are computed against the supplied
    baseline prediction vector when given, else against an all-NO baseline.
    """
    n = len(rows)
    ids = [r["pair_id"] for r in rows]
    y = np.array([str(r["gold"]).upper() == "YES" for r in rows], dtype=int)
    if baseline_pred is None:
        pb = np.zeros(n, dtype=int)
    else:
        pb = np.array([baseline_pred[pid] == "YES" for pid in ids], dtype=int)
    # discordant pair is one where A and B disagree: exactly one of the two is correct
    acc_b = float(np.mean(pb == y))
    tp_c = float(np.sum((pb == 1) & (y == 1)))
    fp_c = float(np.sum((pb == 1) & (y == 0)))
    fn_c = float(np.sum((pb == 0) & (y == 1)))
    f1_b = f1_from_counts(tp_c, fp_c, fn_c)
    disputes = np.array([r["dispute_id"] for r in rows])
    out = {}
    for rate in rates:
        m = int(round(rate * n))
        rng = np.random.default_rng(seed + int(rate * 1000))
        chosen = np.sort(rng.choice(n, size=m, replace=False))
        dis = disputes[chosen]
        uniq = sorted(set(dis.tolist()))
        didx = {d: i for i, d in enumerate(uniq)}
        codes = np.array([didx[d] for d in dis])
        D = len(uniq)
        m_c = np.bincount(codes, minlength=D)
        gold_ch = y[chosen]
        gy = np.where(gold_ch == 1)[0]
        gn = np.where(gold_ch == 0)[0]
        rng2 = np.random.default_rng(seed + 17)
        signs_mc = rng2.integers(0, 2, size=(500, D)) * 2 - 1
        points = []
        for e in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
            pA = 0.5 + e / 2.0
            f_c = rng.binomial(m_c, pA, size=(n_sim, D))
            ftot = f_c.sum(axis=1)
            pair_p = np.array([mcnemar_exact(int(b), int(m - b)) for b in ftot])
            d_c = 2 * f_c - m_c[None, :]
            total_d = d_c.sum(axis=1)
            perm = np.abs(signs_mc @ d_c.T)
            cluster_p = np.mean(perm >= np.abs(total_d)[None, :], axis=0)
            ori = (rng.random((n_sim, m)) < pA).astype(int)  # 1 = A correct, B wrong
            f_gy = ori[:, gy].sum(axis=1) if len(gy) else np.zeros(n_sim, int)
            f_gn = ori[:, gn].sum(axis=1) if len(gn) else np.zeros(n_sim, int)
            tp_a = tp_c + f_gy
            fp_a = fp_c + (len(gn) - f_gn)
            fn_a = fn_c + (len(gy) - f_gy)
            tp_b = tp_c + (len(gy) - f_gy)
            fp_b = fp_c + f_gn
            fn_b = fn_c + f_gy
            f1_a = np.where(2 * tp_a + fp_a + fn_a > 0, 2 * tp_a / np.maximum(2 * tp_a + fp_a + fn_a, 1e-12), 0.0)
            f1_bs = np.where(2 * tp_b + fp_b + fn_b > 0, 2 * tp_b / np.maximum(2 * tp_b + fp_b + fn_b, 1e-12), 0.0)
            points.append({"e": e, "power_pair": float(np.mean(pair_p < .05)),
                           "power_cluster": float(np.mean(cluster_p < .05)),
                           "d_f1": float(np.mean(f1_a - f1_bs)),
                           "d_acc": float(np.mean((2 * (f_gy + f_gn) - m) / n))})
        mde_pair = next((p for p in points if p["power_pair"] >= 0.80), None)
        mde_cluster = next((p for p in points if p["power_cluster"] >= 0.80), None)
        out[str(rate)] = {"m": m, "D": D, "points": points,
                          "mde_pair": mde_pair, "mde_cluster": mde_cluster}
    return {"baseline_f1": float(f1_b), "baseline_acc": acc_b, "by_rate": out}


# ---------------------------------------------------------------------------
# Markdown rendering helpers
# ---------------------------------------------------------------------------
def fmt_ci(ci, d=3):
    return f"[{ci[0]:+.{d}f}, {ci[1]:+.{d}f}]"


def render_primary_table(res: dict) -> str:
    lines = ["| Contrast | ΔF1 [95% cluster CI] | ΔAcc | sign-flip p (D) | Holm p | verdict |",
             "|---|---|---|---|---|---|"]
    for name in PRIMARY_FAMILY:
        r = res["combo"][name]
        supported = (r["p_signflip_holm"] < ALPHA and
                     ((r["f1_ci"][0] > 0 and r["f1_ci"][1] > 0) or (r["f1_ci"][1] < 0 and r["f1_ci"][0] < 0)))
        verdict = "SUPPORTED" if supported else "not supported"
        lines.append(f"| {name} | {r['d_f1']:+.3f} {fmt_ci(r['f1_ci'])} | {r['d_acc']:+.3f} | "
                     f"{r['p_signflip']:.4f} ({r['d_informative']}) | {r['p_signflip_holm']:.4f} | {verdict} |")
    return "\n".join(lines)


def render_simple_table(res: dict, family: str) -> str:
    lines = ["| Contrast | A vs B | b/c (ans) | fix/brk | McNemar p (corr) | ΔF1 [95% cluster CI] | sign-flip p (D) | Holm p | answer sign-flip p |",
             "|---|---|---|---|---|---|---|---|---|"]
    for name, a, b, fam in SIMPLE_CONTRASTS:
        if fam != family:
            continue
        r = res["simple"][name]
        hp = r.get("p_signflip_holm", float("nan"))
        lines.append(f"| {name} | {a} vs {b} | {r['b_answer']}/{r['c_answer']} | {r['fixed']}/{r['broken']} | "
                     f"{r['p_mcnemar_correctness']:.4f} | {r['d_f1']:+.3f} {fmt_ci(r['f1_ci'])} | "
                     f"{r['p_signflip']:.4f} ({r['d_informative']}) | {hp:.4f} | {r['p_signflip_answer']:.4f} |")
    return "\n".join(lines)


def render_exploratory_table(res_expl: dict, res_prim: dict) -> str:
    lines = ["| Contrast | A vs B | b/c (ans) | fix/brk | McNemar p (corr) | ΔF1 [95% cluster CI] | sign-flip p (D) |",
             "|---|---|---|---|---|---|---|"]
    for name, a, b, fam in SIMPLE_CONTRASTS:
        if fam != "exploratory":
            continue
        r = res_expl["simple"][name]
        lines.append(f"| {name} | {a} vs {b} | {r['b_answer']}/{r['c_answer']} | {r['fixed']}/{r['broken']} | "
                     f"{r['p_mcnemar_correctness']:.4f} | {r['d_f1']:+.3f} {fmt_ci(r['f1_ci'])} | "
                     f"{r['p_signflip']:.4f} ({r['d_informative']}) |")
    for name, co, fam in COMBO_CONTRASTS:
        if fam != "exploratory":
            continue
        r = res_expl["combo"][name]
        lines.append(f"| {name} | linear combo | — | — | — | {r['d_f1']:+.3f} {fmt_ci(r['f1_ci'])} | "
                     f"{r['p_signflip']:.4f} ({r['d_informative']}) |")
    return "\n".join(lines)


def render_cells_table(res_cells: dict) -> str:
    lines = ["| Cell | n | P | R | F1 | Acc | #YES |", "|---|---|---|---|---|---|---|"]
    for c, m in res_cells.items():
        lines.append(f"| {c} | {m['n']} | {m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} | "
                     f"{m['accuracy']:.3f} | {m['n_yes']} |")
    return "\n".join(lines)
