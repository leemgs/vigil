#!/usr/bin/env python3
"""Mechanism decomposition of the failed pre-registered support-gate test (offline).

The frozen support gate (VIGIL-SUPPORT-GATE-v1) abstains a YES answer when its
non-empty cited support contains no OPEN authority.  On the prospective single
look it missed all four acceptance criteria (mean dF1 -0.0943; gold-YES false
abstention 43/168 = 25.60%).  This script decomposes WHY, using only the frozen
prospective files and the stored predictions:

  1. Flip inventory by system (vigil_full, gate_only, gate_only_matched,
     vigil_no_gate; seed 0): base/gated F1, flips, gold-YES vs gold-NO flips.
  2. Mechanism taxonomy: status composition of cited support, cited authority
     counts, distinct pairs, split (calibration/heldout), whether the pair has
     an open authority, and the treatment notes of the cited narrowed
     authorities.
  3. Discrimination check: gold-NO purity of prospective flips (Wilson 95% CI)
     against the in-sample primary purity 258/258; hypergeometric comparison of
     the 24 flip pairs' gold labels against the 42/100 base rate; gold-YES rate
     among pairs containing a narrowed authority.
  4. Counterfactual rule predicates (POST HOC, exploratory, NOT pre-registered):
       - frozen VIGIL-SUPPORT-GATE-v1: open required in cited support
       - open_or_narrowed: cited support must contain an open OR narrowed authority
       - pair_no_open: fire only when the PAIR has no open authority anywhere
     Each is scored with the pre-registered endpoints (mean dF1, dispute-cluster
     bootstrap 95% CI over the 28 disputes, dispute sign-flip p with D,
     gold-YES abstention rate, calibration-split gold-YES flips) and compared
     with the same predicates evaluated post hoc on the 66 stored primary runs.
     The pre-registered verdict is NOT changed by these post hoc variants.
  5. Reading.

Usage
  python scripts/analyze_prospective_mechanism.py \\
      --data data/prospective/plre_prospective_candidates.jsonl \\
      --preds-dir outputs/prospective/qwen2.5-7b-instruct-prospective \\
      --primary-data data/plre_test_100.confirmed.jsonl \\
      --primary-preds-dir outputs \\
      --out outputs/prospective_mechanism_summary.md \\
      --csv outputs/prospective_mechanism_summary.csv \\
      --json outputs/prospective_mechanism_summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

import analyze_prospective_gate as apg
import analyze_validity_algebra as ava

SYSTEMS = ["vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate"]
SEED = 0
BOOT_SEED = 20261223
N_BOOT = 10000


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def hypergeom_upper(N: int, K: int, n: int, x: int) -> float:
    """One-sided P(X >= x) for a hypergeometric draw."""
    lo = max(0, n - (N - K))
    hi = min(n, K)
    if x <= lo:
        return 1.0
    return sum(math.comb(K, k) * math.comb(N - K, n - k) for k in range(x, hi + 1)) / math.comb(N, n)


def fire_rule(rule: str, pair: dict, row: dict) -> bool:
    if str(row.get("pred", "")).upper() != "YES":
        return False
    cited = [str(d) for d in (row.get("supporting_doc_ids") or [])]
    if not cited:
        return False
    sm = {p["doc_id"]: p["validity_status"] for p in pair["passages"]}
    if any(d not in sm for d in cited):
        return False
    if any(sm[d] == "open" for d in cited):
        return False
    if rule == "frozen":
        return True
    if rule == "open_or_narrowed":
        return not any(sm[d] in ("open", "narrowed") for d in cited)
    if rule == "pair_no_open":
        return not any(s == "open" for s in sm.values())
    raise ValueError(rule)


def evaluate_prospective(pairs: dict, runs: list[tuple[str, dict[str, dict]]], rule: str) -> dict:
    dispute_ids = sorted({p["dispute_id"] for p in pairs.values()})
    disp_pids = {d: [pid for pid in pairs if pairs[pid]["dispute_id"] == d] for d in dispute_ids}
    run_outcomes = []
    run_rows = []
    pair_delta: dict[str, list[int]] = defaultdict(list)
    flip_events = []
    for system, rows in runs:
        base, gated = [], []
        outcomes = {}
        gy_total = gy_flip = gn_flip = cal_gy_flip = 0
        for pid, pair in pairs.items():
            if pid not in rows:
                continue
            row = rows[pid]
            base_pred = str(row.get("pred", "")).upper()
            flipped = fire_rule(rule, pair, row)
            gated_pred = "NO" if flipped else base_pred
            base.append((pair, base_pred))
            gated.append((pair, gated_pred))
            outcomes[pid] = (pair["gold"], base_pred, gated_pred)
            pair_delta[pid].append(int(gated_pred == pair["gold"]) - int(base_pred == pair["gold"]))
            if flipped:
                flip_events.append((system, pid, pair["gold"], pair.get("prospective_split")))
                if pair["gold"] == "YES":
                    gy_flip += 1
                    if pair.get("prospective_split") == "calibration":
                        cal_gy_flip += 1
                else:
                    gn_flip += 1
            if pair["gold"] == "YES":
                gy_total += 1
        b, g = apg.prf(base), apg.prf(gated)
        run_outcomes.append(outcomes)
        run_rows.append({"system": system, "base_F1": round(b["F1"], 4), "gated_F1": round(g["F1"], 4),
                         "dF1": round(g["F1"] - b["F1"], 4), "flips": gy_flip + gn_flip,
                         "gold_yes_flips": gy_flip, "gold_no_flips": gn_flip, "gold_yes": gy_total,
                         "gold_yes_false_abstention_rate": round(gy_flip / gy_total, 4) if gy_total else 0.0,
                         "calibration_gold_yes_flips": cal_gy_flip})
    n_runs = len(run_rows)
    mean_dF1 = sum(r["dF1"] for r in run_rows) / n_runs
    total_gy = sum(r["gold_yes"] for r in run_rows)
    total_gy_flip = sum(r["gold_yes_flips"] for r in run_rows)
    gy_far = total_gy_flip / total_gy if total_gy else 0.0
    cal_gy_flips = sum(r["calibration_gold_yes_flips"] for r in run_rows)

    dispute_d = {d: sum(sum(pair_delta[pid]) for pid in disp_pids[d]) for d in dispute_ids}
    informative = [d for d in dispute_ids if dispute_d[d] != 0]
    p_sign, p_method = apg.signflip_p([dispute_d[d] for d in informative])

    rng = random.Random(BOOT_SEED)
    boots = []
    for _ in range(N_BOOT):
        sel = []
        for d in (rng.choice(dispute_ids) for _ in dispute_ids):
            sel.extend(disp_pids[d])
        dfs = []
        for outcomes in run_outcomes:
            tp_b = fp_b = fn_b = tp_g = fp_g = fn_g = 0
            for pid in sel:
                gold, base_pred, gated_pred = outcomes[pid]
                if gold == "YES":
                    tp_b += base_pred == "YES"
                    fn_b += base_pred != "YES"
                    tp_g += gated_pred == "YES"
                    fn_g += gated_pred != "YES"
                else:
                    fp_b += base_pred == "YES"
                    fp_g += gated_pred == "YES"
            dfs.append(apg.f1_counts(tp_g, fp_g, fn_g) - apg.f1_counts(tp_b, fp_b, fn_b))
        boots.append(sum(dfs) / len(dfs))
    ci_lo, ci_hi = apg.percentile(boots, 0.025), apg.percentile(boots, 0.975)
    criteria = {
        "cluster_ci_lower_gt_0": ci_lo > 0,
        "signflip_p_lt_0.05_with_D_ge_8": (p_sign < 0.05 and len(informative) >= 8),
        "gold_yes_false_abstention_le_2pct": gy_far <= 0.02,
        "calibration_split_zero_gold_yes_false_abstention": cal_gy_flips == 0,
    }
    return {
        "rule": rule,
        "runs": run_rows,
        "mean_dF1": round(mean_dF1, 4),
        "dispute_cluster_95ci": [round(ci_lo, 4), round(ci_hi, 4)],
        "dispute_signflip_p": p_sign, "signflip_method": p_method,
        "informative_disputes": len(informative),
        "flips": sum(r["flips"] for r in run_rows),
        "gold_yes_flips": total_gy_flip, "gold_no_flips": sum(r["gold_no_flips"] for r in run_rows),
        "gold_yes_total": total_gy,
        "gold_yes_false_abstention_rate": round(gy_far, 4),
        "calibration_gold_yes_flips": cal_gy_flips,
        "criteria": criteria,
        "criteria_met": int(sum(criteria.values())),
        "flip_events": flip_events,
    }


def primary_reference(pairs: dict, preds_dir: Path, rule: str) -> dict:
    runs = ava.load_all_runs(preds_dir)
    diffs_full, diffs_all = [], []
    flips = gy = gn = 0
    for run in runs:
        base, gated = [], []
        for pid, row in run["rows"].items():
            if pid not in pairs:
                continue
            pair = pairs[pid]
            flipped = fire_rule(rule, pair, row)
            base_pred = str(row.get("pred", "")).upper()
            gated_pred = "NO" if flipped else base_pred
            base.append((pair, base_pred))
            gated.append((pair, gated_pred))
            if flipped:
                flips += 1
                if pair["gold"] == "YES":
                    gy += 1
                else:
                    gn += 1
        d = apg.prf(gated)["F1"] - apg.prf(base)["F1"]
        diffs_all.append(d)
        if len(run["rows"]) == 100:
            diffs_full.append(d)
    return {"rule": rule, "n_runs": len(runs), "n_full_runs": len(diffs_full),
            "mean_dF1_full_runs": round(sum(diffs_full) / len(diffs_full), 4) if diffs_full else None,
            "mean_dF1_all_runs": round(sum(diffs_all) / len(diffs_all), 4) if diffs_all else None,
            "flips": flips, "gold_yes_flips": gy, "gold_no_flips": gn}


def compute(pdata: list[dict], preds_dir: Path, primary_data: list[dict], primary_preds_dir: Path) -> dict:
    pairs = {r["pair_id"]: r for r in pdata}
    runs = []
    for system in SYSTEMS:
        p = preds_dir / f"preds_{system}_seed{SEED}.jsonl"
        if p.exists():
            runs.append((system, {r["pair_id"]: r for r in apg.load_jsonl(p)}))

    # --- frozen evaluation via the canonical script functions (cross-check) ---
    frozen = evaluate_prospective(pairs, runs, "frozen")
    variants = {rule: evaluate_prospective(pairs, runs, rule)
                for rule in ("frozen", "open_or_narrowed", "pair_no_open")}

    # --- mechanism inventory on the frozen rule ---
    status_comp = Counter()
    auth_counts = Counter()
    flip_pair_events = Counter()
    pair_gold_auth = defaultdict(lambda: {"gold": None, "split": None, "authorities": Counter()})
    for system, pid, gold, split in frozen["flip_events"]:
        row = next(r for s, rows in runs if s == system for r in [rows[pid]])
        sm = {p["doc_id"]: p["validity_status"] for p in pairs[pid]["passages"]}
        cited = [str(d) for d in (row.get("supporting_doc_ids") or [])]
        status_comp[tuple(sorted(set(sm[d] for d in cited if d in sm)))] += 1
        for d in cited:
            if d in sm:
                auth_counts[d] += 1
        flip_pair_events[pid] += 1
        pair_gold_auth[pid]["gold"] = gold
        pair_gold_auth[pid]["split"] = split
        for d in cited:
            if d in sm:
                pair_gold_auth[pid]["authorities"][d] += 1

    # treatment notes of the authorities cited in flips
    auth_info = {}
    for d in auth_counts:
        for r in pdata:
            hit = next((p for p in r["passages"] if p["doc_id"] == d), None)
            if hit:
                auth_info[d] = {"case_name": hit.get("case_name"), "decision_date": hit.get("decision_date"),
                                "validity_status": hit.get("validity_status"),
                                "treatment_note": hit.get("treatment_note"),
                                "pairs_containing": sum(1 for x in pdata if any(p["doc_id"] == d for p in x["passages"])),
                                "gold_yes_pairs_containing": sum(1 for x in pdata
                                                                 if any(p["doc_id"] == d for p in x["passages"])
                                                                 and x["gold"] == "YES")}
                break

    # gold-YES flip pairs: does the pair still list an open authority?
    gy_pairs = sorted({pid for pid, v in pair_gold_auth.items() if v["gold"] == "YES"})
    gy_pairs_with_open = sum(1 for pid in gy_pairs
                             if any(p["validity_status"] == "open" for p in pairs[pid]["passages"]))
    flip_pairs = sorted(pair_gold_auth)
    flip_pairs_gy = sum(1 for pid in flip_pairs if pairs[pid]["gold"] == "YES")

    # --- discrimination checks ---
    N = len(pdata)
    K = sum(1 for r in pdata if r["gold"] == "YES")
    n_flip_pairs = len(flip_pairs)
    p_hyper_flip = min(1.0, 2.0 * hypergeom_upper(N, K, n_flip_pairs, flip_pairs_gy))
    narrow_pairs = [r["pair_id"] for r in pdata if any(p["validity_status"] == "narrowed" for p in r["passages"])]
    narrow_yes = sum(1 for pid in narrow_pairs if pairs[pid]["gold"] == "YES")
    p_hyper_narrow = min(1.0, 2.0 * hypergeom_upper(N, K, len(narrow_pairs), narrow_yes))
    gn = frozen["gold_no_flips"]
    purity = gn / frozen["flips"] if frozen["flips"] else 0.0
    pur_lo, pur_hi = wilson(gn, frozen["flips"])

    # per-pair flip table
    pair_rows = []
    for pid in flip_pairs:
        r = pairs[pid]
        auths = pair_gold_auth[pid]["authorities"]
        pair_rows.append({
            "pair_id": pid, "gold": r["gold"], "split": pair_gold_auth[pid]["split"],
            "dispute_id": r["dispute_id"], "flip_events": flip_pair_events[pid],
            "cited_authorities": sorted(auths),
            "n_open_passages": sum(1 for p in r["passages"] if p["validity_status"] == "open"),
            "n_narrowed_passages": sum(1 for p in r["passages"] if p["validity_status"] == "narrowed"),
        })

    # --- primary reference on the 66 stored runs ---
    ppairs = {r["pair_id"]: r for r in primary_data}
    primary_ref = {rule: primary_reference(ppairs, primary_preds_dir, rule)
                   for rule in ("frozen", "open_or_narrowed", "pair_no_open")}

    return {
        "analysis": "prospective_support_gate_failure_mechanism",
        "note": ("Post hoc mechanism decomposition of the failed pre-registered prospective test "
                 "(VIGIL-SUPPORT-GATE-PROSPECTIVE-v1). The pre-registered verdict is unchanged; the "
                 "rule variants in section 4 are exploratory post hoc and are not a re-test."),
        "prospective_set": {"pairs": N, "gold_yes": K, "disputes": len({r['dispute_id'] for r in pdata})},
        "frozen_summary_check": {
            "mean_dF1": frozen["mean_dF1"], "ci": frozen["dispute_cluster_95ci"],
            "gold_yes_false_abstention_rate": frozen["gold_yes_false_abstention_rate"],
            "gold_yes_flips": frozen["gold_yes_flips"], "gold_no_flips": frozen["gold_no_flips"],
        },
        "flip_inventory": {
            "status_composition": {str(k): v for k, v in status_comp.items()},
            "authority_counts": dict(auth_counts),
            "distinct_pairs": n_flip_pairs,
            "distinct_pairs_gold_yes": flip_pairs_gy,
            "distinct_pairs_gold_no": n_flip_pairs - flip_pairs_gy,
            "gold_yes_flip_pairs_with_an_open_passage": gy_pairs_with_open,
            "gold_yes_flip_pairs_total": len(gy_pairs),
            "authorities": auth_info,
            "pairs": pair_rows,
        },
        "discrimination": {
            "flip_event_gold_no_purity": round(purity, 4),
            "flip_event_gold_no_purity_wilson95": [round(pur_lo, 4), round(pur_hi, 4)],
            "primary_in_sample_purity": "258/258 = 1.000",
            "hypergeom_flip_pairs_gold_yes": {"observed": flip_pairs_gy, "n_flip_pairs": n_flip_pairs,
                                              "base_yes": K, "N": N, "two_sided_p": round(p_hyper_flip, 4)},
            "narrowed_pairs": {"n": len(narrow_pairs), "gold_yes": narrow_yes,
                               "yes_rate": round(narrow_yes / len(narrow_pairs), 4) if narrow_pairs else None,
                               "base_yes_rate": round(K / N, 4), "two_sided_p": round(p_hyper_narrow, 4)},
        },
        "rule_variants_prospective": {k: {kk: vv for kk, vv in v.items() if kk != "flip_events"}
                                      for k, v in variants.items()},
        "rule_variants_primary_reference": primary_ref,
    }


def render_md(res: dict) -> str:
    L = ["# Why the pre-registered support-gate test failed: mechanism decomposition (offline)", ""]
    L.append("Post hoc analysis of the frozen prospective single-look files. The pre-registered verdict "
             "(all four criteria missed) is unchanged; the rule variants in section 4 are exploratory.")
    L.append("")
    fz = res["frozen_summary_check"]
    L.append("## 1. Frozen VIGIL-SUPPORT-GATE-v1 on the prospective set (100 pairs, 28 disputes, 4 runs)")
    L.append("")
    L.append(f"- mean dF1 {fz['mean_dF1']:+.4f} (dispute-cluster 95% CI [{fz['ci'][0]:+.4f}, {fz['ci'][1]:+.4f}])")
    L.append(f"- flips {fz['gold_yes_flips'] + fz['gold_no_flips']}: gold-YES {fz['gold_yes_flips']}, gold-NO {fz['gold_no_flips']}; "
             f"gold-YES false abstention {fz['gold_yes_flips']}/{res['rule_variants_prospective']['frozen']['gold_yes_total']} = "
             f"{fz['gold_yes_false_abstention_rate']*100:.2f}%")
    L.append("")
    L.append("| System | base F1 | gated F1 | dF1 | flips | gold-YES flips | gold-NO flips | gold-YES abstention |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in res["rule_variants_prospective"]["frozen"]["runs"]:
        L.append(f"| {r['system']} | {r['base_F1']:.4f} | {r['gated_F1']:.4f} | {r['dF1']:+.4f} | {r['flips']} | "
                 f"{r['gold_yes_flips']} | {r['gold_no_flips']} | {r['gold_yes_false_abstention_rate']*100:.2f}% |")
    L.append("")
    inv = res["flip_inventory"]
    L.append("## 2. Mechanism inventory")
    L.append("")
    L.append(f"- Cited-status composition of all 81 flip events: {inv['status_composition']} -- every flip is narrowed-only.")
    L.append(f"- Distinct flipped pairs: {inv['distinct_pairs']} ({inv['distinct_pairs_gold_yes']} gold-YES / "
             f"{inv['distinct_pairs_gold_no']} gold-NO); {inv['gold_yes_flip_pairs_with_an_open_passage']}/"
             f"{inv['gold_yes_flip_pairs_total']} gold-YES flip pairs still list at least one open authority.")
    L.append("")
    L.append("Cited narrowed authorities (status = narrowed, i.e. partially limited but claims survive):")
    L.append("")
    L.append("| Authority | Case | Decision date | Status | Flip events | Pairs containing | gold-YES pairs containing | Treatment note |")
    L.append("|---|---|---|---|---:|---:|---:|---|")
    for d, info in sorted(inv["authorities"].items(), key=lambda kv: -inv["authority_counts"][kv[0]]):
        L.append(f"| `{d}` | {info['case_name']} | {info['decision_date']} | {info['validity_status']} | "
                 f"{inv['authority_counts'][d]} | {info['pairs_containing']} | {info['gold_yes_pairs_containing']} | "
                 f"{info['treatment_note']} |")
    L.append("")
    L.append("Flip pairs:")
    L.append("")
    L.append("| Pair | Gold | Split | Flip events | Cited narrowed authority(ies) | open passages | narrowed passages |")
    L.append("|---|---|---|---:|---|---:|---:|")
    for r in inv["pairs"]:
        L.append(f"| {r['pair_id']} | {r['gold']} | {r['split']} | {r['flip_events']} | "
                 f"{', '.join(r['cited_authorities'])} | {r['n_open_passages']} | {r['n_narrowed_passages']} |")
    L.append("")
    disc = res["discrimination"]
    L.append("## 3. Discrimination check")
    L.append("")
    L.append(f"- Prospective flip-event gold-NO purity: {disc['flip_event_gold_no_purity']:.4f} "
             f"(Wilson 95% CI [{disc['flip_event_gold_no_purity_wilson95'][0]:.4f}, {disc['flip_event_gold_no_purity_wilson95'][1]:.4f}]) "
             f"against the primary in-sample purity {disc['primary_in_sample_purity']}.")
    hp = disc["hypergeom_flip_pairs_gold_yes"]
    L.append(f"- The {hp['n_flip_pairs']} flip pairs are {hp['observed']} gold-YES / {hp['n_flip_pairs']-hp['observed']} gold-NO "
             f"against a {hp['base_yes']}/{hp['N']} base rate (two-sided hypergeometric p = {hp['two_sided_p']}).")
    np_ = disc["narrowed_pairs"]
    L.append(f"- Pairs containing a narrowed authority: {np_['n_pairs'] if 'n_pairs' in np_ else np_['n']} pairs, "
             f"gold-YES {np_['gold_yes']} ({np_['yes_rate']*100:.1f}% vs base {np_['base_yes_rate']*100:.1f}%; "
             f"two-sided hypergeometric p = {np_['two_sided_p']}).")
    L.append("")
    L.append("## 4. Counterfactual rule predicates (POST HOC, exploratory; not a re-test)")
    L.append("")
    L.append("| Rule | flips | gold-YES flips | gold-NO flips | mean dF1 | 95% CI | sign-flip p (D) | gold-YES abstention | calibration gold-YES flips | criteria met |")
    L.append("|---|---:|---:|---:|---:|---|---:|---:|---:|---:|")
    for k in ("frozen", "open_or_narrowed", "pair_no_open"):
        v = res["rule_variants_prospective"][k]
        L.append(f"| {k} | {v['flips']} | {v['gold_yes_flips']} | {v['gold_no_flips']} | {v['mean_dF1']:+.4f} | "
                 f"[{v['dispute_cluster_95ci'][0]:+.4f}, {v['dispute_cluster_95ci'][1]:+.4f}] | "
                 f"{v['dispute_signflip_p']:.4f} (D={v['informative_disputes']}) | "
                 f"{v['gold_yes_false_abstention_rate']*100:.2f}% | {v['calibration_gold_yes_flips']} | "
                 f"{v['criteria_met']}/4 |")
    L.append("")
    L.append("Same predicates evaluated post hoc on the 66 stored primary runs (61 full + 5 partial):")
    L.append("")
    L.append("| Rule | full-run mean dF1 | all-run mean dF1 | flips | gold-YES flips | gold-NO flips |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for k in ("frozen", "open_or_narrowed", "pair_no_open"):
        v = res["rule_variants_primary_reference"][k]
        L.append(f"| {k} | {v['mean_dF1_full_runs']:+.4f} | {v['mean_dF1_all_runs']:+.4f} | {v['flips']} | "
                 f"{v['gold_yes_flips']} | {v['gold_no_flips']} |")
    L.append("")
    L.append("## 5. Reading")
    L.append("")
    L.append("- Mechanism: the frozen rule requires an OPEN cited authority. On the prospective corpus every one of the "
             "81 abstentions cites only a NARROWED authority, and the four cited narrowed authorities are partial-dismissal "
             "decisions whose core exposure claims survived (e.g. In re Google Generative AI: direct claims proceed as to "
             "the core models, dismissed only as to ten models and Alphabet). The proposed gold labels treat these as "
             "supporting exposure, so the strict-open rule abstains legitimate gold-YES answers.")
    L.append("- Discrimination: narrowed-only citation does not separate gold-NO from gold-YES prospectively (purity "
             f"{disc['flip_event_gold_no_purity']*100:.1f}% vs 100% in sample; flip pairs {hp['observed']}/{hp['n_flip_pairs']} gold-YES vs a "
             f"{hp['base_yes']}/{hp['N']} base rate). Relaxing the predicate to `open or narrowed` gives 0 flips and dF1 0 "
             "(passes the abstention criteria but cannot show a gain); the pair-level existence guard (`fire only if the "
             "pair has no open authority`) gives 10 gold-NO flips, 0 gold-YES abstentions and +0.0169 dF1 (CI includes 0, D<8).")
    L.append("- Consequence: the prospective failure is a rule-specification mismatch (status semantics: narrowed != "
             "non-support), not a calibration issue. The pre-registered verdict stands; any refined rule needs a new "
             "pre-registered evaluation.")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "value"])
        for k, v in res["frozen_summary_check"].items():
            w.writerow(["frozen_check", k, json.dumps(v)])
        for k, v in res["flip_inventory"]["authority_counts"].items():
            w.writerow(["flip_authority", k, v])
        for r in res["flip_inventory"]["pairs"]:
            w.writerow(["flip_pair", r["pair_id"], json.dumps(r)])
        for k, v in res["discrimination"].items():
            w.writerow(["discrimination", k, json.dumps(v)])
        for rule, v in res["rule_variants_prospective"].items():
            w.writerow(["rule_prospective", rule, json.dumps({kk: vv for kk, vv in v.items() if kk != "runs"})])
        for rule, v in res["rule_variants_primary_reference"].items():
            w.writerow(["rule_primary", rule, json.dumps(v)])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/prospective/plre_prospective_candidates.jsonl"))
    ap.add_argument("--preds-dir", type=Path,
                    default=Path("outputs/prospective/qwen2.5-7b-instruct-prospective"))
    ap.add_argument("--primary-data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--primary-preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--out", type=Path, default=Path("outputs/prospective_mechanism_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/prospective_mechanism_summary.csv"))
    ap.add_argument("--json", type=Path, default=Path("outputs/prospective_mechanism_summary.json"))
    args = ap.parse_args()
    pdata = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    primary = [json.loads(l) for l in args.primary_data.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = compute(pdata, args.preds_dir, primary, args.primary_preds_dir)
    args.json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.csv, res)
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
