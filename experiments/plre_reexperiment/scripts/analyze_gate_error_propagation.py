#!/usr/bin/env python3
# Scope: P2 relation/action ratios (33/162, 7/156) do not identify binary dated closure FNR/FPR.
# All downstream injections using those numbers are hypothetical scenarios, not measured closure-state performance.
"""Extraction-error propagation and extended retrieval-stage comparators (offline).

Two questions from the reviews are answered without any model call:

1. Oracle vs. extracted validity status (W3 / Q3).  The primary gate conditions
   remove passages marked closed in the released registry (an oracle validity
   interval).  No end-to-end LLM run with the extractor's predicted statuses is
   reported.  From the confirmed 100-pair file (243 passage instances: 21
   closed, 179 open, 36 narrowed, 7 cautionary; 20 pairs carry at least one
   closed passage) and the historical Protocol P2 action-agreement rates
   (missed negative-treatment actions 33/162 = 20.4%, action-changing false
   actions 7/156 = 4.5%; Appendix C), this script quantifies what an extracted
   status layer with those rates would do to the gate's removal decision,
   under a stated model: every closed passage instance is read open with
   probability p_miss, every open instance is read closed with probability
   p_false, independently (closed miss is also evaluated clustered per closing
   edge).  It reports expected cleared closed passages, expected dropped open
   passages, the probability of reproducing the oracle decision exactly, and
   a 10,000-draw Monte Carlo distribution.  This is a model-based propagation,
   not a measurement of an extracted-status end-to-end LLM run, and the 4.5%
   rate includes down-weighting false actions (not a state FPR).

2. Extended deterministic retrieval-stage comparators (W5 / Q5).  The same
   audit adds a BM25 x recency hybrid (score x exp(-lambda age), top-k = the
   number of open passages) and a date-then-BM25 selector (drop passages after
   query_date, then BM25 top-k) to the comparator set of
   analyze_baselines_primary.py, with the same stale-elimination / open
   false-drop metrics.  No accuracy claim is made for them.

Every number is deterministic from the confirmed 100-pair file and the released
49-authority subgraph.  No API call and no new annotation.

Usage
  python scripts/analyze_gate_error_propagation.py \
      --data data/plre_test_100.confirmed.jsonl \
      --out outputs/gate_error_propagation_summary.md \
      --out-csv outputs/gate_error_propagation_summary.csv \
      --out-json outputs/gate_error_propagation_summary.json
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

import analyze_baselines_primary as abp
import analyze_weighting_paths as awp

SEED = 20261224
N_DRAWS = 10000
HYBRID_LAMBDAS = (0.1, 0.25, 0.5, 1.0, 2.0)
EXP = Path(__file__).resolve().parents[1]


def _d(s: str) -> datetime.date:
    return datetime.date.fromisoformat(s)


def _age_years(pair: dict, p: dict) -> float:
    return (_d(pair["query_date"]) - _d(p["decision_date"])).days / 365.25


def select_bm25_recency(pair: dict, scores: dict[str, float], lam: float) -> tuple[set[str], list[str]]:
    """Hybrid: normalised BM25 x exp(-lambda * age), top-k = #open passages."""
    mx = max(scores.values()) if scores else 0.0
    sc = {}
    for p in pair["passages"]:
        b = (scores.get(p["doc_id"], 0.0) / mx) if mx > 0 else 0.0
        sc[p["doc_id"]] = b * math.exp(-lam * _age_years(pair, p))
    k = sum(1 for p in pair["passages"] if p["validity_status"] == "open")
    ordered = [p["doc_id"] for p in abp._order_by_selector(pair, sc)]
    kept = ordered[:k]
    return set(kept), kept


def select_date_then_bm25(pair: dict, scores: dict[str, float]) -> tuple[set[str], list[str]]:
    """Drop passages decided after query_date, then BM25 top-k (k = #open)."""
    k = sum(1 for p in pair["passages"] if p["validity_status"] == "open")
    eligible = {p["doc_id"] for p in pair["passages"] if p["decision_date"] <= pair["query_date"]}
    ordered = [p["doc_id"] for p in abp._order_by_selector(pair, scores) if p["doc_id"] in eligible]
    kept = ordered[:k]
    return set(kept), kept


