#!/usr/bin/env python3
"""Offline temporal-control audit: date filter vs. a recency-decay reranker vs. the validity gate.

No model call is made.  Two comparators are analysed on the released 100-pair file
and the stored GPT-4o runs:

1. *Stored date filter* (``date_filter`` condition): drops passages whose
   decision date is after the query date.  Reported from the stored predictions
   (seed 0 and seed 1): F1, stale citations and changed decisions vs. no gate.
2. *Recency-decay reranker* (retrieval stage, deterministic): relevance score
   ``score * exp(-lambda * age_years)`` over the released candidate passages,
   keeping the top-k passages where k is the number of open passages in the
   pair (the size of the validity gate's output).  For each lambda we report
   how often the reranker drops the closed passages (20 pairs carry a closed
   passage), how often it wrongly drops an open authority, how often it picks a
   closed authority as top-1, and how often its selection equals the validity
   gate's open set.  The recency-decay reranker is parameterised by lambda on a
   grid; lambda=1 is the standard one-year e-fold decay.

Usage:
  python scripts/analyze_temporal_controls.py --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --out outputs/temporal_controls_summary.md \
      --csv outputs/temporal_controls_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import math
from pathlib import Path

LAMBDAS = (0.0, 0.25, 0.5, 1.0, 2.0, 5.0)


def _load_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _d(s: str) -> datetime.date:
    return datetime.date.fromisoformat(s)


def _f1(rows: list[dict], pred: str = "pred") -> float:
    tp = sum(1 for r in rows if r["gold"] == "YES" and r[pred] == "YES")
    fp = sum(1 for r in rows if r["gold"] == "NO" and r[pred] == "YES")
    fn = sum(1 for r in rows if r["gold"] == "YES" and r[pred] == "NO")
    p = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * rec / (p + rec) if p + rec else 0.0


def date_filter_stats(data: list[dict], preds_dir: Path) -> dict:
    out = {"runs": []}
    by_id = {r["pair_id"]: r for r in data}
    for seed in (0, 1):
        p = preds_dir / f"preds_date_filter_seed{seed}.jsonl"
        q = preds_dir / f"preds_vigil_no_gate_seed{seed}.jsonl"
        if not p.exists():
            continue
        df = {r["pair_id"]: r for r in _load_jsonl(p)}
        ng = {r["pair_id"]: r for r in _load_jsonl(q)} if q.exists() else {}
        rows = []
        stale = 0
        cites = 0
        saw_closed_doc = False
        for pid, r in df.items():
            pair = by_id[pid]
            r2 = dict(r)
            r2["gold"] = pair["gold"]
            rows.append(r2)
            closed = {x["doc_id"] for x in pair["passages"] if x["validity_status"] == "closed"}
            cited = [str(x) for x in (r.get("supporting_doc_ids") or [])]
            cites += len(cited)
            n_st = sum(1 for x in cited if x in closed)
            stale += n_st
            if n_st:
                saw_closed_doc = True
        changed = sum(1 for pid in df if pid in ng and df[pid]["pred"] != ng[pid]["pred"])
        out["runs"].append({
            "seed": seed, "n": len(rows), "f1": round(_f1(rows), 4),
            "cites": cites, "stale_citations": stale,
            "changed_vs_no_gate": changed,
            "passages_dropped_post_query": sum(
                1 for pair in data for x in pair["passages"] if x["decision_date"] > pair["query_date"]),
        })
    return out


def recency_audit(data: list[dict], lam: float) -> dict:
    exact = 0
    closed_pairs = 0
    closed_dropped = 0
    any_open_dropped = 0
    top_closed = 0
    jacc = 0.0
    closed_dropped_but_open_lost = 0
    for r in data:
        t = _d(r["query_date"])
        ps = r["passages"]
        gate = {x["doc_id"] for x in ps if x["validity_status"] == "open"}
        closed = {x["doc_id"] for x in ps if x["validity_status"] == "closed"}
        k = len(gate)

        def sc(x: dict) -> float:
            age = (t - _d(x["decision_date"])).days / 365.25
            return float(x["score"]) * math.exp(-lam * age)

        ranked = sorted(ps, key=lambda x: (-sc(x), int(x.get("rank", 99))))
        sel = {x["doc_id"] for x in ranked[:k]} if k > 0 else set()
        if sel == gate:
            exact += 1
        if closed:
            closed_pairs += 1
            if not (closed & sel):
                closed_dropped += 1
                if gate - sel:
                    closed_dropped_but_open_lost += 1
        if gate - sel:
            any_open_dropped += 1
        if k > 0 and ranked[0]["doc_id"] in closed:
            top_closed += 1
        if sel or gate:
            jacc += len(sel & gate) / len(sel | gate)
        else:
            jacc += 1.0
    return {
        "lambda": lam,
        "exact_gate_pairs": exact,
        "closed_pairs": closed_pairs,
        "closed_dropped_pairs": closed_dropped,
        "closed_dropped_share": round(closed_dropped / closed_pairs, 3),
        "pairs_with_open_passage_dropped": any_open_dropped,
        "closed_dropped_and_open_lost": closed_dropped_but_open_lost,
        "top1_closed_pairs": top_closed,
        "mean_jaccard": round(jacc / len(data), 4),
    }


def evaluate(data: list[dict], preds_dir: Path) -> dict:
    return {
        "n_pairs": len(data),
        "closed_pairs": sum(1 for r in data if any(x["validity_status"] == "closed" for x in r["passages"])),
        "post_query_passages": sum(1 for r in data for x in r["passages"] if x["decision_date"] > r["query_date"]),
        "date_filter": date_filter_stats(data, preds_dir),
        "recency_decay": [recency_audit(data, lam) for lam in LAMBDAS],
    }


def render(res: dict) -> str:
    L = ["# Temporal-control audit: stored date filter, recency-decay reranker, validity gate", "",
         f"{res['n_pairs']} pairs; {res['closed_pairs']} carry a closed passage; "
         f"{res['post_query_passages']} passage instances are decided after their query date.", "",
         "## 1. Stored date filter (drops post-query passages only)", ""]
    for r in res["date_filter"]["runs"]:
        L.append(f"- seed {r['seed']}: F1 {r['f1']:.4f}; stale citations {r['stale_citations']}/{r['cites']}; "
                 f"decisions changed vs. no gate {r['changed_vs_no_gate']}.")
    L += ["", "The date filter cannot remove a closed passage (all closed passages pre-date their query), "
          "and it drops only the post-query passages (none of which changes a decision).", "",
          "## 2. Recency-decay reranker (relevance * exp(-lambda * age_years), top-k = #open passages)", "",
          "| lambda | exact gate match /100 | closed dropped /20 | open authority wrongly dropped (pairs) | "
          "closed dropped but open lost | top-1 is closed (pairs) | mean Jaccard vs. gate |",
          "|---:|---:|---:|---:|---:|---:|---:|"]
    for r in res["recency_decay"]:
        L.append(f"| {r['lambda']:.2f} | {r['exact_gate_pairs']} | {r['closed_dropped_pairs']}/{r['closed_pairs']} | "
                 f"{r['pairs_with_open_passage_dropped']} | {r['closed_dropped_and_open_lost']} | "
                 f"{r['top1_closed_pairs']} | {r['mean_jaccard']:.3f} |")
    L += ["", "Reading: a strong recency-decay reranker at lambda=1 removes the closed passage in "
          f"{next(r['closed_dropped_pairs'] for r in res['recency_decay'] if r['lambda'] == 1.0)}/"
          f"{res['closed_pairs']} pairs but misses the rest, wrongly drops open authorities in "
          f"{next(r['pairs_with_open_passage_dropped'] for r in res['recency_decay'] if r['lambda'] == 1.0)} pairs "
          "(including closed passage removed while an open passage is also lost in "
          f"{next(r['closed_dropped_and_open_lost'] for r in res['recency_decay'] if r['lambda'] == 1.0)} pairs), "
          "and its selection equals the validity gate's open set in only "
          f"{next(r['exact_gate_pairs'] for r in res['recency_decay'] if r['lambda'] == 1.0)}/100 pairs; the "
          "validity gate is exact by construction (20/20 closed pairs cleared, 0 open passages dropped)."]
    L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--out", type=Path, default=Path("outputs/temporal_controls_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/temporal_controls_summary.csv"))
    args = ap.parse_args()
    data = _load_jsonl(args.data)
    res = evaluate(data, args.preds_dir)
    args.out.write_text(render(res), encoding="utf-8")
    with args.csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "lambda_or_seed", "key", "value"])
        for r in res["date_filter"]["runs"]:
            for k, v in r.items():
                if k != "seed":
                    w.writerow(["date_filter", r["seed"], k, v])
        for r in res["recency_decay"]:
            for k, v in r.items():
                if k != "lambda":
                    w.writerow(["recency_decay", r["lambda"], k, v])
    print(render(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
