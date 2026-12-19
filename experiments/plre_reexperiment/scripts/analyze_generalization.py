#!/usr/bin/env python3
"""Generalization and sensitivity analyses of the 100-pair controlled re-run (offline).

Every number is recomputed from the confirmed 100-pair file
(data/plre_test_100.confirmed.jsonl) and the published predictions under
outputs/ (GPT-4o seeds 0--1, the prompt-matched gate runs, and the cross-model
runs).  No API call and no new legal judgement are made.

The single-call harness fits no parameters on the pairs, so there is no trained
classifier whose held-out-archetype error could be measured.  What the release
can test is reported in four sections:

  1. Per-archetype performance: precision, recall, F1, confusion counts and
     YES rate of every condition in every model-seed replication, plus the
     macro-F1 over the five archetypes.
  2. Leave-one-archetype-out (LOAO): the stratified pooled mechanism contrasts
     recomputed with each archetype removed in turn (does the conclusion of any
     contrast depend on one archetype?), and the LOAO transfer of the only
     archetype-dependent decision the harness makes -- which condition to
     deploy (chosen on four archetypes, evaluated on the fifth).
  3. Dispute-blocked inference: the 100 pairs come from 27 disputes
     (dispute_id), so pairs within a dispute are not independent.  For the same
     contrasts we report a dispute-cluster bootstrap CI, a dispute-level
     sign-flip test (each dispute flips as one unit), a leave-one-dispute-out
     influence range, dispute-balanced (each dispute weighted equally) F1, and
     dispute-blocked condition selection.
  4. Top-3 defendant sensitivity: the 100-pair file has no defendant field, so
     each pair's dispute is attributed to the defendant-side organisation named
     in the focal case caption of the released registry
     (data/authorities_2020_2025.csv; DISPUTE_DEFENDANT below).  The contrasts
     are recomputed with the three largest defendants excluded and with them
     alone.

Usage
  python scripts/analyze_generalization.py --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --cross-dir outputs/crossmodel \
      --out outputs/generalization_summary.md --csv outputs/generalization_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import itertools
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import analyze_error_anatomy as aea
import analyze_inference as ai
import numpy as np

N_BOOT = 10000
N_CLUSTER_BOOT = 10000
N_SIGNFLIP_MC = 200000

CONDITION_ORDER = (
    "vigil_full",
    "gate_only",
    "gate_only_matched",
    "vigil_no_gate",
    "date_filter",
    "posthoc_filter",
    "b5",
)
CORE_CONDITIONS = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")

# Replications with a full or declared subset coverage.  gpt4o_s1_distractors20
# is the 20-pair partial replication and is reported only by analyze_inference.
PERF_STRATA = ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0")

# Pooled contrast families from analyze_inference (key -> (label, strata)).
FAMILIES = tuple(key for key, _label, _sids in ai.POOLED)

# Defendant-side organisation of each dispute's focal case, read from the
# caption recorded in data/authorities_2020_2025.csv (case slug -> caption).
# This is a derived proxy, not a released field: the 100-pair file carries
# dispute_id only.  Where the caption puts the AI developer first, the entry
# names the party that defended the claim below: Oracle America, Inc. v.
# Google LLC; Google LLC v. Oracle America, Inc. is the same dispute.
DISPUTE_DEFENDANT = {
    "kadrey": "Meta Platforms",          # Kadrey v. Meta Platforms, Inc.
    "oracle": "Google",                   # Oracle America, Inc. v. Google LLC
    "google_books": "Google",             # Authors Guild v. Google, Inc.
    "gonzalez": "Google",                 # Gonzalez v. Google LLC
    "dinerstein": "Google",               # Dinerstein v. Google, LLC
    "bartz": "Anthropic",                 # Bartz v. Anthropic PBC
    "concord": "Anthropic",               # Concord Music Group, Inc. v. Anthropic PBC
    "andersen": "Stability AI",           # Andersen v. Stability AI Ltd.
    "walters": "OpenAI",                  # Walters v. OpenAI, L.L.C.
    "rawstory": "OpenAI",                 # Raw Story Media, Inc. v. OpenAI, Inc.
    "nyt": "Microsoft",                   # The New York Times Co. v. Microsoft Corp.
    "ross": "ROSS Intelligence",          # Thomson Reuters Enterprise Centre GmbH v. ROSS Intelligence Inc.
    "hachette": "Internet Archive",       # Hachette Book Group, Inc. v. Internet Archive
    "young": "NeoCortext",                # Young v. NeoCortext, Inc.
    "lehrman": "Lovo",                    # Lehrman v. Lovo, Inc.
    "maloney": "T3Media",                 # Maloney v. T3Media, Inc.
    "mobley": "Workday",                  # Mobley v. Workday, Inc.
    "fox": "TVEyes",                      # Fox News Network, LLC v. TVEyes, Inc.
    "doe_github": "GitHub",               # Doe 1 v. GitHub, Inc.
    "mata": "Avianca",                    # Mata v. Avianca, Inc.
    "itutor": "iTutorGroup",              # Equal Employment Opportunity Commission v. iTutorGroup, Inc.
    "garcia": "Character Technologies",   # Garcia v. Character Technologies, Inc.
    "clearview": "Clearview AI",          # In re Clearview AI, Inc., Consumer Privacy Litigation
    "rosenbach": "Six Flags",             # Rosenbach v. Six Flags Entertainment Corp.
    "brightdata": "Bright Data",          # Meta Platforms, Inc. v. Bright Data Ltd.
    "harper_row": "Nation Enterprises",   # Harper & Row, Publishers, Inc. v. Nation Enterprises
    "patel": "Facebook",                  # Patel v. Facebook, Inc.
}


def defendant_of(dispute_id: str) -> str:
    """Defendant-side organisation of a pair's focal dispute (caption-derived)."""
    slug = dispute_id[2:] if dispute_id.startswith("d_") else dispute_id
    if slug not in DISPUTE_DEFENDANT:
        raise KeyError(f"no defendant mapping for dispute {dispute_id!r}; add it from the registry caption")
    return DISPUTE_DEFENDANT[slug]


def annotate_defendants(data: list[dict]) -> None:
    """Attach the derived defendant organisation to each pair in place."""
    for row in data:
        row["defendant"] = defendant_of(row["dispute_id"])


