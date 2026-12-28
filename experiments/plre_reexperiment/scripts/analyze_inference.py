#!/usr/bin/env python3
"""Paired inference, effect sizes, and per-archetype error decomposition (offline).

Every number is recomputed from the confirmed 100-pair file
(data/plre_test_100.confirmed.jsonl) and the published predictions under
outputs/ (GPT-4o seeds 0--1, the prompt-matched gate runs, and the cross-model
runs).  No API call and no new legal judgement are made.

The script tests the mechanism asymmetry of Corollary 1 directly:

  * removal under the matched prompt (gate_only_matched vs vigil_no_gate):
    same prompt, closed passages dropped;
  * the prompt-confounded gate-only contrast (gate_only vs vigil_no_gate);
  * label display on identical passages (vigil_full vs gate_only);
  * the prompt alone at fixed passages (gate_only_matched vs gate_only).

For each paired contrast it reports the 2x2 discordant counts (b = A YES/B NO,
c = A NO/B YES), the two-sided exact McNemar p, the conditional odds ratio
b/c with an exact Clopper-Pearson 95% CI, the gold-relative fixed/broken
counts, the paired accuracy difference (fixed - broken)/n, and paired
bootstrap 95% CIs for dF1, dAccuracy and dYES rate (10,000 resamples of pairs;
stratified resampling within each model-seed stratum for pooled rows).

It also reports the 25 full runs of the 100-pair re-run and a per-archetype
error decomposition (confusion, F1, label-induced false positives, and
matched-removal changes for each of the five product archetypes).

Usage
  python scripts/analyze_inference.py --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --cross-dir outputs/crossmodel \
      --out outputs/inference_summary.md --csv outputs/inference_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import zlib
from pathlib import Path

import analyze_error_anatomy as aea
import numpy as np

GPT4O = "gpt-4o-2024-08-06"
GEMINI = "gemini-3.5-flash-lite"
OSS20 = "gpt-oss-20b"

CONTRASTS = (
    ("removal_matched", "gate_only_matched", "vigil_no_gate",
     "removal, matched prompt (closed dropped; no-gate prompt)"),
    ("gate_prompt", "gate_only", "vigil_no_gate",
     "gate-only prompt (closed dropped; announced removal)"),
    ("label_display", "vigil_full", "gate_only",
     "label display (same passages, labels shown vs hidden)"),
    ("full_vs_nogate", "vigil_full", "vigil_no_gate",
     "VIGIL Full vs no gate (labels + removal)"),
    ("matched_vs_gate", "gate_only_matched", "gate_only",
     "prompt only at fixed passages (matched vs gate-only prompt)"),
)


# ---------------------------------------------------------------------------
# exact tests and effect sizes
# ---------------------------------------------------------------------------

def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p from the two discordant counts."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def _binom_pmf(k: int, n: int, p: float) -> float:
    return math.comb(n, k) * (p ** k) * ((1.0 - p) ** (n - k))


def _binom_cdf(k: int, n: int, p: float) -> float:
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return min(1.0, sum(_binom_pmf(i, n, p) for i in range(0, k + 1)))


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact two-sided binomial confidence interval (Clopper-Pearson)."""
    if n <= 0:
        return (0.0, 1.0)
    if k <= 0:
        lower = 0.0
    else:
        lo, hi = 0.0, 1.0
        # solve P_p(X >= k) = alpha/2; increasing in p
        for _ in range(80):
            mid = (lo + hi) / 2.0
            sf = 1.0 - _binom_cdf(k - 1, n, mid)
            if sf > alpha / 2.0:
                hi = mid
            else:
                lo = mid
        lower = hi
    if k >= n:
        upper = 1.0
    else:
        lo, hi = 0.0, 1.0
        # solve P_p(X <= k) = alpha/2; the binomial CDF is decreasing in p
        for _ in range(80):
            mid = (lo + hi) / 2.0
            cdf = _binom_cdf(k, n, mid)
            if cdf > alpha / 2.0:
                lo = mid
            else:
                hi = mid
        upper = hi
    return (lower, upper)


def odds_ratio_ci(b: int, c: int, alpha: float = 0.05) -> tuple[float, float | None]:
    """Conditional odds ratio b/c of the discordant pairs and its exact 95% CI."""
    n = b + c
    if n == 0:
        return (1.0, 1.0)
    if b == 0:
        or_point = 0.0
    elif c == 0:
        or_point = float("inf")
    else:
        or_point = b / c
    lo_pi, hi_pi = clopper_pearson(b, n, alpha)
    lo = 0.0 if lo_pi <= 0.0 else lo_pi / (1.0 - lo_pi)
    hi = None if hi_pi >= 1.0 else hi_pi / (1.0 - hi_pi)
    return or_point, (lo, hi)


