#!/usr/bin/env python3
"""Closure-reading ladder and label-agreement diagnostics from committed data only (offline).

Two reviewers asked for numbers that need no stored model predictions:

1. Closure-reading ladder.  The curated status layer (CSL) uses nine closing
   edges; read the same closure three ways and count, on the committed 100-pair
   file and the committed 49-authority closing-edge table, the closing edges,
   the closed passage instances (of 243) and the affected pairs (of 100) with
   Wilson 95% intervals, plus the contested share (Vacates from the cautionary
   Gonzalez decision and the two same-district Raw Story Not followed edges).
   Prediction-free bound: under the literal reading only the 4 pairs that
   contain the single Supersedes target change their input at all, and all four
   are gold-NO pairs.  Conditional on the reported GPT-4o seed-0 no-gate
   confusion (TP 30, FP 10, FN 0; Table 1), flipping those four gold-NO pairs
   can move F1 only within [0.811, 0.909]; even the best case (+0.052) stays
   below the 9--18-point MDE.  The released predictions (reported in the paper;
   this script does not read them) show that the literal reading flips none
   (F1 0.857).

2. Label-agreement diagnostics for the single non-author return (100-pair
   packet, scored as received): in addition to accuracy and Cohen's kappa
   (already reported), compute the prevalence-adjusted bias-adjusted kappa
   (PABAK), Gwet's AC1, the prevalence and bias indices, and an exact McNemar
   test on the discordant cells, overall and by confidence stratum.  These say
   whether the low kappa is a prevalence artefact (it is not) and whether the
   disagreement is directional (it is not).

Everything here is a deterministic function of committed files
(``data/plre_test_100.confirmed.jsonl``, ``data/authority_graph_edges.csv``,
``human_eval_packet_100/returns/human_100_annotator_responses.csv``); no model
call, no new annotation, no stored prediction file is read.

Usage
  python scripts/analyze_closure_readings_audit.py \
      --data data/plre_test_100.confirmed.jsonl \
      --edges data/authority_graph_edges.csv \
      --annotations human_eval_packet_100/returns/human_100_annotator_responses.csv \
      --out data/closure_readings_audit.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_inference as ai  # noqa: E402
import score_human_100 as sh100  # noqa: E402

READINGS = {
    "literal": ["supersedes"],
    "broad": ["supersedes", "reverses", "vacates"],
    "csl": ["supersedes", "reverses", "vacates", "not followed"],
}
CONTESTED = ("vacates", "not followed")
Z = 1.959963984540054


def wilson(k: int, n: int, z: float = Z) -> list[float]:
    """Wilson score interval for k successes out of n (two-sided 95%)."""
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    den = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def f1_counts(tp: int, fp: int, fn: int) -> float:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def closure_ladder(data: list[dict], edges: list[dict]) -> dict:
    closing = [e for e in edges if e.get("kind") == "closing"]
    out = {}
    for key, rels in READINGS.items():
        sel = [e for e in closing if e.get("relation", "").strip().lower() in rels]
        targets = {e["target_doc_id"] for e in sel}
        inst = 0
        pairs: list[str] = []
        disputes: set[str] = set()
        for r in data:
            drop = [p["doc_id"] for p in r["passages"]
                    if p.get("validity_status") == "closed" and p["doc_id"] in targets]
            if drop:
                inst += len(drop)
                pairs.append(r["pair_id"])
                disputes.add(r["dispute_id"])
        n_inst = sum(len(r["passages"]) for r in data)
        out[key] = {
            "relations": rels,
            "closing_edges": len(sel),
            "closed_instances": inst,
            "instances_total": n_inst,
            "instance_share": round(inst / n_inst, 4),
            "instance_wilson95": wilson(inst, n_inst),
            "closed_pairs": len(pairs),
            "pairs_total": len(data),
            "pair_share": round(len(pairs) / len(data), 4),
            "pair_wilson95": wilson(len(pairs), len(data)),
            "disputes": len(disputes),
            "pair_ids": pairs,
        }
    # contested: instances closed only by Vacates / Not followed signals
    ct = {e["target_doc_id"] for e in closing
          if e.get("relation", "").strip().lower() in CONTESTED}
    ct_inst = 0
    ct_pairs: list[str] = []
    ct_disputes: set[str] = set()
    for r in data:
        drop = [p["doc_id"] for p in r["passages"]
                if p.get("validity_status") == "closed" and p["doc_id"] in ct]
        if drop:
            ct_inst += len(drop)
            ct_pairs.append(r["pair_id"])
            ct_disputes.add(r["dispute_id"])
    out["contested"] = {
        "relations": list(CONTESTED),
        "closing_edges": len([e for e in closing
                              if e.get("relation", "").strip().lower() in CONTESTED]),
        "closed_instances": ct_inst,
        "csl_closed_instances": out["csl"]["closed_instances"],
        "share_of_csl_closed": round(ct_inst / out["csl"]["closed_instances"], 4),
        "wilson95": wilson(ct_inst, out["csl"]["closed_instances"]),
        "pairs": ct_pairs,
        "disputes": sorted(ct_disputes),
    }
    # Prediction-free literal bound, conditional on the reported seed-0 no-gate
    # confusion (TP 30, FP 10, FN 0; Table 1 of the paper).  Only the literal
    # pairs (all gold-NO) can change input at all: each may flip FP->TN or
    # TN->FP (or stay), so F1 lies within the two extreme flips.
    lit_pairs = out["literal"]["closed_pairs"]
    tp, fp, fn = 30, 10, 0
    best = f1_counts(tp, fp - lit_pairs, fn)     # all literal pairs were FP -> TN
    worst = f1_counts(tp, fp + lit_pairs, fn)    # all literal pairs were TN -> FP
    base = f1_counts(tp, fp, fn)
    out["literal_bound"] = {
        "assumption_seed0_no_gate_confusion": {"tp": tp, "fp": fp, "fn": fn},
        "base_f1": round(base, 4),
        "flippable_pairs": lit_pairs,
        "best_f1": round(best, 4),
        "worst_f1": round(worst, 4),
        "best_delta": round(best - base, 4),
    }
    return out


def agreement_diagnostics(gold: list[str], annot: list[str]) -> dict:
    """Binary 2x2 agreement diagnostics (positive class = YES)."""
    n = len(gold)
    tp = sum(1 for g, a in zip(gold, annot) if g == "YES" and a == "YES")
    fn = sum(1 for g, a in zip(gold, annot) if g == "YES" and a == "NO")
    fp = sum(1 for g, a in zip(gold, annot) if g == "NO" and a == "YES")
    tn = sum(1 for g, a in zip(gold, annot) if g == "NO" and a == "NO")
    po = (tp + tn) / n
    p_yes_g = (tp + fn) / n
    p_yes_a = (tp + fp) / n
    pe_kappa = p_yes_g * p_yes_a + (1 - p_yes_g) * (1 - p_yes_a)
    kappa = (po - pe_kappa) / (1 - pe_kappa) if pe_kappa < 1 else 0.0
    pbar = (p_yes_g + p_yes_a) / 2.0
    pe_ac1 = 2.0 * pbar * (1.0 - pbar)
    ac1 = (po - pe_ac1) / (1.0 - pe_ac1) if pe_ac1 < 1 else 0.0
    pabak = 2.0 * po - 1.0
    prev_index = abs(tp - tn) / n
    bias_index = abs(fp - fn) / n
    return {
        "n": n,
        "confusion": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
        "observed_agreement": round(po, 4),
        "accuracy": round(po, 4),
        "accuracy_wilson95": wilson(tp + tn, n),
        "cohen_kappa": round(kappa, 4),
        "pabak": round(pabak, 4),
        "gwet_ac1": round(ac1, 4),
        "prevalence_index": round(prev_index, 4),
        "bias_index": round(bias_index, 4),
        "discordant": {"gold_no_annot_yes": fp, "gold_yes_annot_no": fn},
        "mcnemar_exact_p": round(ai.mcnemar_exact(fp, fn), 4),
        "prevalence_yes_gold": round(p_yes_g, 4),
        "prevalence_yes_annot": round(p_yes_a, 4),
    }


def compute(data: list[dict], edges: list[dict], annotations: list[dict],
            mapping: dict) -> dict:
    gold_by_blind = {k: str(v["gold"]) for k, v in mapping.items()}
    gold: list[str] = []
    annot: list[str] = []
    strata: dict[str, dict] = {"High": {"gold": [], "annot": []},
                               "Medium": {"gold": [], "annot": []},
                               "Low": {"gold": [], "annot": []}}
    for row in annotations:
        bid = str(row["blinded_id"]).strip()
        if bid not in gold_by_blind:
            continue
        lab = str(row.get("annotator_label", "")).strip().upper()
        conf = str(row.get("annotator_confidence", "")).strip()
        if lab not in ("YES", "NO"):
            continue
        gold.append(gold_by_blind[bid])
        annot.append(lab)
        if conf in strata:
            strata[conf]["gold"].append(gold_by_blind[bid])
            strata[conf]["annot"].append(lab)
    out = {
        "analysis": "closure_readings_audit",
        "note": ("Committed-data audit only (100-pair file, 49-authority closing-edge table, "
                 "returned single non-author annotation); offline, no model call, no new "
                 "annotation, no stored prediction file read."),
        "passage_instances_total": sum(len(r["passages"]) for r in data),
        "pairs_total": len(data),
        "closure_readings": closure_ladder(data, edges),
        "agreement": {
            "all": agreement_diagnostics(gold, annot),
            "strata": {k: agreement_diagnostics(v["gold"], v["annot"])
                       for k, v in strata.items() if v["gold"]},
        },
    }
    return out


def render_md(res: dict) -> str:
    cr = res["closure_readings"]
    L = ["# Closure-reading ladder and label-agreement diagnostics (committed data only)", ""]
    L.append("Offline and deterministic: no model call, no new annotation, no stored prediction file. "
             "Counts of closing edges, closed passage instances and pairs come from "
             "`data/plre_test_100.confirmed.jsonl` and `data/authority_graph_edges.csv`; agreement "
             "diagnostics come from the returned single non-author annotation scored as received.")
    L.append("")
    L.append("## Closure readings")
    L.append("")
    L.append("| Reading | relations | closing edges | closed instances | Wilson 95% | closed pairs | Wilson 95% | disputes |")
    L.append("|---|---|---:|---:|---|---:|---|---:|")
    for key in ("literal", "broad", "csl"):
        r = cr[key]
        L.append(f"| {key} | {', '.join(r['relations'])} | {r['closing_edges']} | "
                 f"{r['closed_instances']}/{r['instances_total']} "
                 f"({100*r['closed_instances']/r['instances_total']:.1f}%) | "
                 f"[{r['instance_wilson95'][0]:.3f},{r['instance_wilson95'][1]:.3f}] | "
                 f"{r['closed_pairs']}/{r['pairs_total']} | "
                 f"[{r['pair_wilson95'][0]:.3f},{r['pair_wilson95'][1]:.3f}] | {r['disputes']} |")
    ct = cr["contested"]
    L.append("")
    L.append(f"Contested signals ({', '.join(ct['relations'])}): {ct['closed_instances']}/"
             f"{ct['csl_closed_instances']} CSL-closed instances = "
             f"{100*ct['closed_instances']/ct['csl_closed_instances']:.1f}% "
             f"(Wilson 95% [{ct['wilson95'][0]:.3f},{ct['wilson95'][1]:.3f}]); pairs {', '.join(ct['pairs'])}; "
             f"disputes {', '.join(ct['disputes'])}.")
    lb = cr["literal_bound"]
    L.append("")
    L.append(f"Literal-reading bound (conditional on the reported seed-0 no-gate confusion TP {lb['assumption_seed0_no_gate_confusion']['tp']}, "
             f"FP {lb['assumption_seed0_no_gate_confusion']['fp']}, FN {lb['assumption_seed0_no_gate_confusion']['fn']}): "
             f"only {lb['flippable_pairs']} of 100 pair inputs can change at all, all gold-NO; F1 is confined to "
             f"[{lb['worst_f1']:.4f}, {lb['best_f1']:.4f}] (base {lb['base_f1']:.4f}; best case "
             f"+{lb['best_delta']:.4f}).")
    L.append("")
    L.append("## Agreement diagnostics (single non-author return)")
    L.append("")
    L.append("| subset | n | TP/FP/FN/TN | accuracy | kappa | PABAK | Gwet AC1 | prev. idx | bias idx | McNemar b/c (p) |")
    L.append("|---|---:|---|---:|---:|---:|---:|---:|---:|---|")
    for name, a in [("all", res["agreement"]["all"])] + \
                   [(k, v) for k, v in res["agreement"]["strata"].items()]:
        c = a["confusion"]
        d = a["discordant"]
        L.append(f"| {name} | {a['n']} | {c['TP']}/{c['FP']}/{c['FN']}/{c['TN']} | {a['accuracy']:.4f} | "
                 f"{a['cohen_kappa']:.4f} | {a['pabak']:.4f} | {a['gwet_ac1']:.4f} | {a['prevalence_index']:.2f} | "
                 f"{a['bias_index']:.2f} | {d['gold_no_annot_yes']}/{d['gold_yes_annot_no']} ({a['mcnemar_exact_p']:.4f}) |")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=HERE / "data" / "plre_test_100.confirmed.jsonl")
    ap.add_argument("--edges", type=Path, default=HERE / "data" / "authority_graph_edges.csv")
    ap.add_argument("--annotations", type=Path,
                    default=HERE / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv")
    ap.add_argument("--out", type=Path, default=HERE / "data" / "closure_readings_audit.json")
    ap.add_argument("--md", type=Path, default=None,
                    help="optional Markdown summary path (e.g. an outputs/ file; not committed)")
    args = ap.parse_args(argv)
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(args.edges.open(encoding="utf-8")))
    mapping, _src = sh100.load_key(args.data, None)
    annotations = sh100._read_csv_rows(args.annotations)
    res = compute(data, edges, annotations, mapping)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    if args.md is not None:
        args.md.parent.mkdir(parents=True, exist_ok=True)
        args.md.write_text(render_md(res), encoding="utf-8")
    print(render_md(res))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