def top_defendants(data: list[dict], k: int = 3) -> list[tuple[str, int]]:
    """The k largest defendants by pair count (ties broken by name)."""
    counts = Counter(r["defendant"] for r in data)
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:k]


def top_disputes(data: list[dict], k: int = 3) -> list[tuple[str, int]]:
    counts = Counter(r["dispute_id"] for r in data)
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:k]


# ---------------------------------------------------------------------------
# 1. Per-archetype performance
# ---------------------------------------------------------------------------

def per_archetype_performance(strata: dict, data: list[dict], pairs: dict[str, dict]) -> list[dict]:
    """One row per (archetype, stratum, condition): n, confusion, P/R/F1, YES rate."""
    archetypes = sorted({r["product_archetype"] for r in data})
    out: list[dict] = []
    for sid in PERF_STRATA:
        st = strata.get(sid)
        if not st:
            continue
        for cond in CONDITION_ORDER:
            if cond not in st:
                continue
            rows = st[cond]
            covered = [r for r in data if r["pair_id"] in rows]
            for arch in archetypes:
                ids = [r["pair_id"] for r in covered if r["product_archetype"] == arch]
                if not ids:
                    continue
                c = ai._confusion(rows, ids, pairs)
                n_yes = sum(1 for i in ids if pairs[i]["gold"] == "YES")
                yes_rate = sum(1 for i in ids if rows[i]["pred"] == "YES") / len(ids)
                out.append({
                    "stratum": sid, "condition": cond, "archetype": arch, "n": len(ids),
                    "n_pos": n_yes, **c, "yes_rate": yes_rate,
                })
    return out


def macro_f1(perf: list[dict], sid: str, cond: str) -> float | None:
    """Unweighted mean of the per-archetype F1 values (equal weight per archetype)."""
    vals = [r["F1"] for r in perf if r["stratum"] == sid and r["condition"] == cond and r["n"] > 0]
    return sum(vals) / len(vals) if vals else None


# ---------------------------------------------------------------------------
# helper: pooled contrasts as plain counts (no bootstrap)
# ---------------------------------------------------------------------------

def family_blobs(strata: dict, family: str, keep=None) -> tuple[str, str, list]:
    """(condition_a, condition_b, blobs) for a pooled contrast family.

    ``keep`` is an optional predicate on pair_id applied to every stratum.
    """
    a, b = ai.POOLED_CONTRAST[family]
    sids = dict((key, sids) for key, _label, sids in ai.POOLED)[family]
    blobs = []
    for sid in sids:
        st = strata[sid]
        ids = ai._common_ids(st, a, b)
        if keep is not None:
            ids = [i for i in ids if keep(i)]
        blobs.append((sid, st[a], st[b], ids))
    return a, b, blobs


def point_stats(blobs: list, pairs: dict[str, dict]) -> dict:
    """Pooled discordant counts, gold-relative fix/brk, exact McNemar, point deltas."""
    n = fixed = broken = b = c = 0
    ys, pas, pbs = [], [], []
    for _name, ra, rb, ids in blobs:
        if not ids:
            continue
        n += len(ids)
        y, pa, pb = ai._arrays(ra, rb, ids, pairs)
        ys.append(y)
        pas.append(pa)
        pbs.append(pb)
        for pid in ids:
            gold = pairs[pid]["gold"]
            if ra[pid]["pred"] != rb[pid]["pred"]:
                if ra[pid]["pred"] == gold and rb[pid]["pred"] != gold:
                    fixed += 1
                elif rb[pid]["pred"] == gold and ra[pid]["pred"] != gold:
                    broken += 1
            if ra[pid]["pred"] == "YES" and rb[pid]["pred"] == "NO":
                b += 1
            elif ra[pid]["pred"] == "NO" and rb[pid]["pred"] == "YES":
                c += 1
    y = np.concatenate(ys)
    pa = np.concatenate(pas)
    pb = np.concatenate(pbs)
    return {
        "n": n, "fixed": fixed, "broken": broken, "b": b, "c": c,
        "p": ai.mcnemar_exact(b, c),
        "d_f1": ai.f1_array(y, pa) - ai.f1_array(y, pb),
        "d_acc": float(np.mean(pa == y) - np.mean(pb == y)),
        "d_yes": float(np.mean(pa) - np.mean(pb)),
    }


# ---------------------------------------------------------------------------
# 2. Leave-one-archetype-out (LOAO)
# ---------------------------------------------------------------------------

def loao_contrasts(strata: dict, data: list[dict], pairs: dict[str, dict]) -> list[dict]:
    """For every pooled family: the full estimate and the five leave-one-archetype-out estimates."""
    archetypes = sorted({r["product_archetype"] for r in data})
    arch_of = {r["pair_id"]: r["product_archetype"] for r in data}
    out: list[dict] = []
    for family in FAMILIES:
        _a, _b, blobs = family_blobs(strata, family)
        full = point_stats(blobs, pairs)
        out.append({"family": family, "dropped": "(none)", **full})
        for arch in archetypes:
            _a, _b, sub = family_blobs(strata, family,
                                       keep=lambda pid, arch=arch: arch_of[pid] != arch)
            out.append({"family": family, "dropped": arch, **point_stats(sub, pairs)})
    return out


def _micro_f1(rows: dict[str, dict], ids: list[str], pairs: dict[str, dict]) -> float:
    tp = fp = fn = 0
    for pid in ids:
        gold, pred = pairs[pid]["gold"], rows[pid]["pred"]
        if gold == "YES" and pred == "YES":
            tp += 1
        elif gold == "NO" and pred == "YES":
            fp += 1
        elif gold == "YES" and pred == "NO":
            fn += 1
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return 2 * prec * rec / (prec + rec) if prec + rec else 0.0


def selection_conditions(st: dict[str, dict]) -> tuple[list[str], list[str]]:
    """Conditions and pair ids usable for condition selection in one stratum.

    A condition is eligible when it covers every pair that the stratum's most
    complete condition covers, so a partial run (e.g. gpt4o_s1_distractors20)
    cannot distort the selection.
    """
    conds = [c for c in CONDITION_ORDER if c in st]
    if not conds:
        return [], []
    fullest = max(set(st[c]) for c in conds)
    eligible = [c for c in conds if set(st[c]) == fullest]
    return eligible, sorted(fullest)


