#!/usr/bin/env python3
"""Label-uncertainty sensitivity of the pre-registered prospective test (offline).

The prospective set's 42 YES / 58 NO labels are *proposed* (author confirmation
pending); the single-look result (mean dF1 -0.0943, gold-YES false abstention
43/168 = 25.60%, 9 calibration-split gold-YES flips, sign-flip p = 0.875,
D = 4) is therefore conditional on those labels.  Reviewers asked (Q5 / W6)
how the result would change after author confirmation.  No confirmation record
exists, so this script does NOT confirm, change or invent any label.  It bounds
the dependence of the failed replication on the proposed labels:

  1. Single-label flips: flip each of the 100 proposed labels in turn and
     recompute mean dF1, gold-YES false-abstention rate (FA) and calibration
     gold-YES flips.
  2. Helpful-subset enumeration: the only label changes that can improve the
     gate's outcome are relabeling a flipped gold-YES pair to NO (the gate's
     YES->NO flip then becomes correct, and no gold-YES abstention is counted).
     There are 12 such pairs; all 2^12 = 4,096 subsets are enumerated and the
     minimum number of relabeled pairs needed for (a) mean dF1 > 0,
     (b) gold-YES FA <= 2%, (c) zero calibration gold-YES flips, and (d) all
     three is reported.
  3. The most favourable relabeling (all 12 flipped gold-YES pairs -> NO) is
     scored with the dispute-level sign-flip test and dispute-cluster bootstrap
     (10,000 resamples, seed 20261224) to see whether the pre-registered
     acceptance criteria could pass even in that best case.
  4. Random label-noise simulation: every label is independently flipped with
     probability eps in {1%, 2%, 5%} (10,000 draws each, seed 20261224); the
     share of draws meeting each criterion (using the point estimate and the
     observed cluster-bootstrap SD as a normal approximation for the CI lower
     bound, plus D >= 8 as a necessary condition for the sign-flip criterion)
     is reported.  The 2% rate equals the single error of the 50-pair LLM
     (Claude) label-consistency check (1/50; not human annotation).

Every number is a deterministic function of the frozen prospective set and the
stored prospective predictions under outputs/prospective/.  No model call, no
new data and no new annotation are made.

Usage
  python scripts/analyze_prospective_label_sensitivity.py \
      --data data/prospective/plre_prospective_candidates.jsonl \
      --preds-dir outputs/prospective/qwen2.5-7b-instruct-prospective \
      --out outputs/prospective_label_sensitivity_summary.md \
      --out-csv outputs/prospective_label_sensitivity_summary.csv \
      --out-json outputs/prospective_label_sensitivity_summary.json
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

import analyze_prospective_gate as apg

SYSTEMS = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")
SEED = 20261224
N_BOOT = 10000
NOISE_EPS = (0.01, 0.02, 0.05)
N_NOISE_DRAWS = 10000
ACCEPT_FA_CEILING = 0.02
ACCEPT_MIN_D = 8


def f1_np(tp, fp, fn):
    tp = np.asarray(tp, dtype=np.float64)
    fp = np.asarray(fp, dtype=np.float64)
    fn = np.asarray(fn, dtype=np.float64)
    prec = np.divide(tp, tp + fp, out=np.zeros_like(tp), where=(tp + fp) > 0)
    rec = np.divide(tp, tp + fn, out=np.zeros_like(tp), where=(tp + fn) > 0)
    denom = prec + rec
    return np.divide(2 * prec * rec, denom, out=np.zeros_like(tp), where=denom > 0)


class Prospective:
    def __init__(self, data_path: Path, preds_dir: Path):
        self.rows = apg.load_jsonl(data_path)
        self.pairs = {r["pair_id"]: r for r in self.rows}
        self.pids = [r["pair_id"] for r in self.rows]
        self.disputes = sorted({r["dispute_id"] for r in self.rows})
        self.didx = {d: i for i, d in enumerate(self.disputes)}
        self.dispute_of = [self.didx[self.pairs[p]["dispute_id"]] for p in self.pids]
        self.cal = np.array([pairs_split == "calibration" for pairs_split in
                             (self.pairs[p].get("prospective_split") for p in self.pids)])
        self.gold = {p: self.pairs[p]["gold"] for p in self.pids}
        self.base = {}
        self.gated = {}
        for s in SYSTEMS:
            rows = {r["pair_id"]: r for r in apg.load_jsonl(preds_dir / f"preds_{s}_seed0.jsonl")}
            self.base[s] = {p: str(rows[p].get("pred", "")).upper() for p in self.pids}
            self.gated[s] = {p: apg.apply_gate(self.pairs[p], rows[p])[0] for p in self.pids}
        self.flipped = {s: [p for p in self.pids if self.base[s][p] != self.gated[s][p]] for s in SYSTEMS}
        self.flip_count = defaultdict(int)
        for s in SYSTEMS:
            for p in self.flipped[s]:
                self.flip_count[p] += 1
        self.flipped_yes = sorted([p for p in self.flip_count if self.gold[p] == "YES"],
                                  key=lambda p: (-self.flip_count[p], p))
        self.flipped_no = sorted([p for p in self.flip_count if self.gold[p] == "NO"],
                                 key=lambda p: (-self.flip_count[p], p))
        pub = preds_dir / "prospective_gate_summary.json"
        self.published = json.loads(pub.read_text(encoding="utf-8")) if pub.exists() else None

    # ------------------------------------------------------------------ metrics
    def metrics(self, labels: dict[str, str]) -> dict:
        dF1s = []
        gy_total = gy_flip = cal_flip = 0
        dispute_net = defaultdict(int)
        for s in SYSTEMS:
            tp_b = fp_b = fn_b = tp_g = fp_g = fn_g = 0
            for i, p in enumerate(self.pids):
                g = labels[p]
                bp, gp = self.base[s][p], self.gated[s][p]
                if g == "YES":
                    if bp == "YES":
                        tp_b += 1
                    else:
                        fn_b += 1
                    if gp == "YES":
                        tp_g += 1
                    else:
                        fn_g += 1
                    gy_total += 1
                    if gp != bp:
                        gy_flip += 1
                        if self.cal[i]:
                            cal_flip += 1
                else:
                    if bp == "YES":
                        fp_b += 1
                    if gp == "YES":
                        fp_g += 1
                if bp != gp:
                    dispute_net[self.dispute_of[i]] += int(gp == g) - int(bp == g)
        for s in SYSTEMS:
            f1b = _f1_counts_from(labels, self.pids, self.base[s])
            f1g = _f1_counts_from(labels, self.pids, self.gated[s])
            dF1s.append(f1g - f1b)
        vals = [dispute_net.get(i, 0) for i in range(len(self.disputes))]
        p_sf, method = apg.signflip_p([v for v in vals if v != 0])
        return {
            "per_system_dF1": [float(x) for x in dF1s],
            "mean_dF1": float(sum(dF1s) / len(dF1s)),
            "gold_yes_flips": int(gy_flip), "gold_yes_total": int(gy_total),
            "gold_yes_fa": float(gy_flip / gy_total) if gy_total else 0.0,
            "calibration_gold_yes_flips": int(cal_flip),
            "dispute_signflip_p": float(p_sf), "signflip_method": method,
            "informative_disputes": int(sum(1 for v in vals if v != 0)),
        }

    # ------------------------------------------------------- dispute bootstrap
    def cluster_boot(self, labels: dict[str, str], n_boot: int = N_BOOT, seed: int = SEED) -> np.ndarray:
        """Dispute-cluster bootstrap of mean dF1 over the four systems."""
        d = len(self.disputes)
        # Per dispute / system counts for base and gated.
        tb = np.zeros((d, len(SYSTEMS))); fb = np.zeros_like(tb); nb = np.zeros_like(tb)
        tg = np.zeros_like(tb); fg = np.zeros_like(tb); ng = np.zeros_like(tb)
        for i, p in enumerate(self.pids):
            j = self.dispute_of[i]
            g = labels[p] == "YES"
            for k, s in enumerate(SYSTEMS):
                b = self.base[s][p] == "YES"
                gg = self.gated[s][p] == "YES"
                if g:
                    if b:
                        tb[j, k] += 1
                    else:
                        nb[j, k] += 1
                    if gg:
                        tg[j, k] += 1
                    else:
                        ng[j, k] += 1
                else:
                    if b:
                        fb[j, k] += 1
                    if gg:
                        fg[j, k] += 1
        # Stack into a (d, 12) matrix per condition so one matrix product gives weights.
        mb = np.concatenate([tb, fb, nb], axis=1)   # (d, 3*K)
        mg = np.concatenate([tg, fg, ng], axis=1)
        rng = np.random.default_rng(seed)
        out = np.empty(n_boot, dtype=np.float64)
        chunk = 1000
        done = 0
        while done < n_boot:
            k = min(chunk, n_boot - done)
            idx = rng.integers(0, d, size=(k, d))
            w = np.zeros((k, d), dtype=np.float32)
            rr = np.repeat(np.arange(k), d)
            np.add.at(w, (rr, idx.ravel()), 1.0)
            cb = w @ mb
            cg = w @ mg
            ns = len(SYSTEMS)
            f1b = f1_np(cb[:, :ns], cb[:, ns:2 * ns], cb[:, 2 * ns:])
            f1g = f1_np(cg[:, :ns], cg[:, ns:2 * ns], cg[:, 2 * ns:])
            out[done:done + k] = (f1g - f1b).mean(axis=1)
            done += k
        return out


def _f1_counts_from(labels: dict[str, str], pids: list[str], pred: dict[str, str]) -> float:
    tp = sum(1 for p in pids if labels[p] == "YES" and pred[p] == "YES")
    fp = sum(1 for p in pids if labels[p] == "NO" and pred[p] == "YES")
    fn = sum(1 for p in pids if labels[p] == "YES" and pred[p] == "NO")
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return 2 * prec * rec / (prec + rec) if prec + rec else 0.0


def compute(ps: Prospective, n_boot: int = N_BOOT, seed: int = SEED,
            n_noise: int = N_NOISE_DRAWS) -> dict:
    gold = dict(ps.gold)
    base_m = ps.metrics(gold)
    base_boot = ps.cluster_boot(gold, n_boot=n_boot, seed=seed)
    base_ci = [float(np.percentile(base_boot, 2.5)), float(np.percentile(base_boot, 97.5))]
    base_sd = float(np.std(base_boot, ddof=1))
    pub = ps.published or {}
    pub_ci = pub.get("dispute_cluster_bootstrap_95ci")
    base = {
        "mean_dF1": round(base_m["mean_dF1"], 6),
        "cluster_95ci": [round(x, 6) for x in (pub_ci if pub_ci else base_ci)],
        "cluster_95ci_own_bootstrap": [round(x, 6) for x in base_ci],
        "cluster_95ci_source": "prospective_gate_summary.json (pre-registered 10,000-resample run)" if pub_ci else "own 10,000-resample bootstrap",
        "cluster_boot_sd": round(base_sd, 6),
        "gold_yes_flips": base_m["gold_yes_flips"], "gold_yes_total": base_m["gold_yes_total"],
        "gold_yes_fa": round(base_m["gold_yes_fa"], 6),
        "calibration_gold_yes_flips": base_m["calibration_gold_yes_flips"],
        "dispute_signflip_p": round(base_m["dispute_signflip_p"], 6),
        "informative_disputes": base_m["informative_disputes"],
    }

    # 1. Single-label flips over all 100 labels.
    single = []
    for p in ps.pids:
        lab = dict(gold)
        lab[p] = "NO" if gold[p] == "YES" else "YES"
        m = ps.metrics(lab)
        single.append({
            "pair_id": p, "from": gold[p], "to": lab[p],
            "mean_dF1": round(m["mean_dF1"], 6),
            "gold_yes_fa": round(m["gold_yes_fa"], 6),
            "calibration_gold_yes_flips": m["calibration_gold_yes_flips"],
            "informative_disputes": m["informative_disputes"],
        })
    s_d = [x["mean_dF1"] for x in single]
    s_fa = [x["gold_yes_fa"] for x in single]
    single_summary = {
        "n": len(single),
        "dF1_min": min(s_d), "dF1_max": max(s_d),
        "gold_yes_fa_min": min(s_fa), "gold_yes_fa_max": max(s_fa),
        "n_dF1_gt_0": sum(1 for x in s_d if x > 0),
        "n_fa_le_2pct": sum(1 for x in s_fa if x <= ACCEPT_FA_CEILING),
        "n_cal_zero": sum(1 for x in single if x["calibration_gold_yes_flips"] == 0),
        "n_all_three": sum(1 for x in single if x["mean_dF1"] > 0 and x["gold_yes_fa"] <= ACCEPT_FA_CEILING
                           and x["calibration_gold_yes_flips"] == 0),
    }

    # 2. Exhaustive helpful-subset enumeration over the 12 flipped gold-YES pairs.
    fy = list(ps.flipped_yes)
    best_by_k: dict[int, dict] = {}
    min_k: dict[str, int | None] = {"dF1_gt_0": None, "fa_le_2pct": None, "cal_zero": None,
                                     "all_three": None, "dF1_ci_lower_gt_0_approx": None}
    best_subset = {k: None for k in min_k}
    n_sub = 0
    for bits in range(1 << len(fy)):
        combo = tuple(fy[i] for i in range(len(fy)) if (bits >> i) & 1)
        lab = dict(gold)
        for p in combo:
            lab[p] = "NO"
        m = ps.metrics(lab)
        n_sub += 1
        k = len(combo)
        rec = {"mean_dF1": round(m["mean_dF1"], 6), "gold_yes_fa": round(m["gold_yes_fa"], 6),
               "calibration_gold_yes_flips": m["calibration_gold_yes_flips"],
               "informative_disputes": m["informative_disputes"], "combo": list(combo)}
        if k not in best_by_k or rec["mean_dF1"] > best_by_k[k]["mean_dF1"]:
            best_by_k[k] = rec
        checks = {
            "dF1_gt_0": m["mean_dF1"] > 0,
            "fa_le_2pct": m["gold_yes_fa"] <= ACCEPT_FA_CEILING,
            "cal_zero": m["calibration_gold_yes_flips"] == 0,
            "dF1_ci_lower_gt_0_approx": m["mean_dF1"] > 1.96 * base_sd,
        }
        checks["all_three"] = checks["dF1_gt_0"] and checks["fa_le_2pct"] and checks["cal_zero"]
        for key, ok in checks.items():
            if ok and (min_k[key] is None or k < min_k[key]):
                min_k[key] = k
                best_subset[key] = rec

    # 3. Most favourable relabelling: all 12 flipped gold-YES pairs -> NO.
    lab_ext = dict(gold)
    for p in fy:
        lab_ext[p] = "NO"
    ext_m = ps.metrics(lab_ext)
    ext_boot = ps.cluster_boot(lab_ext, n_boot=n_boot, seed=seed)
    ext_ci = [float(np.percentile(ext_boot, 2.5)), float(np.percentile(ext_boot, 97.5))]
    ext = {
        "relabelled_pairs": fy,
        "n_relabelled": len(fy),
        **{k: ext_m[k] for k in ("mean_dF1", "gold_yes_flips", "gold_yes_total", "gold_yes_fa",
                                 "calibration_gold_yes_flips", "dispute_signflip_p",
                                 "informative_disputes")},
        "cluster_95ci": ext_ci,
        "criteria": {
            "cluster_ci_lower_gt_0": ext_ci[0] > 0,
            "signflip_p_lt_0.05_with_D_ge_8": ext_m["dispute_signflip_p"] < 0.05 and ext_m["informative_disputes"] >= ACCEPT_MIN_D,
            "gold_yes_fa_le_2pct": ext_m["gold_yes_fa"] <= ACCEPT_FA_CEILING,
            "calibration_zero": ext_m["calibration_gold_yes_flips"] == 0,
        },
        "all_four_pass": False,  # filled below
    }
    ext["all_four_pass"] = (ext["criteria"]["cluster_ci_lower_gt_0"]
                            and ext["criteria"]["signflip_p_lt_0.05_with_D_ge_8"]
                            and ext["criteria"]["gold_yes_fa_le_2pct"]
                            and ext["criteria"]["calibration_zero"])

    # 4. Random label-noise simulation.
    rng = np.random.default_rng(seed)
    lab_noise = {}
    disp_masks = [np.array([ps.dispute_of[i] == di for i in range(len(ps.pids))]) for di in range(len(ps.disputes))]
    base_arr = {s: np.array([ps.base[s][p] == "YES" for p in ps.pids]) for s in SYSTEMS}
    gate_arr = {s: np.array([ps.gated[s][p] == "YES" for p in ps.pids]) for s in SYSTEMS}
    g0 = np.array([gold[p] == "YES" for p in ps.pids])
    flip_arr = {s: (base_arr[s] != gate_arr[s]) for s in SYSTEMS}
    cal_arr = ps.cal
    for eps in NOISE_EPS:
        flips = rng.random((n_noise, len(ps.pids))) < eps
        m_d = np.zeros(n_noise); m_fa = np.zeros(n_noise); m_cal = np.zeros(n_noise); m_dinf = np.zeros(n_noise)
        for start in range(0, n_noise, 1000):
            F = flips[start:start + 1000]
            g = g0[None, :] ^ F
            dfs = []
            for s in SYSTEMS:
                pa = base_arr[s][None, :]; pb = gate_arr[s][None, :]
                tp_a = (g & pa).sum(axis=1); fp_a = ((~g) & pa).sum(axis=1); fn_a = (g & ~pa).sum(axis=1)
                tp_b = (g & pb).sum(axis=1); fp_b = ((~g) & pb).sum(axis=1); fn_b = (g & ~pb).sum(axis=1)
                dfs.append(f1_np(tp_b, fp_b, fn_b) - f1_np(tp_a, fp_a, fn_a))
            # gold-YES false abstention: gold YES now, and gate flips the prediction
            gy_total = np.zeros(len(g)); gy_flip = np.zeros(len(g)); cal_flip = np.zeros(len(g))
            contrib = np.zeros((len(g), len(ps.disputes)))
            for s in SYSTEMS:
                f = flip_arr[s][None, :]
                gy_total += g.sum(axis=1)
                gy_flip += (g & f).sum(axis=1)
                cal_flip += (g & f & cal_arr[None, :]).sum(axis=1)
                # dispute net: signed change in correctness for this system
                pa = base_arr[s][None, :]; pb = gate_arr[s][None, :]
                d = (pb == g).astype(np.int8) - (pa == g).astype(np.int8)
                d = d * f
                for di, sel in enumerate(disp_masks):
                    contrib[:, di] += d[:, sel].sum(axis=1)
            mean_d = sum(dfs) / len(dfs)
            fa = np.divide(gy_flip, gy_total, out=np.ones_like(gy_flip), where=gy_total > 0)
            dinf = (contrib != 0).sum(axis=1)
            m_d[start:start + len(F)] = mean_d
            m_fa[start:start + len(F)] = fa
            m_cal[start:start + len(F)] = cal_flip
            m_dinf[start:start + len(F)] = dinf
        ci_lower_ok = m_d > 1.96 * base_sd
        all_pass = ci_lower_ok & (m_fa <= ACCEPT_FA_CEILING) & (m_cal == 0) & (m_dinf >= ACCEPT_MIN_D)
        lab_noise[f"{eps:.2f}"] = {
            "epsilon": eps, "n_draws": n_noise,
            "mean_dF1_q025": float(np.percentile(m_d, 2.5)), "mean_dF1_median": float(np.median(m_d)),
            "mean_dF1_q975": float(np.percentile(m_d, 97.5)),
            "prob_dF1_gt_0": float(np.mean(m_d > 0)),
            "prob_ci_lower_gt_0_approx": float(np.mean(ci_lower_ok)),
            "prob_gy_fa_le_2pct": float(np.mean(m_fa <= ACCEPT_FA_CEILING)),
            "prob_cal_zero": float(np.mean(m_cal == 0)),
            "prob_D_ge_8": float(np.mean(m_dinf >= ACCEPT_MIN_D)),
            "prob_all_four_necessary_conditions": float(np.mean(all_pass)),
        }

    return {
        "analysis": "prospective_label_uncertainty_sensitivity",
        "note": ("Post hoc sensitivity analysis only. The 100 prospective labels remain proposed "
                 "(author confirmation pending); no label was confirmed, changed or invented. "
                 "The baseline reproduces the pre-registered single-look result."),
        "seed": int(seed), "n_boot": int(n_boot), "n_noise_draws": int(n_noise),
        "baseline": base,
        "flipped_gold_yes_pairs": fy, "flipped_gold_no_pairs": list(ps.flipped_no),
        "single_label_flip_summary": single_summary,
        "helpful_subset_enumeration": {
            "pool": fy, "n_pool": len(fy), "n_subsets_enumerated": n_sub,
            "min_k": min_k,
            "best_subset_for_min_k": best_subset,
            "best_dF1_by_k": {str(k): best_by_k[k] for k in sorted(best_by_k)},
        },
        "most_favourable_relabeling": ext,
        "random_label_noise": lab_noise,
    }


def render_md(res: dict) -> str:
    b = res["baseline"]
    s = res["single_label_flip_summary"]
    enum = res["helpful_subset_enumeration"]
    ext = res["most_favourable_relabeling"]
    L = ["# Prospective support-gate test: label-uncertainty sensitivity (post hoc, offline)", ""]
    L.append("The prospective set's 42 YES / 58 NO labels remain *proposed*; no label was confirmed, changed or "
             "invented. This is a post hoc sensitivity analysis of the single-look result on the frozen "
             "prospective set and stored Qwen2.5-7B-Instruct predictions.")
    L.append("")
    L.append(f"- Baseline (reproduces the single look): mean dF1 {b['mean_dF1']:+.4f}, cluster 95% CI "
             f"[{b['cluster_95ci'][0]:+.4f}, {b['cluster_95ci'][1]:+.4f}], gold-YES FA "
             f"{b['gold_yes_flips']}/{b['gold_yes_total']} = {b['gold_yes_fa']:.2%}, calibration gold-YES flips "
             f"{b['calibration_gold_yes_flips']}, sign-flip p {b['dispute_signflip_p']:.4g} "
             f"(D={b['informative_disputes']}); cluster-bootstrap SD {b['cluster_boot_sd']:.4f}.")
    L.append("")
    L.append("## 1. Single-label flips (each of the 100 proposed labels flipped in turn)")
    L.append("")
    L.append(f"- mean dF1 range: {s['dF1_min']:+.4f} to {s['dF1_max']:+.4f}; gold-YES FA range: "
             f"{s['gold_yes_fa_min']:.2%} to {s['gold_yes_fa_max']:.2%}")
    L.append(f"- flips yielding dF1 > 0: {s['n_dF1_gt_0']}/100; gold-YES FA <= 2%: {s['n_fa_le_2pct']}/100; "
             f"calibration zero: {s['n_cal_zero']}/100; all three: {s['n_all_three']}/100")
    L.append("")
    L.append("## 2. Helpful-subset enumeration over the 12 flipped gold-YES pairs (2^12 = 4,096 subsets)")
    L.append("")
    L.append(f"Pool: {', '.join(enum['pool'])}")
    L.append("")
    L.append("| Criterion | Min relabeled pairs to satisfy | Best subset |")
    L.append("|---|---:|---|")
    for key in ("dF1_gt_0", "fa_le_2pct", "cal_zero", "all_three", "dF1_ci_lower_gt_0_approx"):
        k = enum["min_k"][key]
        bs = enum["best_subset_for_min_k"][key]
        if bs is None:
            L.append(f"| {key} | not reached | --- |")
        else:
            L.append(f"| {key} | {k} | mean dF1 {bs['mean_dF1']:+.4f}; FA {bs['gold_yes_fa']:.2%}; "
                     f"cal {bs['calibration_gold_yes_flips']}; D {bs['informative_disputes']} |")
    L.append("")
    L.append("| k relabeled pairs | best mean dF1 in the subset | gold-YES FA | calibration flips |")
    L.append("|---:|---:|---:|---:|")
    for k, rec in enum["best_dF1_by_k"].items():
        if int(k) <= 12:
            L.append(f"| {k} | {rec['mean_dF1']:+.4f} | {rec['gold_yes_fa']:.2%} | {rec['calibration_gold_yes_flips']} |")
    L.append("")
    L.append("## 3. Most favourable relabeling: all 12 flipped gold-YES pairs -> NO")
    L.append("")
    L.append(f"- mean dF1 {ext['mean_dF1']:+.4f}, cluster 95% CI [{ext['cluster_95ci'][0]:+.4f}, "
             f"{ext['cluster_95ci'][1]:+.4f}]; gold-YES FA {ext['gold_yes_flips']}/{ext['gold_yes_total']} = "
             f"{ext['gold_yes_fa']:.2%}; calibration gold-YES flips {ext['calibration_gold_yes_flips']}; "
             f"sign-flip p {ext['dispute_signflip_p']:.4g} (D={ext['informative_disputes']}).")
    L.append("- Criteria: " + "; ".join(f"{k}={v}" for k, v in ext["criteria"].items())
             + f"; all_four_pass={ext['all_four_pass']}.")
    L.append("")
    L.append("## 4. Random label noise (independent label flips with probability eps)")
    L.append("")
    L.append("| eps | mean dF1 [2.5%, 97.5%] | P(dF1>0) | P(CI lower>0 approx) | P(gold-YES FA<=2%) | P(cal zero) | P(D>=8) | P(all four necessary conditions) |")
    L.append("|---:|---|---:|---:|---:|---:|---:|---:|")
    for eps, r in res["random_label_noise"].items():
        L.append(f"| {eps} | {r['mean_dF1_median']:+.4f} [{r['mean_dF1_q025']:+.4f}, {r['mean_dF1_q975']:+.4f}] | "
                 f"{r['prob_dF1_gt_0']:.5f} | {r['prob_ci_lower_gt_0_approx']:.5f} | {r['prob_gy_fa_le_2pct']:.5f} | "
                 f"{r['prob_cal_zero']:.5f} | {r['prob_D_ge_8']:.5f} | {r['prob_all_four_necessary_conditions']:.5f} |")
    L.append("")
    L.append("Notes: `CI lower>0 approx` uses the baseline cluster-bootstrap SD in a normal approximation; "
             "`D>=8` is only the necessary condition of the pre-registered sign-flip criterion (the exact "
             "sign-flip p is not recomputed per simulated draw). The 2% noise rate equals the single error of "
             "the 50-pair LLM (Claude) label-consistency check (1/50; not human annotation).")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    fields = ["section", "key", "value"]
    rows = []
    b = res["baseline"]
    for k in ("mean_dF1", "gold_yes_flips", "gold_yes_total", "gold_yes_fa",
              "calibration_gold_yes_flips", "dispute_signflip_p", "informative_disputes", "cluster_boot_sd"):
        rows.append({"section": "baseline", "key": k, "value": b[k]})
    rows.append({"section": "baseline", "key": "cluster_95ci", "value": str(b["cluster_95ci"])})
    rows.append({"section": "baseline", "key": "cluster_95ci_source", "value": b["cluster_95ci_source"]})
    s = res["single_label_flip_summary"]
    for k, v in s.items():
        rows.append({"section": "single_label_flip", "key": k, "value": v})
    e = res["helpful_subset_enumeration"]
    for k, v in e["min_k"].items():
        rows.append({"section": "helpful_subset_min_k", "key": k, "value": v})
    x = res["most_favourable_relabeling"]
    for k in ("n_relabelled", "mean_dF1", "gold_yes_flips", "gold_yes_total", "gold_yes_fa",
              "calibration_gold_yes_flips", "dispute_signflip_p", "informative_disputes", "all_four_pass"):
        rows.append({"section": "most_favourable_relabeling", "key": k, "value": x[k]})
    rows.append({"section": "most_favourable_relabeling", "key": "cluster_95ci", "value": str(x["cluster_95ci"])})
    rows.append({"section": "most_favourable_relabeling", "key": "criteria", "value": str(x["criteria"])})
    for eps, r in res["random_label_noise"].items():
        for k, v in r.items():
            rows.append({"section": f"random_label_noise_eps{eps}", "key": k, "value": v})
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/prospective/plre_prospective_candidates.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs/prospective/qwen2.5-7b-instruct-prospective"))
    ap.add_argument("--n-boot", type=int, default=N_BOOT)
    ap.add_argument("--n-noise", type=int, default=N_NOISE_DRAWS)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", type=Path, default=Path("outputs/prospective_label_sensitivity_summary.md"))
    ap.add_argument("--out-csv", type=Path, default=Path("outputs/prospective_label_sensitivity_summary.csv"))
    ap.add_argument("--out-json", type=Path, default=Path("outputs/prospective_label_sensitivity_summary.json"))
    args = ap.parse_args()
    ps = Prospective(args.data, args.preds_dir)
    res = compute(ps, n_boot=args.n_boot, seed=args.seed, n_noise=args.n_noise)
    args.out_json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.out_csv, res)
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