def _arrays(rows_a: dict[str, dict], rows_b: dict[str, dict], ids: list[str], pairs: dict[str, dict]):
    y = np.array([pairs[i]["gold"] == "YES" for i in ids], dtype=int)
    pa = np.array([rows_a[i]["pred"] == "YES" for i in ids], dtype=int)
    pb = np.array([rows_b[i]["pred"] == "YES" for i in ids], dtype=int)
    return y, pa, pb


def f1_array(y: np.ndarray, p: np.ndarray) -> float:
    tp = float(np.sum((y == 1) & (p == 1)))
    fp = float(np.sum((y == 0) & (p == 1)))
    fn = float(np.sum((y == 1) & (p == 0)))
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return 2 * prec * rec / (prec + rec) if prec + rec else 0.0


def _boot_stats(y: np.ndarray, pa: np.ndarray, pb: np.ndarray) -> tuple[float, float, float]:
    d_f1 = f1_array(y, pa) - f1_array(y, pb)
    d_acc = float(np.mean(pa == y) - np.mean(pb == y))
    d_yes = float(np.mean(pa) - np.mean(pb))
    return d_f1, d_acc, d_yes


_BOOT_CACHE: dict[tuple[int, int, int], np.ndarray] = {}


def _boot_idx(n: int, n_boot: int, seed: int) -> np.ndarray:
    key = (n, n_boot, seed)
    if key not in _BOOT_CACHE:
        rng = np.random.default_rng(seed)
        _BOOT_CACHE[key] = rng.integers(0, n, size=(n_boot, n))
    return _BOOT_CACHE[key]


def _pct(boots: np.ndarray) -> tuple[float, float]:
    lo, hi = np.percentile(boots, [2.5, 97.5], axis=0)
    return float(lo), float(hi)


def paired_stats(rows_a: dict[str, dict], rows_b: dict[str, dict],
                 ids: list[str], pairs: dict[str, dict],
                 n_boot: int = 10000, seed: int = 0) -> dict:
    """Exact McNemar, effect size, and paired-bootstrap CIs for A vs B."""
    fixed = broken = b = c = 0
    for pid in ids:
        ra, rb = rows_a[pid], rows_b[pid]
        gold = pairs[pid]["gold"]
        if ra["pred"] != rb["pred"]:
            if ra["pred"] == gold and rb["pred"] != gold:
                fixed += 1
            elif rb["pred"] == gold and ra["pred"] != gold:
                broken += 1
        if ra["pred"] == "YES" and rb["pred"] == "NO":
            b += 1
        elif ra["pred"] == "NO" and rb["pred"] == "YES":
            c += 1
    y, pa, pb = _arrays(rows_a, rows_b, ids, pairs)
    d_f1, d_acc, d_yes = _boot_stats(y, pa, pb)
    idx = _boot_idx(len(ids), n_boot, seed)
    boots_f1 = np.empty(n_boot)
    boots_acc = np.empty(n_boot)
    boots_yes = np.empty(n_boot)
    for k in range(n_boot):
        j = idx[k]
        boots_f1[k], boots_acc[k], boots_yes[k] = _boot_stats(y[j], pa[j], pb[j])
    or_point, or_ci = odds_ratio_ci(b, c)
    return {
        "n": len(ids), "fixed": fixed, "broken": broken, "b": b, "c": c,
        "p": mcnemar_exact(b, c),
        "or": or_point, "or_ci": or_ci,
        "d_f1": d_f1, "d_f1_ci": _pct(boots_f1),
        "d_acc": d_acc, "d_acc_ci": _pct(boots_acc),
        "d_yes": d_yes, "d_yes_ci": _pct(boots_yes),
    }