def _argmax_conditions(conds: list[str], scores: dict[str, float]) -> list[str]:
    """All conditions tied at the maximum, in canonical order."""
    best = max(round(scores[c], 9) for c in conds)
    return [c for c in conds if round(scores[c], 9) == best]


def loao_selection(strata: dict, data: list[dict], pairs: dict[str, dict]) -> list[dict]:
    """LOAO transfer of the condition-selection decision.

    For each held-out archetype, the condition with the highest micro-F1 on the
    other four archetypes is deployed on the held-out archetype.  Reported per
    held-out archetype and as a macro-F1 over the held-out archetypes, next to
    the in-sample choice (condition selected on all five archetypes) and the
    per-archetype oracle (best condition on the held-out archetype itself).
    """
    archetypes = sorted({r["product_archetype"] for r in data})
    out: list[dict] = []
    for sid in PERF_STRATA:
        st = strata.get(sid)
        if not st:
            continue
        conds, ids = selection_conditions(st)
        if len(conds) < 2:
            continue
        arch_of = {i: pairs[i]["product_archetype"] for i in ids}
        held_archs = sorted({arch_of[i] for i in ids})
        global_scores = {c: _micro_f1(st[c], ids, pairs) for c in conds}
        global_best = _argmax_conditions(conds, global_scores)[0]
        rows = []
        for held in held_archs:
            train = [i for i in ids if arch_of[i] != held]
            test = [i for i in ids if arch_of[i] == held]
            train_scores = {c: _micro_f1(st[c], train, pairs) for c in conds}
            chosen = _argmax_conditions(conds, train_scores)
            test_scores = {c: _micro_f1(st[c], test, pairs) for c in conds}
            oracle = _argmax_conditions(conds, test_scores)
            rows.append({
                "held_out": held, "n": len(test),
                "chosen": chosen[0], "chosen_tied": chosen,
                "f1_transferred": test_scores[chosen[0]],
                "f1_global_choice": test_scores[global_best],
                "oracle": oracle[0], "f1_oracle": test_scores[oracle[0]],
            })
        macro_transferred = sum(r["f1_transferred"] for r in rows) / len(rows)
        macro_global = sum(r["f1_global_choice"] for r in rows) / len(rows)
        macro_oracle = sum(r["f1_oracle"] for r in rows) / len(rows)
        out.append({
            "stratum": sid, "conditions": conds, "n": len(ids),
            "n_held_out": len(rows), "global_choice": global_best,
            "global_f1": global_scores[global_best],
            "macro_transferred": macro_transferred,
            "macro_global_choice": macro_global,
            "macro_oracle": macro_oracle,
            "rows": rows,
        })
    return out


# ---------------------------------------------------------------------------
# 3. Discovery-level (dispute) structure and dispute-blocked inference
# ---------------------------------------------------------------------------

def dispute_composition(data: list[dict]) -> dict:
    """Dispute and defendant counts, archetype concentration, top-k shares."""
    disputes = sorted({r["dispute_id"] for r in data})
    defendants = sorted({r["defendant"] for r in data})
    arch_comp = {}
    for arch in sorted({r["product_archetype"] for r in data}):
        rows = [r for r in data if r["product_archetype"] == arch]
        c = Counter(r["dispute_id"] for r in rows)
        arch_comp[arch] = {
            "n": len(rows), "n_disputes": len(c),
            "top": sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:3],
        }
    td = top_defendants(data, 3)
    tq = top_disputes(data, 3)
    return {
        "n_pairs": len(data), "n_disputes": len(disputes), "n_defendants": len(defendants),
        "top_defendants": td, "top_defendant_pairs": sum(v for _, v in td),
        "top_disputes": tq, "top_dispute_pairs": sum(v for _, v in tq),
        "defendant_counts": sorted(Counter(r["defendant"] for r in data).items(),
                                   key=lambda kv: (-kv[1], kv[0])),
        "archetype": arch_comp,
    }


def _dispute_codes(ids: list[str], pairs: dict[str, dict]) -> tuple[np.ndarray, int]:
    dis = np.array([pairs[i]["dispute_id"] for i in ids])
    _uniq, codes = np.unique(dis, return_inverse=True)
    return codes, len(_uniq)


def cluster_bootstrap_delta_f1(blobs: list, pairs: dict[str, dict],
                               n_boot: int = N_CLUSTER_BOOT, seed: int = 0) -> tuple[float, float]:
    """Dispute-cluster paired bootstrap 95% CI for dF1.

    Each stratum resamples its disputes (not its pairs) with replacement; all
    pairs of a sampled dispute enter together, so within-dispute correlation is
    preserved.  Strata are resampled independently, as in the pooled pair
    bootstrap of analyze_inference.
    """
    parts = []
    for name, ra, rb, ids in blobs:
        if not ids:
            continue
        y = np.array([pairs[i]["gold"] == "YES" for i in ids], dtype=int)
        pa = np.array([ra[i]["pred"] == "YES" for i in ids], dtype=int)
        pb = np.array([rb[i]["pred"] == "YES" for i in ids], dtype=int)
        codes, n_disputes = _dispute_codes(ids, pairs)
        parts.append((name, y, pa, pb, codes, n_disputes))
    boots = np.empty(n_boot)
    rng = np.random.default_rng(seed)
    for k in range(n_boot):
        ys, pas, pbs = [], [], []
        for _name, y, pa, pb, codes, n_disputes in parts:
            draw = rng.integers(0, n_disputes, size=n_disputes)
            mult = np.bincount(draw, minlength=n_disputes)
            sel = np.repeat(np.arange(len(y)), mult[codes])
            ys.append(y[sel])
            pas.append(pa[sel])
            pbs.append(pb[sel])
        y = np.concatenate(ys)
        pa = np.concatenate(pas)
        pb = np.concatenate(pbs)
        boots[k] = ai.f1_array(y, pa) - ai.f1_array(y, pb)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return float(lo), float(hi)


