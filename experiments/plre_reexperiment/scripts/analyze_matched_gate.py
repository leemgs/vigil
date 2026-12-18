#!/usr/bin/env python3
"""Prompt-matched gate control on the 100-pair set (offline).

`gate_only` and `vigil_no_gate` differ in two ways: which passages are shown
(closed passages dropped vs kept) and the system prompt (the gate-only prompt
says overruled or superseded authorities have already been removed).  The
`gate_only_matched` condition drops the same closed passages but uses the
exact system prompt of `vigil_no_gate`, so only the passage set differs.

This script reports that contrast from the published GPT-4o predictions:

  seed 0, all 100 pairs      gate_only_matched vs vigil_no_gate (same prompt)
  seed 0, all 100 pairs      gate_only vs vigil_no_gate (prompt-confounded)
  seed 0, all 100 pairs      gate_only_matched vs gate_only (same passages)
  seed 1, 20 distractor pairs gate_only_matched vs vigil_no_gate (partial rerun)

No API call is made; every count is a function of the pair file and the
prediction files under outputs/ and outputs/matched_gate/.

Usage
  python scripts/analyze_matched_gate.py --data data/plre_test_100.confirmed.jsonl \
      --out outputs/matched_gate_summary.md --csv outputs/matched_gate_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

from compute_metrics import annotate, closed_ids_by_pair, f1_arrays, paired_bootstrap

CONDITIONS = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")


def load_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def load_gpt4o(out_dir: Path, data: list[dict]) -> dict[int, dict[str, list[dict]]]:
    closed = closed_ids_by_pair(data)
    sets: dict[int, dict[str, list[dict]]] = {0: {}, 1: {}}
    for cond in CONDITIONS:
        p = out_dir / f"preds_{cond}_seed0.jsonl"
        if cond == "gate_only_matched":
            p = out_dir / "matched_gate" / "gpt4o_matched_seed0_full.jsonl"
        if p.exists():
            sets[0][cond] = annotate(load_jsonl(p), closed)
    for cond in ("vigil_no_gate", "gate_only", "vigil_full"):
        p = out_dir / f"preds_{cond}_seed1.jsonl"
        if p.exists():
            sets[1][cond] = annotate(load_jsonl(p), closed)
    sub = out_dir / "matched_gate" / "gpt4o_matched_seed1_distractors20.jsonl"
    if sub.exists():
        sets[1]["gate_only_matched"] = annotate(load_jsonl(sub), closed)
    return sets


def summarize(rows: list[dict]) -> dict:
    y = [1 if r["gold"] == "YES" else 0 for r in rows]
    p = [1 if r["pred"] == "YES" else 0 for r in rows]
    import numpy as np

    prec, rec, f1 = f1_arrays(np.array(y), np.array(p))
    cites = sum(r["n_cited"] for r in rows)
    stale = sum(r["n_stale_cited"] for r in rows) / cites if cites else 0.0
    return {"n": len(rows), "P": prec, "R": rec, "F1": f1, "stale_cite": stale}


def contrast(a_rows: list[dict], b_rows: list[dict], n_boot: int = 10000) -> dict:
    a = {r["pair_id"]: r for r in a_rows}
    b = {r["pair_id"]: r for r in b_rows}
    ids = sorted(set(a) & set(b))
    fixed: list[str] = []
    broken: list[str] = []
    b_cnt = c_cnt = 0
    same_input = same_changed = diff_input = diff_changed = 0
    same_ids: list[str] = []
    diff_ids: list[str] = []
    for pid in ids:
        ra, rb = a[pid], b[pid]
        if ra["pred"] != rb["pred"]:
            if ra["pred"] == ra["gold"] and rb["pred"] != rb["gold"]:
                fixed.append(pid)
            elif rb["pred"] == rb["gold"] and ra["pred"] != ra["gold"]:
                broken.append(pid)
        if ra["pred"] == "YES" and rb["pred"] == "NO":
            b_cnt += 1
        elif ra["pred"] == "NO" and rb["pred"] == "YES":
            c_cnt += 1
        identical = set(ra.get("shown_doc_ids") or []) == set(rb.get("shown_doc_ids") or [])
        if identical:
            same_input += 1
            if ra["pred"] != rb["pred"]:
                same_changed += 1
                same_ids.append(pid)
        else:
            diff_input += 1
            if ra["pred"] != rb["pred"]:
                diff_changed += 1
                diff_ids.append(pid)
    res = {
        "n": len(ids), "fixed": len(fixed), "fixed_ids": fixed,
        "broken": len(broken), "broken_ids": broken,
        "b": b_cnt, "c": c_cnt, "p": mcnemar_exact(b_cnt, c_cnt),
        "same_input": same_input, "same_changed": same_changed, "same_changed_ids": same_ids,
        "diff_input": diff_input, "diff_changed": diff_changed, "diff_changed_ids": diff_ids,
        "dF1_a_minus_b": summarize([a[i] for i in ids])["F1"] - summarize([b[i] for i in ids])["F1"],
    }
    if len(ids) == 100:
        boot = paired_bootstrap([a[i] for i in ids], [b[i] for i in ids], n_boot, 0)
        res["dF1_ci"] = boot["f1_ci"]
    return res


def analyze(sets: dict[int, dict[str, list[dict]]]) -> dict:
    out: dict = {"conditions": {}, "contrasts": {}, "seed1_subset": {}}
    s0 = sets[0]
    for cond in CONDITIONS:
        if cond in s0:
            out["conditions"][cond] = summarize(s0[cond])
    if all(c in s0 for c in ("gate_only_matched", "vigil_no_gate")):
        out["contrasts"]["gate_only_matched vs vigil_no_gate"] = contrast(s0["gate_only_matched"], s0["vigil_no_gate"])
    if all(c in s0 for c in ("gate_only", "vigil_no_gate")):
        out["contrasts"]["gate_only vs vigil_no_gate"] = contrast(s0["gate_only"], s0["vigil_no_gate"])
    if all(c in s0 for c in ("gate_only_matched", "gate_only")):
        out["contrasts"]["gate_only_matched vs gate_only"] = contrast(s0["gate_only_matched"], s0["gate_only"])

    s1 = sets[1]
    if "gate_only_matched" in s1:
        sub_ids = {r["pair_id"] for r in s1["gate_only_matched"]}
        for name, a_key, b_key in (("gate_only_matched vs vigil_no_gate", "gate_only_matched", "vigil_no_gate"),
                                   ("gate_only vs vigil_no_gate", "gate_only", "vigil_no_gate")):
            if a_key in s1 and b_key in s1:
                out["seed1_subset"][name] = contrast(
                    [r for r in s1[a_key] if r["pair_id"] in sub_ids],
                    [r for r in s1[b_key] if r["pair_id"] in sub_ids],
                )
    # pooled over seeds 0 and 1 on the 20 distractor pairs of the partial rerun
    if "gate_only_matched" in s1:
        sub_ids = {r["pair_id"] for r in s1["gate_only_matched"]}
        pooled = {"seeds": [0, 1], "gate_only_matched": [0, 0], "gate_only": [0, 0]}
        for seed, cond_key in ((0, "gate_only_matched"), (0, "gate_only")):
            pass
        def counts(a_rows, b_rows):
            a = {r["pair_id"]: r for r in a_rows if r["pair_id"] in sub_ids}
            b = {r["pair_id"]: r for r in b_rows if r["pair_id"] in sub_ids}
            f = b_ = 0
            for pid in a:
                if a[pid]["pred"] != b[pid]["pred"]:
                    if a[pid]["pred"] == a[pid]["gold"] and b[pid]["pred"] != b[pid]["gold"]:
                        f += 1
                    elif b[pid]["pred"] == b[pid]["gold"] and a[pid]["pred"] != a[pid]["gold"]:
                        b_ += 1
            return f, b_
        m0 = counts(s0["gate_only_matched"], s0["vigil_no_gate"])
        m1 = counts(s1["gate_only_matched"], s1["vigil_no_gate"])
        g0 = counts(s0["gate_only"], s0["vigil_no_gate"])
        g1 = counts(s1["gate_only"], s1["vigil_no_gate"])
        pooled["gate_only_matched"] = [m0[0] + m1[0], m0[1] + m1[1]]
        pooled["gate_only"] = [g0[0] + g1[0], g0[1] + g1[1]]
        pooled["matched_seed0"] = list(m0)
        pooled["matched_seed1"] = list(m1)
        out["pooled_20pairs"] = pooled
    return out


def render(res: dict) -> str:
    lines = ["# Prompt-matched gate control (GPT-4o, 100-pair set)\n"]
    lines.append("`gate_only_matched` drops closed passages and uses the exact system prompt of "
                 "`vigil_no_gate`; the two conditions therefore differ only in the shown passages. "
                 "Computed offline from outputs/preds_*.jsonl and outputs/matched_gate/*.jsonl.\n")
    lines.append("## Conditions, seed 0 (100 pairs)\n")
    lines.append("| condition | n | P | R | F1 | stale (citations) |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for cond in CONDITIONS:
        c = res["conditions"].get(cond)
        if c:
            lines.append(f"| {cond} | {c['n']} | {c['P']:.3f} | {c['R']:.3f} | {c['F1']:.3f} | {c['stale_cite']:.3f} |")
    lines.append("")
    lines.append("## Paired contrasts, seed 0 (100 pairs)\n")
    lines.append("| contrast | changed | fixed / broken | discordant YES/NO | McNemar p | identical-input changed | different-input changed | dF1 (95% CI) |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---|")
    for name, c in res["contrasts"].items():
        ci = c.get("dF1_ci")
        ci_s = f"{c['dF1_a_minus_b']:+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else f"{c['dF1_a_minus_b']:+.3f}"
        lines.append(f"| {name} | {c['fixed'] + c['broken']} | {c['fixed']} / {c['broken']} | {c['b']}/{c['c']} | "
                     f"{c['p']:.3f} | {c['same_changed']}/{c['same_input']} | {c['diff_changed']}/{c['diff_input']} | {ci_s} |")
    lines.append("")
    for name, c in res["contrasts"].items():
        if c["fixed_ids"] or c["broken_ids"] or c["same_changed_ids"]:
            lines.append(f"- **{name}**: fixed {c['fixed_ids'] or '-'} ; broken {c['broken_ids'] or '-'} ; "
                         f"identical-input changes {c['same_changed_ids'] or '-'}")
    lines.append("")
    lines.append("## Seed 1, the 20 distractor pairs (partial rerun)\n")
    lines.append("| contrast | n | fixed / broken | discordant YES/NO | McNemar p | identical-input changed | different-input changed |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for name, c in res.get("seed1_subset", {}).items():
        lines.append(f"| {name} | {c['n']} | {c['fixed']} / {c['broken']} | {c['b']}/{c['c']} | {c['p']:.3f} | "
                     f"{c['same_changed']}/{c['same_input']} | {c['diff_changed']}/{c['diff_input']} |")
    lines.append("")
    if "pooled_20pairs" in res:
        p = res["pooled_20pairs"]
        lines.append("## Pooled over seeds 0 and 1 on the 20 distractor pairs (fix / break)\n")
        lines.append(f"- gate_only_matched: {p['gate_only_matched'][0]} / {p['gate_only_matched'][1]} "
                     f"(seed 0 {p['matched_seed0'][0]}/{p['matched_seed0'][1]}, seed 1 {p['matched_seed1'][0]}/{p['matched_seed1'][1]})")
        lines.append(f"- gate_only: {p['gate_only'][0]} / {p['gate_only'][1]}")
        lines.append("")
    return "\n".join(lines)


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section", "name", "metric", "value"])
        for cond, c in res["conditions"].items():
            for k, v in c.items():
                w.writerow(["condition", cond, k, v])
        for name, c in res["contrasts"].items():
            for k, v in c.items():
                if isinstance(v, (int, float, str)):
                    w.writerow(["contrast", name, k, v])
        for name, c in res.get("seed1_subset", {}).items():
            for k, v in c.items():
                if isinstance(v, (int, float, str)):
                    w.writerow(["seed1_subset", name, k, v])
        if "pooled_20pairs" in res:
            for k, v in res["pooled_20pairs"].items():
                w.writerow(["pooled_20pairs", k, "fix_break", v])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--out", type=Path, default=Path("outputs/matched_gate_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/matched_gate_summary.csv"))
    args = ap.parse_args()
    data = load_jsonl(args.data)
    sets = load_gpt4o(args.out_dir, data)
    res = analyze(sets)
    md = render(res)
    args.out.write_text(md)
    print(md)
    write_csv(args.csv, res)


if __name__ == "__main__":
    main()
