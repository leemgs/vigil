#!/usr/bin/env python3
"""Cross-model analysis of the 100-pair controlled re-run (offline).

Reads the GPT-4o predictions in ../outputs/ and the other-model predictions in
../outputs/crossmodel/ (written by run_crossmodel.py) and reports, per model:

  * P/R/F1 and stale-citation rate for each condition,
  * the prompt-matched gate contrast (gate_only_matched vs vigil_no_gate):
    paired changed decisions, exact McNemar, and the input-matched split,
  * the label-display contrast (vigil_full vs gate_only),
  * agreement with the confirmed labels and pairwise agreement (Cohen's kappa)
    between models on the same condition.

This is multi-model cross-validation, not a human blind re-annotation.

Usage
  python scripts/analyze_crossmodel.py --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --cross-dir outputs/crossmodel --out outputs/crossmodel_summary.md
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from collections import defaultdict
from pathlib import Path

CONDITIONS = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")


def load_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def f1_prf(rows: list[dict]) -> tuple[float, float, float]:
    tp = sum(1 for r in rows if r["gold"] == "YES" and r["pred"] == "YES")
    fp = sum(1 for r in rows if r["gold"] == "NO" and r["pred"] == "YES")
    fn = sum(1 for r in rows if r["gold"] == "YES" and r["pred"] == "NO")
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f1


def stale_cite_rate(rows: list[dict], closed_by_pair: dict[str, set[str]]) -> float:
    cites = sum(len(r.get("supporting_doc_ids") or []) for r in rows)
    stale = sum(1 for r in rows for d in (r.get("supporting_doc_ids") or [])
                if str(d) in closed_by_pair.get(r["pair_id"], set()))
    return stale / cites if cites else 0.0


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value from the two discordant counts."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def cohen_kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    if n == 0:
        return 0.0
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pa_yes = sum(1 for x in a if x == "YES") / n
    pb_yes = sum(1 for y in b if y == "YES") / n
    pe = pa_yes * pb_yes + (1 - pa_yes) * (1 - pb_yes)
    return (po - pe) / (1 - pe) if pe < 1 else 0.0


def load_models(preds_dir: Path, cross_dir: Path) -> dict[str, dict[str, dict[str, dict]]]:
    """model label -> condition -> pair_id -> row."""
    models: dict[str, dict[str, dict[str, dict]]] = defaultdict(lambda: defaultdict(dict))
    for cond in CONDITIONS:
        p = preds_dir / f"preds_{cond}_seed0.jsonl"
        if p.exists():
            for r in load_jsonl(p):
                models["gpt-4o-2024-08-06"][cond][r["pair_id"]] = r
    # gpt-4o prompt-matched gate condition (stored under outputs/matched_gate/)
    mp = preds_dir / "matched_gate" / "gpt4o_matched_seed0_full.jsonl"
    if mp.exists():
        for r in load_jsonl(mp):
            models["gpt-4o-2024-08-06"]["gate_only_matched"][r["pair_id"]] = r
    if cross_dir.exists():
        pat = re.compile(r"^preds_(.+)_(vigil_full|gate_only|gate_only_matched|vigil_no_gate)_seed(\d+)\.jsonl$")
        for p in sorted(cross_dir.glob("preds_*_seed*.jsonl")):
            m = pat.match(p.name)
            if not m:
                continue
            slug, cond, seed = m.group(1), m.group(2), int(m.group(3))
            label = slug if seed == 0 else f"{slug} (seed {seed})"
            for r in load_jsonl(p):
                models[label][cond][r["pair_id"]] = r
    return models


def contrast(rows: dict[str, dict], a: str, b: str) -> dict:
    """Paired comparison on pair_ids present in both conditions."""
    ids = sorted(set(rows[a]) & set(rows[b]))
    n = len(ids)
    fixed = broken = 0
    b_cnt = c_cnt = 0
    same_input = same_changed = 0
    diff_input = diff_changed = 0
    for pid in ids:
        ra, rb = rows[a][pid], rows[b][pid]
        ga, gb = ra["gold"], rb["gold"]
        if ra["pred"] != rb["pred"]:
            if ra["pred"] == ga and rb["pred"] != gb:
                fixed += 1
            elif rb["pred"] == gb and ra["pred"] != ga:
                broken += 1
        # McNemar uses YES/NO discordant pairs: a=YES,b=NO vs a=NO,b=YES
        if ra["pred"] == "YES" and rb["pred"] == "NO":
            b_cnt += 1
        elif ra["pred"] == "NO" and rb["pred"] == "YES":
            c_cnt += 1
        identical = set(ra.get("shown_doc_ids") or []) == set(rb.get("shown_doc_ids") or [])
        if identical:
            same_input += 1
            same_changed += int(ra["pred"] != rb["pred"])
        else:
            diff_input += 1
            diff_changed += int(ra["pred"] != rb["pred"])
    return {"n": n, "fixed": fixed, "broken": broken, "b": b_cnt, "c": c_cnt,
            "p": mcnemar_exact(b_cnt, c_cnt),
            "same_input": same_input, "same_changed": same_changed,
            "diff_input": diff_input, "diff_changed": diff_changed}


def analyze(data: list[dict], models) -> dict:
    gold = {r["pair_id"]: str(r["gold"]).upper() for r in data}
    closed = {r["pair_id"]: {str(p["doc_id"]) for p in r["passages"] if p.get("validity_status") == "closed"}
              for r in data}
    out: dict = {"models": {}, "agreement": {}}
    for slug, conds in models.items():
        m: dict = {"conditions": {}, "contrasts": {}}
        for cond in CONDITIONS:
            rows = conds.get(cond, {})
            if not rows:
                continue
            rws = []
            for pid, r in rows.items():
                r = dict(r)
                r["gold"] = gold.get(pid, r.get("gold", ""))
                rws.append(r)
            p, rec, f1 = f1_prf(rws)
            m["conditions"][cond] = {
                "n": len(rws), "P": p, "R": rec, "F1": f1,
                "stale_cite": stale_cite_rate(rws, closed),
                "acc": sum(1 for r in rws if r["pred"] == r["gold"]) / len(rws) if rws else 0.0,
            }
        # contrasts only where both conditions cover the same pairs
        for a, b in (("gate_only_matched", "vigil_no_gate"), ("vigil_full", "gate_only"),
                     ("gate_only", "vigil_no_gate"), ("vigil_full", "vigil_no_gate")):
            if a in conds and b in conds:
                ids = set(conds[a]) & set(conds[b])
                if ids:
                    sub = {c: {k: v for k, v in conds[c].items() if k in ids} for c in (a, b)}
                    m["contrasts"][f"{a} vs {b}"] = contrast(sub, a, b)
        out["models"][slug] = m

    # pairwise agreement between models on each condition (same pairs only).
    # Only seed-0 model labels enter this comparison.
    slugs = sorted(k for k in models if "(seed " not in k)
    for cond in CONDITIONS:
        for i, s1 in enumerate(slugs):
            for s2 in slugs[i + 1:]:
                r1 = models[s1].get(cond, {})
                r2 = models[s2].get(cond, {})
                ids = sorted(set(r1) & set(r2))
                if not ids:
                    continue
                a = [r1[k]["pred"] for k in ids]
                b = [r2[k]["pred"] for k in ids]
                agree = sum(1 for x, y in zip(a, b) if x == y) / len(ids)
                out["agreement"][f"{cond}|{s1}|{s2}"] = {
                    "n": len(ids), "agree": agree, "kappa": cohen_kappa(a, b),
                }
    return out


def render(data: list[dict], res: dict, models) -> str:
    lines: list[str] = []
    lines.append("# Cross-model check of the 100-pair controlled re-run\n")
    lines.append(
        "Every row is computed from predictions on the same confirmed 100-pair file "
        "(`data/plre_test_100.confirmed.jsonl`), with the same prompts as the GPT-4o "
        "harness. Models: GPT-4o (`gpt-4o-2024-08-06`, seed 0, existing run); "
        "Gemini 3.5 Flash-Lite at seeds 0 and 1 (100 pairs, all four conditions); "
        "GPT-OSS-20B on a 39-pair subset (the 20 distractor pairs plus the first 19 "
        "non-distractor pairs, both matching conditions); GPT-OSS-120B (vigil_full, "
        "first 64 pairs) and Qwen 3.8-27B (vigil_full, first 75 pairs), cut short by "
        "the provider's 100-request-per-day limit. "
        "This is multi-model cross-validation, not a human re-annotation.\n"
    )
    lines.append("## 1. Condition scores per model\n")
    lines.append("| model | condition | n | P | R | F1 | stale (citations) |")
    lines.append("|---|---|---:|---:|---:|---:|---:|")
    for slug in sorted(res["models"]):
        m = res["models"][slug]
        for cond in CONDITIONS:
            c = m["conditions"].get(cond)
            if not c:
                continue
            lines.append(f"| {slug} | {cond} | {c['n']} | {c['P']:.3f} | {c['R']:.3f} | {c['F1']:.3f} | {c['stale_cite']:.3f} |")
    lines.append("")
    lines.append("## 2. Prompt-matched gate contrast (gate_only_matched vs vigil_no_gate)\n")
    lines.append("| model | n | fixed | broken | YES->NO | NO->YES | McNemar p | identical-input changed | different-input changed |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for slug in sorted(res["models"]):
        c = res["models"][slug]["contrasts"].get("gate_only_matched vs vigil_no_gate")
        if not c:
            continue
        lines.append(f"| {slug} | {c['n']} | {c['fixed']} | {c['broken']} | {c['b']} | {c['c']} | {c['p']:.3f} | "
                     f"{c['same_changed']}/{c['same_input']} | {c['diff_changed']}/{c['diff_input']} |")
    lines.append("")
    lines.append("## 3. Label-display contrast (vigil_full vs gate_only, same passages)\n")
    lines.append("| model | n | fixed (Full) | broken (Full) | discordant | McNemar p | F1 Full | F1 Gate only |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for slug in sorted(res["models"]):
        m = res["models"][slug]
        c = m["contrasts"].get("vigil_full vs gate_only")
        if not c:
            continue
        ff = m["conditions"]["vigil_full"]["F1"]
        gf = m["conditions"]["gate_only"]["F1"]
        lines.append(f"| {slug} | {c['n']} | {c['fixed']} | {c['broken']} | {c['b'] + c['c']} | {c['p']:.3f} | {ff:.3f} | {gf:.3f} |")
    lines.append("")
    lines.append("## 4. Gate-only prompt contrast (gate_only vs vigil_no_gate)\n")
    lines.append("| model | n | fixed | broken | McNemar p | identical-input changed | different-input changed |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|")
    for slug in sorted(res["models"]):
        c = res["models"][slug]["contrasts"].get("gate_only vs vigil_no_gate")
        if not c:
            continue
        lines.append(f"| {slug} | {c['n']} | {c['fixed']} | {c['broken']} | {c['p']:.3f} | "
                     f"{c['same_changed']}/{c['same_input']} | {c['diff_changed']}/{c['diff_input']} |")
    lines.append("")
    lines.append("## 5. Pairwise inter-model agreement (same condition, same pairs)\n")
    lines.append("| condition | model A | model B | n | agreement | Cohen's kappa |")
    lines.append("|---|---|---|---:|---:|---:|")
    for key in sorted(res["agreement"]):
        cond, s1, s2 = key.split("|")
        a = res["agreement"][key]
        lines.append(f"| {cond} | {s1} | {s2} | {a['n']} | {a['agree']:.3f} | {a['kappa']:.3f} |")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=Path("outputs/crossmodel"))
    ap.add_argument("--out", type=Path, default=Path("outputs/crossmodel_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/crossmodel_summary.csv"))
    args = ap.parse_args()

    data = load_jsonl(args.data)
    models = load_models(args.preds_dir, args.cross_dir)
    res = analyze(data, models)
    md = render(data, res, models)
    args.out.write_text(md)
    print(md)

    with args.csv.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section", "model", "condition", "metric", "value"])
        for slug, m in sorted(res["models"].items()):
            for cond, c in m["conditions"].items():
                for k in ("n", "P", "R", "F1", "stale_cite", "acc"):
                    w.writerow(["condition", slug, cond, k, c[k]])
            for cname, c in m["contrasts"].items():
                for k, v in c.items():
                    w.writerow(["contrast", slug, cname, k, v])
        for key, a in sorted(res["agreement"].items()):
            cond, s1, s2 = key.split("|")
            w.writerow(["agreement", f"{s1}|{s2}", cond, "n", a["n"]])
            w.writerow(["agreement", f"{s1}|{s2}", cond, "agree", a["agree"]])
            w.writerow(["agreement", f"{s1}|{s2}", cond, "kappa", a["kappa"]])


if __name__ == "__main__":
    main()