def dispute_signflip(blobs: list, pairs: dict[str, dict], seed: int = 20261219) -> dict:
    """Dispute-level sign-flip test of a paired contrast.

    Every dispute contributes its net discordant count d_d = (#A YES/B NO) -
    (#A NO/B YES).  Under the null that the direction of a discordant decision
    has no systematic sign at the dispute level, the sign of each dispute's
    contribution flips independently with probability 1/2.  The two-sided p is
    P(|sum s_d d_d| >= |sum d_d|).  The test is exact (full enumeration) when
    at most 16 disputes have d_d != 0 and a fixed-seed Monte Carlo otherwise.
    It is intentionally conservative: it treats a dispute as one exchangeable
    unit, so it has little resolution when few disputes carry discordant pairs.
    """
    dd: dict[str, int] = defaultdict(int)
    for _name, ra, rb, ids in blobs:
        for pid in ids:
            if ra[pid]["pred"] == "YES" and rb[pid]["pred"] == "NO":
                dd[pairs[pid]["dispute_id"]] += 1
            elif ra[pid]["pred"] == "NO" and rb[pid]["pred"] == "YES":
                dd[pairs[pid]["dispute_id"]] -= 1
    vals = np.array([v for v in dd.values() if v != 0], dtype=int)
    n_informative = len(vals)
    if n_informative == 0:
        return {"n_disputes": 0, "p": 1.0, "method": "none"}
    observed = abs(int(vals.sum()))
    if n_informative <= 16:
        sign_sets = np.array(list(itertools.product((1, -1), repeat=n_informative)), dtype=int)
        ge = int(np.sum(np.abs(sign_sets @ vals) >= observed))
        return {"n_disputes": n_informative, "p": ge / len(sign_sets), "method": "exact"}
    rng = np.random.default_rng(seed)
    ge = 0
    chunk = 20000
    done = 0
    while done < N_SIGNFLIP_MC:
        size = min(chunk, N_SIGNFLIP_MC - done)
        signs = rng.integers(0, 2, size=(size, n_informative)) * 2 - 1
        ge += int(np.sum(np.abs(signs @ vals) >= observed))
        done += size
    return {"n_disputes": n_informative, "p": ge / N_SIGNFLIP_MC, "method": "monte-carlo"}


def lodo_influence(strata: dict, data: list[dict], pairs: dict[str, dict]) -> list[dict]:
    """Leave-one-dispute-out range of each pooled contrast (point estimates)."""
    disputes = sorted({r["dispute_id"] for r in data})
    out: list[dict] = []
    for family in FAMILIES:
        _a, _b, blobs = family_blobs(strata, family)
        full = point_stats(blobs, pairs)
        rows = []
        for disp in disputes:
            _a, _b, sub = family_blobs(strata, family,
                                       keep=lambda pid, disp=disp: pairs[pid]["dispute_id"] != disp)
            st = point_stats(sub, pairs)
            rows.append({"dispute": disp, **st})
        out.append({"family": family, "full": full, "rows": rows})
    return out


def dispute_balanced_f1(rows: dict[str, dict], ids: list[str], pairs: dict[str, dict]) -> float:
    """F1 in which every dispute carries equal total weight (1 / its number of pairs)."""
    counts = Counter(pairs[i]["dispute_id"] for i in ids)
    tp = fp = fn = 0.0
    for pid in ids:
        w = 1.0 / counts[pairs[pid]["dispute_id"]]
        gold, pred = pairs[pid]["gold"], rows[pid]["pred"]
        if gold == "YES" and pred == "YES":
            tp += w
        elif gold == "NO" and pred == "YES":
            fp += w
        elif gold == "YES" and pred == "NO":
            fn += w
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return 2 * prec * rec / (prec + rec) if prec + rec else 0.0


def dispute_blocked_selection(strata: dict, pairs: dict[str, dict]) -> list[dict]:
    """Dispute-blocked condition selection.

    For each held-out dispute, the condition with the highest micro-F1 on the
    other disputes is deployed on that dispute; the held-out predictions of all
    folds are pooled into one micro-F1.  No dispute enters both the selection
    and the evaluation fold.  Reported next to the in-sample choice and the
    per-dispute oracle.
    """
    out: list[dict] = []
    for sid in PERF_STRATA:
        st = strata.get(sid)
        if not st:
            continue
        conds, ids = selection_conditions(st)
        if len(conds) < 2:
            continue
        disp_of = {i: pairs[i]["dispute_id"] for i in ids}
        held_disputes = sorted({disp_of[i] for i in ids})
        global_scores = {c: _micro_f1(st[c], ids, pairs) for c in conds}
        global_best = _argmax_conditions(conds, global_scores)[0]
        transfers: list[tuple[str, list[str]]] = []
        oracles: list[tuple[str, list[str]]] = []
        for held in held_disputes:
            train = [i for i in ids if disp_of[i] != held]
            test = [i for i in ids if disp_of[i] == held]
            train_scores = {c: _micro_f1(st[c], train, pairs) for c in conds}
            chosen = _argmax_conditions(conds, train_scores)[0]
            test_scores = {c: _micro_f1(st[c], test, pairs) for c in conds}
            oracle = _argmax_conditions(conds, test_scores)[0]
            transfers.append((chosen, test))
            oracles.append((oracle, test))

        def pooled(assign: list[tuple[str, list[str]]]) -> float:
            tp = fp = fn = 0
            for cond, test in assign:
                for pid in test:
                    gold, pred = pairs[pid]["gold"], st[cond][pid]["pred"]
                    if gold == "YES" and pred == "YES":
                        tp += 1
                    elif gold == "NO" and pred == "YES":
                        fp += 1
                    elif gold == "YES" and pred == "NO":
                        fn += 1
            prec = tp / (tp + fp) if tp + fp else 0.0
            rec = tp / (tp + fn) if tp + fn else 0.0
            return 2 * prec * rec / (prec + rec) if prec + rec else 0.0

        out.append({
            "stratum": sid, "n_disputes": len(held_disputes), "n": len(ids),
            "global_choice": global_best, "global_f1": global_scores[global_best],
            "blocked_f1": pooled(transfers), "oracle_f1": pooled(oracles),
        })
    return out


# ---------------------------------------------------------------------------
# 4. Top-3 defendant sensitivity
# ---------------------------------------------------------------------------

