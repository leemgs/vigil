#!/usr/bin/env python3
"""Label-flip sensitivity of the primary 100-pair controlled benchmark (offline).

Reviewer Q2 asks whether the primary conclusions survive relabeling of the
single-author confirmed labels (100/100 confirmed, 0 changed, 29 reviewer
notes).  No new labels are created: this is a sensitivity analysis of the
existing labels only ("sensitivity, not new labels").

For each of the five primary contrasts the script recomputes, from the
confirmed 100-pair file and the stored predictions under outputs/ (API-pooled
and GPT-4o replications exactly as Table 44 / Table 50 of the paper):

  * baseline point estimate, dispute-cluster bootstrap 95% CI (2,000 resamples,
    seed 101 + 7919 as in analyze_dispute_clustered.py), dispute-level
    sign-flip p, b/c discordant counts, pair-level exact McNemar p, and
    gold-relative fixed/broken counts;
  * single-label flips: each of the 100 labels flipped in turn (100 pairs);
  * candidate relabelings suggested by the 29 reviewer notes of
    data/label_review_sheet.csv: flip all 29 noted pairs, flip the 9 pairs
    whose top passage is narrowed (8) or cautionary (1), flip the 20 stale-
    distractor pairs, and flip all 100 labels;
  * uniform random label noise: every label independently flipped with
    probability eps in {1, 2, 5, 10, 20, 30, 40, 50}% (10,000 draws each,
    fixed seed); for each draw the dispute-cluster CI is recomputed, and the
    share of draws in which the baseline CI-exclusion status still holds is
    reported together with the flip rate at which it drops below one half;
  * targeted worst-case flips: the smallest number of label flips that changes
    the cluster-CI exclusion status of the contrast (exhaustive over all
    100 single flips and all C(100,2)=4,950 pairs of flips, then a greedy
    beam for larger k when needed).

Sign-flip p and pair-level McNemar p are properties of the predictions (they
do not depend on the gold labels); the CI, F1, dF1 and fixed/broken counts do.
The script reports that distinction explicitly and never changes a label.

Usage
  python scripts/analyze_primary_label_sensitivity.py \\
      --data data/plre_test_100.confirmed.jsonl \\
      --preds-dir outputs --cross-dir outputs/crossmodel \\
      --out outputs/primary_label_sensitivity_summary.md \\
      --out-csv outputs/primary_label_sensitivity_summary.csv \\
      --out-json outputs/primary_label_sensitivity_summary.json
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

import analyze_error_anatomy as aea
import analyze_dispute_clustered as adc

SEED = 20261225
N_BOOT = 2000
N_NOISE = 10000
NOISE_GRID = (0.01, 0.02, 0.05, 0.10, 0.20, 0.30, 0.40, 0.50)

# (key, label, condition A, condition B, strata)
CONTRASTS = (
    ("removal_matched", "Removal, matched prompt (API pooled)",
     "gate_only_matched", "vigil_no_gate",
     ("gpt4o_s0", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0")),
    ("gate_prompt", "Gate-only prompt vs no gate (API pooled)",
     "gate_only", "vigil_no_gate",
     ("gpt4o_s0", "gemini_s0", "gemini_s1")),
    ("label_display", "Label display, Full vs gate only (GPT-4o s0--s1)",
     "vigil_full", "gate_only",
     ("gpt4o_s0", "gpt4o_s1")),
    ("full_vs_nogate", "VIGIL Full vs no gate (GPT-4o s0--s1)",
     "vigil_full", "vigil_no_gate",
     ("gpt4o_s0", "gpt4o_s1")),
    ("prompt_only", "Prompt only, matched vs announced (GPT-4o s0)",
     "gate_only_matched", "gate_only",
     ("gpt4o_s0",)),
)

# Reviewer-note classes (data/label_review_sheet.csv reviewer_notes).
NOTE_STALE = "stale distractor correctly identified (closed authority ranked first); top passage closed/superseded \u2013 rationale correctly discounts it"
NOTE_NARROWED = "top passage narrowed; still supports proposed label"
NOTE_CAUTIONARY = "top passage cautionary; proposal rationale holds"


def f1_np(tp, fp, fn):
    tp = np.asarray(tp, dtype=np.float64)
    fp = np.asarray(fp, dtype=np.float64)
    fn = np.asarray(fn, dtype=np.float64)
    prec = np.divide(tp, tp + fp, out=np.zeros_like(tp), where=(tp + fp) > 0)
    rec = np.divide(tp, tp + fn, out=np.zeros_like(tp), where=(tp + fn) > 0)
    denom = prec + rec
    return np.divide(2 * prec * rec, denom, out=np.zeros_like(tp), where=denom > 0)


class Contrast:
    """One primary contrast with a fast exact dispute-cluster bootstrap."""

    def __init__(self, key, label, cond_a, cond_b, sids, strata, pairs):
        self.key = key
        self.label = label
        self.cond_a = cond_a
        self.cond_b = cond_b
        self.blobs = adc.blobs_for(strata, cond_a, cond_b, sids)
        self.parts = []
        D = []
        pids = []
        for sid, ra, rb, ids in self.blobs:
            dis = np.array([pairs[i]["dispute_id"] for i in ids])
            uniq, codes = np.unique(dis, return_inverse=True)
            pa = np.array([ra[i]["pred"] == "YES" for i in ids], dtype=np.int8)
            pb = np.array([rb[i]["pred"] == "YES" for i in ids], dtype=np.int8)
            M = np.zeros((len(uniq), len(ids)), dtype=np.float64)
            M[codes, np.arange(len(ids))] = 1.0
            self.parts.append(dict(ids=ids, codes=codes, D=len(uniq), pa=pa, pb=pb, M=M))
            D.append(len(uniq))
            pids.extend(ids)
        self.pids = pids                      # observation-level pair ids
        self.distinct_pairs = sorted(set(pids))
        self.y0 = np.array([1.0 if pairs[i]["gold"] == "YES" else 0.0 for i in pids])
        self.offsets = np.cumsum([0] + [len(p["ids"]) for p in self.parts])
        self.n_obs = len(pids)
        # Reproduce the cluster-bootstrap draws of analyze_dispute_clustered._boot
        # (seed 101, cluster=True: rng = default_rng(101 + 7919); for each
        # replicate, for each stratum in order, rng.integers(0, D, size=D)).
        rng = np.random.default_rng(101 + 7919)
        W = [np.zeros((N_BOOT, d)) for d in D]
        for k in range(N_BOOT):
            for j, d in enumerate(D):
                draw = rng.integers(0, d, size=d)
                W[j][k] = np.bincount(draw, minlength=d)
        self.W = [w for w in W]               # list of (N_BOOT, D_j)
        # per-pair index (observation-level) for the 100 distinct pairs
        self.pair_pos = {p: [k for k, x in enumerate(pids) if x == p] for p in self.distinct_pairs}
        # label-independent prediction quantities
        b = c = 0
        fixed_to_broken = 0
        for p in self.parts:
            b += int(np.sum((p["pa"] == 1) & (p["pb"] == 0)))
            c += int(np.sum((p["pa"] == 0) & (p["pb"] == 1)))

    # ---------------------------------------------------------------- counts
    def counts(self, y):
        """Dispute-level (1 x 6) pooled counts for label vector y (length n_obs)."""
        tot = np.zeros(6)
        for j, p in enumerate(self.parts):
            off = self.offsets[j]
            n = len(p["ids"])
            yj = y[off:off + n]
            pa = p["pa"].astype(np.float64)
            pb = p["pb"].astype(np.float64)
            M = p["M"]
            v = np.array([
                (yj * pa) @ M.T, ((1 - yj) * pa) @ M.T, (yj * (1 - pa)) @ M.T,
                (yj * pb) @ M.T, ((1 - yj) * pb) @ M.T, (yj * (1 - pb)) @ M.T,
            ]).sum(axis=1)
            tot += v
        return tot

    def stats(self, y):
        """Point dF1, cluster-bootstrap 95% CI, fixed/broken for label vector y."""
        tot = self.counts(y)
        d = float(f1_np(tot[0], tot[1], tot[2]) - f1_np(tot[3], tot[4], tot[5]))
        T = np.zeros((N_BOOT, 6))
        for j, p in enumerate(self.parts):
            off = self.offsets[j]
            n = len(p["ids"])
            yj = y[off:off + n]
            pa = p["pa"].astype(np.float64)
            pb = p["pb"].astype(np.float64)
            M = p["M"]
            c = np.zeros((p["D"], 6))
            c[:, 0] = (yj * pa) @ M.T
            c[:, 1] = ((1 - yj) * pa) @ M.T
            c[:, 2] = (yj * (1 - pa)) @ M.T
            c[:, 3] = (yj * pb) @ M.T
            c[:, 4] = ((1 - yj) * pb) @ M.T
            c[:, 5] = (yj * (1 - pb)) @ M.T
            T += self.W[j] @ c
        s = f1_np(T[:, 0], T[:, 1], T[:, 2]) - f1_np(T[:, 3], T[:, 4], T[:, 5])
        lo, hi = np.percentile(s, [2.5, 97.5])
        fixed = broken = 0
        for j, p in enumerate(self.parts):
            off = self.offsets[j]
            n = len(p["ids"])
            yj = y[off:off + n]
            pa, pb = p["pa"], p["pb"]
            fixed += int(np.sum((pa != pb) & (pa == yj)))
            broken += int(np.sum((pa != pb) & (pb == yj)))
        return dict(dF1=d, lo=float(lo), hi=float(hi), fixed=fixed, broken=broken)

    # --------------------------------------------------- label-independent stats
    def prediction_stats(self):
        """b = A YES / B NO, c = A NO / B YES discordant observations (label-free)."""
        b = c = 0
        for p in self.parts:
            b += int(np.sum((p["pa"] == 1) & (p["pb"] == 0)))
            c += int(np.sum((p["pa"] == 0) & (p["pb"] == 1)))
        return b, c

    def signflip(self, pairs):
        blobs = self.blobs
        net = adc._dispute_net(blobs, pairs)
        vals = np.array(list(net.values()), dtype=int)
        p_sf, method, d_inf = adc.signflip_p(vals)
        return float(p_sf), d_inf, method

    # ------------------------------------------------------------- flips
    def flip(self, y, pids):
        z = y.copy()
        for pid in pids:
            for k in self.pair_pos[pid]:
                z[k] = 1.0 - z[k]
        return z


def _ci_excl(st):
    return bool(st["lo"] > 0 or st["hi"] < 0)


def _ci_sign(st):
    if st["lo"] > 0:
        return "pos_excl"
    if st["hi"] < 0:
        return "neg_excl"
    return "includes_zero"


def _conclusion_changed(key, base_st, st):
    """Has the contrast's paper conclusion (its CI sign/exclusion status) changed?"""
    return _ci_sign(base_st) != _ci_sign(st)


