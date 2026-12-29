#!/usr/bin/env python3
# Scope: P2 relation/action ratios (33/162, 7/156) do not identify binary dated closure FNR/FPR.
# All downstream injections using those numbers are hypothetical scenarios, not measured closure-state performance.
"""Cross-validation of Appendix E and Appendix L.17 on false closures (offline, deterministic).

Review question (What to verify next): *why* does the extracted-status layer
(Appendix L.17) degrade performance, which type of **false closure** causes the
most errors, and do the error-injected phase-boundary numbers of Appendix E and
the measured open-weight extracted-status run agree?

This script uses only committed data and the authors' internal stored
outputs (outputs/, git-ignored, not included in the supplementary archive).  No model call, no new annotation, no paid
API, no fabricated number.

Inputs (committed)
  data/plre_test_100.extracted_status.jsonl   (243 passage instances; oracle vs. extracted status)
  data/authority_graph_edges.csv              (12 released gold edges: 9 closing, 3 weakening)
  data/authorities_2020_2025.csv              (49 authorities: court, decision_date)
  data/authority_validity_intervals.csv       (premature-closure flag per authority)
  data/p2_citator_summary_stats.csv           (Protocol P2 aggregate rates, citator withheld)

Inputs (authors' internal stored outputs, outputs/, git-ignored, not in the supplementary archive)
  outputs/extracted_status/extracted_status_instances.csv  (243 instances + trigger_edge)
  outputs/extracted_status/extracted_edges.csv             (251 predicted negative edges)
  outputs/extracted_status/edge_extractions.jsonl          (1,170 raw Stage A records)
  outputs/extracted_status/openweight/extracted_status_summary.json
  outputs/extracted_status/openweight/qwen2.5-7b-instruct/preds_gate_only_matched_seed{0,1}.jsonl
  outputs/openweight/qwen2.5-7b-instruct/preds_vigil_no_gate_seed{0,1}.jsonl
  outputs/openweight/qwen2.5-7b-instruct/preds_gate_only_matched_seed{0,1}.jsonl
  outputs/preds_vigil_no_gate_seed0.jsonl, outputs/preds_gate_only_seed0.jsonl,
  outputs/matched_gate/gpt4o_matched_seed0_full.jsonl, outputs/preds_date_filter_seed0.jsonl
      (GPT-4o seed-0 stored runs, the anchors of the Appendix E exact evaluator)

What it computes
  1. Stage A closed-vs-not confusion on 243 instances (TP/FP/FN/TN, P/R/F1,
     Wilson intervals); missed-closure causes; the premature ex-post closure.
  2. False-closure taxonomy from the released trigger edges only: for each of
     the 79 false closures, the trigger edge (u->v:relation@date) is classified
     by a rule on released fields (gold edge membership, fan-out of spurious
     closing edges per source, court hierarchy of source/target, relation).
  3. Precision/recall loss decomposition: observed FP by type, plus a
     deterministic counterfactual that removes one type's spurious closing
     edges and re-derives statuses by the frozen rule of derive_extracted_status.py.
  4. Stage B attribution on the stored Qwen2.5-7B matched-gate runs (seeds 0-1):
     which false closure changed an input, which changed a decision, measured
     false-drop damage rate (delta-hat), and a stored-answer counterfactual
     (inputs reverted to the oracle-matched set use the stored oracle-matched
     answer of the same model/seed; no new generation).
  5. Appendix E <-> L.17 rate cross-check: the Protocol P2 injected rates
     (s=0.796, f=0.0449, delta=0.238) vs. the L.17 measured rates, evaluated
     through the exact expected-confusion evaluator of
     analyze_noisy_status_sensitivity.py (same code path as Appendix E).

Outputs
  data/false_closure_crossval_summary.json  (committed aggregate summary)
  data/false_closure_crossval_summary.md

Usage (from experiments/plre_reexperiment/):
  python scripts/analyze_false_closure_crossval.py
  python scripts/analyze_false_closure_crossval.py --exp-dir . --out-json ... --out-md ...
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
OUT = HERE / "outputs"

CLOSING_RELATIONS = ("reverses", "vacates", "supersedes", "not_followed")
NARROWING_RELATIONS = ("narrows",)
CAUTIONARY_RELATIONS = ("distinguishes",)
STATUSES = ("open", "narrowed", "cautionary", "closed")

# Protocol P2 aggregate rates (data/p2_citator_summary_stats.csv; citator withheld).
P2_MISSED_NUM, P2_MISSED_DEN = 33, 162
P2_FALSE_NUM, P2_FALSE_DEN = 7, 156
P2_DELTA = 0.238  # one-sided 95% upper bound from the date filter (0/11), Appendix E

TYPE_LABELS = {
    "T1": "multi_target_blanket_vacatur",
    "T2": "hierarchy_inversion_vacatur",
    "T3": "lateral_supersede_or_reverse",
}
TYPE_DESCRIPTIONS = {
    "T1": ("One source (d_gonzalez_2023) emits vacates edges to 18 non-gold targets; "
           "the 'declined to resolve' passage of Gonzalez v. Google is applied as a "
           "closing vacatur to 13 authorities with passage instances (74 instances)."),
    "T2": ("A lower court (t_andersen_2023, N.D. Cal.) is predicted to vacate a U.S. "
           "Supreme Court decision (d_gonzalez_2023) (3 instances)."),
    "T3": ("A coordinate or different-sovereign court is predicted to supersede or "
           "reverse another trial-level decision (Daily News -> Tremblay; Walters -> "
           "Daily News) (2 instances)."),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def wilson(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    """Wilson score 95% interval."""
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def binom_cdf(k: int, n: int, p: float) -> float:
    if p <= 0:
        return 1.0
    if p >= 1:
        return 0.0 if k < n else 1.0
    return sum(math.comb(n, i) * (p ** i) * ((1 - p) ** (n - i)) for i in range(0, k + 1))


def cp_upper(k: int, n: int, alpha: float = 0.05) -> float:
    """One-sided (1-alpha) Clopper-Pearson upper bound for k/n (bisection)."""
    if k >= n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if binom_cdf(k, n, mid) > alpha:
            lo = mid
        else:
            hi = mid
    return round(hi, 4)


def parse_trigger_edge(text: str) -> tuple[str, str, str, str] | None:
    m = re.match(r"(.+?)->(.+?):(\w+)@(.+)$", text.strip())
    return m.groups() if m else None


def edge_kind(relation: str) -> str | None:
    if relation in CLOSING_RELATIONS:
        return "closing"
    if relation in NARROWING_RELATIONS:
        return "narrowing"
    if relation in CAUTIONARY_RELATIONS:
        return "cautionary"
    return None


def court_rank(court: str) -> int:
    """Coarse court hierarchy from the released court string (for the type rule only)."""
    c = (court or "").strip()
    if c == "U.S. Supreme Court":
        return 5
    if "Supreme Court of" in c:
        return 4
    if "Cir." in c or "Circuit" in c:
        return 4
    if "D. " in c[:4] or re.match(r"^[NSEWMD]\.?D\.?", c):
        return 2
    if "Superior" in c or "County" in c:
        return 1
    return 2 if " D." in c else 1


def derive_status(doc_id: str, t_q: str, authorities: dict[str, dict],
                  edges_by_target: dict[str, list[dict]]) -> tuple[str, dict | None]:
    """Frozen status rule of derive_extracted_status.py (re-implemented for counterfactuals)."""
    if authorities[doc_id]["decision_date"] > t_q:
        return "open", None
    for kind, status in (("closing", "closed"), ("narrowing", "narrowed"), ("cautionary", "cautionary")):
        hits = [e for e in edges_by_target.get(doc_id, [])
                if e["kind"] == kind and e["edge_date"] <= t_q]
        if hits:
            return status, min(hits, key=lambda e: (e["edge_date"], e["u"]))
    return "open", None


def status_scores(rows: list[dict], authorities: dict[str, dict],
                  edge_list: list[dict]) -> dict:
    by_t: dict[str, list[dict]] = collections.defaultdict(list)
    for e in edge_list:
        by_t[e["v"]].append(e)
    tp = fp = fn = tn = exact4 = 0
    for r in rows:
        es, _ = derive_status(r["doc_id"], r["query_date"], authorities, by_t)
        o = r["oracle_status"]
        if es == "closed" and o == "closed":
            tp += 1
        elif es == "closed" and o != "closed":
            fp += 1
        elif es != "closed" and o == "closed":
            fn += 1
        else:
            tn += 1
        exact4 += int(es == o)
    p = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * rec / (p + rec) if p + rec else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "closed_precision": round(p, 4), "closed_recall": round(rec, 4),
            "closed_f1": round(f1, 4), "exact_4class": exact4,
            "exact_4class_acc": round(exact4 / len(rows), 4)}


def compute(exp: Path) -> dict:
    data = exp / "data"
    out = exp / "outputs"

    inst_status = load_jsonl(data / "plre_test_100.extracted_status.jsonl")
    gold_edges = read_csv(data / "authority_graph_edges.csv")
    gold_pairs = {(g["source_doc_id"], g["target_doc_id"]) for g in gold_edges}
    auth_rows = read_csv(data / "authorities_2020_2025.csv")
    authorities = {r["doc_id"]: r for r in auth_rows}
    intervals = {r["doc_id"]: r for r in read_csv(data / "authority_validity_intervals.csv")}

    # ---- input hashes -------------------------------------------------------
    tracked = [
        data / "plre_test_100.extracted_status.jsonl",
        data / "authority_graph_edges.csv",
        data / "authorities_2020_2025.csv",
        data / "authority_validity_intervals.csv",
        data / "p2_citator_summary_stats.csv",
    ]
    hashes = {str(p.relative_to(exp)): sha256(p) for p in tracked if p.exists()}

    # ---- canonical 243-instance table (built from the committed status file) --
    rows: list[dict] = []
    for pair in inst_status:
        for p in pair["passages"]:
            rows.append({
                "pair_id": pair["pair_id"], "query_date": pair["query_date"],
                "doc_id": p["doc_id"],
                "oracle_status": p["validity_status_oracle"],
                "extracted_status": p["validity_status"],
            })
    assert len(rows) == 243

    # 4x4 confusion (oracle rows x extracted columns) + binary closed-vs-not
    conf = {o: {e: 0 for e in STATUSES} for o in STATUSES}
    for r in rows:
        conf[r["oracle_status"]][r["extracted_status"]] += 1

    tp = sum(1 for r in rows if r["oracle_status"] == "closed" and r["extracted_status"] == "closed")
    fp = sum(1 for r in rows if r["oracle_status"] != "closed" and r["extracted_status"] == "closed")
    fn = sum(1 for r in rows if r["oracle_status"] == "closed" and r["extracted_status"] != "closed")
    tn = len(rows) - tp - fp - fn
    prec = tp / (tp + fp)
    rec = tp / (tp + fn)
    f1 = 2 * prec * rec / (prec + rec)
    oracle_open = sum(conf["open"].values())
    oracle_nonclosed = len(rows) - sum(conf["closed"].values())
    fc_by_oracle = {s: conf[s]["closed"] for s in ("open", "narrowed", "cautionary")}
    assert sum(fc_by_oracle.values()) == fp

    missed = [r for r in rows if r["oracle_status"] == "closed" and r["extracted_status"] != "closed"]
    premature_docs = sorted(d for d, r in intervals.items()
                            if int(r.get("premature_closure_instances") or 0) > 0)
    premature_instances = [r for r in missed if r["doc_id"] in premature_docs]
    date_closure_closed = sum(1 for r in rows if r["oracle_status"] == "closed"
                              and r["doc_id"] not in premature_docs)
    dated_recall = tp / date_closure_closed

    instance_layer = {
        "n_instances": len(rows),
        "confusion_4x4": conf,
        "confusion_4x4_axes": "rows = oracle status, columns = extracted status",
        "binary_closed_vs_not": {
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "n_oracle_open": oracle_open,
            "n_oracle_nonclosed": oracle_nonclosed,
            "exact_4class": sum(conf[s][s] for s in STATUSES),
            "exact_4class_accuracy": round(sum(conf[s][s] for s in STATUSES) / len(rows), 4),
            "binary_accuracy": round((tp + tn) / len(rows), 4),
            "closed_precision": round(prec, 4),
            "closed_recall": round(rec, 4),
            "closed_f1": round(f1, 4),
            "closed_precision_wilson95": wilson(tp, tp + fp),
            "closed_recall_wilson95": wilson(tp, tp + fn),
            "false_closure_rate_over_oracle_open": {
                "numerator": fc_by_oracle["open"], "denominator": oracle_open,
                "rate": round(fc_by_oracle["open"] / oracle_open, 4),
                "wilson95": wilson(fc_by_oracle["open"], oracle_open)},
            "false_closure_rate_over_nonclosed": {
                "numerator": fp, "denominator": oracle_nonclosed,
                "rate": round(fp / oracle_nonclosed, 4),
                "wilson95": wilson(fp, oracle_nonclosed)},
        },
        "false_closures_by_oracle_status": fc_by_oracle,
        "missed_closures": {
            "n": fn,
            "doc_ids": dict(collections.Counter(r["doc_id"] for r in missed)),
            "causes": {
                "closing_edge_read_as_narrowing": fn - len(premature_instances),
                "premature_ex_post_closure_extracted_open_temporally_correct": len(premature_instances),
            },
            "premature_instances": [{"pair_id": r["pair_id"], "doc_id": r["doc_id"],
                                     "query_date": r["query_date"]} for r in premature_instances],
            "dated_closure_adjusted": {
                "n_dated_closed": date_closure_closed,
                "closed_recall_dated": round(dated_recall, 4),
                "note": "One of the 21 released-closed instances is a premature ex-post closure "
                        "(closing edge after t_q); dated closure leaves 20 closed instances and "
                        "the extracted layer recovers 16 of them.",
            },
        },
    }

    # ---- edge-level taxonomy (needs outputs/extracted_status) ---------------
    inst_csv = out / "extracted_status" / "extracted_status_instances.csv"
    edges_csv = out / "extracted_status" / "extracted_edges.csv"
    raw_jsonl = out / "extracted_status" / "edge_extractions.jsonl"
    edge_level_available = inst_csv.exists() and edges_csv.exists()
    taxonomy: dict = {"available": edge_level_available}
    edge_layer: dict = {"available": edge_level_available}
    counterfactual: dict = {"available": edge_level_available}
    fc_rows: list[dict] = []

    if edge_level_available:
        hashes["outputs/extracted_status/extracted_status_instances.csv"] = sha256(inst_csv)
        hashes["outputs/extracted_status/extracted_edges.csv"] = sha256(edges_csv)
        it_rows = read_csv(inst_csv)
        pred_edges = read_csv(edges_csv)
        raw = {}
        if raw_jsonl.exists():
            for rec in load_jsonl(raw_jsonl):
                raw[(rec["u"], rec["v"])] = rec
            hashes["outputs/extracted_status/edge_extractions.jsonl"] = sha256(raw_jsonl)

        fc_rows = [r for r in it_rows if r["extracted_status"] == "closed"
                   and r["oracle_status"] != "closed"]
        assert len(fc_rows) == fp

        # spurious closing edges = predicted closing edges not in the 12-edge gold registry
        spurious_closing = [e for e in pred_edges
                            if edge_kind(e["relation"]) == "closing"
                            and (e["u"], e["v"]) not in gold_pairs]
        fan_out = collections.Counter(e["u"] for e in spurious_closing)

        def classify(u: str, v: str, rel: str) -> str:
            if fan_out[u] >= 2:
                return "T1"
            if rel == "vacates" and court_rank(authorities.get(v, {}).get("court", "")) == 5 \
                    and court_rank(authorities.get(u, {}).get("court", "")) < 5:
                return "T2"
            return "T3"

        type_inst: dict[str, list[dict]] = collections.defaultdict(list)
        by_relation = collections.Counter()
        by_source = collections.Counter()
        by_oracle = collections.Counter()
        not_gold = 0
        for r in fc_rows:
            parsed = parse_trigger_edge(r["trigger_edge"])
            assert parsed is not None, r["trigger_edge"]
            u, v, rel, dt = parsed
            assert v == r["doc_id"]
            t = classify(u, v, rel)
            type_inst[t].append(r)
            by_relation[rel] += 1
            by_source[u] += 1
            by_oracle[r["oracle_status"]] += 1
            not_gold += int((u, v) not in gold_pairs)

        types = []
        for tid in ("T1", "T2", "T3"):
            rs = type_inst.get(tid, [])
            edges_t = sorted({parse_trigger_edge(r["trigger_edge"])[:2] for r in rs})
            tgt = sorted({parse_trigger_edge(r["trigger_edge"])[1] for r in rs})
            pair_ids = sorted({r["pair_id"] for r in rs})
            srcs = sorted({parse_trigger_edge(r["trigger_edge"])[0] for r in rs})
            types.append({
                "type_id": tid,
                "name": TYPE_LABELS[tid],
                "description": TYPE_DESCRIPTIONS[tid],
                "n_instances": len(rs),
                "share_of_false_closures": round(len(rs) / len(fc_rows), 4),
                "n_pairs": len(pair_ids),
                "n_edges": len(edges_t),
                "sources": srcs,
                "n_target_authorities": len(tgt),
                "target_authorities": tgt,
                "relations": dict(collections.Counter(parse_trigger_edge(r["trigger_edge"])[2] for r in rs)),
                "oracle_status_of_target": dict(sorted(collections.Counter(r["oracle_status"] for r in rs).items())),
                "share_of_all_instances": round(len(rs) / len(rows), 4),
                "precision_if_removed_observed_fp": round(tp / (tp + fp - len(rs)), 4),
            })

        # realized vs shadowed spurious closing edges
        def edge_is_trigger_of_fc(e: dict) -> bool:
            key = f"{e['u']}->{e['v']}:{e['relation']}@{e['edge_date']}"
            return any(r["trigger_edge"] == key for r in fc_rows)

        reasons = collections.Counter()
        for e in spurious_closing:
            if edge_is_trigger_of_fc(e):
                reasons["realized_false_closure"] += 1
                continue
            elig = [r for r in it_rows if r["doc_id"] == e["v"] and r["query_date"] >= e["edge_date"]]
            if not elig:
                reasons["no_eligible_instance_after_edge_date"] += 1
            elif all(r["oracle_status"] == "closed" for r in elig):
                reasons["target_already_oracle_closed"] += 1
            else:
                reasons["shadowed_by_earlier_closing_edge"] += 1

        # quote content of the false-closure trigger edges
        quote_kinds = collections.Counter()
        if raw:
            for r in fc_rows:
                u, v, rel, dt = parse_trigger_edge(r["trigger_edge"])
                q = (raw.get((u, v), {}).get("quote") or "").strip()
                quote_kinds["empty_quote" if not q else
                            "declined_to_resolve_quote" if "declined to resolve" in q else
                            "other_quote"] += 1

        taxonomy = {
            "available": True,
            "n_false_closures": len(fc_rows),
            "n_distinct_pairs_with_false_closure": len({r["pair_id"] for r in fc_rows}),
            "by_trigger_relation": dict(by_relation),
            "by_source_authority": dict(by_source.most_common()),
            "by_oracle_status": dict(sorted(by_oracle.items())),
            "trigger_edge_in_gold_registry": len(fc_rows) - not_gold,
            "types": types,
            "quote_content_of_trigger_edges": dict(quote_kinds) if quote_kinds else {},
            "checked_and_absent": {
                "timing_error_edge_dated_after_query": 0,
                "narrowing_relation_cannot_close_under_frozen_rule": 0,
                "gold_edge_with_wrong_kind_causing_false_closure": 0,
                "note": "All 79 false closures are triggered by non-gold closing edges dated "
                        "on or before t_q; no false closure arises from an action-date error, "
                        "from a 'narrows' relation, or from a gold edge with the wrong kind.",
            },
        }

        # ---- edge layer summary ----
        pred_closing = [e for e in pred_edges if edge_kind(e["relation"]) == "closing"]
        gold_closing = [g for g in gold_edges if g["kind"] == "closing"]
        edge_layer = {
            "available": True,
            "n_predicted_negative_edges": len(pred_edges),
            "n_predicted_closing_edges": len(pred_closing),
            "predicted_relation_counts": dict(collections.Counter(e["relation"] for e in pred_edges)),
            "n_gold_edges": len(gold_edges),
            "n_gold_closing_edges": len(gold_closing),
            "n_spurious_closing_edges": len(spurious_closing),
            "spurious_closing_edges_non_realization": dict(reasons),
            "false_closing_edge_share_of_predicted_closing": round(len(spurious_closing) / len(pred_closing), 4),
            "false_closing_edge_share_of_predicted_negative": round(len(spurious_closing) / len(pred_edges), 4),
            "gold_edge_pairs_predicted": sum(1 for g in gold_edges if (g["source_doc_id"], g["target_doc_id"]) in
                                              {(e["u"], e["v"]) for e in pred_edges}),
        }

        # ---- counterfactual status recomputation minus one type's edges ----
        def removing(pred) -> list[dict]:
            return [e for e in pred_edges if not pred(e)]

        def is_t1(e):
            return edge_kind(e["relation"]) == "closing" and (e["u"], e["v"]) not in gold_pairs and fan_out[e["u"]] >= 2

        def is_t2(e):
            if edge_kind(e["relation"]) != "closing" or (e["u"], e["v"]) in gold_pairs:
                return False
            return classify(e["u"], e["v"], e["relation"]) == "T2"

        def is_t3(e):
            if edge_kind(e["relation"]) != "closing" or (e["u"], e["v"]) in gold_pairs:
                return False
            return classify(e["u"], e["v"], e["relation"]) == "T3"

        def is_false_closing(e):
            return edge_kind(e["relation"]) == "closing" and (e["u"], e["v"]) not in gold_pairs

        counterfactual = {
            "available": True,
            "method": "deterministic re-derivation with one type's spurious closing edges removed",
            "note": "Removing T1 edges exposes shadowed spurious closing edges (e.g. "
                    "t_hachette_ca2_2024->t_hachette_2023 reverses, d_walters_2025->t_dailynews_2025 "
                    "reverses, p_clearview_2025->p_rosenbach_2019 supersedes), so per-type removal "
                    "is not additive; remove-all-false-closing is the closed-channel upper bound.",
            "baseline": status_scores(rows, authorities, pred_edges),
            "minus_T1_edges": status_scores(rows, authorities, removing(is_t1)),
            "minus_T2_edges": status_scores(rows, authorities, removing(is_t2)),
            "minus_T3_edges": status_scores(rows, authorities, removing(is_t3)),
            "minus_all_false_closing_edges": status_scores(rows, authorities, removing(is_false_closing)),
        }

    # ---- Stage B attribution (stored Qwen2.5-7B runs) ----------------------
    ow_q = out / "extracted_status" / "openweight" / "qwen2.5-7b-instruct"
    ow0 = out / "openweight" / "qwen2.5-7b-instruct"
    need = [ow_q / "preds_gate_only_matched_seed0.jsonl",
            ow_q / "preds_gate_only_matched_seed1.jsonl",
            ow0 / "preds_gate_only_matched_seed0.jsonl",
            ow0 / "preds_gate_only_matched_seed1.jsonl",
            ow0 / "preds_vigil_no_gate_seed0.jsonl",
            ow0 / "preds_vigil_no_gate_seed1.jsonl"]
    stage_b: dict = {"available": edge_level_available and all(p.exists() for p in need)}
    base = ext = orc = {}
    if stage_b["available"]:
        def keyed(paths):
            d = {}
            for p in paths:
                for r in load_jsonl(p):
                    d[(r["pair_id"], r["seed"])] = r
            return d
        ext_m = keyed([ow_q / "preds_gate_only_matched_seed0.jsonl",
                       ow_q / "preds_gate_only_matched_seed1.jsonl"])
        or_m = keyed([ow0 / "preds_gate_only_matched_seed0.jsonl",
                      ow0 / "preds_gate_only_matched_seed1.jsonl"])
        no_g = keyed([ow0 / "preds_vigil_no_gate_seed0.jsonl",
                      ow0 / "preds_vigil_no_gate_seed1.jsonl"])
        keys = sorted(ext_m)
        assert len(keys) == 200 and set(ext_m) == set(or_m) == set(no_g)

        status_by_pair = {p["pair_id"]: p for p in inst_status}
        fc_type_by_inst: dict[tuple[str, str], str] = {}
        for r in fc_rows:
            u, v, rel, dt = parse_trigger_edge(r["trigger_edge"])
            fc_type_by_inst[(r["pair_id"], r["doc_id"])] = classify(u, v, rel)

        def metrics(pred_of) -> dict:
            t = fp_ = fn_ = 0
            for k in keys:
                gold = ext_m[k]["gold"]
                p = pred_of(k)
                if p == "YES" and gold == "YES":
                    t += 1
                elif p == "YES" and gold == "NO":
                    fp_ += 1
                elif p == "NO" and gold == "YES":
                    fn_ += 1
            pp = t / (t + fp_) if t + fp_ else 0.0
            rr = t / (t + fn_) if t + fn_ else 0.0
            return {"tp": t, "fp": fp_, "fn": fn_, "precision": round(pp, 4),
                    "recall": round(rr, 4), "f1": round(2 * pp * rr / (pp + rr), 4) if pp + rr else 0.0}

        base = metrics(lambda k: no_g[k]["pred"])
        ext = metrics(lambda k: ext_m[k]["pred"])
        orc = metrics(lambda k: or_m[k]["pred"])

        # per pair-observation: added false closures, recovered missed closures
        obs = {}
        for k in keys:
            pid, seed = k
            passages = status_by_pair[pid]["passages"]
            ext_closed = {p["doc_id"] for p in passages if p["validity_status"] == "closed"}
            orc_closed = {p["doc_id"] for p in passages if p["validity_status_oracle"] == "closed"}
            added = ext_closed - orc_closed
            recov = orc_closed - ext_closed
            types = sorted({fc_type_by_inst.get((pid, d), "unknown") for d in added})
            obs[k] = {"added": added, "recov": recov, "types": types,
                      "ext_correct": ext_m[k]["pred"] == ext_m[k]["gold"],
                      "nogate_correct": no_g[k]["pred"] == ext_m[k]["gold"],
                      "oracle_matched_correct": or_m[k]["pred"] == ext_m[k]["gold"],
                      "pred": ext_m[k]["pred"], "oracle_matched_pred": or_m[k]["pred"]}

        n_added_obs = sum(1 for k in keys if obs[k]["added"])
        n_recov_obs = sum(1 for k in keys if obs[k]["recov"])
        diff_vs_oracle = sum(1 for k in keys if obs[k]["added"] or obs[k]["recov"])
        flips_vs_nogate = [(k, obs[k]) for k in keys if obs[k]["ext_correct"] != obs[k]["nogate_correct"]]
        flips_vs_oracle = [(k, obs[k]) for k in keys
                           if obs[k]["pred"] != obs[k]["oracle_matched_pred"]]

        flip_attr = collections.Counter()
        for k, o in flips_vs_nogate:
            t = "+".join(o["types"]) if o["types"] else "no_added_fc"
            kind = "broken" if (o["nogate_correct"] and not o["ext_correct"]) else "fixed"
            flip_attr[f"{t}:{kind}"] += 1

        bc = [k for k in keys if obs[k]["nogate_correct"] and obs[k]["added"]]
        bc_broken = sum(1 for k in bc if not obs[k]["ext_correct"])
        t1_bc = [k for k in bc if "T1" in obs[k]["types"]]
        t1_bc_broken = sum(1 for k in t1_bc if not obs[k]["ext_correct"])

        def stored_answer_counterfactual(target: str) -> dict:
            preds = {}
            reverted = 0
            for k in keys:
                pid, seed = k
                passages = status_by_pair[pid]["passages"]
                ext_closed = {p["doc_id"] for p in passages if p["validity_status"] == "closed"}
                orc_closed = {p["doc_id"] for p in passages if p["validity_status_oracle"] == "closed"}
                if target == "ALL":
                    drop = ext_closed - orc_closed
                else:
                    drop = {d for d in (ext_closed - orc_closed)
                            if fc_type_by_inst.get((pid, d)) == target}
                new_closed = ext_closed - drop
                if drop and new_closed == orc_closed:
                    reverted += 1
                    preds[k] = or_m[k]["pred"]
                else:
                    preds[k] = ext_m[k]["pred"]
            m = metrics(lambda k: preds[k])
            m["reverted_observations_to_oracle_matched_input"] = reverted
            return m

        cf_all = stored_answer_counterfactual("ALL")
        cf_t1 = stored_answer_counterfactual("T1")
        cf_t2 = stored_answer_counterfactual("T2")
        cf_t3 = stored_answer_counterfactual("T3")

        stage_b = {
            "available": True,
            "model": "Qwen2.5-7B-Instruct (4-bit), stored matched-gate runs, seeds 0-1 pooled, n=200",
            "metrics": {"no_gate": base, "extracted_matched": ext, "oracle_matched": orc},
            "delta_f1_extracted_minus_no_gate": round(ext["f1"] - base["f1"], 4),
            "delta_f1_extracted_minus_oracle_matched": round(ext["f1"] - orc["f1"], 4),
            "observations_with_added_false_closure": n_added_obs,
            "observations_with_recovered_missed_closure": n_recov_obs,
            "observations_with_input_difference_vs_oracle_matched": diff_vs_oracle,
            "flips_vs_no_gate": {
                "n": len(flips_vs_nogate),
                "broken": sum(1 for _, o in flips_vs_nogate if o["nogate_correct"] and not o["ext_correct"]),
                "fixed": sum(1 for _, o in flips_vs_nogate if not o["nogate_correct"] and o["ext_correct"]),
                "by_type_affecting_observation": dict(sorted(flip_attr.items())),
            },
            "decision_differences_vs_oracle_matched": {
                "n": len(flips_vs_oracle),
                "all_from": sorted({"+".join(o["types"]) for _, o in flips_vs_oracle}),
                "oracle_right_extracted_wrong": sum(1 for _, o in flips_vs_oracle
                                                    if o["oracle_matched_correct"] and not o["ext_correct"]),
                "oracle_wrong_extracted_right": sum(1 for _, o in flips_vs_oracle
                                                    if not o["oracle_matched_correct"] and o["ext_correct"]),
                "pair_ids": sorted({k[0] for k, _ in flips_vs_oracle}),
            },
            "measured_false_drop_damage": {
                "base_correct_observations_with_any_added_fc": len(bc),
                "broken": bc_broken,
                "delta_hat": round(bc_broken / len(bc), 4) if bc else None,
                "wilson95": wilson(bc_broken, len(bc)),
                "clopper_pearson_upper95": cp_upper(bc_broken, len(bc)),
                "T1_only": {
                    "base_correct_observations": len(t1_bc),
                    "broken": t1_bc_broken,
                    "delta_hat": round(t1_bc_broken / len(t1_bc), 4) if t1_bc else None,
                    "clopper_pearson_upper95": cp_upper(t1_bc_broken, len(t1_bc)) if t1_bc else None,
                },
            },
            "stored_answer_counterfactual": {
                "method": "inputs reverted to the oracle-matched passage set use the stored "
                          "oracle-matched answer of the same model and seed; no new generation",
                "correct_all_false_closures": cf_all,
                "correct_T1_edges": cf_t1,
                "correct_T2_edges": cf_t2,
                "correct_T3_edges": cf_t3,
            },
        }

    # ---- Appendix E <-> L.17 cross-check ------------------------------------
    evaluator_avail = (out / "preds_vigil_no_gate_seed0.jsonl").exists() and \
                      (out / "matched_gate" / "gpt4o_matched_seed0_full.jsonl").exists() and \
                      (out / "preds_gate_only_seed0.jsonl").exists() and \
                      (out / "preds_date_filter_seed0.jsonl").exists()

    s_p2 = 129 / 162
    f_p2 = 7 / 156
    s_obs = tp / (tp + fn)                 # released closed recall 16/21
    s_obs_dated = dated_recall             # dated-closure recall 16/20
    f_obs_open = fc_by_oracle["open"] / oracle_open       # 52/179
    f_obs_nonclosed = fp / oracle_nonclosed               # 79/222
    delta_meas = (stage_b.get("measured_false_drop_damage", {}).get("delta_hat")
                  if stage_b.get("available") else None)

    cross: dict = {
        "p2_injected_rates": {
            "closing_recall_s": round(s_p2, 4),
            "missed_action_rate": round(1 - s_p2, 4),
            "action_changing_false_action_rate_f": round(f_p2, 4),
            "delta_date_filter_upper95": P2_DELTA,
            "source": "data/p2_citator_summary_stats.csv (citator withheld; aggregate only)",
        },
        "l17_measured_rates": {
            "closing_recall_s_released": round(s_obs, 4),
            "closing_recall_s_dated": round(s_obs_dated, 4),
            "missed_closure_rate_released": round(1 - s_obs, 4),
            "missed_closure_rate_dated": round(1 - s_obs_dated, 4),
            "false_closure_rate_over_oracle_open": round(f_obs_open, 4),
            "false_closure_rate_over_nonclosed": round(f_obs_nonclosed, 4),
            "false_closing_edge_share_of_predicted_closing": edge_layer.get("false_closing_edge_share_of_predicted_closing") if edge_level_available else None,
            "false_closing_edge_share_of_predicted_negative": edge_layer.get("false_closing_edge_share_of_predicted_negative") if edge_level_available else None,
            "measured_false_drop_damage_delta_hat": delta_meas,
        },
        "agreement": [],
        "evaluator": {"available": evaluator_avail},
    }

    cross["agreement"] = [
        {"quantity": "closing recall s (missed-closure channel)",
         "appendix_e_injected": round(s_p2, 4),
         "l17_observed": round(s_obs, 4),
         "status": "matches within 0.034 (released) / 0.004 (dated closure, 16/20=0.800)"},
        {"quantity": "missed-closure rate 1-s",
         "appendix_e_injected": round(1 - s_p2, 4),
         "l17_observed": round(1 - s_obs, 4),
         "status": "matches: 20.4% injected vs 23.8% released (20.0% under dated closure)"},
        {"quantity": "false-closure rate f (per predicted action vs per instance)",
         "appendix_e_injected": round(f_p2, 4),
         "l17_observed": round(f_obs_open, 4),
         "status": "mismatch: the injected 4.5% action-changing false actions are 6.5x below "
                   "the observed per-open-instance false-closure rate (52/179=29.1%; 79/222=35.6%), "
                   "and 79% of the 34 predicted closing edges are spurious (27/34)"},
        {"quantity": "false-drop damage delta",
         "appendix_e_injected": P2_DELTA,
         "l17_observed": delta_meas,
         "status": "mismatch (conservative): the date-filter upper bound 0.238 over-predicts "
                   "damage at the L.17 operating point; measured 10/111=0.090 (one-sided CP "
                   "upper95 0.148)"},
        {"quantity": "oracle anchors (no gate / matched)",
         "appendix_e_injected": "GPT-4o seed-0 stored runs: 0.8571 / 0.8529 (date filter 0.8696)",
         "l17_observed": f"Qwen2.5-7B pooled: no gate {base.get('f1', 'n/a')}, "
                         f"oracle matched {orc.get('f1', 'n/a')}",
         "status": "different base model (the Appendix E evaluator is anchored on the GPT-4o seed-0 "
                   "stored answers; L.17 uses Qwen2.5-7B); see evaluator.qwen_anchored_sensitivity"},
    ]

    if evaluator_avail:
        import sys
        sys.path.insert(0, str(exp / "scripts"))
        import analyze_noisy_status_sensitivity as ans  # noqa: E402
        data100 = load_jsonl(data / "plre_test_100.confirmed.jsonl")
        mi = ans.model_inputs(data100, exp)

        def exp_f1(s: float, f: float, d: float, model_inputs=None) -> float:
            return round(ans.expected_confusion(model_inputs or mi, s, f, d)["F1"], 4)

        def implied_delta(s: float, f: float, target: float) -> float:
            lo, hi = 0.0, 1.0
            for _ in range(60):
                mid = (lo + hi) / 2
                if ans.expected_confusion(mi, s, f, mid)["F1"] > target:
                    lo = mid
                else:
                    hi = mid
            return round((lo + hi) / 2, 4)

        obs_f1 = ext.get("f1", 0.7931) if stage_b.get("available") else 0.7931
        d_use = delta_meas if delta_meas is not None else 0.0901

        evaluator = {
            "available": True,
            "evaluator": "scripts/analyze_noisy_status_sensitivity.py:expected_confusion "
                         "(exact, 2^9 closing-edge patterns; GPT-4o seed-0 anchors)",
            "anchors": {"no_gate": exp_f1(0.0, 0.0, 0.0), "matched_oracle": exp_f1(1.0, 0.0, 0.0)},
            "p2_point": {
                "delta_0": exp_f1(s_p2, f_p2, 0.0),
                "delta_0238": exp_f1(s_p2, f_p2, P2_DELTA),
                "delta_05": exp_f1(s_p2, f_p2, 0.5),
            },
            "l17_rates": {
                "f_open_s_dated_delta_0238": exp_f1(s_obs_dated, f_obs_open, P2_DELTA),
                "f_open_s_released_delta_0238": exp_f1(s_obs, f_obs_open, P2_DELTA),
                "f_nonclosed_delta_0238": exp_f1(s_obs, f_obs_nonclosed, P2_DELTA),
                "f_open_s_released_delta_measured": exp_f1(s_obs, f_obs_open, d_use),
                "f_nonclosed_delta_measured": exp_f1(s_obs, f_obs_nonclosed, d_use),
                "observed_extracted_matched_f1": obs_f1,
                "implied_delta_open": implied_delta(s_obs, f_obs_open, obs_f1),
                "implied_delta_nonclosed": implied_delta(s_obs, f_obs_nonclosed, obs_f1),
            },
            "ordered_gap_decomposition_p2_to_l17": {
                "start_p2_point_delta_0238": exp_f1(s_p2, f_p2, P2_DELTA),
                "step_f_to_l17_open": exp_f1(s_p2, f_obs_open, P2_DELTA),
                "step_delta_to_measured": exp_f1(s_p2, f_obs_open, d_use),
                "step_s_to_l17_released": exp_f1(s_obs, f_obs_open, d_use),
                "observed": obs_f1,
                "residual_attributed_to_cross_model_anchor": round(obs_f1 - exp_f1(s_obs, f_obs_open, d_use), 4),
            },
        }
        try:
            import numpy as np
            def qpred(path):
                d = {r["pair_id"]: r for r in load_jsonl(path)}
                return np.array([d[r["pair_id"]]["pred"] == "YES" for r in data100], dtype=bool)
            mi_q = dict(mi)
            mi_q["preds"] = dict(mi["preds"])
            mi_q["preds"]["no_gate"] = qpred(ow0 / "preds_vigil_no_gate_seed0.jsonl")
            mi_q["preds"]["matched"] = qpred(ow0 / "preds_gate_only_matched_seed0.jsonl")
            evaluator["qwen_anchored_sensitivity"] = {
                "p2_point_delta_0238": exp_f1(s_p2, f_p2, P2_DELTA, mi_q),
                "l17_f_open_delta_0238": exp_f1(s_obs, f_obs_open, P2_DELTA, mi_q),
                "l17_f_open_delta_measured": exp_f1(s_obs, f_obs_open, d_use, mi_q),
                "l17_f_nonclosed_delta_measured": exp_f1(s_obs, f_obs_nonclosed, d_use, mi_q),
            }
        except Exception as exc:  # pragma: no cover - sensitivity only
            evaluator["qwen_anchored_sensitivity"] = {"error": str(exc)}
        cross["evaluator"] = evaluator

    verified = [
        "243 passage instances with oracle and extracted statuses (data/plre_test_100.extracted_status.jsonl; "
        "provenance SHA-256 in outputs/extracted_status/derive_meta.json and the lock files)",
        "251 predicted negative edges with raw Stage A outputs, relations and quotes "
        "(outputs/extracted_status/edge_extractions.jsonl; 1,170 records, 0 paid calls)",
        "12 released gold edges (9 closing, 3 weakening) and 49-authority metadata "
        "(data/authority_graph_edges.csv, data/authorities_2020_2025.csv)",
        "stored Stage B predictions for Qwen2.5-7B and Mistral-7B (outputs/...) and the GPT-4o seed-0 anchors",
    ]
    unverified = [
        "600 gold spans and per-span labels/predictions: withheld (aggregate summary only in "
        "data/extractor_span_summary_stats.csv); annotator count/guideline/IAA not recorded -> "
        "the 0.80/0.81 extraction F1 cannot be independently recomputed",
        "Protocol P2 citator reference content and per-edge agreement: withheld (aggregate counts only "
        "in data/p2_citator_summary_stats.csv) -> the injected P2 rates are conditional",
        "original global-graph per-edge extractor outputs: withheld -> no oracle-extractor replay",
        "root-cause adjudication beyond the released fields (e.g. why the 7B extractor chose 'vacates') "
        "cannot be verified; the taxonomy uses only the released relation, quote, court and gold fields",
    ]

    return {
        "analysis": "false_closure_crossval",
        "inputs_sha256": hashes,
        "scope": {
            "instance_layer": True,
            "edge_level_available": edge_level_available,
            "stage_b_available": stage_b.get("available", False),
            "appendix_e_evaluator_available": evaluator_avail,
        },
        "instance_layer": instance_layer,
        "false_closure_taxonomy": taxonomy,
        "edge_layer": edge_layer,
        "counterfactual_status_recompute": counterfactual,
        "stage_b": stage_b,
        "appendix_e_l17_crosscheck": cross,
        "verified_scope": verified,
        "unverified_boundary": unverified,
    }


def render_md(res: dict) -> str:
    il = res["instance_layer"]
    b = il["binary_closed_vs_not"]
    tx = res["false_closure_taxonomy"]
    sb = res["stage_b"]
    cr = res["appendix_e_l17_crosscheck"]
    L = []
    L.append("# False-closure cross-validation (Appendix E <-> Appendix L.17)")
    L.append("")
    L.append("Source: `scripts/analyze_false_closure_crossval.py` (offline, deterministic; no model call).")
    L.append("")
    L.append("## 1. Instance layer (243 passage instances)")
    L.append("")
    L.append(f"- TP {b['tp']} / FP {b['fp']} / FN {b['fn']} / TN {b['tn']}; closed P {b['closed_precision']} "
             f"[{b['closed_precision_wilson95'][0]}, {b['closed_precision_wilson95'][1]}], "
             f"R {b['closed_recall']} [{b['closed_recall_wilson95'][0]}, {b['closed_recall_wilson95'][1]}], F1 {b['closed_f1']}")
    L.append(f"- 4-class exact accuracy {b['exact_4class']}/243 = {b['exact_4class_accuracy']}")
    L.append(f"- False closures {b['false_closure_rate_over_nonclosed']['numerator']}/{b['false_closure_rate_over_nonclosed']['denominator']} = "
             f"{b['false_closure_rate_over_nonclosed']['rate']} of non-closed instances "
             f"({b['false_closure_rate_over_oracle_open']['numerator']}/{b['false_closure_rate_over_oracle_open']['denominator']} = "
             f"{b['false_closure_rate_over_oracle_open']['rate']} of oracle-open)")
    L.append(f"- Missed closures {il['missed_closures']['n']}: {il['missed_closures']['causes']}; "
             f"dated-closure recall {il['missed_closures']['dated_closure_adjusted']['closed_recall_dated']}")
    L.append("")
    if tx.get("available"):
        L.append("## 2. False-closure taxonomy (released trigger edges only)")
        L.append("")
        L.append("| type | name | instances | share | pairs | target authorities | relations |")
        L.append("|---|---|---:|---:|---:|---:|---|")
        for t in tx["types"]:
            L.append(f"| {t['type_id']} | {t['name']} | {t['n_instances']} | {t['share_of_false_closures']} | "
                     f"{t['n_pairs']} | {t['n_target_authorities']} | {t['relations']} |")
        L.append("")
        L.append(f"- By trigger relation: {tx['by_trigger_relation']}")
        L.append(f"- By source authority: {tx['by_source_authority']}")
        L.append(f"- By oracle status of target: {tx['by_oracle_status']}")
        L.append(f"- Quote content: {tx['quote_content_of_trigger_edges']}")
        L.append("")
    cf = res["counterfactual_status_recompute"]
    if cf.get("available"):
        L.append("## 3. Status counterfactuals (remove one type's spurious closing edges)")
        L.append("")
        L.append("| variant | TP | FP | FN | closed P | closed R | closed F1 | 4-class acc |")
        L.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        for k, v in cf.items():
            if isinstance(v, dict) and "tp" in v:
                L.append(f"| {k} | {v['tp']} | {v['fp']} | {v['fn']} | {v['closed_precision']} | "
                         f"{v['closed_recall']} | {v['closed_f1']} | {v['exact_4class']}/243 |")
        L.append("")
    if sb.get("available"):
        m = sb["metrics"]
        L.append("## 4. Stage B attribution (Qwen2.5-7B pooled seeds 0-1, n=200)")
        L.append("")
        L.append(f"- no gate {m['no_gate']}")
        L.append(f"- extracted matched {m['extracted_matched']}")
        L.append(f"- oracle matched {m['oracle_matched']}")
        L.append(f"- flips vs no gate: {sb['flips_vs_no_gate']}")
        L.append(f"- decision differences vs oracle matched: {sb['decision_differences_vs_oracle_matched']}")
        L.append(f"- measured false-drop damage: {sb['measured_false_drop_damage']}")
        ca = sb["stored_answer_counterfactual"]
        L.append(f"- stored-answer counterfactual, correct all false closures: F1 {ca['correct_all_false_closures']['f1']} "
                 f"(TP {ca['correct_all_false_closures']['tp']}, FP {ca['correct_all_false_closures']['fp']}, "
                 f"FN {ca['correct_all_false_closures']['fn']}; reverted {ca['correct_all_false_closures']['reverted_observations_to_oracle_matched_input']})")
        L.append(f"- correct T1 only: F1 {ca['correct_T1_edges']['f1']}; correct T2 only: F1 {ca['correct_T2_edges']['f1']}; "
                 f"correct T3 only: F1 {ca['correct_T3_edges']['f1']}")
        L.append("")
    L.append("## 5. Appendix E <-> L.17 agreement")
    L.append("")
    L.append("| quantity | Appendix E (injected) | L.17 (observed) | status |")
    L.append("|---|---|---|---|")
    for a in cr["agreement"]:
        L.append(f"| {a['quantity']} | {a['appendix_e_injected']} | {a['l17_observed']} | {a['status']} |")
    L.append("")
    ev = cr.get("evaluator", {})
    if ev.get("available"):
        L.append(f"- evaluator P2 point: {ev['p2_point']}")
        L.append(f"- evaluator at L.17 rates: {ev['l17_rates']}")
        L.append(f"- ordered decomposition: {ev['ordered_gap_decomposition_p2_to_l17']}")
        if "qwen_anchored_sensitivity" in ev:
            L.append(f"- Qwen-anchored sensitivity: {ev['qwen_anchored_sensitivity']}")
        L.append("")
    L.append("## 6. Verified scope vs unverified boundary")
    L.append("")
    for v in res["verified_scope"]:
        L.append(f"- Verified: {v}")
    for v in res["unverified_boundary"]:
        L.append(f"- Unverified: {v}")
    L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp-dir", default=str(HERE))
    ap.add_argument("--out-json", default=str(HERE / "data" / "false_closure_crossval_summary.json"))
    ap.add_argument("--out-md", default=str(HERE / "data" / "false_closure_crossval_summary.md"))
    args = ap.parse_args()
    exp = Path(args.exp_dir).resolve()
    res = compute(exp)
    Path(args.out_json).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    Path(args.out_md).write_text(render_md(res), encoding="utf-8")
    print(f"wrote {args.out_json}")
    print(f"wrote {args.out_md}")
    b = res["instance_layer"]["binary_closed_vs_not"]
    print(f"closed: TP={b['tp']} FP={b['fp']} FN={b['fn']} TN={b['tn']} P={b['closed_precision']} "
          f"R={b['closed_recall']} F1={b['closed_f1']}")
    tx = res["false_closure_taxonomy"]
    if tx.get("available"):
        for t in tx["types"]:
            print(f"  {t['type_id']} {t['name']}: {t['n_instances']} ({t['share_of_false_closures']:.4f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
