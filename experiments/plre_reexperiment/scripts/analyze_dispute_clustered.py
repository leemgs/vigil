#!/usr/bin/env python3
"""Dispute-clustered inference and power (MDE) analysis on the stored runs (offline).

Every number is a deterministic function of the confirmed 100-pair file
(data/plre_test_100.confirmed.jsonl) and the stored prediction files under
outputs/ (GPT-4o seeds 0--1 and the prompt-matched control; Gemini 3.5
Flash-Lite seeds 0--1; GPT-OSS-20B 39-pair subset; Qwen2.5-7B-Instruct and
Mistral-7B-Instruct-v0.3 seeds 0--4).  No API call, no new model run and no
new legal judgement are made.

Why this script exists.  The 100 pairs come from only 27 dispute clusters
(dispute_id), so pairs of one dispute are not independent.  The paired tests
of analyze_inference.py resample pairs; this script re-does every key contrast
with the dispute as the resampling unit:

  * paired-bootstrap 95% CI (pairs resampled within each replication) -- the
    pair-level interval, repeated here for comparison;
  * dispute-cluster bootstrap 95% CI (disputes resampled with replacement
    within each replication; all pairs of a dispute enter together);
  * dispute-level sign-flip test: each dispute contributes its net discordant
    count d_c = (# A YES / B NO) - (# A NO / B YES) summed over all
    replications of the contrast; under the null the sign of each dispute's
    contribution is symmetric.  Exact enumeration when at most 16 disputes are
    informative, fixed-seed Monte Carlo otherwise -- the same test as
    analyze_generalization.dispute_signflip, extended to the five-seed
    open-weight replications;
  * design effect DEFF = Var_cluster(dF1) / Var_pair(dF1) (ratio of the two
    bootstrap variances).

Contrasts (A vs. B):
  removal_matched       gate_only_matched vs vigil_no_gate   (closed removed,
                        no-gate prompt)
  gate_prompt           gate_only vs vigil_no_gate           (announced gate)
  gate_only_vs_matched  gate_only vs gate_only_matched       (prompt wording only)
  label_display         vigil_full vs gate_only              (validity labels on
                        identical passages)
  full_vs_nogate        vigil_full vs vigil_no_gate

Stale citations: a citation is stale when the cited doc_id has
validity_status == "closed" in the pair.  For every family we report stale
citations / total citations by condition and, for the contrast on pairs with at
least one stale citation, the exact McNemar p and the dispute sign-flip p.
Stale citations are zero in every gated condition (gate-only, matched and
Full), so the stale contrast is the removal of stale citations relative to the
ungated condition (gate only vs no gate / matched vs no gate are identical for
the stale indicator, which is carried by the passages).

Power / minimum detectable effect (MDE).  The design has 100 pairs, 30 gold
positives and 27 disputes.  Following the conditional McNemar power setup we
fix the observed number of discordant pairs m of a contrast and let each
discordant pair favour A with probability p_A = 0.5 + e/2 (and B otherwise);
concordant pairs keep their observed (identical) prediction.  For a grid of e
we simulate the design (fixed seed), compute (i) the two-sided exact McNemar
p (pair-level) and (ii) the two-sided dispute sign-flip p (cluster-level) and
record power = share of replicates with p < 0.05.  The MDE is the smallest e
whose power reaches 0.80, translated to the implied dF1 and accuracy gain of
the simulated replicates.  A design-level grid uses the same simulation with
discordant pairs placed uniformly at random (fixed seed) for discordance rates
5--30% on this exact 100-pair / 30-positive / 27-dispute file.

Usage
  python scripts/analyze_dispute_clustered.py \
      --data data/plre_test_100.confirmed.jsonl --preds-dir outputs \
      --out outputs/dispute_clustered_summary.md \
      --csv outputs/dispute_clustered_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import itertools
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

import analyze_error_anatomy as aea
import analyze_inference as ai

CORE = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")
GPT4O = "gpt-4o-2024-08-06"
GEMINI = "gemini-3.5-flash-lite"

CONTRASTS = (
    ("removal_matched", "gate_only_matched", "vigil_no_gate",
     "removal, matched prompt (matched vs no gate)"),
    ("gate_prompt", "gate_only", "vigil_no_gate",
     "gate-only prompt vs no gate (announced)"),
    ("gate_only_vs_matched", "gate_only", "gate_only_matched",
     "gate only vs matched (prompt wording only)"),
    ("label_display", "vigil_full", "gate_only",
     "label display (Full vs gate only)"),
    ("full_vs_nogate", "vigil_full", "vigil_no_gate",
     "Full vs no gate"),
)
CONTRAST_KEYS = tuple(c[0] for c in CONTRASTS)

REPLICATION_ORDER = (
    "gpt4o_s0", "gpt4o_s1", "gpt4o_s1_distractors20",
    "gemini_s0", "gemini_s1",
    "qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4",
    "mistral_s0", "mistral_s1", "mistral_s2", "mistral_s3", "mistral_s4",
    "gpt_oss_20b_s0",
)
REPLICATION_LABEL = {
    "gpt4o_s0": "GPT-4o seed 0",
    "gpt4o_s1": "GPT-4o seed 1",
    "gpt4o_s1_distractors20": "GPT-4o seed 1, 20 distractor pairs",
    "gemini_s0": "Gemini 3.5 FL seed 0",
    "gemini_s1": "Gemini 3.5 FL seed 1",
    "qwen_s0": "Qwen2.5-7B seed 0", "qwen_s1": "Qwen2.5-7B seed 1",
    "qwen_s2": "Qwen2.5-7B seed 2", "qwen_s3": "Qwen2.5-7B seed 3",
    "qwen_s4": "Qwen2.5-7B seed 4",
    "mistral_s0": "Mistral-7B seed 0", "mistral_s1": "Mistral-7B seed 1",
    "mistral_s2": "Mistral-7B seed 2", "mistral_s3": "Mistral-7B seed 3",
    "mistral_s4": "Mistral-7B seed 4",
    "gpt_oss_20b_s0": "GPT-OSS-20B seed 0 (39 pairs)",
}

# Family-level multi-seed pools and the API pooled rows of analyze_inference.
POOLED_SPECS = (
    ("api_removal", "API pooled: removal, matched prompt (GPT-4o s0, Gemini s0–s1, GPT-OSS-20B s0)",
     "removal_matched", ("gpt4o_s0", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0")),
    ("api_gate_prompt", "API pooled: gate-only prompt vs no gate (GPT-4o s0, Gemini s0–s1)",
     "gate_prompt", ("gpt4o_s0", "gemini_s0", "gemini_s1")),
    ("api_label_gpt4o", "API pooled: label display, GPT-4o seeds 0–1",
     "label_display", ("gpt4o_s0", "gpt4o_s1")),
    ("api_label_gemini", "API pooled: label display, Gemini seeds 0–1",
     "label_display", ("gemini_s0", "gemini_s1")),
    ("api_label_all4", "API pooled: label display, four API replications",
     "label_display", ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1")),
    ("api_full_gpt4o", "API pooled: Full vs no gate, GPT-4o seeds 0–1",
     "full_vs_nogate", ("gpt4o_s0", "gpt4o_s1")),
    ("api_full_gemini", "API pooled: Full vs no gate, Gemini seeds 0–1",
     "full_vs_nogate", ("gemini_s0", "gemini_s1")),
    ("api_announcement_gpt4o_s0", "API: prompt only, fixed passages (gate only vs matched), GPT-4o s0",
     "gate_only_vs_matched", ("gpt4o_s0",)),
    ("gpt4o_2seed_gate_prompt", "GPT-4o seeds 0–1: gate-only prompt vs no gate",
     "gate_prompt", ("gpt4o_s0", "gpt4o_s1")),
    ("gpt4o_2seed_label", "GPT-4o seeds 0–1: label display",
     "label_display", ("gpt4o_s0", "gpt4o_s1")),
    ("gpt4o_2seed_full", "GPT-4o seeds 0–1: Full vs no gate",
     "full_vs_nogate", ("gpt4o_s0", "gpt4o_s1")),
    ("gemini_2seed_removal", "Gemini seeds 0–1: removal, matched prompt",
     "removal_matched", ("gemini_s0", "gemini_s1")),
    ("gemini_2seed_gate_prompt", "Gemini seeds 0–1: gate-only prompt vs no gate",
     "gate_prompt", ("gemini_s0", "gemini_s1")),
    ("gemini_2seed_announcement", "Gemini seeds 0–1: prompt only (gate only vs matched)",
     "gate_only_vs_matched", ("gemini_s0", "gemini_s1")),
    ("gemini_2seed_label", "Gemini seeds 0–1: label display",
     "label_display", ("gemini_s0", "gemini_s1")),
    ("gemini_2seed_full", "Gemini seeds 0–1: Full vs no gate",
     "full_vs_nogate", ("gemini_s0", "gemini_s1")),
    ("qwen_5seed_removal", "Qwen2.5-7B seeds 0–4: removal, matched prompt",
     "removal_matched", ("qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4")),
    ("qwen_5seed_gate_prompt", "Qwen2.5-7B seeds 0–4: gate-only prompt vs no gate",
     "gate_prompt", ("qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4")),
    ("qwen_5seed_announcement", "Qwen2.5-7B seeds 0–4: prompt only (gate only vs matched)",
     "gate_only_vs_matched", ("qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4")),
    ("qwen_5seed_label", "Qwen2.5-7B seeds 0–4: label display",
     "label_display", ("qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4")),
    ("qwen_5seed_full", "Qwen2.5-7B seeds 0–4: Full vs no gate",
     "full_vs_nogate", ("qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4")),
    ("mistral_5seed_removal", "Mistral-7B seeds 0–4: removal, matched prompt",
     "removal_matched", ("mistral_s0", "mistral_s1", "mistral_s2", "mistral_s3", "mistral_s4")),
    ("mistral_5seed_gate_prompt", "Mistral-7B seeds 0–4: gate-only prompt vs no gate",
     "gate_prompt", ("mistral_s0", "mistral_s1", "mistral_s2", "mistral_s3", "mistral_s4")),
    ("mistral_5seed_announcement", "Mistral-7B seeds 0–4: prompt only (gate only vs matched)",
     "gate_only_vs_matched", ("mistral_s0", "mistral_s1", "mistral_s2", "mistral_s3", "mistral_s4")),
    ("mistral_5seed_label", "Mistral-7B seeds 0–4: label display",
     "label_display", ("mistral_s0", "mistral_s1", "mistral_s2", "mistral_s3", "mistral_s4")),
    ("mistral_5seed_full", "Mistral-7B seeds 0–4: Full vs no gate",
     "full_vs_nogate", ("mistral_s0", "mistral_s1", "mistral_s2", "mistral_s3", "mistral_s4")),
    ("openweight_10rep_removal", "Open-weight 7B, both families (10 replications): removal",
     "removal_matched", tuple(f"{f}_s{s}" for f in ("qwen", "mistral") for s in range(5))),
    ("openweight_10rep_gate_prompt", "Open-weight 7B, both families (10 replications): gate-only prompt",
     "gate_prompt", tuple(f"{f}_s{s}" for f in ("qwen", "mistral") for s in range(5))),
    ("openweight_10rep_announcement", "Open-weight 7B, both families (10 replications): prompt only",
     "gate_only_vs_matched", tuple(f"{f}_s{s}" for f in ("qwen", "mistral") for s in range(5))),
    ("openweight_10rep_label", "Open-weight 7B, both families (10 replications): label display",
     "label_display", tuple(f"{f}_s{s}" for f in ("qwen", "mistral") for s in range(5))),
    ("openweight_10rep_full", "Open-weight 7B, both families (10 replications): Full vs no gate",
     "full_vs_nogate", tuple(f"{f}_s{s}" for f in ("qwen", "mistral") for s in range(5))),
)

# MDE is evaluated per spec and explicitly listed contrast (a spec may lack a
# condition in some seeds, e.g. the seed-1 matched control covers 20 pairs only).
_QWEN = ("qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4")
_MISTRAL = ("mistral_s0", "mistral_s1", "mistral_s2", "mistral_s3", "mistral_s4")
_GEMINI = ("gemini_s0", "gemini_s1")
MDE_SPECS = (
    ("gpt4o_s0", "GPT-4o s0", ("gpt4o_s0",), CONTRAST_KEYS),
    ("gemini_2seed", "Gemini 3.5 FL (2 seeds)", _GEMINI, CONTRAST_KEYS),
    ("api_removal", "API pooled (4 reps)", ("gpt4o_s0", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0"), ("removal_matched",)),
    ("api_gate_prompt", "API pooled (3 reps)", ("gpt4o_s0", "gemini_s0", "gemini_s1"), ("gate_prompt",)),
    ("api_label_all4", "API pooled (4 reps)", ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1"), ("label_display",)),
    ("api_full_gpt4o", "API GPT-4o (2 seeds)", ("gpt4o_s0", "gpt4o_s1"), ("full_vs_nogate",)),
    ("api_full_gemini", "API Gemini (2 seeds)", _GEMINI, ("full_vs_nogate",)),
    ("api_announcement_gpt4o_s0", "API GPT-4o s0", ("gpt4o_s0",), ("gate_only_vs_matched",)),
    ("qwen_5seed", "Qwen2.5-7B (5 seeds)", _QWEN, CONTRAST_KEYS),
    ("mistral_5seed", "Mistral-7B (5 seeds)", _MISTRAL, CONTRAST_KEYS),
    ("openweight_10rep", "Open-weight 7B (10 reps)", _QWEN + _MISTRAL, CONTRAST_KEYS),
)
MDE_CONTRAST_LABEL = {k: lab for k, _a, _b, lab in CONTRASTS}


# ---------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------

def _load(path: Path) -> dict[str, dict]:
    return {r["pair_id"]: r for r in aea.load_jsonl(path) if r.get("pair_id")}


def load_strata(preds_dir: Path, cross_dir: Path) -> dict[str, dict[str, dict[str, dict]]]:
    strata: dict[str, dict[str, dict[str, dict]]] = {}
    s0 = {c: _load(preds_dir / f"preds_{c}_seed0.jsonl") for c in ("vigil_full", "gate_only", "vigil_no_gate")}
    m0 = preds_dir / "matched_gate" / "gpt4o_matched_seed0_full.jsonl"
    if m0.exists():
        s0["gate_only_matched"] = _load(m0)
    strata["gpt4o_s0"] = s0
    s1 = {c: _load(preds_dir / f"preds_{c}_seed1.jsonl") for c in ("vigil_full", "gate_only", "vigil_no_gate")}
    strata["gpt4o_s1"] = s1
    m1 = preds_dir / "matched_gate" / "gpt4o_matched_seed1_distractors20.jsonl"
    if m1.exists():
        matched1 = _load(m1)
        sub = set(matched1)
        strata["gpt4o_s1_distractors20"] = {
            c: {k: v for k, v in s1[c].items() if k in sub} for c in s1
        }
        strata["gpt4o_s1_distractors20"]["gate_only_matched"] = matched1
    for seed in (0, 1):
        st = {}
        for c in CORE:
            p = cross_dir / f"preds_{GEMINI}_{c}_seed{seed}.jsonl"
            if p.exists():
                st[c] = _load(p)
        strata[f"gemini_s{seed}"] = st
    for fam, slug in (("qwen", "qwen2.5-7b-instruct"), ("mistral", "mistral-7b-instruct-v0.3")):
        ow = preds_dir / "openweight" / slug
        for seed in range(5):
            st = {}
            for c in CORE:
                p = ow / f"preds_{c}_seed{seed}.jsonl"
                if p.exists():
                    st[c] = _load(p)
            if len(st) == len(CORE):
                strata[f"{fam}_s{seed}"] = st
    p39m = cross_dir / "preds_gpt-oss-20b_gate_only_matched_seed0.jsonl"
    p39n = cross_dir / "preds_gpt-oss-20b_vigil_no_gate_seed0.jsonl"
    if p39m.exists() and p39n.exists():
        strata["gpt_oss_20b_s0"] = {"gate_only_matched": _load(p39m), "vigil_no_gate": _load(p39n)}
    return strata


def blobs_for(strata: dict, cond_a: str, cond_b: str, strata_keys) -> list[tuple]:
    """(key, rows_a, rows_b, common_ids) for each stratum that has both conditions."""
    blobs = []
    for sid in strata_keys:
        st = strata.get(sid)
        if not st or cond_a not in st or cond_b not in st:
            continue
        ids = sorted(set(st[cond_a]) & set(st[cond_b]))
        if ids:
            blobs.append((sid, st[cond_a], st[cond_b], ids))
    return blobs


# ---------------------------------------------------------------------------
# paired statistics with the dispute as the resampling unit
# ---------------------------------------------------------------------------

def _f1(tp: float, fp: float, fn: float) -> float:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def _arrays(blobs, pairs):
    out = []
    for sid, ra, rb, ids in blobs:
        y = np.array([pairs[i]["gold"] == "YES" for i in ids], dtype=int)
        pa = np.array([ra[i]["pred"] == "YES" for i in ids], dtype=int)
        pb = np.array([rb[i]["pred"] == "YES" for i in ids], dtype=int)
        dis = np.array([pairs[i]["dispute_id"] for i in ids])
        out.append((y, pa, pb, dis))
    return out


def _diffs(y, pa, pb):
    return (ai.f1_array(y, pa) - ai.f1_array(y, pb),
            float(np.mean(pa == y) - np.mean(pb == y)),
            float(np.mean(pa) - np.mean(pb)))


def point_stats(blobs, pairs) -> dict:
    arr = _arrays(blobs, pairs)
    y = np.concatenate([a[0] for a in arr])
    pa = np.concatenate([a[1] for a in arr])
    pb = np.concatenate([a[2] for a in arr])
    b = c = fixed = broken = 0
    for (y_, pa_, pb_, _dis) in arr:
        for g, xa, xb in zip(y_, pa_, pb_):
            if xa != xb:
                if xa == 1:
                    b += 1
                else:
                    c += 1
                if xa == g:
                    fixed += 1
                elif xb == g:
                    broken += 1
    d_f1, d_acc, d_yes = _diffs(y, pa, pb)
    return {"n": len(y), "b": b, "c": c, "fixed": fixed, "broken": broken,
            "p_mcnemar": ai.mcnemar_exact(b, c),
            "d_f1": d_f1, "d_acc": d_acc, "d_yes": d_yes}


def _dispute_net(blobs, pairs) -> dict[str, int]:
    dd: dict[str, int] = defaultdict(int)
    for sid, ra, rb, ids in blobs:
        for pid in ids:
            xa = ra[pid]["pred"] == "YES"
            xb = rb[pid]["pred"] == "YES"
            if xa == xb:
                continue
            d = pairs[pid]["dispute_id"]
            dd[d] += 1 if xa else -1
    return {k: v for k, v in dd.items() if v != 0}


def signflip_p(vals: np.ndarray, n_mc: int = 20000, seed: int = 20261222) -> tuple[float, str, int]:
    """Two-sided dispute-level sign-flip p for an array of dispute net counts."""
    n = len(vals)
    if n == 0:
        return 1.0, "none", 0
    observed = int(abs(int(vals.sum())))
    if n <= 16:
        signs = np.array(list(itertools.product((1, -1), repeat=n)), dtype=int)
        ge = int(np.sum(np.abs(signs @ vals) >= observed))
        return ge / len(signs), "exact", n
    rng = np.random.default_rng(seed)
    ge = 0
    done = 0
    while done < n_mc:
        chunk = min(20000, n_mc - done)
        signs = rng.integers(0, 2, size=(chunk, n)) * 2 - 1
        ge += int(np.sum(np.abs(signs @ vals) >= observed))
        done += chunk
    return ge / n_mc, "monte-carlo", n


def _boot(blobs, pairs, n_boot: int, seed: int, cluster: bool):
    """Paired bootstrap of dF1 and dAcc; pair-level or dispute-cluster."""
    arr = _arrays(blobs, pairs)
    if not cluster:
        parts = []
        for y, pa, pb, dis in arr:
            n = len(y)
            uniq, codes = np.unique(dis, return_inverse=True)
            parts.append((y, pa, pb, codes, len(uniq), n))
        seed_salt = 0
    else:
        parts = []
        for y, pa, pb, dis in arr:
            uniq, codes = np.unique(dis, return_inverse=True)
            parts.append((y, pa, pb, codes, len(uniq), len(y)))
        seed_salt = 1
    rng = np.random.default_rng(seed + seed_salt * 7919)
    sizes = [p[5] for p in parts]
    offsets = np.cumsum([0] + sizes[:-1])
    yf1 = np.empty(n_boot)
    yacc = np.empty(n_boot)
    for k in range(n_boot):
        ys = []
        pas = []
        pbs = []
        for j, (y, pa, pb, codes, D, n) in enumerate(parts):
            if not cluster:
                draw = rng.integers(0, n, size=n)
                ys.append(y[draw]); pas.append(pa[draw]); pbs.append(pb[draw])
            else:
                draw = rng.integers(0, D, size=D)
                mult = np.bincount(draw, minlength=D)
                sel = np.repeat(np.arange(n), mult[codes])
                ys.append(y[sel]); pas.append(pa[sel]); pbs.append(pb[sel])
        y = np.concatenate(ys); pa = np.concatenate(pas); pb = np.concatenate(pbs)
        yf1[k], yacc[k], _ = _diffs(y, pa, pb)
    lo_f1, hi_f1 = np.percentile(yf1, [2.5, 97.5])
    lo_acc, hi_acc = np.percentile(yacc, [2.5, 97.5])
    return {"f1_ci": (float(lo_f1), float(hi_f1)), "acc_ci": (float(lo_acc), float(hi_acc)),
            "f1_var": float(np.var(yf1, ddof=1)), "acc_var": float(np.var(yacc, ddof=1)),
            "f1_samples": yf1, "acc_samples": yacc}


def contrast_stats(blobs, pairs, n_boot: int = 2000) -> dict:
    ps = point_stats(blobs, pairs)
    pb = _boot(blobs, pairs, n_boot=n_boot, seed=101, cluster=False)
    cb = _boot(blobs, pairs, n_boot=n_boot, seed=101, cluster=True)
    net = _dispute_net(blobs, pairs)
    vals = np.array(list(net.values()), dtype=int)
    p_sf, sf_method, d_inf = signflip_p(vals)
    deff = (cb["f1_var"] / pb["f1_var"]) if pb["f1_var"] > 0 else float("nan")
    out = dict(ps)
    out.update({
        "pair_f1_ci": pb["f1_ci"], "pair_acc_ci": pb["acc_ci"],
        "cluster_f1_ci": cb["f1_ci"], "cluster_acc_ci": cb["acc_ci"],
        "p_signflip": p_sf, "signflip_method": sf_method, "d_informative": d_inf,
        "n_disputes_clusters": int(sum(len(np.unique(a[3])) for a in _arrays(blobs, pairs))),
        "deff": deff,
    })
    return out


# ---------------------------------------------------------------------------
# power / minimum detectable effect
# ---------------------------------------------------------------------------

def _discordant_obs(blobs, pairs):
    """(gold, A_correct, dispute) for every discordant (stratum, pair) observation.

    When the two conditions disagree on a pair, exactly one of them answers the
    gold label, so every discordant observation is a correction or a break of A
    relative to B.
    """
    rows = []
    for sid, ra, rb, ids in blobs:
        for pid in ids:
            xa = ra[pid]["pred"] == "YES"
            xb = rb[pid]["pred"] == "YES"
            if xa != xb:
                gold = pairs[pid]["gold"] == "YES"
                rows.append({"gold": gold, "a_correct": xa == gold,
                             "dispute": pairs[pid]["dispute_id"]})
    return rows


def _power_curve(blobs, pairs, e_grid, n_sim: int = 600, n_sign: int = 500, seed: int = 7):
    """Conditional McNemar power under p(correct | discordant) = 0.5 + e/2.

    The observed discordant pairs are fixed; in each simulated replicate a
    discordant pair favours A (A correct, B wrong) with probability 0.5 + e/2
    and B otherwise.  Concordant pairs keep their observed identical prediction.
    Pair-level rejection = two-sided exact McNemar on (fixed, broken); cluster
    rejection = two-sided dispute sign-flip test on the dispute net counts
    (fixed - broken).
    """
    arr = _arrays(blobs, pairs)
    y_all = np.concatenate([a[0] for a in arr])
    pa_all = np.concatenate([a[1] for a in arr])
    pb_all = np.concatenate([a[2] for a in arr])
    N = len(y_all)
    # concordant observations keep the same prediction in A and B
    conc = pa_all == pb_all
    tp_c = float(np.sum(conc & (y_all == 1) & (pb_all == 1)))
    fp_c = float(np.sum(conc & (y_all == 0) & (pb_all == 1)))
    fn_c = float(np.sum(conc & (y_all == 1) & (pb_all == 0)))
    f1_b = _f1(float(np.sum((y_all == 1) & (pb_all == 1))),
               float(np.sum((y_all == 0) & (pb_all == 1))),
               float(np.sum((y_all == 1) & (pb_all == 0))))
    acc_b = float(np.mean(pb_all == y_all))
    disc = _discordant_obs(blobs, pairs)
    m = len(disc)
    if m == 0:
        return {"m": 0, "points": []}
    disputes = sorted({d["dispute"] for d in disc})
    didx = {d: i for i, d in enumerate(disputes)}
    D = len(disputes)
    d_gold = np.array([x["gold"] for x in disc], dtype=int)
    d_dis = np.array([didx[x["dispute"]] for x in disc], dtype=int)
    m_c = np.bincount(d_dis, minlength=D)
    gy = np.where(d_gold == 1)[0]
    gn = np.where(d_gold == 0)[0]
    rng = np.random.default_rng(seed)
    signs_mc = rng.integers(0, 2, size=(n_sign, D)) * 2 - 1
    points = []
    for e in e_grid:
        pA = 0.5 + e / 2.0
        f_c = rng.binomial(m_c, pA, size=(n_sim, D))  # A-correct discordants per dispute
        ftot = f_c.sum(axis=1)
        pair_p = np.array([ai.mcnemar_exact(int(b), int(m - b)) for b in ftot])
        d_c = 2 * f_c - m_c[None, :]
        total_d = d_c.sum(axis=1)
        perm = np.abs(signs_mc @ d_c.T)  # (n_sign, n_sim)
        cluster_p = np.mean(perm >= np.abs(total_d)[None, :], axis=0)
        # per-observation draw for the implied dF1 / dacc of the simulated pair
        ori = (rng.random((n_sim, m)) < pA).astype(int)  # 1 = A correct, B wrong
        f_gy = ori[:, gy].sum(axis=1)
        f_gn = ori[:, gn].sum(axis=1)
        tp_a = tp_c + f_gy
        fp_a = fp_c + (len(gn) - f_gn)
        fn_a = fn_c + (len(gy) - f_gy)
        tp_b_s = tp_c + (len(gy) - f_gy)
        fp_b_s = fp_c + f_gn
        fn_b_s = fn_c + f_gy

        def _f1_vec(tp, fp, fn):
            prec = tp / np.maximum(tp + fp, 1e-9)
            rec = tp / np.maximum(tp + fn, 1e-9)
            return 2 * prec * rec / np.maximum(prec + rec, 1e-9)

        f1_a = _f1_vec(tp_a, fp_a, fn_a)
        f1_b_s = _f1_vec(tp_b_s, fp_b_s, fn_b_s)
        acc_a = (tp_a + (N - tp_a - fp_a - fn_a)) / N
        acc_b_s = (tp_b_s + (N - tp_b_s - fp_b_s - fn_b_s)) / N
        d_f1 = float(np.mean(f1_a - f1_b_s))
        d_acc = float(np.mean(acc_a - acc_b_s))
        points.append({"e": float(e), "power_pair": float(np.mean(pair_p < 0.05)),
                       "power_cluster": float(np.mean(cluster_p < 0.05)),
                       "d_f1": d_f1, "d_acc": d_acc})
    return {"m": m, "D": D, "points": points}


def mde(blobs, pairs, n_sim: int = 600, target: float = 0.80) -> dict:
    """Smallest e with 80% power for pair and cluster tests (grid + bisection)."""
    disc = _discordant_obs(blobs, pairs)
    m = len(disc)
    if m == 0:
        return {"m": 0}
    grid = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    res = _power_curve(blobs, pairs, grid, n_sim=n_sim)
    pts = res["points"]
    out = {"m": m, "D": res["D"]}
    for key in ("power_pair", "power_cluster"):
        lo, hi = 0.0, None
        for pt in pts:
            if pt[key] >= target:
                hi = pt["e"]
                break
            lo = pt["e"]
        if hi is None:
            out[key.replace("power", "mde")] = None
            continue
        for _ in range(3):
            mid = (lo + hi) / 2
            mres = _power_curve(blobs, pairs, [mid], n_sim=n_sim, seed=11)
            if mres["points"][0][key] >= target:
                hi = mid
            else:
                lo = mid
        out[key.replace("power", "mde")] = round(hi, 3)
    for which in ("mde_pair", "mde_cluster"):
        e = out.get(which)
        if e is None:
            continue
        r = _power_curve(blobs, pairs, [e], n_sim=n_sim * 2)
        pt = r["points"][0]
        out[f"{which}_d_f1"] = pt["d_f1"]
        out[f"{which}_d_acc"] = pt["d_acc"]
        out[f"{which}_power_pair"] = pt["power_pair"]
        out[f"{which}_power_cluster"] = pt["power_cluster"]
    ps = point_stats(blobs, pairs)
    m_disc = ps["fixed"] + ps["broken"]
    if m_disc > 0:
        e_obs = abs(ps["fixed"] - ps["broken"]) / m_disc
        if e_obs > 0:
            r = _power_curve(blobs, pairs, [e_obs], n_sim=n_sim * 2)
            pt = r["points"][0]
            out["e_obs"] = e_obs
            out["obs_power_pair"] = pt["power_pair"]
            out["obs_power_cluster"] = pt["power_cluster"]
        else:
            out["e_obs"] = 0.0
            out["obs_power_pair"] = 0.05
            out["obs_power_cluster"] = 0.05
    return out


def design_level_mde(pairs, rate: float, n_sim: int = 600, seed: int = 20261223) -> dict:
    """Design-level MDE for 100 pairs / 30 positives / 27 disputes at a discordance rate.

    The discordant pairs are placed uniformly at random on the 100 pairs (fixed
    seed); a discordant pair is one where the two conditions disagree, so it is
    either a correction or a break of A relative to B.
    """
    ids = sorted(pairs)
    n = len(ids)
    m = int(round(rate * n))
    rng = np.random.default_rng(seed + int(rate * 1000))
    chosen = sorted(rng.choice(n, size=m, replace=False).tolist())
    dis = np.array([pairs[ids[i]]["dispute_id"] for i in chosen])
    uniq = sorted(set(dis))
    didx = {d: i for i, d in enumerate(uniq)}
    codes = np.array([didx[d] for d in dis])
    D = len(uniq)
    m_c = np.bincount(codes, minlength=D)
    rng2 = np.random.default_rng(seed + 17)
    signs_mc = rng2.integers(0, 2, size=(500, D)) * 2 - 1
    out_points = []
    for e in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        pA = 0.5 + e / 2
        f_c = rng.binomial(m_c, pA, size=(n_sim, D))
        ftot = f_c.sum(axis=1)
        pair_p = np.array([ai.mcnemar_exact(int(b), int(m - b)) for b in ftot])
        d_c = 2 * f_c - m_c[None, :]
        total_d = d_c.sum(axis=1)
        perm = np.abs(signs_mc @ d_c.T)
        cluster_p = np.mean(perm >= np.abs(total_d)[None, :], axis=0)
        out_points.append({"e": e, "power_pair": float(np.mean(pair_p < .05)),
                           "power_cluster": float(np.mean(cluster_p < .05))})

    def first_e(key):
        for pt in out_points:
            if pt[key] >= 0.80:
                return pt["e"]
        return None

    mp, mc = first_e("power_pair"), first_e("power_cluster")
    return {"rate": rate, "m": m, "D": D, "points": out_points,
            "mde_pair": mp, "mde_cluster": mc,
            "mde_pair_d_acc": None if mp is None else mp * m / n,
            "mde_cluster_d_acc": None if mc is None else mc * m / n}


# ---------------------------------------------------------------------------
# stale citations
# ---------------------------------------------------------------------------

def stale_stats(blobs, pairs, n_boot: int = 2000) -> dict:
    """Stale-citation counts and paired contrast for A vs B (stale = cited closed)."""
    def per_side(is_a: bool):
        cites = stale = pairs_stale = 0
        for sid, ra, rb, ids in blobs:
            rows = ra if is_a else rb
            for pid in ids:
                row = rows[pid]
                closed = {str(p["doc_id"]) for p in pairs[pid]["passages"]
                          if p["validity_status"] == "closed"}
                cited = [str(x) for x in (row.get("supporting_doc_ids") or [])]
                k = sum(1 for x in cited if x in closed)
                cites += len(cited)
                stale += k
                pairs_stale += 1 if k else 0
        return {"cites": cites, "stale": stale, "pairs_stale": pairs_stale,
                "rate_per_100": 100.0 * stale / cites if cites else 0.0}
    a = per_side(True)
    b = per_side(False)
    # pair-level stale indicator contrast (b_ / c_ discordant)
    b_, c_, fixed, broken = 0, 0, 0, 0
    for sid, ra, rb, ids in blobs:
        for pid in ids:
            closed = {str(p["doc_id"]) for p in pairs[pid]["passages"]
                      if p["validity_status"] == "closed"}
            sa = any(str(x) in closed for x in (ra[pid].get("supporting_doc_ids") or []))
            sb = any(str(x) in closed for x in (rb[pid].get("supporting_doc_ids") or []))
            if sa != sb:
                if sa:
                    b_ += 1
                else:
                    c_ += 1
                gold = pairs[pid]["gold"] == "YES"
                pred_a = ra[pid]["pred"] == "YES"
                pred_b = rb[pid]["pred"] == "YES"
                if pred_a == gold:
                    fixed += 1
                elif pred_b == gold:
                    broken += 1
    # cluster bootstrap of the stale citation rate difference (A - B, per 100 citations)
    rng = np.random.default_rng(321)
    arr = _arrays(blobs, pairs)
    boots = np.empty(n_boot)
    for k in range(n_boot):
        sa = sb = ca = cb = 0
        for (sid, ra, rb, ids), (y, pa, pb, dis) in zip(blobs, arr):
            uniq, codes = np.unique(dis, return_inverse=True)
            draw = rng.integers(0, len(uniq), size=len(uniq))
            mult = np.bincount(draw, minlength=len(uniq))
            sel = np.repeat(np.arange(len(ids)), mult[codes])
            for j in sel:
                pid = ids[j]
                closed = {str(p["doc_id"]) for p in pairs[pid]["passages"]
                          if p["validity_status"] == "closed"}
                cit_a = [str(x) for x in (ra[pid].get("supporting_doc_ids") or [])]
                cit_b = [str(x) for x in (rb[pid].get("supporting_doc_ids") or [])]
                ca += len(cit_a); cb += len(cit_b)
                sa += sum(1 for x in cit_a if x in closed)
                sb += sum(1 for x in cit_b if x in closed)
        boots[k] = (100.0 * sa / ca if ca else 0.0) - (100.0 * sb / cb if cb else 0.0)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    net = defaultdict(int)
    for sid, ra, rb, ids in blobs:
        for pid in ids:
            closed = {str(p["doc_id"]) for p in pairs[pid]["passages"]
                      if p["validity_status"] == "closed"}
            sa = any(str(x) in closed for x in (ra[pid].get("supporting_doc_ids") or []))
            sb = any(str(x) in closed for x in (rb[pid].get("supporting_doc_ids") or []))
            if sa != sb:
                net[pairs[pid]["dispute_id"]] += 1 if sa else -1
    vals = np.array([v for v in net.values() if v != 0], dtype=int)
    p_sf, sf_method, d_inf = signflip_p(vals)
    return {"a": a, "b": b, "delta_rate": a["rate_per_100"] - b["rate_per_100"],
            "delta_ci": (float(lo), float(hi)),
            "pair_b": b_, "pair_c": c_, "p_mcnemar": ai.mcnemar_exact(b_, c_),
            "p_signflip": p_sf, "signflip_method": sf_method, "d_informative": d_inf}


# ---------------------------------------------------------------------------
# rendering
# ---------------------------------------------------------------------------

def _fmt(x: float, d: int = 3) -> str:
    return f"{x:+.{d}f}"


def _ci(c: tuple[float, float], d: int = 3) -> str:
    return f"[{c[0]:+.{d}f}, {c[1]:+.{d}f}]"


def render_md(res: dict) -> str:
    L: list[str] = []
    add = L.append
    add("# Dispute-clustered inference and power (MDE) analysis (offline)")
    add("")
    add("Offline computation from `data/plre_test_100.confirmed.jsonl` and the stored predictions under `outputs/`. "
        "No API call, no new model run, no new legal judgement. The 100 pairs come from 27 dispute clusters; "
        "a pair bootstrap resamples pairs, a dispute-cluster bootstrap resamples disputes (all pairs of a "
        "dispute enter together), and the dispute-level sign-flip test flips the sign of each dispute's net "
        "discordant count as one unit (exact enumeration when at most 16 disputes are informative, fixed-seed "
        "Monte Carlo otherwise). `D` = informative disputes. DEFF = Var_cluster(dF1) / Var_pair(dF1) from the two "
        "bootstraps.")
    add("")
    ds = res["design"]
    add("## 1. Design: 100 pairs / 30 positives / 27 disputes")
    add("")
    add(f"- Pairs: {ds['n_pairs']} (gold YES {ds['n_yes']}, gold NO {ds['n_no']}); disputes: {ds['n_disputes']}.")
    add(f"- Dispute sizes: " + ", ".join(f"{k} pair(s) × {v}" for k, v in sorted(ds["size_hist"].items())) +
        f"; largest dispute {ds['max_size']} pairs ({100 * ds['max_size'] / ds['n_pairs']:.1f}%); "
        f"top-3 disputes {ds['top3_pairs']} pairs ({100 * ds['top3_pairs'] / ds['n_pairs']:.1f}%).")
    add(f"- Disputes carrying at least one gold-YES pair: {ds['disputes_with_yes']}; "
        f"mean pairs per dispute {ds['n_pairs'] / ds['n_disputes']:.2f}.")
    add("")
    add("## 2. Dispute-clustered inference by replication")
    add("")
    add("| replication | contrast | n | b/c | pair McNemar p | pair-boot ΔF1 [95% CI] | dispute-cluster ΔF1 [95% CI] | dispute sign-flip p (D) | DEFF |")
    add("|---|---|---:|---:|---:|---|---|---|---:|")
    for r in res["replications"]:
        add(f"| {r['label']} | {r['contrast']} | {r['n']} | {r['b']}/{r['c']} | {r['p_mcnemar']:.4f} | "
            f"{_fmt(r['d_f1'])} {_ci(r['pair_f1_ci'])} | {_fmt(r['d_f1'])} {_ci(r['cluster_f1_ci'])} | "
            f"{r['p_signflip']:.4f} ({r['d_informative']}, {r['signflip_method']}) | "
            + ("n/a" if math.isnan(r["deff"]) else f"{r['deff']:.2f}") + " |")
    add("")
    add("## 3. Family-level and API-pooled contrasts (dispute-clustered)")
    add("")
    add("| pooled contrast | n | b/c | pair McNemar p | pair-boot ΔF1 [95% CI] | dispute-cluster ΔF1 [95% CI] | dispute sign-flip p (D) | DEFF |")
    add("|---|---:|---:|---:|---|---|---|---:|")
    for r in res["pooled"]:
        add(f"| {r['label']} | {r['n']} | {r['b']}/{r['c']} | {r['p_mcnemar']:.4f} | "
            f"{_fmt(r['d_f1'])} {_ci(r['pair_f1_ci'])} | {_fmt(r['d_f1'])} {_ci(r['cluster_f1_ci'])} | "
            f"{r['p_signflip']:.4f} ({r['d_informative']}, {r['signflip_method']}) | "
            + ("n/a" if math.isnan(r["deff"]) else f"{r['deff']:.2f}") + " |")
    add("")
    add("## 4. Stale citations (dispute-clustered)")
    add("")
    add("Stale = cited doc_id has `validity_status == \"closed\"` in the pair. Stale citations are zero in all "
        "gated conditions (gate only, matched, Full); the ungated condition (no gate) is the only one that cites closed "
        "authorities. Contrast is A (gated) vs B (no gate) for the stale indicator.")
    add("")
    add("| family pool | condition A vs B | A stale/cites | B stale/cites | Δ rate per 100 cites [cluster-boot 95% CI] | pairs with ≥1 stale b/c | pair McNemar p | dispute sign-flip p (D) |")
    add("|---|---|---|---:|---|---:|---:|---:|")
    for r in res["stale"]:
        add(f"| {r['label']} | {r['a_cond']} vs {r['b_cond']} | {r['a']['stale']}/{r['a']['cites']} | "
            f"{r['b']['stale']}/{r['b']['cites']} | {_fmt(r['delta_rate'], 2)} {_ci(r['delta_ci'], 2)} | "
            f"{r['pair_b']}/{r['pair_c']} | {r['p_mcnemar']:.4g} | {r['p_signflip']:.4f} ({r['d_informative']}, {r['signflip_method']}) |")
    add("")
    add("## 5. Power and minimum detectable effect (MDE)")
    add("")
    add("Conditional McNemar power: the observed discordant pairs of a contrast are fixed and each favours A with "
        "probability 0.5 + e/2 (concordant pairs keep their observed identical prediction); 600 simulated "
        "replicates per e, fixed seed; power = share of replicates rejecting at two-sided α = 0.05 "
        "(pair-level exact McNemar; dispute-level sign-flip on the observed dispute allocation of discordant pairs). "
        "MDE = smallest e reaching 80% power, translated to the mean ΔF1 and Δaccuracy of the simulated replicates "
        "at that e. Observed |e| = |b − c| / (b + c).")
    add("")
    add("### 5a. Design-level grid for this 100-pair / 30-positive / 27-dispute file")
    add("")
    add("| discordant rate | discordant pairs m | pair-level MDE e | dispute-level MDE e | pair MDE Δacc | dispute MDE Δacc |")
    add("|---|---:|---:|---:|---:|---:|")
    for d in res["design_mde"]:
        def _e(x):
            return ">1.0" if x is None else f"{x:.2f}"
        def _a(x):
            return "n/a" if x is None else f"{x * 100:.1f} pp"
        add(f"| {100 * d['rate']:.0f}% | {d['m']} | {_e(d['mde_pair'])} | {_e(d['mde_cluster'])} | "
            f"{_a(d['mde_pair_d_acc'])} | {_a(d['mde_cluster_d_acc'])} |")
    add("")
    add("### 5b. Plug-in MDE for the observed contrasts")
    add("")
    add("| spec | contrast | discordant m | observed \\|e\\| (power pair / cluster) | pair MDE e (ΔF1, Δacc) | cluster MDE e (ΔF1, Δacc) |")
    add("|---|---|---:|---|---|---|")
    for d in res["mde"]:
        po = d.get("obs_power_pair")
        pc = d.get("obs_power_cluster")
        obs = (f"{d['e_obs']:.2f} ({po:.2f} / {pc:.2f})" if po is not None else "n/a")
        def _mp(x):
            if d.get(x) is None:
                return ">1.0"
            return f"{d[x]:.2f} ({_fmt(d.get(x + '_d_f1'), 3)}, {100 * d.get(x + '_d_acc', 0):+.1f} pp)"
        add(f"| {d['spec']} | {d['contrast']} | {d['m']} | {obs} | {_mp('mde_pair')} | {_mp('mde_cluster')} |")
    add("")
    add("Reading: with 27 disputes the dispute-level sign-flip test has far less resolution than the pair-level exact "
        "McNemar test; on the primary 100-pair design the pair-level MDE corresponds to effects that leave the "
        "dispute-level test at low power, so every non-null contrast has to be read as pair-level evidence whose "
        "cluster-level significance is weaker (Section 2). With five open-weight seeds the extra replications "
        "reduce the pair-level MDE but the number of disputes (27) is unchanged, so the dispute-level resolution "
        "improves only through repeated measures inside the same 27 clusters.")
    add("")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    cols = ["section", "label", "contrast", "n", "b", "c", "p_mcnemar", "d_f1",
            "pair_f1_lo", "pair_f1_hi", "cluster_f1_lo", "cluster_f1_hi",
            "p_signflip", "d_informative", "signflip_method", "deff",
            "m", "e_obs", "mde_pair", "mde_pair_d_f1", "mde_pair_d_acc",
            "mde_cluster", "mde_cluster_d_f1", "mde_cluster_d_acc",
            "obs_power_pair", "obs_power_cluster"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for section, rows in (("replication", res["replications"]), ("pooled", res["pooled"])):
            for r in rows:
                w.writerow([section, r["label"], r["contrast_key"], r["n"], r["b"], r["c"],
                            round(r["p_mcnemar"], 6), round(r["d_f1"], 4),
                            round(r["pair_f1_ci"][0], 4), round(r["pair_f1_ci"][1], 4),
                            round(r["cluster_f1_ci"][0], 4), round(r["cluster_f1_ci"][1], 4),
                            round(r["p_signflip"], 6), r["d_informative"], r["signflip_method"],
                            "" if math.isnan(r["deff"]) else round(r["deff"], 3)]
                           + [""] * 10)
        for r in res["stale"]:
            w.writerow(["stale", r["label"], r["a_cond"] + " vs " + r["b_cond"], "", "", "", "", "",
                        round(r["a"]["rate_per_100"], 3), round(r["b"]["rate_per_100"], 3),
                        round(r["delta_ci"][0], 3), round(r["delta_ci"][1], 3),
                        round(r["p_signflip"], 6), r["d_informative"], r["signflip_method"], "",
                        "", "", "", "", "", "", "", "", "", ""])
        for d in res["mde"]:
            def _v(x):
                return "" if x is None else (round(x, 4) if isinstance(x, float) else x)
            w.writerow(["mde", d["spec"], d["contrast_key"], d["m"], "", "", "", "",
                        "", "", "", "", "", d.get("D", ""), "", "",
                        d["m"], _v(d.get("e_obs")), _v(d.get("mde_pair")),
                        _v(d.get("mde_pair_d_f1")), _v(d.get("mde_pair_d_acc")),
                        _v(d.get("mde_cluster")), _v(d.get("mde_cluster_d_f1")),
                        _v(d.get("mde_cluster_d_acc")),
                        _v(d.get("obs_power_pair")), _v(d.get("obs_power_cluster"))])


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def compute_all(data: list[dict], strata: dict, n_boot: int = 2000, run_mde: bool = True) -> dict:
    pairs = {r["pair_id"]: r for r in data}
    disputes = sorted({r["dispute_id"] for r in data})
    sizes = Counter(pairs[i]["dispute_id"] for i in pairs)
    top3 = sorted(sizes.values(), reverse=True)[:3]
    design = {
        "n_pairs": len(data), "n_yes": sum(1 for r in data if r["gold"] == "YES"),
        "n_no": sum(1 for r in data if r["gold"] == "NO"), "n_disputes": len(disputes),
        "size_hist": dict(Counter(sizes.values())), "max_size": max(sizes.values()),
        "top3_pairs": sum(top3),
        "disputes_with_yes": len({r["dispute_id"] for r in data if r["gold"] == "YES"}),
    }
    rep_rows = []
    for sid in REPLICATION_ORDER:
        if sid not in strata:
            continue
        for key, a, b, _lab in CONTRASTS:
            blobs = blobs_for(strata, a, b, (sid,))
            if not blobs:
                continue
            st = contrast_stats(blobs, pairs, n_boot=n_boot)
            st.update({"label": REPLICATION_LABEL[sid], "stratum": sid,
                       "contrast": _lab, "contrast_key": key})
            rep_rows.append(st)
    # pooled rows
    pooled_rows = []
    for key, label, ckey, sids in POOLED_SPECS:
        a, b = {c[0]: (c[1], c[2]) for c in CONTRASTS}[ckey]
        blobs = blobs_for(strata, a, b, sids)
        if not blobs:
            continue
        st = contrast_stats(blobs, pairs, n_boot=n_boot)
        st.update({"label": label, "pool": key, "contrast_key": ckey, "contrast": label})
        pooled_rows.append(st)
    # stale contrasts: for each family pool, gated vs ungated
    stale_specs = (
        ("GPT-4o seed 0", ("gpt4o_s0",), "gate_only_matched", "vigil_no_gate"),
        ("GPT-4o seed 1", ("gpt4o_s1",), "gate_only_matched", "vigil_no_gate"),
        ("Gemini seeds 0–1", ("gemini_s0", "gemini_s1"), "gate_only_matched", "vigil_no_gate"),
        ("Qwen2.5-7B seeds 0–4", ("qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4"),
         "gate_only_matched", "vigil_no_gate"),
        ("Mistral-7B seeds 0–4", ("mistral_s0", "mistral_s1", "mistral_s2", "mistral_s3", "mistral_s4"),
         "gate_only_matched", "vigil_no_gate"),
        ("GPT-4o seeds 0–1 (gate only vs no gate)", ("gpt4o_s0", "gpt4o_s1"), "gate_only", "vigil_no_gate"),
        ("Qwen2.5-7B seeds 0–4 (gate only vs no gate)", ("qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4"),
         "gate_only", "vigil_no_gate"),
        ("Mistral-7B seeds 0–4 (gate only vs no gate)", ("mistral_s0", "mistral_s1", "mistral_s2", "mistral_s3", "mistral_s4"),
         "gate_only", "vigil_no_gate"),
    )
    stale_rows = []
    for label, sids, ca, cb in stale_specs:
        blobs = blobs_for(strata, ca, cb, sids)
        if not blobs:
            continue
        s = stale_stats(blobs, pairs)
        s.update({"label": label, "a_cond": ca, "b_cond": cb})
        stale_rows.append(s)

    mde_rows = []
    design_mde = []
    if run_mde:
        # design-level grid
        for rate in (0.05, 0.10, 0.15, 0.20, 0.30):
            design_mde.append(design_level_mde(pairs, rate))
        # plug-in MDE for observed contrasts
        c_map = {k: (a, b) for k, a, b, _lab in CONTRASTS}
        for skey, lab, sids, ckeys in MDE_SPECS:
            for ckey in ckeys:
                a, b = c_map[ckey]
                blobs = blobs_for(strata, a, b, sids)
                if not blobs:
                    continue
                r = mde(blobs, pairs)
                if r.get("m", 0) == 0:
                    continue
                r.update({"spec": lab, "spec_key": skey, "contrast": MDE_CONTRAST_LABEL[ckey],
                          "contrast_key": ckey})
                mde_rows.append(r)

    return {"design": design, "replications": rep_rows, "pooled": pooled_rows,
            "stale": stale_rows, "mde": mde_rows, "design_mde": design_mde}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=Path("outputs/dispute_clustered_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/dispute_clustered_summary.csv"))
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--no-mde", action="store_true")
    args = ap.parse_args()
    cross = args.cross_dir or (args.preds_dir / "crossmodel")
    data = aea.load_jsonl(args.data)
    strata = load_strata(args.preds_dir, cross)
    res = compute_all(data, strata, n_boot=args.n_boot, run_mde=not args.no_mde)
    md = render_md(res)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md, encoding="utf-8")
    write_csv(args.csv, res)
    print(md)


if __name__ == "__main__":
    main()