def _margin(key, base_st, st):
    """Signed distance to a conclusion change (positive = changed)."""
    if key == "removal_matched":
        # baseline is null (CI includes 0); change = CI excludes zero
        return max(st["lo"], -st["hi"])
    if base_st["lo"] > 0:          # baseline positive exclusion -> need lo <= 0
        return -st["lo"]
    # baseline negative exclusion -> need hi >= 0
    return st["hi"]


def compute_contrast(C, pairs, note_sets, run_noise=True, n_noise=N_NOISE,
                     run_k2=True, run_greedy=True, max_greedy=12):
    base = C.stats(C.y0)
    p_sf, d_inf, sf_method = C.signflip(pairs)
    b, c = C.prediction_stats()
    base.update({
        "b": b, "c": c,
        "mcnemar_p": float(adc.ai.mcnemar_exact(b, c)),
        "signflip_p": p_sf, "informative_disputes": d_inf, "signflip_method": sf_method,
        "ci_sign": _ci_sign(base), "ci_excludes_zero": _ci_excl(base),
    })
    out = {"key": C.key, "label": C.label,
           "definition": f"{C.cond_a} vs {C.cond_b}",
           "n_obs": C.n_obs, "n_pairs": len(C.distinct_pairs),
           "baseline": {**_r(base), "b": b, "c": c,
                        "mcnemar_p": round(float(base["mcnemar_p"]), 6),
                        "signflip_p": round(p_sf, 6),
                        "informative_disputes": int(d_inf),
                        "signflip_method": sf_method}}

    # 1. single-label flips: all 100 distinct pairs
    singles = []
    for pid in C.distinct_pairs:
        st = C.stats(C.flip(C.y0, [pid]))
        singles.append((pid, st))
    changed = [(pid, st) for pid, st in singles if _conclusion_changed(C.key, base, st)]
    ds = [st["dF1"] for _, st in singles]
    out["single_flip"] = {
        "n": len(singles),
        "dF1_min": round(min(ds), 6), "dF1_max": round(max(ds), 6),
        "n_change_ci_status": len(changed),
        "changed_pairs": [{"pair_id": pid, "dF1": round(st["dF1"], 6),
                            "lo": round(st["lo"], 6), "hi": round(st["hi"], 6),
                            "fixed": st["fixed"], "broken": st["broken"],
                            "from": "YES" if C.y0[C.pair_pos[pid][0]] == 1 else "NO"}
                           for pid, st in changed],
        "margin_best_pair": _best_single(C, base, singles),
    }

    # 2. candidate relabelings from the reviewer notes
    cand = {}
    for name, pset in note_sets.items():
        ps = [p for p in pset if p in C.pair_pos]
        st = C.stats(C.flip(C.y0, ps))
        cand[name] = {"n_pairs": len(ps), **{k: (round(v, 6) if isinstance(v, float) else v)
                                               for k, v in st.items()},
                      "ci_sign": _ci_sign(st),
                      "ci_excludes_zero": _ci_excl(st),
                      "conclusion_changed": _conclusion_changed(C.key, base, st)}
    out["candidate_flips"] = cand

    # 3. uniform random label noise
    if run_noise:
        rng = np.random.default_rng(SEED)
        noise = {}
        for eps in NOISE_GRID:
            d_list = []
            excl_pos = excl_neg = incl = 0
            fl_lt_br = fb_both = 0
            for start in range(0, n_noise, 250):
                m = min(250, n_noise - start)
                flips = rng.random((m, C.n_obs)) < eps
                for row in range(m):
                    y = np.where(flips[row], 1.0 - C.y0, C.y0)
                    st = C.stats(y)
                    d_list.append(st["dF1"])
                    if st["lo"] > 0:
                        excl_pos += 1
                    elif st["hi"] < 0:
                        excl_neg += 1
                    else:
                        incl += 1
                    if st["fixed"] < st["broken"]:
                        fl_lt_br += 1
            noise[f"{eps:.2f}"] = {
                "epsilon": eps, "n_draws": n_noise,
                "mean_dF1": round(float(np.mean(d_list)), 6),
                "sd_dF1": round(float(np.std(d_list, ddof=1)), 6),
                "prob_pos_excl": round(excl_pos / n_noise, 4),
                "prob_neg_excl": round(excl_neg / n_noise, 4),
                "prob_includes_zero": round(incl / n_noise, 4),
                "prob_fixed_lt_broken": round(fl_lt_br / n_noise, 4),
            }
        out["random_noise"] = noise
        # breakpoint: first epsilon where the baseline CI-exclusion status is
        # held in fewer than half of the draws
        hold = ("prob_pos_excl" if base["lo"] > 0 else
                "prob_neg_excl" if base["hi"] < 0 else "prob_includes_zero")
        hold_label = {"prob_pos_excl": "CI positive, excludes zero",
                      "prob_neg_excl": "CI negative, excludes zero",
                      "prob_includes_zero": "CI includes zero"}[hold]
        bp = None
        for eps in NOISE_GRID:
            if noise[f"{eps:.2f}"][hold] < 0.5:
                bp = eps
                break
        out["noise_breakpoint_eps"] = bp
        out["baseline_hold_field"] = hold
        out["baseline_hold_label"] = hold_label

    # 4. targeted worst-case flips (minimal k changing the CI-exclusion status)
    search = {"exhaustive_k1": len(changed) > 0,
              "k1_changed_pairs": [pid for pid, _ in changed]}
    if changed:
        search.update({"min_k": 1, "pairs": [changed[0][0]],
                       "best": _r(changed[0][1])})
    else:
        best2 = None
        if run_k2:
            pairs_list = C.distinct_pairs
            for i, p1 in enumerate(pairs_list):
                for p2 in pairs_list[i + 1:]:
                    st = C.stats(C.flip(C.y0, [p1, p2]))
                    if _conclusion_changed(C.key, base, st):
                        if best2 is None or _margin(C.key, base, st) > _margin(C.key, base, best2[2]):
                            best2 = ((p1, p2), None, st)
            if best2 is not None:
                search.update({"min_k": 2, "pairs": list(best2[0]), "best": _r(best2[2])})
        if best2 is None and run_greedy:
            cur = []
            k = 0
            st_cur = base
            while k < max_greedy:
                best = None
                for pid in C.distinct_pairs:
                    if pid in cur:
                        continue
                    st = C.stats(C.flip(C.y0, cur + [pid]))
                    mg = _margin(C.key, base, st)
                    if best is None or mg > best[1]:
                        best = (pid, mg, st)
                cur.append(best[0])
                k += 1
                st_cur = best[2]
                if _conclusion_changed(C.key, base, st_cur):
                    search.update({"min_k": k, "pairs": list(cur), "best": _r(st_cur),
                                   "method": "greedy_hill_climb"})
                    break
            if "min_k" not in search:
                search.update({"min_k": None, "pairs": None, "best": None,
                               "method": "greedy_hill_climb_not_reached",
                               "greedy_pairs": cur})
    out["targeted_flips"] = search
    return out