def propagation(data: list[dict], n_draws: int = N_DRAWS, seed: int = SEED) -> dict:
    status = defaultdict(int)
    closed_per_pair = []
    open_per_pair = []
    closed_docs = defaultdict(int)
    for r in data:
        c = o = 0
        for p in r["passages"]:
            s = p["validity_status"]
            status[s] += 1
            if s == "closed":
                c += 1
                closed_docs[p["doc_id"]] += 1
            elif s == "open":
                o += 1
        closed_per_pair.append(c)
        open_per_pair.append(o)
    closed_inst = status["closed"]
    open_inst = status["open"]
    closed_pairs = sum(1 for c in closed_per_pair if c > 0)
    p_miss = awp.P2_MISSED_ACTIONS / awp.P2_NEG_ACTIONS
    p_false = awp.P2_FALSE_ACTIONS / awp.P2_PRED_ACTIONS

    # Instance-independent model (analytic expectations).
    exp_closed_cleared = closed_inst * (1 - p_miss)
    exp_open_dropped = open_inst * p_false
    exp_closed_pairs_cleared = sum((1 - p_miss) ** c for c in closed_per_pair if c > 0)
    exp_pairs_open_dropped = sum(1 - (1 - p_false) ** o for o in open_per_pair if o > 0)
    p_all_closed_cleared = (1 - p_miss) ** closed_inst
    p_no_open_drop = (1 - p_false) ** open_inst
    p_exact_oracle = p_all_closed_cleared * p_no_open_drop

    rng = np.random.default_rng(seed)
    # Vectorised Monte Carlo for the instance-independent model.
    miss_c = (rng.random((n_draws, closed_inst)) < p_miss).sum(axis=1)   # closed instances missed
    false_d = (rng.random((n_draws, open_inst)) < p_false).sum(axis=1)   # open instances dropped
    cleared = closed_inst - miss_c
    mc = {
        "n_draws": n_draws, "seed": seed,
        "closed_cleared_mean": float(cleared.mean()),
        "closed_cleared_q025": float(np.percentile(cleared, 2.5)),
        "closed_cleared_median": float(np.median(cleared)),
        "closed_cleared_q975": float(np.percentile(cleared, 97.5)),
        "open_dropped_mean": float(false_d.mean()),
        "open_dropped_q025": float(np.percentile(false_d, 2.5)),
        "open_dropped_median": float(np.median(false_d)),
        "open_dropped_q975": float(np.percentile(false_d, 97.5)),
        "prob_all_closed_cleared": float(np.mean(cleared == closed_inst)),
        "prob_no_open_drop": float(np.mean(false_d == 0)),
        "prob_exact_oracle_decision": float(np.mean((cleared == closed_inst) & (false_d == 0))),
    }

    # Closing-edge-clustered miss model (9 closing edges; target authority's
    # instances stay in context when its closing edge is missed).
    edges_path = EXP / "data" / "authority_graph_edges.csv"
    edge_rows = list(csv.DictReader(edges_path.open(encoding="utf-8"))) if edges_path.exists() else []
    closing_edges = [e for e in edge_rows if e.get("kind") == "closing"]
    targets = sorted({e["target_doc_id"] for e in closing_edges})
    inst_by_doc = {}
    for r in data:
        for p in r["passages"]:
            if p["validity_status"] == "closed":
                inst_by_doc[p["doc_id"]] = inst_by_doc.get(p["doc_id"], 0) + 1
    # missing any closing edge of a target leaves its instances uncleared
    edge_miss = rng.random((n_draws, len(closing_edges))) < p_miss
    missed_targets_per_draw = defaultdict(int)
    for j, e in enumerate(closing_edges):
        missed_targets_per_draw[e["target_doc_id"] + "#" + str(j)] = edge_miss[:, j]
    # a target is missed if at least one of its closing edges is missed
    target_miss = np.zeros((n_draws, len(targets)), dtype=bool)
    for j, e in enumerate(closing_edges):
        ti = targets.index(e["target_doc_id"])
        target_miss[:, ti] |= edge_miss[:, j]
    missed_inst = np.zeros(n_draws, dtype=int)
    for ti, doc in enumerate(targets):
        missed_inst += target_miss[:, ti].astype(int) * inst_by_doc.get(doc, 0)
    # closed doc ids in pairs not covered by a closing edge (if any) are excluded from this model
    covered_inst = sum(inst_by_doc.get(t, 0) for t in targets)
    cluster = {
        "closing_edges": len(closing_edges), "targets": len(targets),
        "closed_instance_covered_by_closing_edges": int(covered_inst),
        "closed_instance_total": int(closed_inst),
        "expected_closed_cleared": float(closed_inst - p_miss * covered_inst),
        "prob_all_covered_closed_cleared": float((1 - p_miss) ** len(closing_edges)) if closing_edges else None,
        "mc_closed_cleared_mean": float((closed_inst - missed_inst).mean()),
        "mc_closed_cleared_q025": float(np.percentile(closed_inst - missed_inst, 2.5)),
        "mc_closed_cleared_q975": float(np.percentile(closed_inst - missed_inst, 97.5)),
        "note": ("Closing edges missed independently with the P2 missed-action rate; all closed passage "
                 "instances of the target authority stay in context when its closing edge is missed. "
                 "Open-passage false drops are not modelled here (instance model above)."),
    }
    return {
        "status_counts": dict(status),
        "closed_carrying_pairs": int(closed_pairs),
        "closed_doc_ids": dict(sorted(closed_docs.items())),
        "p2_rates": {"missed_actions": awp.P2_MISSED_ACTIONS, "negative_actions": awp.P2_NEG_ACTIONS,
                     "p_miss": round(p_miss, 6), "false_actions": awp.P2_FALSE_ACTIONS,
                     "predicted_actions": awp.P2_PRED_ACTIONS, "p_false": round(p_false, 6),
                     "point_in_time_validity_accuracy": awp.P2_VALIDITY_ACC},
        "instance_independent_model": {
            "closed_instances": int(closed_inst), "open_instances": int(open_inst),
            "expected_closed_cleared": round(exp_closed_cleared, 4),
            "expected_closed_cleared_share": round(exp_closed_cleared / closed_inst, 6),
            "expected_closed_missed": round(closed_inst - exp_closed_cleared, 4),
            "expected_open_dropped": round(exp_open_dropped, 4),
            "expected_open_dropped_share": round(exp_open_dropped / open_inst, 6),
            "expected_closed_pairs_fully_cleared": round(exp_closed_pairs_cleared, 4),
            "expected_pairs_with_an_open_drop": round(exp_pairs_open_dropped, 4),
            "prob_all_closed_cleared": float(p_all_closed_cleared),
            "prob_no_open_drop": float(p_no_open_drop),
            "prob_exact_oracle_decision": float(p_exact_oracle),
        },
        "monte_carlo_instance_model": mc,
        "closing_edge_clustered_model": cluster,
    }


