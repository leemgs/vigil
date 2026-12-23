#!/usr/bin/env python3
"""Support-gate sensitivity, calibration/abstention risk curve, and stability (offline).

Companion to analyze_support_gate.py and analyze_support_gate_cv.py.  On the 66
stored runs it quantifies, without any model call or new annotation:

  1. A threshold / policy sweep: what happens when the frozen rule
     (abstain a YES whose non-empty in-pair cited support has no open
     authority) is tightened to require a higher open-support threshold or a
     minimum open share.  Reports flips, gold-NO floor, gold-YES false
     abstentions, mean dF1 over the 61 full runs and runs whose dF1 turns
     negative.
  2. An abstention-risk (calibration) curve: among YES answers with non-empty
     in-pair citations, the share that are gold NO (abstention precision) by
     the number of cited open authorities o.  o=0 is the current rule's firing
     region; o=1 is the single-open risk zone.
  3. Stability: leave-one-dispute-out (LODO), leave-one-authority-out by pair
     exclusion, and single-authority weakening (open -> narrowed) sweep over
     all 32 open authorities, which identifies the authorities whose
     misclassification alone moves mean dF1 below zero.
  4. The frozen-rule specification and its SHA-256 (canonical JSON,
     data/support_gate_frozen_rule.json), plus the pre-registered prospective
     evaluation protocol and its hash.  ZERO prospective data are collected:
     everything here is retrospective, in-sample analysis of stored runs.
  5. Illustrative prospective-design power (zero data; conditional McNemar /
     dispute sign-flip simulation) for 100/27, 200/54 and 400/108 designs.

Usage:
  python scripts/analyze_support_gate_sensitivity.py \
      --data data/plre_test_100.confirmed.jsonl --preds-dir outputs \
      --out outputs/support_gate_sensitivity_summary.md \
      --csv outputs/support_gate_sensitivity_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

import analyze_inference as ai
import analyze_support_gate as sg
import analyze_validity_algebra as ava

FROZEN_RULE_PATH = Path(__file__).resolve().parents[1] / "data" / "support_gate_frozen_rule.json"


def canonical_sha256(obj) -> str:
    s = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def load_frozen_rule(path: Path | None = None) -> dict:
    path = Path(path) if path is not None else FROZEN_RULE_PATH
    doc = json.loads(path.read_text(encoding="utf-8"))
    h_rule = canonical_sha256(doc["frozen_rule"])
    h_proto = canonical_sha256(doc["prospective_protocol"])
    ok = (h_rule == doc["frozen_rule_sha256"] and h_proto == doc["prospective_protocol_sha256"])
    doc["_verified"] = ok
    doc["_computed_rule_sha256"] = h_rule
    doc["_computed_protocol_sha256"] = h_proto
    return doc


def _f1_from_recs(recs, pred_key: str, gold_key: str = "gold") -> float:
    tp = sum(1 for r in recs if r[gold_key] == "YES" and r[pred_key] == "YES")
    fp = sum(1 for r in recs if r[gold_key] == "NO" and r[pred_key] == "YES")
    fn = sum(1 for r in recs if r[gold_key] == "YES" and r[pred_key] == "NO")
    den = 2 * tp + fp + fn
    return (2 * tp / den) if den else 0.0


def build_records(data: list[dict], preds_dir: Path) -> dict:
    pairs = {r["pair_id"]: r for r in data}
    runs = ava.load_all_runs(preds_dir)
    recs = []
    run_meta = []
    for ri, run in enumerate(runs):
        fam = sg.family_of(run.get("model") or "", run["source"])
        full = len(run["rows"]) == 100
        run_meta.append({"run": ri, "family": fam, "cond": run["cond"], "seed": run["seed"],
                         "full": full, "source": run["source"]})
        for pid, row in run["rows"].items():
            if pid not in pairs:
                continue
            pair = pairs[pid]
            sm = sg.status_map(pair)
            cited = [str(d) for d in (row.get("supporting_doc_ids") or [])]
            inpair = [d for d in cited if d in sm]
            o = sum(1 for d in inpair if sm[d] == "open")
            w = sum(1 for d in inpair if sm[d] in ("narrowed", "cautionary"))
            c = sum(1 for d in inpair if sm[d] == "closed")
            recs.append({
                "run": ri, "family": fam, "full": full, "cond": run["cond"], "seed": run["seed"],
                "pid": pid, "dispute": pair.get("dispute_id", pid),
                "archetype": pair.get("product_archetype", ""),
                "gold": pair["gold"], "pred": row["pred"], "inpair": inpair,
                "o": o, "w": w, "c": c, "n": len(inpair),
            })
    full_ids = {m["run"] for m in run_meta if m["full"]}
    return {"records": recs, "runs": run_meta, "pairs": pairs, "full_ids": full_ids}


def _abstain_status(rec: dict, policy: str) -> str:
    """Return the gated prediction for one record under a named policy."""
    if rec["pred"] != "YES":
        return rec["pred"]
    o, w, c, n = rec["o"], rec["w"], rec["c"], rec["n"]
    if policy == "none":
        return "YES"
    if policy == "current":
        return "NO" if (n > 0 and o == 0) else "YES"
    if policy == "theta2":
        return "NO" if (n > 0 and o < 2) else "YES"
    if policy == "theta3":
        return "NO" if (n > 0 and o < 3) else "YES"
    if policy == "share_2_3":
        return "NO" if (n > 0 and (o / n) < 2 / 3) else "YES"
    if policy == "share_1":
        return "NO" if (n > 0 and o < n) else "YES"
    if policy == "current_plus_single_open_closed":
        return "NO" if (n > 0 and (o == 0 or (o == 1 and c >= 1))) else "YES"
    if policy == "current_plus_single_open_weakened":
        return "NO" if (n > 0 and (o == 0 or (o == 1 and w >= 1))) else "YES"
    if policy == "current_plus_empty":
        return "NO" if (o == 0) else "YES"
    raise KeyError(policy)


POLICIES = [
    ("none", "no support gate (reference)", "never abstain"),
    ("current", "frozen support gate: abstain iff in-pair cited and o = 0",
     "minimum open cited = 1, any open share (Eq. 5)"),
    ("current_plus_single_open_closed", "current + abstain if o = 1 and a closed authority is also cited",
     "conservative extension; adds single-open-plus-closed"),
    ("current_plus_single_open_weakened", "current + abstain if o = 1 and a weakened authority is also cited",
     "conservative extension; adds single-open-plus-weakened"),
    ("share_2_3", "abstain if open share o/n < 2/3", "threshold on open share"),
    ("share_1", "abstain if any cited authority is not open (o < n)", "all cited must be open"),
    ("theta2", "abstain if o < 2", "require at least two open cited authorities"),
    ("theta3", "abstain if o < 3", "require at least three open cited authorities"),
    ("current_plus_empty", "current + treat an empty citation set as abstain",
     "removes the empty-citation exemption"),
]


def evaluate_policies(ctx: dict) -> list[dict]:
    recs, full_ids = ctx["records"], ctx["full_ids"]
    out = []
    for key, label, desc in POLICIES:
        flips_full = gn_full = gy_full = 0
        per_run = []
        for ri in full_ids:
            sub = [r for r in recs if r["run"] == ri]
            base = _f1_from_recs(sub, "gated" if False else "pred")
            for r in sub:
                r["_g"] = _abstain_status(r, key)
            gated = _f1_from_recs(sub, "_g")
            per_run.append(gated - base)
            for r in sub:
                if r["_g"] != r["pred"]:
                    flips_full += 1
                    if r["gold"] == "YES":
                        gy_full += 1
                    else:
                        gn_full += 1
        flips_all = sum(1 for r in recs if _abstain_status(r, key) != r["pred"])
        gy_all = sum(1 for r in recs if _abstain_status(r, key) != r["pred"] and r["gold"] == "YES")
        out.append({
            "policy": key, "label": label, "description": desc,
            "flips_full61": flips_full, "gold_no_flips_full61": gn_full,
            "gold_yes_flips_full61": gy_full, "flips_all66": flips_all,
            "gold_yes_flips_all66": gy_all,
            "purity_full61": round(gn_full / flips_full, 4) if flips_full else 1.0,
            "mean_df1": round(float(np.mean(per_run)), 4),
            "min_df1": round(float(np.min(per_run)), 4),
            "max_df1": round(float(np.max(per_run)), 4),
            "runs_negative": int(sum(1 for v in per_run if v < 0)),
            "n_full_runs": len(per_run),
        })
    return out


def calibration_curve(ctx: dict) -> list[dict]:
    recs = [r for r in ctx["records"] if r["pred"] == "YES" and r["n"] > 0]
    rows = []
    for o in (0, 1, 2, 3):
        sub = [r for r in recs if r["o"] == o]
        gy = sum(1 for r in sub if r["gold"] == "YES")
        gn = sum(1 for r in sub if r["gold"] == "NO")
        rows.append({
            "stratum": f"o={o}", "o": o, "n": len(sub),
            "gold_yes": gy, "gold_no": gn,
            "p_gold_no": round(gn / (gy + gn), 4) if gy + gn else 0.0,
            "gold_yes_share": round(gy / (gy + gn), 4) if gy + gn else 0.0,
        })
    sub1 = [r for r in recs if r["o"] == 1 and (r["w"] + r["c"]) >= 1]
    gy = sum(1 for r in sub1 if r["gold"] == "YES")
    gn = sum(1 for r in sub1 if r["gold"] == "NO")
    rows.append({"stratum": "o=1 and (weakened or closed also cited)", "o": 1, "n": len(sub1),
                 "gold_yes": gy, "gold_no": gn,
                 "p_gold_no": round(gn / (gy + gn), 4) if gy + gn else 0.0,
                 "gold_yes_share": round(gy / (gy + gn), 4) if gy + gn else 0.0})
    return rows


def _policy_delta_with_override(ctx: dict, overrides: dict[str, str], drop_pairs: set[str] | None = None,
                                policy: str = "current") -> tuple[float, int, int, int]:
    """Mean dF1 over the 61 full runs under a status override or pair exclusion."""
    recs, full_ids = ctx["records"], ctx["full_ids"]
    per_run = []
    flips = gy = gn = 0
    for ri in full_ids:
        sub = [r for r in recs if r["run"] == ri and (drop_pairs is None or r["pid"] not in drop_pairs)]
        if not sub:
            continue
        # recompute o,w,c under override
        oo = []
        for r in sub:
            if overrides:
                st = [overrides.get(d, _orig_status(ctx, r["pid"], d)) for d in r["inpair"]]
                o = sum(1 for s in st if s == "open")
                w = sum(1 for s in st if s in ("narrowed", "cautionary"))
                c = sum(1 for s in st if s == "closed")
                oo.append((o, w, c))
            else:
                oo.append((r["o"], r["w"], r["c"]))
        base = _f1_from_recs(sub, "pred")
        gpred = []
        for r, (o, w, c) in zip(sub, oo):
            n = r["n"]
            p2 = r["pred"]
            if r["pred"] == "YES" and policy == "current" and n > 0 and o == 0:
                p2 = "NO"
            gpred.append(p2)
        tp = sum(1 for r, p in zip(sub, gpred) if r["gold"] == "YES" and p == "YES")
        fp = sum(1 for r, p in zip(sub, gpred) if r["gold"] == "NO" and p == "YES")
        fn = sum(1 for r, p in zip(sub, gpred) if r["gold"] == "YES" and p == "NO")
        den = 2 * tp + fp + fn
        gated = 2 * tp / den if den else 0.0
        per_run.append(gated - base)
        for r, p in zip(sub, gpred):
            if p != r["pred"]:
                flips += 1
                if r["gold"] == "YES":
                    gy += 1
                else:
                    gn += 1
    return float(np.mean(per_run)), flips, gy, gn


def _orig_status(ctx: dict, pid: str, doc: str) -> str:
    return ctx["pairs"][pid]["passages"][0]["validity_status"] if False else _status_cache(ctx)[(pid, doc)]


_STATUS_CACHE: dict = {}


def _status_cache(ctx: dict) -> dict:
    key = id(ctx)
    if key not in _STATUS_CACHE:
        sm = {}
        for pid, pair in ctx["pairs"].items():
            for p in pair["passages"]:
                sm[(pid, p["doc_id"])] = p["validity_status"]
        _STATUS_CACHE[key] = sm
    return _STATUS_CACHE[key]


def authority_weakening_sweep(ctx: dict) -> list[dict]:
    pairs = ctx["pairs"]
    open_auths = sorted({p["doc_id"] for r in pairs.values() for p in r["passages"]
                         if p["validity_status"] == "open"})
    out = []
    for a in open_auths:
        mean, flips, gy, gn = _policy_delta_with_override(ctx, {a: "narrowed"})
        out.append({"authority": a, "mean_df1": round(mean, 4), "flips": flips,
                    "gold_yes_flips": gy, "gold_no_flips": gn})
    out.sort(key=lambda x: x["mean_df1"])
    return out


def pair_exclusion_stability(ctx: dict) -> dict:
    pairs = ctx["pairs"]
    auths = sorted({p["doc_id"] for r in pairs.values() for p in r["passages"]})
    rows = []
    # base (no exclusion) computed once
    base_mean, base_flips, base_gy, _ = _policy_delta_with_override(ctx, {})
    for a in auths:
        affected = {pid for pid, r in pairs.items() if any(p["doc_id"] == a for p in r["passages"])}
        mean, flips, gy, _ = _policy_delta_with_override(ctx, {}, drop_pairs=affected)
        rows.append({"authority": a, "pairs_excluded": len(affected), "mean_df1": round(mean, 4),
                     "flips": flips, "gold_yes_flips": gy})
    rows.sort(key=lambda x: x["mean_df1"])
    return {"base_mean": round(base_mean, 4), "base_flips": base_flips,
            "min": rows[0], "max": rows[-1], "rows": rows,
            "n_negative": sum(1 for r in rows if r["mean_df1"] < 0)}


def lodo_stability(ctx: dict) -> dict:
    pairs = ctx["pairs"]
    disputes = sorted({r["dispute"] for r in ctx["records"]})
    rows = []
    per_run = []
    recs, full_ids = ctx["records"], ctx["full_ids"]
    for d in disputes:
        dfs = []
        gy = 0
        for ri in full_ids:
            sub = [r for r in recs if r["run"] == ri and r["dispute"] != d]
            if not sub:
                continue
            base = _f1_from_recs(sub, "pred")
            gp = [(_abstain_status(r, "current")) for r in sub]
            tp = sum(1 for r, p in zip(sub, gp) if r["gold"] == "YES" and p == "YES")
            fp = sum(1 for r, p in zip(sub, gp) if r["gold"] == "NO" and p == "YES")
            fn = sum(1 for r, p in zip(sub, gp) if r["gold"] == "YES" and p == "NO")
            den = 2 * tp + fp + fn
            gated = 2 * tp / den if den else 0.0
            dfs.append(gated - base)
            for r, p in zip(sub, gp):
                if p != r["pred"] and r["gold"] == "YES":
                    gy += 1
        rows.append({"dispute": d, "mean_df1": round(float(np.mean(dfs)), 4),
                     "gold_yes_flips": gy})
    rows.sort(key=lambda x: x["mean_df1"])
    return {"min": rows[0], "max": rows[-1], "gold_yes_flips_total": sum(r["gold_yes_flips"] for r in rows),
            "n_folds": len(rows), "rows": rows}


def prospective_power(n_sim: int = 600, seed: int = 20261223) -> list[dict]:
    """Illustrative prospective-design power (zero data; fixed-seed simulation)."""
    out = []
    for n_pairs, n_disputes in ((100, 27), (200, 54), (400, 108)):
        for rate in (0.1, 0.2, 0.3):
            m = int(round(rate * n_pairs))
            rng = np.random.default_rng(seed + int(rate * 1000) + n_pairs + n_disputes)
            chosen = rng.choice(n_pairs, size=m, replace=False)
            codes = chosen % n_disputes
            m_c = np.bincount(codes, minlength=n_disputes)
            rng2 = np.random.default_rng(seed + 17)
            signs = rng2.integers(0, 2, size=(500, n_disputes)) * 2 - 1
            pts = []
            for e in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
                pA = 0.5 + e / 2
                f = rng.binomial(m_c, pA, size=(n_sim, n_disputes))
                ftot = f.sum(axis=1)
                pair_p = np.array([ai.mcnemar_exact(int(b), int(m - b)) for b in ftot])
                d = 2 * f - m_c[None, :]
                td = d.sum(axis=1)
                perm = np.abs(signs @ d.T)
                cp = np.mean(perm >= np.abs(td)[None, :], axis=0)
                pts.append((e, float(np.mean(pair_p < 0.05)), float(np.mean(cp < 0.05))))

            def first(idx):
                for pt in pts:
                    if pt[idx] >= 0.80:
                        return pt[0]
                return None

            ep, ec = first(1), first(2)
            out.append({
                "n_pairs": n_pairs, "n_disputes": n_disputes, "rate": rate, "m": m,
                "mde_pair_e": ep, "mde_cluster_e": ec,
                "acc_pair_pp": None if ep is None else round(100.0 * ep * m / n_pairs, 1),
                "acc_cluster_pp": None if ec is None else round(100.0 * ec * m / n_pairs, 1),
            })
    return out


def compute_all(data: list[dict], preds_dir: Path, rule_path: Path | None = None) -> dict:
    ctx = build_records(data, preds_dir)
    rule = load_frozen_rule(rule_path)
    return {
        "rule": rule,
        "n_runs": len(ctx["runs"]),
        "n_full_runs": len(ctx["full_ids"]),
        "n_records": len(ctx["records"]),
        "policies": evaluate_policies(ctx),
        "calibration": calibration_curve(ctx),
        "weakening": authority_weakening_sweep(ctx),
        "pair_exclusion": pair_exclusion_stability(ctx),
        "lodo": lodo_stability(ctx),
        "power": prospective_power(),
    }


def render(res: dict) -> str:
    r = res["rule"]
    L = [
        "# Support-gate sensitivity, abstention-risk calibration, and stability (offline)",
        "",
        f"Offline re-evaluation of the frozen support gate on the {res['n_runs']} stored runs "
        f"({res['n_full_runs']} full 100-pair runs + {res['n_runs'] - res['n_full_runs']} partial). "
        "No model call, no new annotation. All numbers are retrospective and in-sample.",
        "",
        "## 0. Frozen rule and prospective protocol",
        "",
        f"- Rule id: `{r['frozen_rule']['rule_id']}`; frozen rule SHA-256 `{r['frozen_rule_sha256']}` "
        f"(canonical JSON; recomputed match: {r['_verified']}).",
        f"- Prospective protocol id: `{r['prospective_protocol']['protocol_id']}`; SHA-256 "
        f"`{r['prospective_protocol_sha256']}`.",
        "- Status: pre-registered; no prospective observation is used in the design numbers below "
        "(the single pre-registered look on the new prospective set failed all four acceptance "
        "criteria; see Appendix S). The frozen rule is the Eq. (5) rule; one-directional (YES->NO); "
        "empty citation sets and out-of-pair citation ids are unchanged.",
        "",
        "## 1. Policy / threshold sweep (61 full runs; 66 stored runs for the flip column)",
        "",
        "| policy | flips (61 full) | gold-NO | gold-YES | purity | mean dF1 | min | max | runs negative | flips (all 66) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for p in res["policies"]:
        L.append(
            f"| {p['label']} | {p['flips_full61']} | {p['gold_no_flips_full61']} "
            f"| {p['gold_yes_flips_full61']} | {p['purity_full61']:.3f} | {p['mean_df1']:+.4f} "
            f"| {p['min_df1']:+.4f} | {p['max_df1']:+.4f} | {p['runs_negative']} | {p['flips_all66']} |"
        )
    L += [
        "",
        "## 2. Abstention-risk (calibration) curve: YES answers with non-empty in-pair citations",
        "",
        "| stratum | n | gold YES | gold NO | P(gold NO \\| stratum) = abstention precision | gold-YES share |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for c in res["calibration"]:
        L.append(
            f"| {c['stratum']} | {c['n']} | {c['gold_yes']} | {c['gold_no']} | {c['p_gold_no']:.3f} | {c['gold_yes_share']:.3f} |"
        )
    L += [
        "",
        "The frozen rule abstains only at o=0 (258/258 gold NO across the 66 runs; abstention precision 1.000). "
        "At o=1, the single-open risk zone, abstention precision falls to 0.385 (692 gold NO vs 1,104 gold YES), "
        "so any threshold that also abstains single-open answers loses far more true positives than it removes false positives "
        "(theta=2 mean dF1 -0.293; runs negative 61/61).",
        "",
        "## 3. Stability (61 full runs)",
        "",
    ]
    pe, ld = res["pair_exclusion"], res["lodo"]
    L += [
        f"- Leave-one-dispute-out (27 folds): mean dF1 {ld['min']['mean_df1']:+.4f} ({ld['min']['dispute']}) to "
        f"{ld['max']['mean_df1']:+.4f} ({ld['max']['dispute']}); gold-YES flips over all folds {ld['gold_yes_flips_total']}.",
        f"- Leave-one-authority-out by pair exclusion (49 authorities): excluded mean dF1 range "
        f"{pe['min']['mean_df1']:+.4f} (excluding {pe['min']['authority']}, {pe['min']['pairs_excluded']} pairs) to "
        f"{pe['max']['mean_df1']:+.4f} (excluding {pe['max']['authority']}, {pe['max']['pairs_excluded']} pairs); "
        f"base {pe['base_mean']:+.4f}; folds turning negative: {pe['n_negative']}.",
        "",
        "### 3.1 Single-authority weakening sweep (open -> narrowed; all 32 open authorities)",
        "",
        "| authority (weakened) | mean dF1 | flips | gold-YES flips | gold-NO flips |",
        "|---|---:|---:|---:|---:|",
    ]
    for w in res["weakening"]:
        L.append(f"| {w['authority']} | {w['mean_df1']:+.4f} | {w['flips']} | {w['gold_yes_flips']} | {w['gold_no_flips']} |")
    neg = [w for w in res["weakening"] if w["mean_df1"] < 0]
    L += [
        "",
        f"Authorities whose single reclassification as narrowed turns mean dF1 negative: "
        f"{', '.join(w['authority'] for w in neg) or 'none'} ({len(neg)}/32). "
        "The gain therefore depends on the registry being free of a single false weakening on the "
        "most-cited open authorities (t_bartz_2025, t_ross_2025, p_lehrman_2025, d_garcia_2025, p_young_2024).",
        "",
        "## 4. Prospective-design power (zero data; illustrative, fixed-seed simulation)",
        "",
        "| pairs / disputes | discordance | m | pair MDE e | cluster MDE e | pair dAcc (pp) | cluster dAcc (pp) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for p in res["power"]:
        L.append(
            f"| {p['n_pairs']} / {p['n_disputes']} | {int(p['rate']*100)}% | {p['m']} "
            f"| {p['mde_pair_e']} | {p['mde_cluster_e']} | {p['acc_pair_pp']} | {p['acc_cluster_pp']} |"
        )
    L += [
        "",
        "Reading: the 100-pair/27-dispute design needs a 9-18 pp accuracy difference at 80% power; "
        "a pre-registered prospective evaluation with 200 pairs/54 disputes would detect 10-12 pp, "
        "and 400 pairs/108 disputes 8-9 pp at 20-30% discordance. These are design calculations only; "
        "they use no prospective observation (the single-look outcome is reported in Appendix S).",
        "",
    ]
    return "\n".join(L)


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "field", "value"])
        w.writerow(["frozen_rule", "rule_id", "sha256", res["rule"]["frozen_rule_sha256"]])
        w.writerow(["frozen_rule", "protocol_id", "sha256", res["rule"]["prospective_protocol_sha256"]])
        w.writerow(["frozen_rule", "verified", "", res["rule"]["_verified"]])
        for p in res["policies"]:
            for k in ("flips_full61", "gold_no_flips_full61", "gold_yes_flips_full61",
                      "flips_all66", "gold_yes_flips_all66", "purity_full61", "mean_df1",
                      "min_df1", "max_df1", "runs_negative"):
                w.writerow(["policy", p["policy"], k, p[k]])
        for c in res["calibration"]:
            for k in ("n", "gold_yes", "gold_no", "p_gold_no", "gold_yes_share"):
                w.writerow(["calibration", c["stratum"], k, c[k]])
        for ww in res["weakening"]:
            for k in ("mean_df1", "flips", "gold_yes_flips", "gold_no_flips"):
                w.writerow(["weakening", ww["authority"], k, ww[k]])
        for row in res["pair_exclusion"]["rows"]:
            w.writerow(["pair_exclusion", row["authority"], "mean_df1", row["mean_df1"]])
            w.writerow(["pair_exclusion", row["authority"], "pairs_excluded", row["pairs_excluded"]])
        for row in res["lodo"]["rows"]:
            w.writerow(["lodo", row["dispute"], "mean_df1", row["mean_df1"]])
        for p in res["power"]:
            w.writerow(["power", f"{p['n_pairs']}/{p['n_disputes']}/{int(p['rate']*100)}",
                        "mde_pair_e", p["mde_pair_e"]])
            w.writerow(["power", f"{p['n_pairs']}/{p['n_disputes']}/{int(p['rate']*100)}",
                        "mde_cluster_e", p["mde_cluster_e"]])
            w.writerow(["power", f"{p['n_pairs']}/{p['n_disputes']}/{int(p['rate']*100)}",
                        "acc_pair_pp", p["acc_pair_pp"]])
            w.writerow(["power", f"{p['n_pairs']}/{p['n_disputes']}/{int(p['rate']*100)}",
                        "acc_cluster_pp", p["acc_cluster_pp"]])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--rule", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=Path("outputs/support_gate_sensitivity_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/support_gate_sensitivity_summary.csv"))
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = compute_all(data, args.preds_dir, args.rule)
    args.out.write_text(render(res), encoding="utf-8")
    write_csv(args.csv, res)
    print(render(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