def _best_single(C, base, singles):
    if C.key == "removal_matched":
        pid, st = min(singles, key=lambda x: x[1]["hi"])
    elif base["lo"] > 0:
        pid, st = min(singles, key=lambda x: x[1]["lo"])
    else:
        pid, st = max(singles, key=lambda x: x[1]["hi"])
    return {"pair_id": pid, "dF1": round(st["dF1"], 6),
            "lo": round(st["lo"], 6), "hi": round(st["hi"], 6)}


def _r(st):
    return {"dF1": round(st["dF1"], 6), "lo": round(st["lo"], 6), "hi": round(st["hi"], 6),
            "fixed": int(st["fixed"]), "broken": int(st["broken"]),
            "ci_excludes_zero": _ci_excl(st), "ci_sign": _ci_sign(st)}


def load_note_sets(data_path: Path, pairs_list):
    rows = list(csv.DictReader((data_path.parent / "label_review_sheet.csv").open(encoding="utf-8")))
    notes = {r["pair_id"]: r["reviewer_notes"] for r in rows}
    pids = [r["pair_id"] for r in pairs_list]

    def kind(n):
        if n == NOTE_STALE:
            return "stale_distractor"
        if n == NOTE_NARROWED:
            return "top_narrowed"
        if n == NOTE_CAUTIONARY:
            return "top_cautionary"
        return "other" if n else "none"

    noted = [p for p in pids if notes.get(p)]
    narrowed = [p for p in noted if kind(notes[p]) == "top_narrowed"]
    cautionary = [p for p in noted if kind(notes[p]) == "top_cautionary"]
    distractor = [p for p in noted if kind(notes[p]) == "stale_distractor"]
    note_types = Counter(kind(notes.get(p, "")) for p in pids)
    sets = {
        "all_100": pids,
        "noted_29": noted,
        "narrowed_cautionary_9": narrowed + cautionary,
        "stale_distractor_20": distractor,
    }
    meta = {
        "note_types": dict(note_types),
        "noted_29": noted, "narrowed_cautionary_9": narrowed + cautionary,
        "stale_distractor_20": distractor,
        "gold_of_noted": {p: next(r["gold"] for r in pairs_list if r["pair_id"] == p) for p in noted},
    }
    return sets, meta


