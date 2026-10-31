#!/usr/bin/env python3
"""Pull out PLRE pairs for error analysis from per-instance predictions.

Compares a gated system (default vigil_full) with an ungated one (default
vigil_no_gate) on the same seed and writes:

  error_analysis_seed{S}.csv   one row per selected pair, with an empty
                               manual_label column for human annotation
  error_analysis_seed{S}.md    counts plus up to --examples pairs per bucket

Buckets (mechanical, from labels and cited documents only):
  gate_fixed    gated correct, ungated wrong (the gate changed the outcome)
  gate_broke    gated wrong, ungated correct
  both_wrong    both wrong
  gated_fp      gated predicts YES on a gold NO (subset of gated errors)
  gated_fn      gated predicts NO on a gold YES (subset of gated errors)

Legal error types (missed extraction, narrowing misjudged, product/theory
mismatch) cannot be inferred automatically; annotators fill manual_label.
This script only reorganizes predictions; it produces no new results.

Usage:
  python error_analysis.py --data ../data/plre_test.jsonl \
      --pred-glob "../outputs/preds_*.jsonl" --seed 0
"""
from __future__ import annotations

import argparse
import csv
import glob
from collections import Counter
from pathlib import Path

from compute_metrics import annotate, closed_ids_by_pair, load_jsonl

FIELDS = [
    "bucket", "pair_id", "gold", "gated_pred", "ungated_pred", "is_stale_distractor",
    "query_date", "product_attribute", "risk_theory",
    "gated_cited", "ungated_cited", "ungated_cited_closed", "removed_by_gate",
    "gated_cited_statuses", "gated_unknown_cited", "manual_label",
]


def statuses(pair: dict) -> dict[str, str]:
    return {str(p.get("doc_id")): str(p.get("validity_status", "unknown")) for p in pair.get("passages", [])}


def bucket_of(gold: str, a: str, b: str) -> str | None:
    a_ok, b_ok = a == gold, b == gold
    if a_ok and not b_ok:
        return "gate_fixed"
    if b_ok and not a_ok:
        return "gate_broke"
    if not a_ok and not b_ok:
        return "both_wrong"
    return None


def build_rows(data: list[dict], preds: list[dict], gated: str, ungated: str, seed: int) -> list[dict]:
    by_pair = {r["pair_id"]: r for r in data}
    rows = annotate(preds, closed_ids_by_pair(data))
    a = {r["pair_id"]: r for r in rows if r["system"] == gated and r.get("seed") == seed}
    b = {r["pair_id"]: r for r in rows if r["system"] == ungated and r.get("seed") == seed}
    out = []
    for pid in sorted(set(a) & set(b)):
        ra, rb, pair = a[pid], b[pid], by_pair.get(pid, {})
        st = statuses(pair)
        cited_a = [str(i) for i in ra.get("supporting_doc_ids") or []]
        cited_b = [str(i) for i in rb.get("supporting_doc_ids") or []]
        common = {
            "pair_id": pid, "gold": ra["gold"], "gated_pred": ra["pred"], "ungated_pred": rb["pred"],
            "is_stale_distractor": ra["is_stale_distractor"],
            "query_date": pair.get("query_date", ""),
            "product_attribute": str(pair.get("product_attribute", ""))[:300],
            "risk_theory": str(pair.get("risk_theory", ""))[:300],
            "gated_cited": " ".join(cited_a), "ungated_cited": " ".join(cited_b),
            "ungated_cited_closed": " ".join(i for i in cited_b if st.get(i) == "closed"),
            "removed_by_gate": " ".join(sorted(set(rb.get("shown_doc_ids") or []) - set(ra.get("shown_doc_ids") or []))),
            "gated_cited_statuses": " ".join(f"{i}:{st.get(i, 'not_in_data')}" for i in cited_a),
            "gated_unknown_cited": ra["n_unknown_cited"], "manual_label": "",
        }
        bucket = bucket_of(ra["gold"], ra["pred"], rb["pred"])
        if bucket:
            out.append({"bucket": bucket, **common})
        if ra["pred"] != ra["gold"]:
            out.append({"bucket": "gated_fp" if ra["pred"] == "YES" else "gated_fn", **common})
    return out


def write_outputs(rows: list[dict], n_pairs: int, out_dir: Path, seed: int, examples: int, gated: str, ungated: str) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"error_analysis_seed{seed}.csv"
    with csv_path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    counts = Counter(r["bucket"] for r in rows)
    order = ["gate_fixed", "gate_broke", "both_wrong", "gated_fp", "gated_fn"]
    lines = [f"# Error analysis: {gated} vs {ungated}, seed {seed}", "",
             f"Paired pairs: {n_pairs}", "", "| bucket | pairs | of which stale distractors |", "|---|---|---|"]
    for b in order:
        sel = [r for r in rows if r["bucket"] == b]
        lines.append(f"| {b} | {len(sel)} | {sum(bool(r['is_stale_distractor']) for r in sel)} |")
    lines += ["", "Fill `manual_label` in the CSV with a legal error type before reporting categories.", ""]
    for b in order:
        sel = [r for r in rows if r["bucket"] == b][:examples]
        if not sel:
            continue
        lines += [f"## {b} (first {len(sel)} of {counts[b]})", ""]
        for r in sel:
            lines += [f"- **{r['pair_id']}** gold={r['gold']} gated={r['gated_pred']} ungated={r['ungated_pred']}"
                      f" distractor={r['is_stale_distractor']} date={r['query_date']}",
                      f"  - attribute: {r['product_attribute']}",
                      f"  - theory: {r['risk_theory']}",
                      f"  - removed by gate: {r['removed_by_gate'] or '-'}; ungated cited closed: {r['ungated_cited_closed'] or '-'}",
                      f"  - gated cited: {r['gated_cited_statuses'] or '-'}"]
        lines.append("")
    md_path = out_dir / f"error_analysis_seed{seed}.md"
    md_path.write_text("\n".join(lines))
    return csv_path, md_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--pred-glob", default="../outputs/preds_*.jsonl")
    ap.add_argument("--gated", default="vigil_full")
    ap.add_argument("--ungated", default="vigil_no_gate")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--examples", type=int, default=5)
    ap.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parents[1] / "outputs")
    args = ap.parse_args()

    paths = [Path(p) for p in sorted(glob.glob(args.pred_glob))]
    if not paths:
        raise SystemExit(f"No prediction files matched {args.pred_glob}")
    data = load_jsonl(args.data)
    preds = [r for p in paths for r in load_jsonl(p)]
    systems = {r["system"] for r in preds}
    for s in (args.gated, args.ungated):
        if s not in systems:
            raise SystemExit(f"system {s!r} not found in predictions ({sorted(systems)})")
    rows = build_rows(data, preds, args.gated, args.ungated, args.seed)
    n_pairs = len({r["pair_id"] for r in preds if r["system"] == args.gated and r.get("seed") == args.seed}
                  & {r["pair_id"] for r in preds if r["system"] == args.ungated and r.get("seed") == args.seed})
    csv_path, md_path = write_outputs(rows, n_pairs, args.out_dir, args.seed, args.examples, args.gated, args.ungated)
    print(f"Wrote {csv_path}\nWrote {md_path}")


if __name__ == "__main__":
    main()