def top3_sensitivity(strata: dict, data: list[dict], pairs: dict[str, dict]) -> list[dict]:
    """Each pooled family on all pairs, excluding, and only the top-3 defendants."""
    top3 = {name for name, _ in top_defendants(data, 3)}
    out: list[dict] = []
    for family in FAMILIES:
        _a, _b, blobs = family_blobs(strata, family)
        out.append({"family": family, "subset": "all", **point_stats(blobs, pairs)})
        _a, _b, excl = family_blobs(strata, family,
                                    keep=lambda pid: pairs[pid]["defendant"] not in top3)
        out.append({"family": family, "subset": "excl_top3", **point_stats(excl, pairs)})
        _a, _b, only = family_blobs(strata, family,
                                    keep=lambda pid: pairs[pid]["defendant"] in top3)
        out.append({"family": family, "subset": "top3_only", **point_stats(only, pairs)})
    return out


def top3_dispute_sensitivity(strata: dict, data: list[dict], pairs: dict[str, dict]) -> list[dict]:
    """Same, with the top-3 dispute clusters (not defendant organisations) as the split."""
    top3 = {name for name, _ in top_disputes(data, 3)}
    out: list[dict] = []
    for family in FAMILIES:
        _a, _b, excl = family_blobs(strata, family,
                                    keep=lambda pid: pairs[pid]["dispute_id"] not in top3)
        out.append({"family": family, "subset": "excl_top3_disputes", **point_stats(excl, pairs)})
        _a, _b, only = family_blobs(strata, family,
                                    keep=lambda pid: pairs[pid]["dispute_id"] in top3)
        out.append({"family": family, "subset": "top3_disputes_only", **point_stats(only, pairs)})
    return out


def condition_metrics_by_subset(strata: dict, data: list[dict], pairs: dict[str, dict]) -> list[dict]:
    """P/R/F1 of each core condition on all / non-top-3-defendant / top-3-defendant pairs."""
    top3 = {name for name, _ in top_defendants(data, 3)}
    out: list[dict] = []
    for sid in ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1"):
        st = strata.get(sid)
        if not st:
            continue
        for cond in CORE_CONDITIONS:
            if cond not in st:
                continue
            rows = st[cond]
            for subset, keep in (
                ("all", lambda pid: pid in rows),
                ("excl_top3", lambda pid: pid in rows and pairs[pid]["defendant"] not in top3),
                ("top3_only", lambda pid: pid in rows and pairs[pid]["defendant"] in top3),
            ):
                ids = [r["pair_id"] for r in data if keep(r["pair_id"])]
                if not ids:
                    continue
                c = ai._confusion(rows, ids, pairs)
                out.append({"stratum": sid, "condition": cond, "subset": subset, "n": len(ids), **c})
    return out


# ---------------------------------------------------------------------------
# rendering
# ---------------------------------------------------------------------------

FAMILY_LABEL = {key: label for key, label, _sids in ai.POOLED}


def _fmt_ci(pt: float, ci: tuple[float, float], digits: int = 3) -> str:
    return f"{pt:+.{digits}f} [{ci[0]:+.{digits}f}, {ci[1]:+.{digits}f}]"


def _perf_blocks(perf: list[dict]) -> list[str]:
    lines: list[str] = []
    lines.append("### Per-archetype precision / recall / F1 (all conditions)\n")
    for sid in PERF_STRATA:
        rows = [r for r in perf if r["stratum"] == sid]
        if not rows:
            continue
        conds = [c for c in CONDITION_ORDER if any(r["condition"] == c for r in rows)]
        archs = sorted({r["archetype"] for r in rows})
        lines.append(f"**{ai.STRATUM_LABEL[sid]}**\n")
        if sid == "gpt_oss_20b_s0":
            lines.append("(39-pair subset: four archetypes, 3 / 3 / 13 / 20 pairs; the 3-pair "
                         "model-weight release slice has no positive pair, so its F1 is 0 by construction "
                         "and the macro-F1 of this stratum is not comparable with the 100-pair strata.)\n")
        lines.append("| archetype | pairs (YES) | " + " | ".join(conds) + " |")
        lines.append("|---|---:|" + "---|" * len(conds))
        for arch in archs:
            cells = []
            pairs_n = 0
            n_pos = 0
            for cond in conds:
                hit = [r for r in rows if r["archetype"] == arch and r["condition"] == cond]
                if not hit:
                    cells.append("--")
                    continue
                r = hit[0]
                pairs_n, n_pos = r["n"], r["n_pos"]
                cells.append(f"{r['P']:.2f}/{r['R']:.2f}/{r['F1']:.3f}")
            lines.append(f"| {arch} | {pairs_n} ({n_pos}) | " + " | ".join(cells) + " |")
        macro_row = []
        for cond in conds:
            m = macro_f1(perf, sid, cond)
            macro_row.append("--" if m is None else f"{m:.3f}")
        lines.append("| **macro F1** | | " + " | ".join(macro_row) + " |")
        lines.append("")
    return lines