def compute(data_path: Path, preds_dir: Path, cross_dir: Path | None = None,
            run_noise: bool = True, n_noise: int = N_NOISE,
            run_k2: bool = True, run_greedy: bool = True) -> dict:
    data = aea.load_jsonl(data_path)
    pairs = {r["pair_id"]: r for r in data}
    strata = adc.load_strata(preds_dir, cross_dir or (preds_dir / "crossmodel"))
    note_sets, note_meta = load_note_sets(data_path, data)
    contrasts = {}
    for key, label, a, b, sids in CONTRASTS:
        C = Contrast(key, label, a, b, sids, strata, pairs)
        contrasts[key] = compute_contrast(C, pairs, note_sets, run_noise=run_noise,
                                          n_noise=n_noise, run_k2=run_k2, run_greedy=run_greedy)
    base_counts = {}
    for key in contrasts:
        base_counts[key] = contrasts[key]["baseline"]
    return {
        "analysis": "primary_100_pair_label_flip_sensitivity",
        "note": ("Post hoc sensitivity only: no label was changed, confirmed or invented. "
                 "The 100 confirmed labels (one author, 0 changed, 29 notes) are flipped "
                 "in-silico to bound how far the primary conclusions depend on them."),
        "seed": SEED, "n_boot": N_BOOT, "n_noise_draws": n_noise,
        "noise_grid": list(NOISE_GRID),
        "design": {"n_pairs": len(data),
                   "n_yes": sum(1 for r in data if r["gold"] == "YES"),
                   "n_no": sum(1 for r in data if r["gold"] == "NO"),
                   "n_disputes": len({r["dispute_id"] for r in data}),
                   "note_types": note_meta["note_types"],
                   "noted_29": note_meta["noted_29"],
                   "narrowed_cautionary_9": note_meta["narrowed_cautionary_9"],
                   "stale_distractor_20": note_meta["stale_distractor_20"],
                   "gold_of_noted": note_meta["gold_of_noted"]},
        "label_independent_statistics": (
            "The dispute sign-flip p and the pair-level exact McNemar p are computed on the "
            "A/B predictions (YES/NO discordance) and do not depend on the gold labels; "
            "F1, dF1, the cluster bootstrap CI and fixed/broken counts do."),
        "contrasts": contrasts,
    }