def pooled_stats(strata: list[tuple[str, dict, dict, list[str]]],
                 pairs: dict[str, dict], n_boot: int = 10000, seed: int = 0) -> dict:
    """Pooled discordant counts and stratified paired-bootstrap CIs.

    ``strata`` is a list of (name, rows_a, rows_b, pair_ids).  McNemar is the
    exact binomial test on the pooled discordant counts (b + c), i.e. a
    stratified sign test under the null of no direction effect in any stratum.
    The bootstrap resamples pairs within each stratum independently.
    """
    n = fixed = broken = b = c = 0
    ys, pas, pbs = [], [], []
    idx_by_stratum = []
    for name, rows_a, rows_b, ids in strata:
        n += len(ids)
        y, pa, pb = _arrays(rows_a, rows_b, ids, pairs)
        ys.append(y); pas.append(pa); pbs.append(pb)
        for pid in ids:
            ra, rb = rows_a[pid], rows_b[pid]
            gold = pairs[pid]["gold"]
            if ra["pred"] != rb["pred"]:
                if ra["pred"] == gold and rb["pred"] != gold:
                    fixed += 1
                elif rb["pred"] == gold and ra["pred"] != gold:
                    broken += 1
            if ra["pred"] == "YES" and rb["pred"] == "NO":
                b += 1
            elif ra["pred"] == "NO" and rb["pred"] == "YES":
                c += 1
        s_seed = seed + (zlib.crc32(name.encode()) % 100000)
        idx_by_stratum.append(_boot_idx(len(ids), n_boot, s_seed))
    y = np.concatenate(ys); pa = np.concatenate(pas); pb = np.concatenate(pbs)
    d_f1, d_acc, d_yes = _boot_stats(y, pa, pb)
    boots_f1 = np.empty(n_boot); boots_acc = np.empty(n_boot); boots_yes = np.empty(n_boot)
    sizes = [len(ids) for _, _, _, ids in strata]
    for k in range(n_boot):
        parts = [idx[k] for idx in idx_by_stratum]
        j = np.concatenate([p + off for p, off in zip(parts, np.cumsum([0] + sizes[:-1]))])
        boots_f1[k], boots_acc[k], boots_yes[k] = _boot_stats(y[j], pa[j], pb[j])
    or_point, or_ci = odds_ratio_ci(b, c)
    return {
        "n": n, "n_strata": len(strata), "fixed": fixed, "broken": broken,
        "b": b, "c": c, "p": mcnemar_exact(b, c),
        "or": or_point, "or_ci": or_ci,
        "d_f1": d_f1, "d_f1_ci": _pct(boots_f1),
        "d_acc": d_acc, "d_acc_ci": _pct(boots_acc),
        "d_yes": d_yes, "d_yes_ci": _pct(boots_yes),
    }


# ---------------------------------------------------------------------------
# loading the published runs
# ---------------------------------------------------------------------------

def load_strata(preds_dir: Path, cross_dir: Path) -> dict[str, dict[str, dict[str, dict]]]:
    """Model-seed strata -> condition -> pair_id -> prediction row."""
    def load(path: Path) -> dict[str, dict]:
        return {r["pair_id"]: r for r in aea.load_jsonl(path) if r.get("pair_id")}

    def gpt4o(seed: int, extra: bool = True) -> dict[str, dict]:
        out = {
            "vigil_full": load(preds_dir / f"preds_vigil_full_seed{seed}.jsonl"),
            "gate_only": load(preds_dir / f"preds_gate_only_seed{seed}.jsonl"),
            "vigil_no_gate": load(preds_dir / f"preds_vigil_no_gate_seed{seed}.jsonl"),
        }
        if extra:
            for cond in ("date_filter", "posthoc_filter", "b5"):
                p = preds_dir / f"preds_{cond}_seed{seed}.jsonl"
                if p.exists():
                    out[cond] = load(p)
        return out

    def gemini(seed: int) -> dict[str, dict]:
        lab = {"vigil_full": "vigil_full", "gate_only": "gate_only",
               "gate_only_matched": "gate_only_matched", "vigil_no_gate": "vigil_no_gate"}
        out = {}
        for cond, name in lab.items():
            p = cross_dir / f"preds_{GEMINI}_{name}_seed{seed}.jsonl"
            if p.exists():
                out[cond] = load(p)
        return out

    strata: dict[str, dict[str, dict[str, dict]]] = {}
    s0 = gpt4o(0)
    s0["gate_only_matched"] = load(preds_dir / "matched_gate" / "gpt4o_matched_seed0_full.jsonl")
    strata["gpt4o_s0"] = s0
    strata["gpt4o_s1"] = gpt4o(1)
    strata["gpt4o_s1_distractors20"] = {
        "gate_only_matched": load(preds_dir / "matched_gate" / "gpt4o_matched_seed1_distractors20.jsonl"),
        "vigil_no_gate": strata["gpt4o_s1"]["vigil_no_gate"],
        "gate_only": strata["gpt4o_s1"]["gate_only"],
    }
    # The seed-1 matched run covers only 20 distractor pairs: restrict every
    # condition of that stratum to those 20 pair_ids so the stratum is a clean
    # 20-pair replication.
    sub_ids = set(strata["gpt4o_s1_distractors20"]["gate_only_matched"])
    strata["gpt4o_s1_distractors20"] = {
        cond: {pid: row for pid, row in rows.items() if pid in sub_ids}
        for cond, rows in strata["gpt4o_s1_distractors20"].items()
    }
    strata["gemini_s0"] = gemini(0)
    strata["gemini_s1"] = gemini(1)
    oss20 = cross_dir / f"preds_{OSS20}_gate_only_matched_seed0.jsonl"
    if oss20.exists():
        strata["gpt_oss_20b_s0"] = {
            "gate_only_matched": load(oss20),
            "vigil_no_gate": load(cross_dir / f"preds_{OSS20}_vigil_no_gate_seed0.jsonl"),
        }
    return strata