def render_md(perf: list[dict], loao: list[dict], loao_sel: list[dict], comp: dict,
              pair_ci: dict[str, tuple[float, float]],
              cluster: dict[str, tuple[float, float]], signflip: dict[str, dict],
              lodo: list[dict], blocked_sel: list[dict], top3: list[dict],
              top3_disp: list[dict], subset_metrics: list[dict],
              dispute_f1: dict[tuple[str, str], tuple[float, float]]) -> str:
    lines: list[str] = []
    lines.append("# Generalization and sensitivity of the 100-pair controlled re-run\n")
    lines.append(
        "Offline computation from `data/plre_test_100.confirmed.jsonl` and the published predictions "
        "under `outputs/` (GPT-4o seeds 0--1, the prompt-matched gate runs, and the cross-model runs). "
        "No API call and no new legal judgement. The single-call harness fits no parameters on the pairs, "
        "so there is no trained classifier whose held-out-archetype error could be measured; the "
        "leave-one-archetype-out analysis tests whether each pooled contrast survives removing any one "
        "archetype and whether a condition chosen on four archetypes transfers to the fifth. "
        "`b` = A YES/B NO, `c` = A NO/B YES; fix/brk are gold-relative; p is the two-sided exact "
        "McNemar test unless a dispute-level test is named.\n"
    )

    # ---- 1. per-archetype ----
    lines.append("## 1. Per-archetype performance\n")
    lines.extend(_perf_blocks(perf))

    # ---- 2. LOAO contrasts ----
    lines.append("## 2. Leave-one-archetype-out (LOAO)\n")
    lines.append("### 2.1 Pooled contrasts under LOAO (each archetype removed in turn)\n")
    lines.append("| contrast | full n | full b/c | full p | full fix/brk | full dF1 | LOAO dF1 range | LOAO p range | sign holds |")
    lines.append("|---|---:|---:|---:|---|---:|---|---|---|")
    for row in loao:
        if row["dropped"] != "(none)":
            continue
        fam = row["family"]
        subs = [r for r in loao if r["family"] == fam and r["dropped"] != "(none)"]
        d_f1s = [r["d_f1"] for r in subs]
        ps = [r["p"] for r in subs]
        sign = all((r["d_f1"] > 0) == (row["d_f1"] > 0) for r in subs if abs(row["d_f1"]) > 1e-12)
        lines.append(
            f"| {FAMILY_LABEL[fam]} | {row['n']} | {row['b']}/{row['c']} | {row['p']:.4f} | "
            f"{row['fixed']}/{row['broken']} | {row['d_f1']:+.3f} | "
            f"{min(d_f1s):+.3f} to {max(d_f1s):+.3f} | {min(ps):.4f} to {max(ps):.4f} | "
            f"{'yes' if sign else 'NO'} |"
        )
    lines.append("")
    lines.append("Per left-out archetype (dF1 and exact McNemar p):\n")
    lines.append("| contrast | " + " | ".join(sorted({r["dropped"] for r in loao if r["dropped"] != "(none)"})) + " |")
    archs = sorted({r["dropped"] for r in loao if r["dropped"] != "(none)"})
    lines.append("|---|" + "---|" * len(archs))
    for fam in FAMILIES:
        cells = []
        for arch in archs:
            r = next(x for x in loao if x["family"] == fam and x["dropped"] == arch)
            cells.append(f"{r['d_f1']:+.3f} (p={r['p']:.4f}, {r['fixed']}/{r['broken']})")
        lines.append(f"| {FAMILY_LABEL[fam]} | " + " | ".join(cells) + " |")
    lines.append("")

    lines.append("### 2.2 LOAO transfer of condition selection\n")
    lines.append("Condition chosen by micro-F1 on four archetypes, evaluated on the held-out archetype "
                 "(macro-F1 over held-out archetypes), next to the in-sample choice and the per-archetype oracle.\n")
    lines.append("| replication | n (held-out folds) | all-data choice (F1) | LOAO transferred | in-sample choice | oracle |")
    lines.append("|---|---:|---|---:|---:|---:|")
    for r in loao_sel:
        lines.append(
            f"| {ai.STRATUM_LABEL[r['stratum']]} | {r['n']} ({r['n_held_out']}) | "
            f"{r['global_choice']} ({r['global_f1']:.3f}) | {r['macro_transferred']:.3f} | "
            f"{r['macro_global_choice']:.3f} | {r['macro_oracle']:.3f} |"
        )
    lines.append("")
    lines.append("Per held-out archetype:\n")
    lines.append("| replication | held-out archetype | n | chosen on other four | held-out F1 (transferred) | all-data choice F1 | oracle (held-out F1) |")
    lines.append("|---|---|---:|---|---:|---:|---|")
    for r in loao_sel:
        for h in r["rows"]:
            lines.append(
                f"| {ai.STRATUM_LABEL[r['stratum']]} | {h['held_out']} | {h['n']} | {h['chosen']} | "
                f"{h['f1_transferred']:.3f} | {h['f1_global_choice']:.3f} | {h['oracle']} ({h['f1_oracle']:.3f}) |"
            )
    lines.append("")

    # ---- 3. disputes and top-3 defendants ----
    lines.append("## 3. Disputes and top-3 defendants\n")
    lines.append("### 3.1 Composition\n")
    lines.append(
        f"- Pairs: {comp['n_pairs']}; disputes (`dispute_id`): {comp['n_disputes']}; "
        f"defendant organisations (caption-derived proxy): {comp['n_defendants']}."
    )
    lines.append(
        "- Top-3 disputes: " + ", ".join(f"{d} {n}" for d, n in comp["top_disputes"])
        + f" -> {comp['top_dispute_pairs']} pairs ({comp['top_dispute_pairs'] / comp['n_pairs']:.1%})."
    )
    lines.append(
        "- Top-3 defendants: " + ", ".join(f"{d} {n}" for d, n in comp["top_defendants"])
        + f" -> {comp['top_defendant_pairs']} pairs ({comp['top_defendant_pairs'] / comp['n_pairs']:.1%})."
    )
    lines.append("- Defendant counts: " + ", ".join(f"{d} {n}" for d, n in comp["defendant_counts"]) + ".")
    lines.append("")
    lines.append("| archetype | pairs | disputes | top disputes |")
    lines.append("|---|---:|---:|---|")
    for arch, c in comp["archetype"].items():
        lines.append(f"| {arch} | {c['n']} | {c['n_disputes']} | "
                     + ", ".join(f"{d} {n}" for d, n in c["top"]) + " |")
    lines.append("")

    lines.append("### 3.2 Top-3 defendant sensitivity (excluded vs included)\n")
    lines.append("| contrast | all: n, b/c, p, fix/brk, dF1 | excl. top-3: n, b/c, p, fix/brk, dF1 | top-3 only: n, b/c, p, fix/brk, dF1 |")
    lines.append("|---|---|---|---|")
    for fam in FAMILIES:
        cells = {}
        for sub in ("all", "excl_top3", "top3_only"):
            r = next(x for x in top3 if x["family"] == fam and x["subset"] == sub)
            cells[sub] = f"{r['n']}, {r['b']}/{r['c']}, p={r['p']:.4f}, {r['fixed']}/{r['broken']}, dF1={r['d_f1']:+.3f}"
        lines.append(f"| {FAMILY_LABEL[fam]} | {cells['all']} | {cells['excl_top3']} | {cells['top3_only']} |")
    lines.append("")
    lines.append("Top-3 dispute clusters (d_kadrey, d_oracle, d_bartz) as the split, for comparison:\n")
    lines.append("| contrast | excl. top-3 disputes | top-3 disputes only |")
    lines.append("|---|---|---|")
    for fam in FAMILIES:
        ex = next(x for x in top3_disp if x["family"] == fam and x["subset"] == "excl_top3_disputes")
        on = next(x for x in top3_disp if x["family"] == fam and x["subset"] == "top3_disputes_only")
        lines.append(
            f"| {FAMILY_LABEL[fam]} | n={ex['n']}, {ex['b']}/{ex['c']}, p={ex['p']:.4f}, "
            f"{ex['fixed']}/{ex['broken']}, dF1={ex['d_f1']:+.3f} | "
            f"n={on['n']}, {on['b']}/{on['c']}, p={on['p']:.4f}, {on['fixed']}/{on['broken']}, dF1={on['d_f1']:+.3f} |"
        )
    lines.append("")

    lines.append("Core-condition P/R/F1 on all / non-top-3 / top-3 pairs:\n")
    lines.append("| replication | condition | all P/R/F1 | excl. top-3 P/R/F1 (n) | top-3 only P/R/F1 (n) |")
    lines.append("|---|---|---|---|---|")
    for sid in ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1"):
        for cond in CORE_CONDITIONS:
            cells = {}
            for sub in ("all", "excl_top3", "top3_only"):
                hit = [r for r in subset_metrics if r["stratum"] == sid and r["condition"] == cond and r["subset"] == sub]
                if not hit:
                    cells[sub] = "--"
                    continue
                r = hit[0]
                cells[sub] = f"{r['P']:.2f}/{r['R']:.2f}/{r['F1']:.3f} (n={r['n']})"
            lines.append(f"| {ai.STRATUM_LABEL[sid]} | {cond} | {cells['all']} | {cells['excl_top3']} | {cells['top3_only']} |")
    lines.append("")

    lines.append("### 3.3 Dispute-blocked inference\n")
    lines.append("| contrast | pair bootstrap dF1 CI | dispute-cluster bootstrap dF1 CI | McNemar p | dispute sign-flip p (informative disputes) | LODO dF1 range (min dispute / max dispute) | LODO p range |")
    lines.append("|---|---|---|---:|---|---|---|")
    lodo_by_fam = {row["family"]: row for row in lodo}
    for row in loao:
        if row["dropped"] != "(none)":
            continue
        fam = row["family"]
        ci_c = cluster[fam]
        sf = signflip[fam]
        lo = lodo_by_fam[fam]
        d_f1s = [r["d_f1"] for r in lo["rows"]]
        ps = [r["p"] for r in lo["rows"]]
        imin = min(lo["rows"], key=lambda r: r["d_f1"])
        imax = max(lo["rows"], key=lambda r: r["d_f1"])
        ci_p = pair_ci[fam]
        lines.append(
            f"| {FAMILY_LABEL[fam]} | [{ci_p[0]:+.3f}, {ci_p[1]:+.3f}] | "
            f"[{ci_c[0]:+.3f}, {ci_c[1]:+.3f}] | {row['p']:.4f} | "
            f"{sf['p']:.3f} ({sf['n_disputes']}) | "
            f"{min(d_f1s):+.3f} ({imin['dispute']}) to {max(d_f1s):+.3f} ({imax['dispute']}) | "
            f"{min(ps):.4f} to {max(ps):.4f} |"
        )
    lines.append("")
    lines.append("Dispute-balanced F1 (each dispute weighted equally) vs pair F1:\n")
    lines.append("| replication | condition | pair F1 | dispute-balanced F1 |")
    lines.append("|---|---|---:|---:|")
    for (sid, cond), (f_pair, f_bal) in dispute_f1.items():
        lines.append(f"| {ai.STRATUM_LABEL[sid]} | {cond} | {f_pair:.3f} | {f_bal:.3f} |")
    lines.append("")
    lines.append("Dispute-blocked condition selection (leave-one-dispute-out: choose on the other 26 disputes, "
                 "evaluate on the held-out dispute; pooled held-out micro-F1):\n")
    lines.append("| replication | disputes | all-data choice (F1) | dispute-blocked selection F1 | per-dispute oracle F1 |")
    lines.append("|---|---:|---|---:|---:|")
    for r in blocked_sel:
        lines.append(
            f"| {ai.STRATUM_LABEL[r['stratum']]} | {r['n_disputes']} | {r['global_choice']} ({r['global_f1']:.3f}) | "
            f"{r['blocked_f1']:.3f} | {r['oracle_f1']:.3f} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_csv(path: Path, perf: list[dict], loao: list[dict], loao_sel: list[dict],
              pair_ci: dict, cluster: dict, signflip: dict, lodo: list[dict],
              blocked_sel: list[dict], top3: list[dict], top3_disp: list[dict],
              subset_metrics: list[dict], dispute_f1: dict) -> None:
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "stratum", "archetype", "subset", "condition", "n",
                    "metric", "value", "ci_low", "ci_high"])
        for r in perf:
            for metric in ("tp", "fp", "fn", "tn", "P", "R", "F1", "yes_rate"):
                w.writerow(["archetype_performance", r["condition"], r["stratum"], r["archetype"],
                            "all", r["condition"], r["n"], metric, r[metric], "", ""])
        for r in loao:
            for metric in ("n", "b", "c", "fixed", "broken", "p", "d_f1", "d_acc", "d_yes"):
                w.writerow(["loao_contrast", r["family"], "", "", r["dropped"], "", r["n"],
                            metric, r[metric], "", ""])
        for r in loao_sel:
            w.writerow(["loao_selection", "macro", r["stratum"], "", "", r["global_choice"], r["n"],
                        "macro_transferred", r["macro_transferred"], "", ""])
            w.writerow(["loao_selection", "macro", r["stratum"], "", "", r["global_choice"], r["n"],
                        "macro_global_choice", r["macro_global_choice"], "", ""])
            w.writerow(["loao_selection", "macro", r["stratum"], "", "", r["global_choice"], r["n"],
                        "macro_oracle", r["macro_oracle"], "", ""])
            for h in r["rows"]:
                w.writerow(["loao_selection", "heldout", r["stratum"], h["held_out"], "", h["chosen"],
                            h["n"], "f1_transferred", h["f1_transferred"], "", ""])
                w.writerow(["loao_selection", "heldout", r["stratum"], h["held_out"], "", h["chosen"],
                            h["n"], "f1_global_choice", h["f1_global_choice"], "", ""])
                w.writerow(["loao_selection", "heldout", r["stratum"], h["held_out"], "", h["oracle"],
                            h["n"], "f1_oracle", h["f1_oracle"], "", ""])
        for r in top3:
            for metric in ("n", "b", "c", "fixed", "broken", "p", "d_f1", "d_acc", "d_yes"):
                w.writerow(["top3_defendant", r["family"], "", "", r["subset"], r["n"],
                            metric, r[metric], "", ""])
        for r in top3_disp:
            for metric in ("n", "b", "c", "fixed", "broken", "p", "d_f1", "d_acc", "d_yes"):
                w.writerow(["top3_dispute", r["family"], "", "", r["subset"], r["n"],
                            metric, r[metric], "", ""])
        for r in subset_metrics:
            for metric in ("tp", "fp", "fn", "tn", "P", "R", "F1"):
                w.writerow(["condition_subset", r["condition"], r["stratum"], "", r["subset"],
                            r["condition"], r["n"], metric, r[metric], "", ""])
        for fam, (lo, hi) in pair_ci.items():
            w.writerow(["pair_bootstrap", fam, "", "", "pair", "", "", "d_f1_ci_low", lo, lo, hi])
        for fam, (lo, hi) in cluster.items():
            w.writerow(["cluster_bootstrap", fam, "", "", "dispute_cluster", "", "", "d_f1_ci_low", lo, lo, hi])
        for fam, sf in signflip.items():
            w.writerow(["dispute_signflip", fam, "", "", "", "", sf["n_disputes"], "p", sf["p"], "", ""])
        for row in lodo:
            for r in row["rows"]:
                w.writerow(["lodo", row["family"], "", "", r["dispute"], "", r["n"], "p", r["p"], "", ""])
                w.writerow(["lodo", row["family"], "", "", r["dispute"], "", r["n"], "d_f1", r["d_f1"], "", ""])
        for r in blocked_sel:
            w.writerow(["dispute_blocked_selection", "blocked", r["stratum"], "", "", r["global_choice"],
                        r["n"], "blocked_f1", r["blocked_f1"], "", ""])
            w.writerow(["dispute_blocked_selection", "global", r["stratum"], "", "", r["global_choice"],
                        r["n"], "global_f1", r["global_f1"], "", ""])
            w.writerow(["dispute_blocked_selection", "oracle", r["stratum"], "", "", "", r["n"],
                        "oracle_f1", r["oracle_f1"], "", ""])
        for (sid, cond), (f_pair, f_bal) in dispute_f1.items():
            w.writerow(["dispute_balanced_f1", cond, sid, "", "dispute_balanced", cond, "", "pair_F1", f_pair, "", ""])
            w.writerow(["dispute_balanced_f1", cond, sid, "", "dispute_balanced", cond, "", "balanced_F1", f_bal, "", ""])