def render_md(res: dict) -> str:
    d = res["design"]
    L = ["# Primary 100-pair benchmark: label-flip sensitivity (post hoc, offline)", ""]
    L.append("No label was changed, confirmed or invented. The 100 confirmed labels (one author, "
             "0 changed, 29 reviewer notes) are flipped in silico to bound how far the primary "
             "conclusions depend on them. The 29 notes classify as "
             f"{d['note_types'].get('stale_distractor', 0)} stale-distractor, "
             f"{d['note_types'].get('top_narrowed', 0)} top-narrowed and "
             f"{d['note_types'].get('top_cautionary', 0)} top-cautionary pairs.")
    L.append("")
    L.append(f"Bootstrap: {res['n_boot']} dispute-cluster resamples (seed 101 + 7919, same draws as "
             "Table 44 / Table 50); random label noise: "
             f"{res['n_noise_draws']} draws per rate (seed {res['seed']}).")
    L.append("")
    L.append("## 1. Contrasts: baseline, single-label flips, candidate relabelings, noise breakpoint, minimal targeted flips")
    L.append("")
    L.append("| contrast | baseline dF1 [95% CI] | single flips: dF1 range; # changing CI status | "
             "flip all 29 noted | flip 9 narrowed/caut. | flip 20 distractors | flip all 100 | "
             "noise eps50 | min k (pairs) |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for key, c in res["contrasts"].items():
        b = c["baseline"]
        s = c["single_flip"]
        cf = c["candidate_flips"]
        def cell(x):
            return f"{x['dF1']:+.4f} [{x['lo']:+.4f},{x['hi']:+.4f}]" + ("" if not x["conclusion_changed"] else " *")
        bp = c.get("noise_breakpoint_eps")
        tf = c["targeted_flips"]
        mk = tf.get("min_k")
        mk_s = f"{mk} ({', '.join(tf.get('pairs') or [])})" if mk else "not reached"
        L.append(f"| {c['label']} | {b['dF1']:+.4f} [{b['lo']:+.4f},{b['hi']:+.4f}] | "
                 f"{s['dF1_min']:+.4f}..{s['dF1_max']:+.4f}; {s['n_change_ci_status']}/{s['n']} | "
                 f"{cell(cf['noted_29'])} | {cell(cf['narrowed_cautionary_9'])} | "
                 f"{cell(cf['stale_distractor_20'])} | {cell(cf['all_100'])} | "
                 f"{('%.2f' % bp) if bp is not None else '>0.50'} | {mk_s} |")
    L.append("")
    L.append("`*` = the cluster-CI sign/exclusion status differs from the baseline "
             "(includes zero / positive exclusion / negative exclusion). "
             "Sign-flip p and pair-level McNemar p are label-independent (not listed here).")
    L.append("")
    L.append("## 2. Random label noise (share of draws in which the baseline CI status holds: includes zero / pos. exclusion / neg. exclusion)")
    L.append("")
    L.append("| contrast (baseline CI status) | eps=1% | 2% | 5% | 10% | 20% | 30% | 40% | 50% |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for key, c in res["contrasts"].items():
        if "random_noise" not in c:
            continue
        hold = c.get("baseline_hold_field")
        vals = [f"{c['random_noise'][f'{e:.2f}'][hold]:.3f}" for e in res["noise_grid"]]
        L.append(f"| {c['label']} ({c.get('baseline_hold_label', hold)}) | " + " | ".join(vals) + " |")
    L.append("")
    L.append("## 3. Single-label flips that change the CI-exclusion status")
    L.append("")
    for key, c in res["contrasts"].items():
        ch = c["single_flip"]["changed_pairs"]
        if not ch:
            L.append(f"- {c['label']}: none (0/100). Closest: `{c['single_flip']['margin_best_pair']['pair_id']}` "
                     f"(dF1 {c['single_flip']['margin_best_pair']['dF1']:+.4f} "
                     f"[{c['single_flip']['margin_best_pair']['lo']:+.4f},"
                     f"{c['single_flip']['margin_best_pair']['hi']:+.4f}]).")
        else:
            for x in ch:
                L.append(f"- {c['label']}: `{x['pair_id']}` {x['from']}->flipped "
                         f"dF1 {x['dF1']:+.4f} [{x['lo']:+.4f},{x['hi']:+.4f}]")
    L.append("")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    rows = []
    for key, c in res["contrasts"].items():
        b = c["baseline"]
        row = {"contrast": key, "label": c["label"], "n_obs": c["n_obs"], "n_pairs": c["n_pairs"],
               "base_dF1": round(b["dF1"], 6), "base_lo": round(b["lo"], 6), "base_hi": round(b["hi"], 6),
               "base_ci_excludes_zero": b["ci_excludes_zero"], "base_fixed": b["fixed"],
               "base_broken": b["broken"], "base_b": b["b"], "base_c": b["c"],
               "base_mcnemar_p": round(b["mcnemar_p"], 6), "base_signflip_p": round(b["signflip_p"], 6),
               "base_informative_disputes": b["informative_disputes"],
               "single_dF1_min": c["single_flip"]["dF1_min"], "single_dF1_max": c["single_flip"]["dF1_max"],
               "single_n_change_ci_status": c["single_flip"]["n_change_ci_status"],
               "noise_breakpoint_eps": c.get("noise_breakpoint_eps"),
               "min_k": c["targeted_flips"].get("min_k"),
               "min_k_pairs": ";".join(c["targeted_flips"].get("pairs") or [])}
        for name, x in c["candidate_flips"].items():
            row[f"{name}_dF1"] = x["dF1"]
            row[f"{name}_lo"] = x["lo"]
            row[f"{name}_hi"] = x["hi"]
            row[f"{name}_changed"] = x["conclusion_changed"]
        rows.append(row)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def dump(pairs):
    return {k: (round(v, 6) if isinstance(v, float) else v) for k, v in pairs.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=Path("outputs/primary_label_sensitivity_summary.md"))
    ap.add_argument("--out-csv", type=Path, default=Path("outputs/primary_label_sensitivity_summary.csv"))
    ap.add_argument("--out-json", type=Path, default=Path("outputs/primary_label_sensitivity_summary.json"))
    ap.add_argument("--n-noise", type=int, default=N_NOISE)
    ap.add_argument("--no-noise", action="store_true")
    ap.add_argument("--no-k2", action="store_true")
    ap.add_argument("--no-greedy", action="store_true")
    args = ap.parse_args()
    res = compute(args.data, args.preds_dir, args.cross_dir,
                  run_noise=not args.no_noise, n_noise=args.n_noise,
                  run_k2=not args.no_k2, run_greedy=not args.no_greedy)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.out_csv, res)
    args.out_json.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(render_md(res))


if __name__ == "__main__":
    main()