def comparators(data: list[dict]) -> dict:
    scores = abp.bm25_scores(data)
    rows = []
    rows.append({"selector": "No filter (all candidates)", "lambda": None, **abp._row_for(data, abp.select_none)})
    rows.append({"selector": "Exact-date filter", "lambda": None, **abp._row_for(data, abp.select_date_filter)})
    rows.append({"selector": "BM25 top-k", "lambda": None,
                 **abp._row_for(data, lambda r: abp.select_bm25(r, scores[r["pair_id"]]))})
    for lam in HYBRID_LAMBDAS:
        rows.append({"selector": f"BM25 x recency (lambda={lam})", "lambda": lam,
                     **abp._row_for(data, lambda r, lam=lam: select_bm25_recency(r, scores[r["pair_id"]], lam))})
    rows.append({"selector": "Date then BM25 top-k", "lambda": None,
                 **abp._row_for(data, lambda r: select_date_then_bm25(r, scores[r["pair_id"]]))})
    rows.append({"selector": "Recency-decay (lambda=1, top-k)", "lambda": 1.0,
                 **abp._row_for(data, lambda r: abp.select_recency_topk(r, 1.0))})
    graph_closed = abp.load_graph_closed_docs(EXP / "outputs" / "courtlistener_primary_verification.json") \
        if (EXP / "outputs" / "courtlistener_primary_verification.json").exists() else set()
    rows.append({"selector": "Citation-only (no validity)", "lambda": None,
                 **abp._row_for(data, lambda r: abp.select_citation_only(r, graph_closed))})
    rows.append({"selector": "Oracle validity interval (= gate only)", "lambda": None,
                 **abp._row_for(data, abp.select_oracle_interval)})
    return {"rows": rows}