def compute_all(data: list[dict], strata: dict, pairs: dict[str, dict]) -> dict:
    """Compute every section; kept separate from I/O so tests can call it."""
    annotate_defendants(data)
    perf = per_archetype_performance(strata, data, pairs)
    loao = loao_contrasts(strata, data, pairs)
    loao_sel = loao_selection(strata, data, pairs)
    comp = dispute_composition(data)
    pair_ci: dict[str, tuple[float, float]] = {}
    cluster: dict[str, tuple[float, float]] = {}
    signflip: dict[str, dict] = {}
    for family in FAMILIES:
        _a, _b, blobs = family_blobs(strata, family)
        pair_ci[family] = ai.pooled_stats(blobs, pairs, n_boot=N_BOOT)["d_f1_ci"]
        cluster[family] = cluster_bootstrap_delta_f1(blobs, pairs)
        signflip[family] = dispute_signflip(blobs, pairs)
    lodo = lodo_influence(strata, data, pairs)
    blocked_sel = dispute_blocked_selection(strata, pairs)
    top3 = top3_sensitivity(strata, data, pairs)
    top3_disp = top3_dispute_sensitivity(strata, data, pairs)
    subset_metrics = condition_metrics_by_subset(strata, data, pairs)
    dispute_f1: dict[tuple[str, str], tuple[float, float]] = {}
    for sid in PERF_STRATA:
        st = strata.get(sid)
        if not st:
            continue
        for cond in CONDITION_ORDER:
            if cond not in st:
                continue
            ids = sorted(st[cond])
            if len(ids) < 100:
                continue
            dispute_f1[(sid, cond)] = (
                _micro_f1(st[cond], ids, pairs),
                dispute_balanced_f1(st[cond], ids, pairs),
            )
    return {
        "perf": perf, "loao": loao, "loao_sel": loao_sel, "comp": comp,
        "pair_ci": pair_ci, "cluster": cluster, "signflip": signflip, "lodo": lodo,
        "blocked_sel": blocked_sel, "top3": top3, "top3_disp": top3_disp,
        "subset_metrics": subset_metrics, "dispute_f1": dispute_f1,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=Path("outputs/crossmodel"))
    ap.add_argument("--out", type=Path, default=Path("outputs/generalization_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/generalization_summary.csv"))
    args = ap.parse_args()

    data = aea.load_jsonl(args.data)
    pairs = {r["pair_id"]: r for r in data}
    strata = ai.load_strata(args.preds_dir, args.cross_dir)
    res = compute_all(data, strata, pairs)
    md = render_md(res["perf"], res["loao"], res["loao_sel"], res["comp"], res["pair_ci"],
                   res["cluster"], res["signflip"], res["lodo"], res["blocked_sel"], res["top3"],
                   res["top3_disp"], res["subset_metrics"], res["dispute_f1"])
    args.out.write_text(md)
    write_csv(args.csv, res["perf"], res["loao"], res["loao_sel"], res["pair_ci"], res["cluster"],
              res["signflip"], res["lodo"], res["blocked_sel"], res["top3"],
              res["top3_disp"], res["subset_metrics"], res["dispute_f1"])
    print(md)


if __name__ == "__main__":
    main()
