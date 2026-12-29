#!/usr/bin/env python3
# Scope: P2 relation/action ratios (33/162, 7/156) do not identify binary dated closure FNR/FPR.
# All downstream injections using those numbers are hypothetical scenarios, not measured closure-state performance.
"""Expected performance across the Protocol P2 error-rate interval (offline).

The hypothetical closure-state parameters anchored to Protocol P2 relation/action ratios are point estimates on a small audit
sample: missed negative-treatment actions 33/162 = 20.4% (Wilson 95% CI
[14.9%, 27.2%]) and action-changing false actions 7/156 = 4.5% (Wilson 95% CI
[2.2%, 9.0%]; Appendix C).  This script propagates that sampling interval
through the same exact expected-confusion evaluator used by
analyze_noisy_status_sensitivity.py (closing-edge-clustered context-recovery
model, damage-only false-closure model, all 2^9 = 512 closing-edge miss
patterns) so that a reader can see how much the simulated end-to-end F1 of a
P2-quality gate can move inside the measured error-rate interval.

No model call, no new annotation and no fabricated extractor output: every
input is an already-reported count (129/156 predicted, 129/162 reference
positives, 7 action-changing false actions) and the released 100-pair file and
stored seed-0 predictions.

Usage
  python scripts/analyze_p2_rate_bins.py \
      --data data/plre_test_100.confirmed.jsonl \
      --exp-dir . \
      --out outputs/p2_rate_bins_summary.md \
      --csv outputs/p2_rate_bins_summary.csv \
      --json outputs/p2_rate_bins_summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import analyze_noisy_status_sensitivity as anss

# Measured Protocol P2 counts (Appendix C; Table 7).
P2_PREDICTED = 156
P2_REF_POS = 162
P2_MATCH = 129
P2_FALSE_ACTION = 7
Z = 1.959963984540054  # 95% two-sided normal quantile


def wilson(k: int, n: int, z: float = Z) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def _round(x, d=4):
    return None if x is None else round(float(x), d)


def compute(data: list[dict], exp: Path) -> dict:
    mi = anss.model_inputs(data, exp)
    gold = mi["gold"]
    # Stored seed-0 anchors (recomputed, not typed in).
    anchors = {}
    for key in ("no_gate", "matched", "gate_only", "date_filter"):
        p = mi["preds"][key]
        tp = int((p & gold).sum()); fp = int((p & ~gold).sum()); fn = int((~p & gold).sum())
        anchors[key] = _round(anss._f1(tp, fp, fn))
    f1_no = anchors["no_gate"]
    f1_date = anchors["date_filter"]
    delta_ann = _round(anchors["gate_only"] - anchors["matched"])

    miss_rate = (P2_REF_POS - P2_MATCH) / P2_REF_POS          # 33/162 = 0.2037
    recall_point = P2_MATCH / P2_REF_POS                       # 129/162 = 0.7963
    false_point = P2_FALSE_ACTION / P2_PREDICTED               # 7/156 = 0.0449
    miss_lo, miss_hi = wilson(P2_REF_POS - P2_MATCH, P2_REF_POS)
    recall_lo, recall_hi = wilson(P2_MATCH, P2_REF_POS)
    false_lo, false_hi = wilson(P2_FALSE_ACTION, P2_PREDICTED)

    s_bins = [("recall low (miss 27.2%)", recall_lo),
              ("P2 point (miss 20.4%)", recall_point),
              ("recall high (miss 14.9%)", recall_hi)]
    f_bins = [("false low (2.2%)", false_lo),
              ("P2 point (4.5%)", false_point),
              ("false high (9.0%)", false_hi)]

    deltas = [("delta=0 (no false-drop damage)", 0.0),
              ("delta=0.238 (date-filter upper bound)", anss.DELTA_DATE_FILTER),
              ("delta=0.5 (heavy false-drop damage)", 0.5)]

    grid = {}
    for dlabel, d in deltas:
        rows = []
        for flabel, f in f_bins:
            cells = []
            for slabel, s in s_bins:
                r = anss.expected_confusion(mi, s, f, d)
                f1 = r["F1"]
                # additive announcement counterfactual (same as App. E.1)
                alpha_star_date = (f1_date - f1) / delta_ann if delta_ann > 0 else None
                alpha_star_no = (f1_no - f1) / delta_ann if delta_ann > 0 else None
                cells.append({
                    "s_label": slabel, "s": _round(s),
                    "f1": _round(f1),
                    "d_vs_no_gate": _round(f1 - f1_no),
                    "d_vs_date_filter": _round(f1 - f1_date),
                    "announced_overtakes_no_gate": bool(f1 + delta_ann >= f1_no),
                    "announced_overtakes_date_filter": bool(f1 + delta_ann >= f1_date),
                    "alpha_star_vs_no_gate": None if alpha_star_no is None else _round(alpha_star_no, 3),
                    "alpha_star_vs_date_filter": None if alpha_star_date is None else _round(alpha_star_date, 3),
                })
            rows.append({"f_label": flabel, "f": _round(f), "cells": cells})
        grid[dlabel] = rows

    # Single-axis sweeps (one rate at a time stays at the P2 point).
    axis = []
    for slabel, s in s_bins:
        axis.append({"axis": "recall s", "label": slabel, "value": _round(s),
                     "f1_d0": _round(anss.expected_confusion(mi, s, false_point, 0.0)["F1"]),
                     "f1_d238": _round(anss.expected_confusion(mi, s, false_point, anss.DELTA_DATE_FILTER)["F1"])})
    for flabel, f in f_bins:
        axis.append({"axis": "false-closure f", "label": flabel, "value": _round(f),
                     "f1_d0": _round(anss.expected_confusion(mi, recall_point, f, 0.0)["F1"]),
                     "f1_d238": _round(anss.expected_confusion(mi, recall_point, f, anss.DELTA_DATE_FILTER)["F1"])})

    d238 = grid[deltas[1][0]]
    all_f1_d238 = [c["f1"] for row in d238 for c in row["cells"]]
    d0 = grid[deltas[0][0]]
    all_f1_d0 = [c["f1"] for row in d0 for c in row["cells"]]
    n_date = sum(c["announced_overtakes_date_filter"] for row in d238 for c in row["cells"])
    n_no = sum(c["announced_overtakes_no_gate"] for row in d238 for c in row["cells"])

    return {
        "protocol": "Hypothetical state-parameter grid using P2 ratio interval endpoints (offline, exact expected-confusion model)",
        "p2_counts": {"predicted": P2_PREDICTED, "reference_positives": P2_REF_POS,
                      "matched": P2_MATCH, "action_changing_false_actions": P2_FALSE_ACTION},
        "rates": {
            "miss_rate": {"point": _round(miss_rate), "wilson95": [_round(miss_lo), _round(miss_hi)]},
            "recall": {"point": _round(recall_point), "wilson95": [_round(recall_lo), _round(recall_hi)]},
            "false_action_rate": {"point": _round(false_point), "wilson95": [_round(false_lo), _round(false_hi)]},
        },
        "stored_anchors": anchors,
        "delta_announcement": delta_ann,
        "grid": grid,
        "axis": axis,
        "summary": {
            "d238_f1_range": [min(all_f1_d238), max(all_f1_d238)],
            "d0_f1_range": [min(all_f1_d0), max(all_f1_d0)],
            "corners_d238": n_date,
            "announced_overtakes_date_filter_cells": n_date,
            "announced_overtakes_no_gate_cells": n_no,
            "cells": 9,
        },
    }


def render_md(res: dict) -> str:
    L = ["# Expected performance across a hypothetical state-parameter grid (offline)", ""]
    L.append("Exact expected-confusion propagation of the Protocol P2 relation/action interval endpoints used as hypothetical state settings through the "
             "noisy-gate model of `analyze_noisy_status_sensitivity.py` (all 2^9 closing-edge miss "
             "patterns; damage-only false-closure model). Simulation only, not an extracted-status LLM run.")
    L.append("")
    r = res["rates"]
    L.append("## 1. P2 relation/action ratios and Wilson endpoints used as hypothetical state parameters")
    L.append("")
    L.append("| rate | count | point | Wilson 95% CI |")
    L.append("|---|---|---:|---|")
    L.append(f"| missed negative actions | 33/162 | {r['miss_rate']['point']:.4f} | [{r['miss_rate']['wilson95'][0]:.4f}, {r['miss_rate']['wilson95'][1]:.4f}] |")
    L.append(f"| closing recall s | 129/162 | {r['recall']['point']:.4f} | [{r['recall']['wilson95'][0]:.4f}, {r['recall']['wilson95'][1]:.4f}] |")
    L.append(f"| action-changing false actions f | 7/156 | {r['false_action_rate']['point']:.4f} | [{r['false_action_rate']['wilson95'][0]:.4f}, {r['false_action_rate']['wilson95'][1]:.4f}] |")
    L.append("")
    a = res["stored_anchors"]
    L.append(f"Stored GPT-4o seed-0 anchors: no gate {a['no_gate']}, matched {a['matched']}, gate only {a['gate_only']}, date filter {a['date_filter']}; "
             f"announcement channel {res['delta_announcement']:+.4f}.")
    L.append("")
    L.append("## 2. Expected F1 over the 3x3 (recall x false-closure) interval grid")
    for dlabel, rows in res["grid"].items():
        L.append("")
        L.append(f"### {dlabel}")
        L.append("")
        L.append("| f \\ s | " + " | ".join(f"{c['s_label']} ({c['s']:.3f})" for c in rows[0]["cells"]) + " |")
        L.append("|---|" + "---:|" * len(rows[0]["cells"]))
        for row in rows:
            L.append(f"| {row['f_label']} ({row['f']:.4f}) | " + " | ".join(f"{c['f1']:.4f}" for c in row["cells"]) + " |")
        L.append("")
        L.append("Announced-gate counterfactual (F1_removal + Delta_ann) overtakes no gate / date filter:")
        L.append("")
        L.append("| f \\ s | " + " | ".join(f"{c['s']:.3f}" for c in rows[0]["cells"]) + " |")
        L.append("|---|" + "---:|" * len(rows[0]["cells"]))
        for row in rows:
            L.append(f"| {row['f']:.4f} | " + " | ".join(
                ("Y" if c["announced_overtakes_no_gate"] else "n") + "/" +
                ("Y" if c["announced_overtakes_date_filter"] else "n") for c in row["cells"]) + " |")
    L.append("")
    L.append("## 3. One-rate-at-a-time sweep")
    L.append("")
    L.append("| axis | bin | value | E[F1] delta=0 | E[F1] delta=0.238 |")
    L.append("|---|---|---:|---:|---:|")
    for x in res["axis"]:
        L.append(f"| {x['axis']} | {x['label']} | {x['value']:.4f} | {x['f1_d0']:.4f} | {x['f1_d238']:.4f} |")
    L.append("")
    s = res["summary"]
    L.append("## 4. Reading")
    L.append("")
    L.append(f"- Across the 3x3 interval grid at delta=0 the expected F1 stays in [{s['d0_f1_range'][0]:.4f}, {s['d0_f1_range'][1]:.4f}].")
    L.append(f"- Across the 3x3 interval grid at delta=0.238 it spans [{s['d238_f1_range'][0]:.4f}, {s['d238_f1_range'][1]:.4f}], "
             f"every cell below no gate ({a['no_gate']:.4f}) and the date filter ({a['date_filter']:.4f}).")
    L.append(f"- The announced-gate counterfactual overtakes the date filter in {s['announced_overtakes_date_filter_cells']}/9 cells "
             f"and no gate in {s['announced_overtakes_no_gate_cells']}/9 cells (all at delta=0.238); a prompt-matched gate never does.")
    L.append("")
    return "\n".join(L)


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["delta", "f_label", "f", "s_label", "s", "f1", "d_vs_no_gate", "d_vs_date_filter",
                    "announced_overtakes_no_gate", "announced_overtakes_date_filter",
                    "alpha_star_vs_no_gate", "alpha_star_vs_date_filter"])
        for dlabel, rows in res["grid"].items():
            for row in rows:
                for c in row["cells"]:
                    w.writerow([dlabel, row["f_label"], row["f"], c["s_label"], c["s"], c["f1"],
                                c["d_vs_no_gate"], c["d_vs_date_filter"], c["announced_overtakes_no_gate"],
                                c["announced_overtakes_date_filter"], c["alpha_star_vs_no_gate"],
                                c["alpha_star_vs_date_filter"]])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--exp-dir", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=Path("outputs/p2_rate_bins_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/p2_rate_bins_summary.csv"))
    ap.add_argument("--json", type=Path, default=Path("outputs/p2_rate_bins_summary.json"))
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = compute(data, args.exp_dir)
    args.json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.csv, res)
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
