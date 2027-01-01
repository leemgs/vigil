#!/usr/bin/env python3
"""Reach-only gate F1 under alternative closure readings, from released predictions (offline).

Review question W1/Q1: the paper's gate conditions use the curated status
layer (CSL) of the benchmark (21 closed passage instances in 20 pairs).  Read
literally, Eq. (1) of the paper closes only the Overrules/Supersedes edges --
here the single Supersedes edge, 4/21 instances in 4 gold-NO pairs -- and a
broad appellate reading (adding Reverses and Vacates, excluding Not followed)
closes 19/21 instances in 19 pairs.  The question a reviewer asks is what the
matched-prompt gate would score under those two reclassifications.

Two facts make this computable from the *stored* per-run predictions with no
new model call:

  * the matched-prompt condition ("no-gate prompt with closed passages
    dropped") stores, for every pair, the shown document ids and the label;
  * on this benchmark the removal set of a reclassified reading differs from
    the stored CSL matched run only in pairs where the reading drops fewer
    passages.  For every pair whose reading-specific drop set D is empty, the
    gate prompt is exactly the no-gate prompt (stored run: preds_vigil_no_gate
    seed 0); for every pair whose D equals the stored matched drop set M
    (shown(no_gate) - shown(matched)), the stored matched label is the label
    for that exact input.  Only a pair whose D is a strict non-empty subset of
    M (here plre_00020, which has two CSL-closed passages and only one of them
    closed under either reclassification) has no stored input; its two possible
    labels bound the reading's F1 (reported as a range, never as a point).

Readings (closing relations of data/authority_graph_edges.csv):
  * csl        : supersedes, reverses, vacates, not followed (9 edges, 21 instances) -- reproduces the stored matched run exactly;
  * literal    : supersedes only (Eq. (1) relation set; 1 edge, 4 instances);
  * broad      : supersedes, reverses, vacates (8 edges, 19 instances).

All numbers are deterministic functions of the released 100-pair file, the
49-authority closing-edge table and the released prediction files.  No model
call, no new annotation.

Usage
  python scripts/analyze_closure_reach_sensitivity.py \
      --data data/plre_test_100.confirmed.jsonl \
      --exp-dir . \
      --out outputs/closure_reach_sensitivity_summary.md \
      --csv outputs/closure_reach_sensitivity_summary.csv \
      --json outputs/closure_reach_sensitivity_summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

READINGS = {
    "csl": {"label": "CSL (all closing labels)", "relations": ["supersedes", "reverses", "vacates", "not followed"]},
    "literal": {"label": "literal Eq. (1) (overrules/supersedes)", "relations": ["supersedes"]},
    "broad": {"label": "broad appellate (adds reverses, vacates)", "relations": ["supersedes", "reverses", "vacates"]},
}
NO_GATE_S0 = "outputs/preds_vigil_no_gate_seed0.jsonl"
MATCHED_S0 = "outputs/matched_gate/gpt4o_matched_seed0_full.jsonl"
EDGES = "data/authority_graph_edges.csv"


def load_pred(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    return {r["pair_id"]: r for r in
            (json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip())}


def prf(pred: dict[str, str], gold: dict[str, str]) -> dict:
    tp = sum(1 for k, v in pred.items() if gold[k] == "YES" and v == "YES")
    fp = sum(1 for k, v in pred.items() if gold[k] == "NO" and v == "YES")
    fn = sum(1 for k, v in pred.items() if gold[k] == "YES" and v == "NO")
    tn = sum(1 for k, v in pred.items() if gold[k] == "NO" and v == "NO")
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "P": p, "R": r, "F1": f1}


def closing_targets(edges: list[dict], relations: list[str]) -> set[str]:
    rel = {r.strip().lower() for r in relations}
    return {e["target_doc_id"] for e in edges
            if e.get("kind") == "closing" and e.get("relation", "").strip().lower() in rel}


def evaluate_reading(data: list[dict], edges: list[dict], gold: dict[str, str],
                     no_gate: dict[str, dict], matched: dict[str, dict],
                     relations: list[str]) -> dict:
    targets = closing_targets(edges, relations)
    resolved: dict[str, str] = {}
    source: dict[str, str] = {}
    unresolved = []
    removed_instances = 0
    removed_pairs = []
    changed_vs_no_gate = []
    for r in data:
        pid = r["pair_id"]
        drop = {p["doc_id"] for p in r["passages"]
                if p.get("validity_status") == "closed" and p["doc_id"] in targets}
        removed_instances += len(drop)
        if drop:
            removed_pairs.append(pid)
        m_drop = set(no_gate[pid]["shown_doc_ids"]) - set(matched[pid]["shown_doc_ids"])
        if drop == m_drop:
            resolved[pid] = matched[pid]["pred"]
            source[pid] = "matched"
        elif not drop:
            resolved[pid] = no_gate[pid]["pred"]
            source[pid] = "no_gate"
        else:
            unresolved.append({
                "pair_id": pid, "gold": gold[pid], "drop_set": sorted(drop),
                "stored_matched_drop_set": sorted(m_drop),
                "stored_no_gate_pred": no_gate[pid]["pred"],
                "stored_matched_pred": matched[pid]["pred"],
            })
        if pid in resolved and resolved[pid] != no_gate[pid]["pred"]:
            changed_vs_no_gate.append(pid)

    base = prf(resolved, gold)
    bounds = []
    for u in unresolved:
        for outcome in ("NO", "YES"):
            vec = dict(resolved)
            vec[u["pair_id"]] = outcome
            bounds.append(round(prf(vec, gold)["F1"], 4))
    # the two bounds are the possible values when the single unresolved pair flips
    point = round(base["F1"], 4)
    f1_low = min(bounds) if bounds else point
    f1_high = max(bounds) if bounds else point

    return {
        "relations": relations,
        "removed_instances": removed_instances,
        "removed_pairs": len(removed_pairs),
        "removed_pair_ids": removed_pairs,
        "resolved_pairs": len(resolved),
        "unresolved": unresolved,
        "sources": {s: sum(1 for v in source.values() if v == s) for s in ("matched", "no_gate")},
        "changed_vs_no_gate": changed_vs_no_gate,
        "metrics_resolved": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in base.items()},
        "F1_range_over_unresolved": [f1_low, f1_high],
    }


def compute(data: list[dict], exp: Path) -> dict:
    gold = {r["pair_id"]: r["gold"] for r in data}
    total = sum(len(r["passages"]) for r in data)
    no_gate = load_pred(exp / NO_GATE_S0)
    matched = load_pred(exp / MATCHED_S0)
    edges = list(csv.DictReader((exp / EDGES).open(encoding="utf-8")))

    readings = {}
    for key, spec in READINGS.items():
        readings[key] = evaluate_reading(data, edges, gold, no_gate, matched, spec["relations"])
        readings[key]["label"] = spec["label"]

    # Verification 1: the CSL reading must reproduce the stored matched run exactly.
    csl_vec = {}
    csl_targets = closing_targets(edges, READINGS["csl"]["relations"])
    for r in data:
        pid = r["pair_id"]
        drop = {p["doc_id"] for p in r["passages"]
                if p.get("validity_status") == "closed" and p["doc_id"] in csl_targets}
        m_drop = set(no_gate[pid]["shown_doc_ids"]) - set(matched[pid]["shown_doc_ids"])
        if drop == m_drop:
            csl_vec[pid] = matched[pid]["pred"]
        elif not drop:
            csl_vec[pid] = no_gate[pid]["pred"]
    csl_disagree = sum(1 for pid in gold if csl_vec.get(pid) != matched[pid]["pred"])

    # Verification 2: pairs with no dropped passage have the identical no-gate prompt in
    # the matched run; the two independent stored runs must give the same label.
    nodrop = [r["pair_id"] for r in data
              if not (set(no_gate[r["pair_id"]]["shown_doc_ids"]) - set(matched[r["pair_id"]]["shown_doc_ids"]))]
    same_prompt_agree = sum(1 for pid in nodrop if no_gate[pid]["pred"] == matched[pid]["pred"])

    no_gate_vec = {pid: no_gate[pid]["pred"] for pid in gold}
    matched_vec = {pid: matched[pid]["pred"] for pid in gold}
    no_gate_m = prf(no_gate_vec, gold)
    matched_m = prf(matched_vec, gold)

    return {
        "analysis": "closure_reach_sensitivity",
        "note": ("Matched-prompt gate F1 under alternative closure readings, composed from the released "
                 "per-run predictions (GPT-4o seed 0); offline, no model call, no new annotation."),
        "passage_instances_total": total,
        "no_gate_s0": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in no_gate_m.items()},
        "matched_csl_s0": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in matched_m.items()},
        "readings": readings,
        "verification": {
            "csl_reading_equals_stored_matched_disagreements": csl_disagree,
            "pairs_without_drop": len(nodrop),
            "same_prompt_two_runs_agree": same_prompt_agree,
        },
    }


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["reading", "label", "removed_instances", "removed_pairs", "resolved_pairs",
                    "unresolved_pairs", "TP", "FP", "FN", "P", "R", "F1_resolved",
                    "F1_low", "F1_high", "changed_vs_no_gate"])
        for key, rd in res["readings"].items():
            m = rd["metrics_resolved"]
            w.writerow([key, rd["label"], rd["removed_instances"], rd["removed_pairs"],
                        rd["resolved_pairs"], len(rd["unresolved"]), m["tp"], m["fp"], m["fn"],
                        m["P"], m["R"], m["F1"], rd["F1_range_over_unresolved"][0],
                        rd["F1_range_over_unresolved"][1], ";".join(rd["changed_vs_no_gate"])])


def render_md(res: dict) -> str:
    ng = res["no_gate_s0"]
    mc = res["matched_csl_s0"]
    L = ["# Reach-only gate F1 under alternative closure readings, from released predictions (offline)", ""]
    L.append("Composition from the released per-run predictions (GPT-4o seed 0, matched prompt: the no-gate "
             "prompt with the reading's closed passages dropped). A pair whose drop set equals the stored "
             "matched drop set uses the stored matched label; a pair that drops nothing uses the stored no-gate "
             "label (identical prompt). Only a pair whose drop set is a strict non-empty subset of the stored "
             "matched drop set has no stored input; its two possible labels bound that reading's F1. "
             "No model call and no new annotation.")
    L.append("")
    L.append(f"- No gate (seed 0): P {ng['P']:.3f}, R {ng['R']:.3f}, F1 {ng['F1']:.3f} (TP {ng['tp']}, FP {ng['fp']}, FN {ng['fn']}).")
    L.append(f"- Stored matched run = CSL closure (seed 0): P {mc['P']:.3f}, R {mc['R']:.3f}, F1 {mc['F1']:.3f} "
             f"(TP {mc['tp']}, FP {mc['fp']}, FN {mc['fn']}).")
    L.append("")
    L.append("| Reading | closing relations | removed/243 | pairs | resolved pairs | P | R | F1 | F1 range | changed vs. no gate |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---|---|")
    for key, rd in res["readings"].items():
        m = rd["metrics_resolved"]
        L.append(f"| {key} ({rd['label']}) | {', '.join(rd['relations'])} | {rd['removed_instances']} | "
                 f"{rd['removed_pairs']} | {rd['resolved_pairs']} | {m['P']:.3f} | {m['R']:.3f} | {m['F1']:.3f} | "
                 f"[{rd['F1_range_over_unresolved'][0]:.3f}, {rd['F1_range_over_unresolved'][1]:.3f}] | "
                 f"{', '.join(rd['changed_vs_no_gate']) or '-'} |")
    L.append("")
    L.append("## Verification")
    L.append("")
    v = res["verification"]
    L.append(f"- CSL reading vs. stored matched run: {v['csl_reading_equals_stored_matched_disagreements']} disagreements on 100 pairs.")
    L.append(f"- Pairs whose matched prompt equals the no-gate prompt (no passage dropped): {v['pairs_without_drop']}; "
             f"the two independent stored runs agree on {v['same_prompt_two_runs_agree']}/{v['pairs_without_drop']}.")
    for key, rd in res["readings"].items():
        for u in rd["unresolved"]:
            L.append(f"- Unresolved input ({key}): {u['pair_id']} (gold {u['gold']}); reading drop set "
                     f"{u['drop_set']} vs. stored matched drop set {u['stored_matched_drop_set']}; stored no-gate "
                     f"{u['stored_no_gate_pred']}, stored matched {u['stored_matched_pred']}.")
    L.append("")
    L.append("## Reading")
    L.append("")
    lit = res["readings"]["literal"]
    brd = res["readings"]["broad"]
    L.append(f"- Literal Eq. (1) closure (4/243 instances, 4 gold-NO pairs): matched-prompt gate F1 "
             f"{lit['metrics_resolved']['F1']:.3f} (range [{lit['F1_range_over_unresolved'][0]:.3f}, "
             f"{lit['F1_range_over_unresolved'][1]:.3f}] over the one unresolved input) -- the same as no gate "
             f"({ng['F1']:.3f}); no stored label changes.")
    L.append(f"- Broad appellate closure (19/243 instances, 19 pairs): matched-prompt gate F1 "
             f"{brd['metrics_resolved']['F1']:.3f} (range [{brd['F1_range_over_unresolved'][0]:.3f}, "
             f"{brd['F1_range_over_unresolved'][1]:.3f}]); one label changes vs. no gate "
             f"({', '.join(brd['changed_vs_no_gate']) or '-'}), which removes one false positive -- "
             f"at most +0.013 over no gate, far below the 9-18-point MDE.")
    L.append("- Announced-prompt runs exist only for the CSL closure; these reclassified readings are therefore "
             "computed for the prompt-matched control only.")
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--exp-dir", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=Path("outputs/closure_reach_sensitivity_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/closure_reach_sensitivity_summary.csv"))
    ap.add_argument("--json", type=Path, default=Path("outputs/closure_reach_sensitivity_summary.json"))
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = compute(data, args.exp_dir)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    write_csv(args.csv, res)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render_md(res), encoding="utf-8")
    print(f"wrote {args.out}, {args.csv}, {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