STRATUM_LABEL = {
    "gpt4o_s0": "GPT-4o s0",
    "gpt4o_s1": "GPT-4o s1",
    "gpt4o_s1_distractors20": "GPT-4o s1 (20 distr.)",
    "gemini_s0": "Gemini 3.5 FL s0",
    "gemini_s1": "Gemini 3.5 FL s1",
    "gpt_oss_20b_s0": "GPT-OSS-20B s0 (39)",
}

# Strata that enter the pooled mechanism tests.  The GPT-4o s1 matched run
# covers only the 20 distractor pairs (partial) and is reported separately.
PRIMARY_STRATA = ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1")
POOLED = (
    ("removal_matched", "removal, matched prompt", ("gpt4o_s0", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0")),
    ("gate_prompt", "gate-only prompt (prompt-confounded)", ("gpt4o_s0", "gemini_s0", "gemini_s1")),
    ("label_display_gpt4o", "label display, GPT-4o", ("gpt4o_s0", "gpt4o_s1")),
    ("label_display_gemini", "label display, Gemini 3.5 FL", ("gemini_s0", "gemini_s1")),
    ("label_display_all", "label display, all 4 replications", ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1")),
    ("full_vs_nogate_gpt4o", "VIGIL Full vs no gate, GPT-4o", ("gpt4o_s0", "gpt4o_s1")),
    ("full_vs_nogate_gemini", "VIGIL Full vs no gate, Gemini 3.5 FL", ("gemini_s0", "gemini_s1")),
    ("matched_vs_gate_gpt4o", "prompt only at fixed passages, GPT-4o s0", ("gpt4o_s0",)),
)
POOLED_CONTRAST = {
    "removal_matched": ("gate_only_matched", "vigil_no_gate"),
    "gate_prompt": ("gate_only", "vigil_no_gate"),
    "label_display_gpt4o": ("vigil_full", "gate_only"),
    "label_display_gemini": ("vigil_full", "gate_only"),
    "label_display_all": ("vigil_full", "gate_only"),
    "full_vs_nogate_gpt4o": ("vigil_full", "vigil_no_gate"),
    "full_vs_nogate_gemini": ("vigil_full", "vigil_no_gate"),
    "matched_vs_gate_gpt4o": ("gate_only_matched", "gate_only"),
}


def _common_ids(st: dict[str, dict], a: str, b: str) -> list[str]:
    return sorted(set(st[a]) & set(st[b]))


def compute_contrasts(strata: dict[str, dict[str, dict[str, dict]]],
                      pairs: dict[str, dict]) -> list[dict]:
    out: list[dict] = []
    for sid in ("gpt4o_s0", "gpt4o_s1", "gpt4o_s1_distractors20", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0"):
        st = strata.get(sid)
        if not st:
            continue
        for key, a, b, _label in CONTRASTS:
            if a in st and b in st:
                ids = _common_ids(st, a, b)
                if not ids:
                    continue
                r = paired_stats(st[a], st[b], ids, pairs)
                r.update({"contrast": key, "stratum": sid})
                out.append(r)
    return out


def compute_pooled(strata: dict[str, dict[str, dict[str, dict]]], pairs: dict[str, dict]) -> list[dict]:
    out: list[dict] = []
    for key, label, sids in POOLED:
        a, b = POOLED_CONTRAST[key]
        blobs = []
        for sid in sids:
            st = strata[sid]
            ids = _common_ids(st, a, b)
            blobs.append((sid, st[a], st[b], ids))
        r = pooled_stats(blobs, pairs)
        r.update({"family": key, "label": label, "strata": "+".join(sids)})
        # keep numeric count of strata separately (pooled_stats returns strata count too)
        r["strata_names"] = "+".join(sids)
        out.append(r)
    return out


# ---------------------------------------------------------------------------
# per-archetype error decomposition and the 25 full runs
# ---------------------------------------------------------------------------

ARCH_STRATA = ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1")


def _confusion(rows: list[dict], ids: list[str], pairs: dict[str, dict]) -> dict:
    tp = fp = fn = tn = 0
    for pid in ids:
        r = rows[pid]
        gold = pairs[pid]["gold"]
        if gold == "YES" and r["pred"] == "YES":
            tp += 1
        elif gold == "NO" and r["pred"] == "YES":
            fp += 1
        elif gold == "YES" and r["pred"] == "NO":
            fn += 1
        else:
            tn += 1
    p = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * rec / (p + rec) if p + rec else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "P": p, "R": rec, "F1": f1}


def archetype_breakdown(strata: dict[str, dict[str, dict[str, dict]]],
                        data: list[dict], pairs: dict[str, dict]) -> list[dict]:
    archetypes = sorted({r["product_archetype"] for r in data})
    out: list[dict] = []
    for arch in archetypes:
        ids = [r["pair_id"] for r in data if r["product_archetype"] == arch]
        row: dict = {
            "archetype": arch, "n": len(ids),
            "n_pos": sum(1 for i in ids if pairs[i]["gold"] == "YES"),
            "n_dist": sum(1 for i in ids if pairs[i].get("is_stale_distractor")),
            "n_closed": sum(1 for i in ids for p in pairs[i]["passages"] if p.get("validity_status") == "closed"),
            "by_stratum": {},
        }
        for sid in ARCH_STRATA:
            st = strata.get(sid, {})
            sub: dict = {"conditions": {}, "label_induced_fp": None,
                         "matched_fix": None, "matched_brk": None,
                         "gate_fix": None, "gate_brk": None}
            for cond in ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate"):
                if cond in st:
                    use = [i for i in ids if i in st[cond]]
                    if use:
                        sub["conditions"][cond] = _confusion(st[cond], use, pairs)
            if "vigil_full" in st and "gate_only" in st:
                sub["label_induced_fp"] = sum(
                    1 for i in ids
                    if pairs[i]["gold"] == "NO"
                    and i in st["vigil_full"] and i in st["gate_only"]
                    and st["vigil_full"][i]["pred"] == "YES" and st["gate_only"][i]["pred"] == "NO"
                )
            for pair_key, a, b in (("matched", "gate_only_matched", "vigil_no_gate"),
                                   ("gate", "gate_only", "vigil_no_gate")):
                if a in st and b in st:
                    use = [i for i in ids if i in st[a] and i in st[b]]
                    fx = sum(1 for i in use if st[a][i]["pred"] != st[b][i]["pred"]
                             and st[a][i]["pred"] == pairs[i]["gold"])
                    br = sum(1 for i in use if st[a][i]["pred"] != st[b][i]["pred"]
                             and st[b][i]["pred"] == pairs[i]["gold"])
                    sub[f"{pair_key}_fix"] = fx
                    sub[f"{pair_key}_brk"] = br
            row["by_stratum"][sid] = sub
        out.append(row)
    return out


def full_runs_summary(preds_dir: Path, cross_dir: Path, pairs: dict[str, dict]) -> dict:
    runs = aea.load_runs(preds_dir, cross_dir)
    full = [r for r in runs if not r["partial"]]
    rows = []
    for run in full:
        c = aea.confusion(aea.annotate_rows(run, pairs))
        rows.append({"model": run["model"], "seed": run["seed"], "cond": run["cond"], **c})
    return {
        "n_runs": len(rows),
        "n_pair_decisions": sum(r["n"] for r in rows),
        "runs": rows,
        "recall_min": min(r["R"] for r in rows),
        "recall_max": max(r["R"] for r in rows),
        "recall_ge_0867": sum(1 for r in rows if r["R"] >= 0.866),
        "precision_min": min(r["P"] for r in rows),
        "precision_max": max(r["P"] for r in rows),
        "stale_total": sum(r["stale"] for r in rows),
        "cites_total": sum(r["cites"] for r in rows),
    }


# ---------------------------------------------------------------------------
# rendering
# ---------------------------------------------------------------------------

def _fmt_or(stat: dict) -> str:
    or_point = stat["or"]
    ci = stat["or_ci"]
    if or_point == float("inf"):
        s = "inf"
    else:
        s = f"{or_point:.2f}"
    lo = f"{ci[0]:.2f}"
    hi = "inf" if ci[1] is None else f"{ci[1]:.2f}"
    return f"{s} [{lo}, {hi}]"


def _fmt_ci(pt: float, ci: tuple[float, float], digits: int = 3) -> str:
    return f"{pt:+.{digits}f} [{ci[0]:+.{digits}f}, {ci[1]:+.{digits}f}]"


def render_md(contrasts: list[dict], pooled: list[dict], archetypes: list[dict],
              full: dict) -> str:
    lines: list[str] = []
    lines.append("# Paired inference and per-archetype errors on the 100-pair re-run\n")
    lines.append(
        "Offline computation from `data/plre_test_100.confirmed.jsonl` and the published "
        "predictions under `outputs/` (GPT-4o seeds 0--1, prompt-matched gate runs, and "
        "cross-model runs). No API call and no new legal judgement. "
        "`b` = A answers YES and B NO; `c` = A answers NO and B YES; "
        "McNemar is two-sided exact on the discordant pairs; OR is the conditional odds "
        "ratio b/c with Clopper-Pearson 95% CI; `fix/brk` are gold-relative; "
        "`dAcc` = (fix - brk)/n; CIs for dF1, dAcc and dYES are paired bootstrap "
        "(10,000 resamples of pairs; stratified within each stratum for pooled rows).\n"
    )
    lines.append("## 1. Paired contrasts by stratum\n")
    lines.append("| contrast | model (seed) | n | b/c | McNemar p | OR [95% CI] | fix/brk | dAcc [95% CI] | dF1 [95% CI] | dYES [95% CI] |")
    lines.append("|---|---|---:|---:|---:|---|---:|---|---|---|")
    for r in contrasts:
        lines.append(
            f"| {r['contrast']} | {STRATUM_LABEL[r['stratum']]} | {r['n']} | {r['b']}/{r['c']} | "
            f"{r['p']:.4f} | {_fmt_or(r)} | {r['fixed']}/{r['broken']} | "
            f"{_fmt_ci(r['d_acc'], r['d_acc_ci'])} | {_fmt_ci(r['d_f1'], r['d_f1_ci'])} | "
            f"{_fmt_ci(r['d_yes'], r['d_yes_ci'])} |"
        )
    lines.append("")
    lines.append("## 2. Stratified pooled tests (mechanism asymmetry)\n")
    lines.append("| family | strata (n) | n | b/c | McNemar p | OR [95% CI] | fix/brk | dAcc [95% CI] | dF1 [95% CI] | dYES [95% CI] |")
    lines.append("|---|---|---:|---:|---:|---|---:|---|---|---|")
    for r in pooled:
        n_strata = r["n_strata"]
        lines.append(
            f"| {r['label']} | {n_strata} | {r['n']} | {r['b']}/{r['c']} | {r['p']:.4f} | "
            f"{_fmt_or(r)} | {r['fixed']}/{r['broken']} | {_fmt_ci(r['d_acc'], r['d_acc_ci'])} | "
            f"{_fmt_ci(r['d_f1'], r['d_f1_ci'])} | {_fmt_ci(r['d_yes'], r['d_yes_ci'])} |"
        )
    lines.append("")
    lines.append("Reading:")
    for r in pooled:
        if r["family"] == "removal_matched":
            lines.append(
                f"- **Removal under the matched prompt** corrects {r['fixed']} and breaks {r['broken']} "
                f"across {r['n']} pairs in {len(r['strata_names'].split('+'))} replications "
                f"(McNemar p = {r['p']:.3f}; dF1 {_fmt_ci(r['d_f1'], r['d_f1_ci'])}); no correction surplus."
            )
        if r["family"] == "gate_prompt":
            lines.append(
                f"- **Gate-only prompt** corrects {r['fixed']} and breaks {r['broken']} "
                f"(McNemar p = {r['p']:.4f}; dF1 {_fmt_ci(r['d_f1'], r['d_f1_ci'])}); the surplus is created by the announcement."
            )
        if r["family"] == "label_display_gpt4o":
            lines.append(
                f"- **Label display, GPT-4o**: {r['b']} YES-shifts against {r['c']} (McNemar p = {r['p']:.4f}), "
                f"dYES {_fmt_ci(r['d_yes'], r['d_yes_ci'])}, dF1 {_fmt_ci(r['d_f1'], r['d_f1_ci'])}."
            )
        if r["family"] == "label_display_gemini":
            lines.append(
                f"- **Label display, Gemini 3.5 Flash-Lite**: {r['b']} against {r['c']} "
                f"(McNemar p = {r['p']:.3f}), dYES {_fmt_ci(r['d_yes'], r['d_yes_ci'])}; the GPT-4o shift does not replicate."
            )
        if r["family"] == "matched_vs_gate_gpt4o":
            lines.append(
                f"- **Prompt wording alone at fixed passages** (matched vs gate-only prompt, GPT-4o s0): "
                f"fix/brk {r['fixed']}/{r['broken']}, dF1 {_fmt_ci(r['d_f1'], r['d_f1_ci'])}."
            )
    lines.append("")
    lines.append("## 3. Per-archetype error decomposition (GPT-4o, seeds 0--1)\n")
    lines.append("| archetype | pairs (YES) | distr. (closed) | Full F1 s0/s1 | Gate only F1 s0/s1 | Matched F1 s0 | No gate F1 s0/s1 | label-induced FP s0/s1 | matched fix/brk s0 | gate-only fix/brk s0 |")
    lines.append("|---|---:|---:|---|---|---|---|---|---|---|")
    for a in archetypes:
        bs = a["by_stratum"]
        def f1(sid, cond):
            c = bs.get(sid, {}).get("conditions", {}).get(cond)
            return f"{c['F1']:.3f}" if c else "--"
        def pair_vals(sid, key):
            sub = bs.get(sid, {})
            return sub.get(f"{key}_fix"), sub.get(f"{key}_brk")
        li0 = bs.get("gpt4o_s0", {}).get("label_induced_fp")
        li1 = bs.get("gpt4o_s1", {}).get("label_induced_fp")
        mf, mb = pair_vals("gpt4o_s0", "matched")
        gf, gb = pair_vals("gpt4o_s0", "gate")
        lines.append(
            f"| {a['archetype']} | {a['n']} ({a['n_pos']}) | {a['n_dist']} ({a['n_closed']}) | "
            f"{f1('gpt4o_s0', 'vigil_full')}/{f1('gpt4o_s1', 'vigil_full')} | "
            f"{f1('gpt4o_s0', 'gate_only')}/{f1('gpt4o_s1', 'gate_only')} | "
            f"{f1('gpt4o_s0', 'gate_only_matched')} | "
            f"{f1('gpt4o_s0', 'vigil_no_gate')}/{f1('gpt4o_s1', 'vigil_no_gate')} | "
            f"{li0}/{li1} | {mf}/{mb} | {gf}/{gb} |"
        )
    lines.append("")
    lines.append("Label-induced false positives (vigil_full YES, gate_only NO on a negative pair) by archetype and replication:\n")
    lines.append("| archetype | GPT-4o s0 | GPT-4o s1 | Gemini s0 | Gemini s1 |")
    lines.append("|---|---:|---:|---:|---:|")
    for a in archetypes:
        bs = a["by_stratum"]
        vals = [bs.get(sid, {}).get("label_induced_fp") for sid in ARCH_STRATA]
        lines.append("| " + a["archetype"] + " | " + " | ".join("--" if v is None else str(v) for v in vals) + " |")
    lines.append("")
    lines.append("Matched-removal changes (fixed/broken vs no gate) by archetype: only the rows with a non-zero cell are listed.\n")
    any_change = False
    for a in archetypes:
        for sid in ARCH_STRATA:
            sub = a["by_stratum"].get(sid, {})
            if sub.get("matched_fix") is None:
                continue
            if sub["matched_fix"] or sub["matched_brk"]:
                any_change = True
                lines.append(f"- {a['archetype']} / {STRATUM_LABEL[sid]}: {sub['matched_fix']}/{sub['matched_brk']} "
                             f"(n = {sub['conditions'].get('vigil_no_gate', {}).get('tp', 0) + sub['conditions'].get('vigil_no_gate', {}).get('fp', 0) + sub['conditions'].get('vigil_no_gate', {}).get('fn', 0) + sub['conditions'].get('vigil_no_gate', {}).get('tn', 0)} pairs)")
    if not any_change:
        lines.append("- none")
    lines.append("")
    lines.append("## 4. The 25 full runs of the 100-pair re-run\n")
    lines.append(
        f"- Full runs: {full['n_runs']} ({full['n_pair_decisions']} pair-decisions). "
        f"Recall {full['recall_min']:.3f}--{full['recall_max']:.3f} "
        f"({full['recall_ge_0867']} of {full['n_runs']} at or above 0.867); "
        f"precision {full['precision_min']:.3f}--{full['precision_max']:.3f}."
    )
    lines.append(f"- Stale citations: {full['stale_total']} of {full['cites_total']} citations across the 25 full runs.")
    lines.append("")
    lines.append("| model | seed | condition | n | TP | FP | FN | TN | P | R | F1 |")
    lines.append("|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in full["runs"]:
        lines.append(
            f"| {r['model']} | {r['seed']} | {r['cond']} | {r['n']} | {r['tp']} | {r['fp']} | "
            f"{r['fn']} | {r['tn']} | {r['P']:.3f} | {r['R']:.3f} | {r['F1']:.3f} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_csv(path: Path, contrasts: list[dict], pooled: list[dict],
              archetypes: list[dict], full: dict) -> None:
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "stratum_or_model", "seed", "condition", "n",
                    "metric", "value", "ci_low", "ci_high"])
        for r in contrasts:
            for metric in ("fixed", "broken", "b", "c", "p", "or", "d_f1", "d_acc", "d_yes"):
                val = r[metric]
                lo = hi = ""
                if metric in ("or",):
                    lo, hi = r["or_ci"][0], ("" if r["or_ci"][1] is None else r["or_ci"][1])
                elif f"{metric}_ci" in r:
                    lo, hi = r[f"{metric}_ci"]
                w.writerow(["stratum_contrast", r["contrast"], r["stratum"], "", "", r["n"], metric, val, lo, hi])
        for r in pooled:
            for metric in ("fixed", "broken", "b", "c", "p", "or", "d_f1", "d_acc", "d_yes"):
                val = r[metric]
                lo = hi = ""
                if metric in ("or",):
                    lo, hi = r["or_ci"][0], ("" if r["or_ci"][1] is None else r["or_ci"][1])
                elif f"{metric}_ci" in r:
                    lo, hi = r[f"{metric}_ci"]
                w.writerow(["pooled", r["family"], r["strata_names"], "", "", r["n"], metric, val, lo, hi])
        for a in archetypes:
            w.writerow(["archetype", a["archetype"], "", "", "", a["n"], "n_pos", a["n_pos"], "", ""])
            w.writerow(["archetype", a["archetype"], "", "", "", a["n"], "n_dist", a["n_dist"], "", ""])
            w.writerow(["archetype", a["archetype"], "", "", "", a["n"], "n_closed", a["n_closed"], "", ""])
            for sid, sub in a["by_stratum"].items():
                for cond, c in sub["conditions"].items():
                    for k in ("tp", "fp", "fn", "tn", "P", "R", "F1"):
                        w.writerow(["archetype_condition", a["archetype"], sid, "", cond, c["tp"] + c["fp"] + c["fn"] + c["tn"], k, c[k], "", ""])
                if sub.get("label_induced_fp") is not None:
                    w.writerow(["archetype_label", a["archetype"], sid, "", "vigil_full_vs_gate_only", "", "label_induced_fp", sub["label_induced_fp"], "", ""])
                for pk in ("matched", "gate"):
                    if sub.get(f"{pk}_fix") is not None:
                        w.writerow(["archetype_pair", a["archetype"], sid, "", f"{pk}_vs_nogate", "", "fix", sub[f"{pk}_fix"], "", ""])
                        w.writerow(["archetype_pair", a["archetype"], sid, "", f"{pk}_vs_nogate", "", "brk", sub[f"{pk}_brk"], "", ""])
        for r in full["runs"]:
            for k in ("tp", "fp", "fn", "tn", "P", "R", "F1", "stale", "cites"):
                w.writerow(["full_run", r["model"], r["model"], r["seed"], r["cond"], r["n"], k, r[k], "", ""])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=Path("outputs/crossmodel"))
    ap.add_argument("--out", type=Path, default=Path("outputs/inference_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/inference_summary.csv"))
    args = ap.parse_args()

    data = aea.load_jsonl(args.data)
    pairs = {r["pair_id"]: r for r in data}
    strata = load_strata(args.preds_dir, args.cross_dir)
    contrasts = compute_contrasts(strata, pairs)
    pooled = compute_pooled(strata, pairs)
    archetypes = archetype_breakdown(strata, data, pairs)
    full = full_runs_summary(args.preds_dir, args.cross_dir, pairs)
    md = render_md(contrasts, pooled, archetypes, full)
    args.out.write_text(md)
    write_csv(args.csv, contrasts, pooled, archetypes, full)
    print(md)


if __name__ == "__main__":
    main()