def compute(data: list[dict], n_draws: int = N_DRAWS, seed: int = SEED) -> dict:
    return {
        "analysis": "gate_error_propagation_and_extended_comparators",
        "note": ("Model-based propagation of the measured P2 extraction error rates to the 100-pair "
                 "gate's removal decision, and two additional deterministic retrieval-stage comparators. "
                 "No model call, no end-to-end extracted-status LLM run and no new annotation."),
        "seed": int(seed), "n_draws": int(n_draws),
        "propagation": propagation(data, n_draws=n_draws, seed=seed),
        "comparators": comparators(data),
    }


def render_md(res: dict) -> str:
    p = res["propagation"]
    ii = p["instance_independent_model"]
    mc = p["monte_carlo_instance_model"]
    ce = p["closing_edge_clustered_model"]
    L = ["# Extraction-error propagation and extended retrieval-stage comparators (offline)", ""]
    L.append("Model-based propagation from the illustrative parameters (not measured state rates) to the 100-pair gate removal decision, and two "
             "deterministic comparator extensions. No model call and no end-to-end extracted-status LLM run.")
    L.append("")
    sc = p["status_counts"]
    L.append(f"Released passage instances: {sum(sc.values())} = open {sc.get('open', 0)}, narrowed {sc.get('narrowed', 0)}, "
             f"closed {sc.get('closed', 0)}, cautionary {sc.get('cautionary', 0)}; closed-carrying pairs "
             f"{p['closed_carrying_pairs']}; closed doc ids {p['closed_doc_ids']}.")
    L.append(f"P2 rates used: missed actions {p['p2_rates']['missed_actions']}/{p['p2_rates']['negative_actions']} = "
             f"{p['p2_rates']['p_miss']:.4f}; false actions {p['p2_rates']['false_actions']}/{p['p2_rates']['predicted_actions']} = "
             f"{p['p2_rates']['p_false']:.4f}.")
    L.append("")
    L.append("## 1. Instance-independent propagation (closed missed with p_miss, open falsely dropped with p_false)")
    L.append("")
    L.append(f"- Expected closed cleared: {ii['expected_closed_cleared']:.2f}/{ii['closed_instances']} "
             f"({ii['expected_closed_cleared_share']*100:.1f}%), i.e. {ii['expected_closed_missed']:.2f} closed instances stay in context.")
    L.append(f"- Expected open dropped: {ii['expected_open_dropped']:.2f}/{ii['open_instances']} "
             f"({ii['expected_open_dropped_share']*100:.1f}%).")
    L.append(f"- Expected closed-carrying pairs fully cleared: {ii['expected_closed_pairs_fully_cleared']:.2f}/{p['closed_carrying_pairs']}; "
             f"expected pairs with at least one open drop: {ii['expected_pairs_with_an_open_drop']:.2f}/100.")
    L.append(f"- P(all 21 closed cleared) = {ii['prob_all_closed_cleared']:.4g}; P(no open drop) = {ii['prob_no_open_drop']:.4g} "
             f"(= P(exact oracle decision) {ii['prob_exact_oracle_decision']:.3g}).")
    L.append("")
    L.append(f"Monte Carlo ({mc['n_draws']:,} draws, seed {mc['seed']}): closed cleared mean {mc['closed_cleared_mean']:.2f} "
             f"[2.5%, 97.5%] = [{mc['closed_cleared_q025']:.1f}, {mc['closed_cleared_q975']:.1f}]; open dropped mean "
             f"{mc['open_dropped_mean']:.2f} [{mc['open_dropped_q025']:.1f}, {mc['open_dropped_q975']:.1f}]; "
             f"P(all closed cleared) {mc['prob_all_closed_cleared']:.4g}; P(0 open drops) {mc['prob_no_open_drop']:.4g}; "
             f"P(exact oracle decision) {mc['prob_exact_oracle_decision']:.3g}.")
    L.append("")
    L.append("## 2. Closing-edge-clustered miss model (9 closing edges; target's instances stay when its edge is missed)")
    L.append("")
    L.append(f"- Closing edges {ce['closing_edges']}, target authorities {ce['targets']}, closed instances covered "
             f"{ce['closed_instance_covered_by_closing_edges']}/{ce['closed_instance_total']}.")
    L.append(f"- Expected closed cleared {ce['expected_closed_cleared']:.2f}/{ce['closed_instance_total']}; "
             f"P(all covered closed cleared) = {ce['prob_all_covered_closed_cleared']:.4g}; Monte Carlo mean "
             f"{ce['mc_closed_cleared_mean']:.2f} [{ce['mc_closed_cleared_q025']:.1f}, {ce['mc_closed_cleared_q975']:.1f}].")
    L.append("")
    L.append("## 3. Extended deterministic retrieval-stage comparators (no LLM call; no accuracy claim)")
    L.append("")
    L.append("| Selector | Closed inst. cleared /21 | Closed pairs cleared /20 | Open inst. dropped /179 | Open pairs dropped /100 | Top-1 closed /100 |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for r in res["comparators"]["rows"]:
        L.append(f"| {r['selector']} | {r['closed_inst_cleared']} | {r['closed_pairs_cleared']} | "
                 f"{r['open_inst_dropped']} | {r['open_pairs_dropped']} | {r['top1_closed_pairs']} |")
    L.append("")
    L.append(f"Answer to Q3/W3: at the illustrative parameters (not measured state rates) an extracted-status gate would be expected to leave about "
             f"{ii['expected_closed_missed']:.1f} of {ii['closed_instances']} closed passages and to drop about "
             f"{ii['expected_open_dropped']:.1f} of {ii['open_instances']} open passages per run, and the chance that it "
             f"reproduces the oracle removal decision exactly is {ii['prob_exact_oracle_decision']:.2g} under independence "
             f"(closing-edge-clustered miss model: {ce['prob_all_covered_closed_cleared']:.3g} chance all closed cleared); "
             "the oracle gate is a validity reference, not an F1 upper bound. The 4.5% rate includes "
             "down-weighting false actions, so the hypothetical open-drop expectation is not a bound on actual false closure.")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "value"])
        p = res["propagation"]; ii = p["instance_independent_model"]; mc = p["monte_carlo_instance_model"]; ce = p["closing_edge_clustered_model"]
        for k, v in p["p2_rates"].items():
            w.writerow(["p2_rates", k, v])
        for k, v in ii.items():
            w.writerow(["instance_independent_model", k, v])
        for k, v in mc.items():
            w.writerow(["monte_carlo_instance_model", k, v])
        for k, v in ce.items():
            w.writerow(["closing_edge_clustered_model", k, v])
        for r in res["comparators"]["rows"]:
            w.writerow(["comparator", r["selector"],
                        json.dumps({k: r[k] for k in ("closed_inst_cleared", "closed_pairs_cleared",
                                                      "open_inst_dropped", "open_pairs_dropped",
                                                      "top1_closed_pairs", "stale_elim_rate_inst",
                                                      "open_false_drop_rate_inst")})])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--n-draws", type=int, default=N_DRAWS)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", type=Path, default=Path("outputs/gate_error_propagation_summary.md"))
    ap.add_argument("--out-csv", type=Path, default=Path("outputs/gate_error_propagation_summary.csv"))
    ap.add_argument("--out-json", type=Path, default=Path("outputs/gate_error_propagation_summary.json"))
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = compute(data, n_draws=args.n_draws, seed=args.seed)
    args.out_json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.out_csv, res)
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
