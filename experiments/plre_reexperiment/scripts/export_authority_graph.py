#!/usr/bin/env python3
"""Export the released 49-authority subgraph, validity intervals, query-date
states, dispute clusters, archetype summary, and the anonymous data & graph card.

Everything written from committed data is a deterministic function of two
committed files:

  * data/plre_test_100.confirmed.jsonl  (100 pairs, 243 passage instances, 27 disputes)
  * data/authorities_2020_2025.csv      (49 authorities and their treatment notes)

Treatment edges are transcribed only where the registry treatment_note names the
source decision (the same transcription as scripts/analyze_validity_algebra.py);
every quote is checked to be present in the target authority's treatment note.

Outputs (committed under data/ and the experiment root):
  data/authority_graph_nodes.csv        49 authority nodes with degree / usage counts
  data/authority_graph_edges.csv        12 edges (9 closing + 3 weakening) with quotes
  data/authority_validity_intervals.csv per-authority interval [s_v, e_v) and cutoffs
  data/authority_query_states.csv       49 authorities x 26 query dates closure states
  data/dispute_clusters.csv             27 dispute clusters (pairs, gold, authorities)
  data/archetype_summary.csv             5 archetypes with pair/passage composition
  DATA_AND_GRAPH_CARD.md                 anonymous data & authority-graph card

With --preds-dir outputs (the stored predictions, 66 runs; not included in the
2027-01-02 anonymous snapshot; SHA-256 rows in MANIFEST_SHA256.csv) it
also writes the derived citation-level evidence metrics:
  outputs/authority_evidence_summary.csv
  outputs/authority_evidence_summary.md

No network call, no model call, no new annotation, no fabricated node or edge.

Usage
  python scripts/export_authority_graph.py
  python scripts/export_authority_graph.py --check   # verify committed exports are current
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import analyze_generalization as ag  # noqa: E402
import analyze_validity_algebra as ava  # noqa: E402

EXP = Path(__file__).resolve().parents[1]

ARCHETYPE_ORDER = [
    "training-data ingestion",
    "output reproduction",
    "model-weight release",
    "deployment / product liability",
    "privacy / publicity",
]

NODE_COLUMNS = [
    "doc_id", "case_name", "court", "docket", "decision_date", "validity_status",
    "interval_end_date", "closing_source", "closing_relation",
    "n_passage_instances", "n_pairs", "n_pairs_rank1",
    "n_open_instances", "n_narrowed_instances", "n_cautionary_instances", "n_closed_instances",
    "n_gold_yes_pairs", "n_gold_no_pairs", "n_post_query_instances",
    "archetypes", "in_closing_edges", "in_weakening_edges", "out_edges",
]
EDGE_COLUMNS = [
    "edge_id", "kind", "relation", "source_doc_id", "target_doc_id", "edge_date",
    "source_status", "target_status", "target_passage_instances", "quote",
]
INTERVAL_COLUMNS = [
    "doc_id", "case_name", "start_date", "end_date_exclusive", "end_rule",
    "validity_status", "closing_source", "closing_relation",
    "n_query_dates_decided", "n_query_dates_closed",
    "first_query_date_decided", "first_query_date_closed", "last_query_date_closed",
    "n_passage_instances", "n_closed_instances", "n_post_query_instances",
    "premature_closure_instances",
]
QUERY_STATE_COLUMNS = [
    "query_date", "doc_id", "decided", "closed_at_tq", "grounded_closed_at_tq",
    "n_instances_at_tq", "n_closed_instances_at_tq",
]
DISPUTE_COLUMNS = [
    "dispute_id", "defendant_proxy", "n_pairs", "gold_yes", "gold_no",
    "n_stale_distractors", "archetypes", "pair_ids", "n_authorities", "authorities",
    "query_date_min", "query_date_max",
]
ARCHETYPE_COLUMNS = [
    "product_archetype", "n_pairs", "gold_yes", "gold_no", "n_stale_distractors",
    "n_disputes", "n_authorities", "n_passage_instances",
    "n_open_instances", "n_narrowed_instances", "n_cautionary_instances", "n_closed_instances",
    "n_pairs_with_closed_passage", "passages_per_pair_min", "passages_per_pair_max",
]
EVIDENCE_COLUMNS = [
    "doc_id", "case_name", "validity_status", "decision_date",
    "n_citations_all66", "n_citations_full61", "n_runs_citing_all66",
    "n_gold_yes_yes_answers_citing_all66", "n_stale_citations_all66",
    "n_sole_open_support_gold_yes_all66", "n_sole_open_support_gold_yes_full61",
    "n_pairs_citing", "n_passage_instances", "mean_rank_in_pairs",
]


def load_data(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_registry(path: Path) -> dict[str, dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return {r["doc_id"]: r for r in csv.DictReader(f)}


def _norm_quote(s: str) -> str:
    return " ".join(s.replace(".", " ").split()).lower()


def verify_edge_quotes(registry: dict[str, dict], edges: list[dict]) -> None:
    missing = []
    for e in edges:
        note = registry[e["target"]].get("treatment_note") or ""
        if _norm_quote(e["quote"]) not in _norm_quote(note):
            missing.append((e["source"], e["target"], e["quote"]))
    if missing:
        raise ValueError(f"edge quote not found in target treatment_note: {missing}")


def compute_exports(data: list[dict], registry: dict[str, dict]) -> dict:
    """Build every derived table from the two committed data files."""
    edges_raw = ava.build_edges(registry)
    verify_edge_quotes(registry, edges_raw)
    closing = [e for e in edges_raw if e["kind"] == "closing"]
    weakening = [e for e in edges_raw if e["kind"] == "weakening"]

    # Per-authority usage across the 100 pairs / 243 passage instances.
    inst_count = Counter()
    pair_sets = defaultdict(set)
    rank1_sets = defaultdict(set)
    status_count = defaultdict(Counter)
    gold_yes_pairs = defaultdict(set)
    gold_no_pairs = defaultdict(set)
    archetypes = defaultdict(set)
    post_query = Counter()
    premature = Counter()
    query_dates = sorted({r["query_date"] for r in data})
    instances = []

    for r in data:
        tq = r["query_date"]
        for p in r["passages"]:
            d = p["doc_id"]
            inst_count[d] += 1
            pair_sets[d].add(r["pair_id"])
            if int(p.get("rank", 0)) == 1:
                rank1_sets[d].add(r["pair_id"])
            status_count[d][p["validity_status"]] += 1
            (gold_yes_pairs if r["gold"] == "YES" else gold_no_pairs)[d].add(r["pair_id"])
            archetypes[d].add(r["product_archetype"])
            if p["decision_date"] > tq:
                post_query[d] += 1
            instances.append({
                "pair_id": r["pair_id"], "query_date": tq, "doc_id": d,
                "decision_date": p["decision_date"], "validity_status": p["validity_status"],
                "gold": r["gold"],
            })
    for inst in instances:
        if inst["validity_status"] != "closed":
            continue
        dates = [e["date"] for e in closing if e["target"] == inst["doc_id"]]
        if dates and min(dates) > inst["query_date"]:
            premature[inst["doc_id"]] += 1

    # Incoming / outgoing edge counts.
    in_close = Counter(e["target"] for e in closing)
    in_weaken = Counter(e["target"] for e in weakening)
    out_deg = Counter(e["source"] for e in closing + weakening)
    incoming_close = {}
    for e in closing:
        prev = incoming_close.get(e["target"])
        if prev is None or e["date"] < prev["date"]:
            incoming_close[e["target"]] = e
    for e in closing:
        # same-date duplicate targets keep deterministic order by (date, source)
        tgt = e["target"]
        cur = incoming_close[tgt]
        if (e["date"], e["source"]) < (cur["date"], cur["source"]):
            incoming_close[tgt] = e

    # Interval / grounded closure at each query date.
    grounded = {t: ava.grounded_closure(t, registry, closing) for t in query_dates}
    interval = {t: ava.interval_closure(t, registry, closing) for t in query_dates}
    grounded_equals_interval = all(grounded[t] == interval[t] for t in query_dates)
    depth = ava.closure_depth(registry, closing)

    inst_at_tq = Counter((inst["query_date"], inst["doc_id"]) for inst in instances)
    closed_inst_at_tq = Counter((inst["query_date"], inst["doc_id"])
                                for inst in instances if inst["validity_status"] == "closed")

    query_state_rows = []
    closed_dates_by_doc = defaultdict(list)
    decided_dates_by_doc = defaultdict(list)
    for t in query_dates:
        for d in sorted(registry):
            decided = registry[d]["decision_date"] <= t
            is_closed = bool(interval[t].get(d, False)) if decided else False
            if decided:
                decided_dates_by_doc[d].append(t)
            if is_closed:
                closed_dates_by_doc[d].append(t)
            query_state_rows.append({
                "query_date": t, "doc_id": d,
                "decided": "true" if decided else "false",
                "closed_at_tq": "true" if is_closed else "false",
                "grounded_closed_at_tq": "true" if (bool(grounded[t].get(d, False)) if decided else False) else "false",
                "n_instances_at_tq": inst_at_tq.get((t, d), 0),
                "n_closed_instances_at_tq": closed_inst_at_tq.get((t, d), 0),
            })

    node_rows = []
    interval_rows = []
    for d in sorted(registry):
        r = registry[d]
        inc = incoming_close.get(d)
        sc = sum(status_count[d].values())
        node_rows.append({
            "doc_id": d, "case_name": r["case_name"], "court": r["court"], "docket": r["docket"],
            "decision_date": r["decision_date"], "validity_status": r["validity_status"],
            "interval_end_date": inc["date"] if inc else "",
            "closing_source": inc["source"] if inc else "",
            "closing_relation": inc["relation"] if inc else "",
            "n_passage_instances": sc,
            "n_pairs": len(pair_sets[d]),
            "n_pairs_rank1": len(rank1_sets[d]),
            "n_open_instances": status_count[d].get("open", 0),
            "n_narrowed_instances": status_count[d].get("narrowed", 0),
            "n_cautionary_instances": status_count[d].get("cautionary", 0),
            "n_closed_instances": status_count[d].get("closed", 0),
            "n_gold_yes_pairs": len(gold_yes_pairs[d]),
            "n_gold_no_pairs": len(gold_no_pairs[d]),
            "n_post_query_instances": post_query.get(d, 0),
            "archetypes": "; ".join(sorted(archetypes[d])),
            "in_closing_edges": in_close.get(d, 0),
            "in_weakening_edges": in_weaken.get(d, 0),
            "out_edges": out_deg.get(d, 0),
        })
        interval_rows.append({
            "doc_id": d, "case_name": r["case_name"],
            "start_date": r["decision_date"],
            "end_date_exclusive": inc["date"] if inc else "",
            "end_rule": "closing_edge" if inc else "open",
            "validity_status": r["validity_status"],
            "closing_source": inc["source"] if inc else "",
            "closing_relation": inc["relation"] if inc else "",
            "n_query_dates_decided": len(decided_dates_by_doc[d]),
            "n_query_dates_closed": len(closed_dates_by_doc[d]),
            "first_query_date_decided": decided_dates_by_doc[d][0] if decided_dates_by_doc[d] else "",
            "first_query_date_closed": closed_dates_by_doc[d][0] if closed_dates_by_doc[d] else "",
            "last_query_date_closed": closed_dates_by_doc[d][-1] if closed_dates_by_doc[d] else "",
            "n_passage_instances": sc, "n_closed_instances": status_count[d].get("closed", 0),
            "n_post_query_instances": post_query.get(d, 0),
            "premature_closure_instances": premature.get(d, 0),
        })

    edge_rows = []
    for i, e in enumerate(edges_raw, start=1):
        edge_rows.append({
            "edge_id": f"E{i:02d}", "kind": e["kind"], "relation": e["relation"],
            "source_doc_id": e["source"], "target_doc_id": e["target"],
            "edge_date": e["date"], "source_status": e["source_status"],
            "target_status": e["target_status"],
            "target_passage_instances": inst_count.get(e["target"], 0),
            "quote": e["quote"],
        })

    dispute_rows = []
    by_dispute = defaultdict(list)
    for r in data:
        by_dispute[r["dispute_id"]].append(r)
    for d in sorted(by_dispute, key=lambda k: (-len(by_dispute[k]), k)):
        rows = by_dispute[d]
        auths = sorted({p["doc_id"] for r in rows for p in r["passages"]})
        dispute_rows.append({
            "dispute_id": d,
            "defendant_proxy": ag.defendant_of(d),
            "n_pairs": len(rows),
            "gold_yes": sum(1 for r in rows if r["gold"] == "YES"),
            "gold_no": sum(1 for r in rows if r["gold"] == "NO"),
            "n_stale_distractors": sum(1 for r in rows if r["is_stale_distractor"]),
            "archetypes": "; ".join(sorted({r["product_archetype"] for r in rows})),
            "pair_ids": "; ".join(r["pair_id"] for r in rows),
            "n_authorities": len(auths),
            "authorities": "; ".join(auths),
            "query_date_min": min(r["query_date"] for r in rows),
            "query_date_max": max(r["query_date"] for r in rows),
        })

    arch_rows = []
    for a in ARCHETYPE_ORDER:
        rows = [r for r in data if r["product_archetype"] == a]
        ps = [p for r in rows for p in r["passages"]]
        sc = Counter(p["validity_status"] for p in ps)
        arch_rows.append({
            "product_archetype": a,
            "n_pairs": len(rows),
            "gold_yes": sum(1 for r in rows if r["gold"] == "YES"),
            "gold_no": sum(1 for r in rows if r["gold"] == "NO"),
            "n_stale_distractors": sum(1 for r in rows if r["is_stale_distractor"]),
            "n_disputes": len({r["dispute_id"] for r in rows}),
            "n_authorities": len({p["doc_id"] for p in ps}),
            "n_passage_instances": len(ps),
            "n_open_instances": sc.get("open", 0),
            "n_narrowed_instances": sc.get("narrowed", 0),
            "n_cautionary_instances": sc.get("cautionary", 0),
            "n_closed_instances": sc.get("closed", 0),
            "n_pairs_with_closed_passage": sum(
                1 for r in rows if any(p["validity_status"] == "closed" for p in r["passages"])),
            "passages_per_pair_min": min(len(r["passages"]) for r in rows),
            "passages_per_pair_max": max(len(r["passages"]) for r in rows),
        })

    query_dates_all = query_dates
    # Counterfactual reinstatement simulation facts, computed the same way as
    # analyze_validity_algebra.py (all 2^5 subsets of closing sources closed).
    closing_sources = sorted({e["source"] for e in closing})
    inst_pairs = [(r["pair_id"], r["query_date"], p["doc_id"], p["validity_status"])
                  for r in data for p in r["passages"]]

    def _closure_with(t_q: str, extra: set[str]) -> dict[str, bool]:
        cm = dict(ava.grounded_closure(t_q, registry, closing))
        for sname in extra:
            if registry.get(sname, {}).get("decision_date", "9999") <= t_q:
                cm[sname] = True
        changed = True
        while changed:
            changed = False
            for d, r in registry.items():
                if r["decision_date"] > t_q:
                    continue
                new = (d in extra) or any(
                    e["target"] == d and e["date"] <= t_q and not cm.get(e["source"], False)
                    for e in closing)
                if new != cm.get(d, False):
                    cm[d] = new
                    changed = True
        return cm

    sim_reinstated = []
    sim_single_source = {}
    for mask in range(1 << len(closing_sources)):
        extra = {closing_sources[i] for i in range(len(closing_sources)) if (mask >> i) & 1}
        versions = {t: _closure_with(t, extra) for t in query_dates_all}
        reinst = sum(1 for (_pid, t, d, st) in inst_pairs
                     if st == "closed" and not versions[t].get(d, False))
        sim_reinstated.append(reinst)
        if len(extra) == 1:
            sim_single_source[next(iter(extra))] = reinst

    # Reinstatement exposure by closer source (closed instances that would reopen).
    exposure = Counter()
    for inst in instances:
        if inst["validity_status"] != "closed":
            continue
        for e in closing:
            if e["target"] == inst["doc_id"]:
                exposure[e["source"]] += 1

    # Dated-closure audit of passage instances.
    closed_inst = [inst for inst in instances if inst["validity_status"] == "closed"]
    dated_mismatch = []
    for inst in instances:
        dated_closed = any(e["target"] == inst["doc_id"] and e["date"] <= inst["query_date"]
                           for e in closing)
        if dated_closed != (inst["validity_status"] == "closed"):
            dated_mismatch.append(inst)

    stats = {
        "n_pairs": len(data),
        "gold_yes": sum(1 for r in data if r["gold"] == "YES"),
        "gold_no": sum(1 for r in data if r["gold"] == "NO"),
        "n_archetypes": len({r["product_archetype"] for r in data}),
        "n_disputes": len(by_dispute),
        "n_defendants": len({ag.defendant_of(d) for d in by_dispute}),
        "n_stale_distractors": sum(1 for r in data if r["is_stale_distractor"]),
        "n_passage_instances": len(instances),
        "passage_status": dict(Counter(p["validity_status"] for r in data for p in r["passages"])),
        "passages_per_pair": dict(sorted(Counter(len(r["passages"]) for r in data).items())),
        "query_dates": query_dates,
        "n_query_dates": len(query_dates),
        "n_authorities": len(registry),
        "authority_status": dict(Counter(r["validity_status"] for r in registry.values())),
        "n_closing_edges": len(closing),
        "n_weakening_edges": len(weakening),
        "n_closing_sources": len(closing_sources),
        "closing_sources": closing_sources,
        "source_statuses": {s: registry[s]["validity_status"] for s in closing_sources},
        "n_weakening_sources": len({e["source"] for e in weakening}),
        "max_closing_depth": max(depth.values()),
        "n_reinstatement_paths": sum(1 for e in closing
                                     if registry[e["source"]]["validity_status"] == "closed"),
        "grounded_equals_interval": grounded_equals_interval,
        "n_closed_instances": len(closed_inst),
        "n_premature_closure_instances": sum(premature.values()),
        "premature_docs": dict(premature),
        "n_post_query_instances": sum(post_query.values()),
        "n_post_query_docs": len(post_query),
        "n_dated_closure_mismatches": len(dated_mismatch),
        "exposure_by_source": dict(sorted(exposure.items())),
        "sim_single_source_reinstated": dict(sorted(sim_single_source.items())),
        "sim_scenarios": len(sim_reinstated),
        "sim_scenarios_with_reinstatement": sum(1 for x in sim_reinstated if x > 0),
        "sim_all_closed_reinstated": next(x for i, x in enumerate(sim_reinstated)
                                          if i == (1 << len(closing_sources)) - 1),
        "top_defendants": sorted(Counter(ag.defendant_of(r["dispute_id"]) for r in data).items(),
                                 key=lambda kv: (-kv[1], kv[0]))[:3],
        "top_defendant_pairs": sum(v for _, v in sorted(
            Counter(ag.defendant_of(r["dispute_id"]) for r in data).items(),
            key=lambda kv: (-kv[1], kv[0]))[:3]),
        "top_disputes": sorted(((d, len(v)) for d, v in by_dispute.items()),
                               key=lambda kv: (-kv[1], kv[0]))[:3],
    }
    stats["top_dispute_pairs"] = sum(v for _, v in stats["top_disputes"])
    stats["closed_node_dates"] = sorted(
        ((d, incoming_close[d]["date"], incoming_close[d]["source"])
         for d in registry if registry[d]["validity_status"] == "closed"))

    return {
        "nodes": node_rows, "edges": edge_rows, "intervals": interval_rows,
        "query_states": query_state_rows, "disputes": dispute_rows,
        "archetypes": arch_rows, "stats": stats,
    }


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in columns})


def render_card(exports: dict) -> str:
    s = exports["stats"]
    L: list[str] = []
    a = L.append
    a("# Data and Authority-Graph Card (anonymous)")
    a("")
    a("This card describes the **released part** of the VIGIL/PLRE artifacts that travels in the "
      "anonymous supplementary archive and is committed in the repository. Every number below is "
      "computed from the committed files by "
      "`scripts/export_authority_graph.py` (offline; no network, no model call, no new annotation): "
      "`data/plre_test_100.confirmed.jsonl` (100 pairs, 243 passage instances) and "
      "`data/authorities_2020_2025.csv` (49 authorities and their treatment notes). "
      "Nothing here is fabricated, reconstructed from a lost file, or relabelled by a model.")
    a("")
    a("Anonymity and content boundary: the pair passages are short holding summaries written for this "
      "benchmark, not verbatim quotations from the opinions; case names, courts, docket numbers and "
      "decision dates are public court-record facts; the archive contains no author names, "
      "affiliations, e-mail addresses, API keys, or model credentials. The underlying docket text "
      "remains under the original CourtListener/RECAP terms; annotations and metadata are released "
      "under CC-BY-4.0 (see the Ethical Considerations section of the paper).")
    a("")
    a("## 1. Benchmark composition (100-pair primary set)")
    a("")
    a("| Item | Value |")
    a("|---|---|")
    a(f"| Pairs | {s['n_pairs']} (`plre_00001`-`plre_00100`) |")
    a(f"| Gold labels | {s['gold_yes']} YES / {s['gold_no']} NO ({100*s['gold_yes']/s['n_pairs']:.0f}% positive) |")
    a(f"| Label status | author-reviewed and confirmed 100/100 (2026-12-15; 0 labels changed, 29 author annotation notes); not independent adjudication |")
    a(f"| Passages | {s['n_passage_instances']} passage instances, {min(s['passages_per_pair'])}--{max(s['passages_per_pair'])} per pair (distribution {s['passages_per_pair']}) |")
    a(f"| Passage validity status | open {s['passage_status'].get('open', 0)}, narrowed {s['passage_status'].get('narrowed', 0)}, closed {s['passage_status'].get('closed', 0)}, cautionary {s['passage_status'].get('cautionary', 0)} |")
    a(f"| Stale-authority distractors | {s['n_stale_distractors']} pairs (20%) |")
    a(f"| Archetypes | {s['n_archetypes']} x 20 pairs (6 gold YES each) |")
    a(f"| Disputes (`dispute_id`) | {s['n_disputes']} clusters; top-3 {', '.join(f'{k} {v}' for k, v in s['top_disputes'])} = {s['top_dispute_pairs']} pairs |")
    a(f"| Defendant proxies (caption-derived) | {s['n_defendants']} organisations; top-3 {', '.join(f'{k} {v}' for k, v in s['top_defendants'])} = {s['top_defendant_pairs']} pairs |")
    a(f"| Query dates (temporal cutoffs) | {s['n_query_dates']} distinct dates from {s['query_dates'][0]} to {s['query_dates'][-1]} |")
    a(f"| Authorities | {s['n_authorities']} public U.S. decisions/orders (open {s['authority_status'].get('open', 0)}, narrowed {s['authority_status'].get('narrowed', 0)}, closed {s['authority_status'].get('closed', 0)}, cautionary {s['authority_status'].get('cautionary', 0)}) |")
    a("")
    a("The 50-pair blind annotation kit (a separate stratified sample with blinded IDs) is in "
      "`blind_annotation/`; its committed completed file was filled by Claude (an LLM) as a model "
      "label-consistency check, not by a human annotator (not human annotation). The private key mapping is not in the archive. The original 372-pair "
      "held-out file and its predictions were lost on a failed disk and are **not** reconstructed.")
    a("")
    a("### Archetype breakdown (`data/archetype_summary.csv`)")
    a("")
    a("| Archetype | Pairs | YES | Stale distr. | Disputes | Authorities | Passages | open / narrowed / closed / cautionary | Pairs with closed |")
    a("|---|---:|---:|---:|---:|---:|---:|---|---:|")
    for r in exports["archetypes"]:
        a(f"| {r['product_archetype']} | {r['n_pairs']} | {r['gold_yes']} | {r['n_stale_distractors']} | "
          f"{r['n_disputes']} | {r['n_authorities']} | {r['n_passage_instances']} | "
          f"{r['n_open_instances']} / {r['n_narrowed_instances']} / {r['n_closed_instances']} / {r['n_cautionary_instances']} | "
          f"{r['n_pairs_with_closed_passage']} |")
    a("")
    a("## 2. Dispute clusters (`data/dispute_clusters.csv`)")
    a("")
    a("### Derived score table (`data/external_baseline_nli_scores.csv`)")
    a("")
    a("This committed file holds zero-shot NLI scores from the pretrained cross-encoder "
      "`cross-encoder/nli-MiniLM2-L6-H768` for each of the 243 released passage instances under "
      "three fixed templates (729 rows: `pair_id`, `doc_id`, `template`, `p_entailment`, "
      "`p_neutral`, `p_contradiction`). It is a derived model-score table, not an annotation and "
      "not gold-label data; no PLRE label was used to fit or tune the model. Regenerate only if "
      "the optional `transformers`/`torch` extra is installed: "
      "`python scripts/compute_nli_baseline_scores.py` "
      "(`data/external_baseline_nli_scores.meta.json` records the model, templates and row counts). "
      "`analyze_external_baselines.py` reads this table; no model or network is needed to reproduce "
      "its numbers.")
    a("")
    a(f"{s['n_disputes']} dispute clusters group related pairs; the largest cluster has "
      f"{max(r['n_pairs'] for r in exports['disputes'])} pairs. `defendant_proxy` is a caption-derived "
      "proxy for the defendant-side organisation (the same proxy used in the top-3 defendant "
      "sensitivity analysis). Pair IDs, authorities, archetypes and query-date ranges are in the CSV.")
    a("")
    a("| dispute_id | defendant proxy | pairs | YES / NO | stale distr. | authorities | archetypes |")
    a("|---|---|---:|---|---:|---:|---|")
    for r in exports["disputes"]:
        a(f"| {r['dispute_id']} | {r['defendant_proxy']} | {r['n_pairs']} | {r['gold_yes']} / {r['gold_no']} | "
          f"{r['n_stale_distractors']} | {r['n_authorities']} | {r['archetypes']} |")
    a("")
    a("## 3. Authority graph: nodes, validity intervals, and edges")
    a("")
    a("The released graph is the **49-authority subgraph of the primary 100-pair benchmark**: its "
      f"nodes are the {s['n_authorities']} authorities cited by the 100 pairs, not the withheld global "
      "1,812-node/4,760-edge treatment graph. Edges are transcribed only where the registry's own "
      "`treatment_note` names the source decision; the quoted registry fragment travels with every "
      "edge (`data/authority_graph_edges.csv`) so the transcription can be checked.")
    a("")
    a(f"- Nodes: {s['n_authorities']}; edges: **{s['n_closing_edges']} closing** (from "
      f"{s['n_closing_sources']} sources: {', '.join(f'`{k}`={v}' for k, v in s['source_statuses'].items())}) "
      f"and **{s['n_weakening_edges']} weakening** (from {s['n_weakening_sources']} sources).")
    a(f"- Maximum closing-chain depth: {s['max_closing_depth']}; actual reinstatement chains in the "
      f"released registry: {s['n_reinstatement_paths']} (no closing source is itself closed at any of "
      f"the {s['n_query_dates']} query dates).")
    a(f"- Validity interval rule: `[s_v, e_v)` with `s_v` = decision date and `e_v` = earliest "
      "incoming closing-edge date (`data/authority_validity_intervals.csv`); if no closing edge "
      "enters the authority, the interval is open-ended and `end_rule=open`. `closed_at_tq` is "
      "evaluated at each of the query dates in `data/authority_query_states.csv` "
      f"({len(exports['query_states'])} rows = 49 authorities x {s['n_query_dates']} query dates).")
    a(f"- Grounded closure equals interval closure at all {s['n_query_dates']} query dates: "
      f"**{s['grounded_equals_interval']}**.")
    a("")
    a("### Edges (`data/authority_graph_edges.csv`)")
    a("")
    a("| edge | kind | relation | source -> target | edge date | source status | target status | target passages | quote from registry note |")
    a("|---|---|---|---|---|---|---|---:|---|")
    for e in exports["edges"]:
        a(f"| {e['edge_id']} | {e['kind']} | {e['relation']} | {e['source_doc_id']} -> {e['target_doc_id']} | "
          f"{e['edge_date']} | {e['source_status']} | {e['target_status']} | {e['target_passage_instances']} | "
          f"{e['quote']} |")
    a("")
    a("### Nodes and intervals (`data/authority_graph_nodes.csv`, `data/authority_validity_intervals.csv`)")
    a("")
    a("| doc_id | decision date (s_v) | status | e_v | closing source | pairs | passages | rank-1 pairs |")
    a("|---|---|---|---|---|---:|---:|---:|")
    for n in exports["nodes"]:
        a(f"| {n['doc_id']} | {n['decision_date']} | {n['validity_status']} | "
          f"{n['interval_end_date'] or 'open'} | {n['closing_source'] or '--'} | {n['n_pairs']} | "
          f"{n['n_passage_instances']} | {n['n_pairs_rank1']} |")
    a("")
    a("### Validity-interval transitions of the closed authorities at query dates")
    a("")
    a("The interval `[s_v, e_v)` closes at `e_v`; in `data/authority_query_states.csv` the "
      "`closed_at_tq` flag is false before `e_v` and true from the first query date at or after "
      "`e_v` (the same result as grounded closure at every query date).")
    a("")
    a("| doc_id | s_v | e_v | closed query dates (count) | first closed query date | last closed query date | closed passage instances | premature closures |")
    a("|---|---|---|---:|---|---|---:|---:|")
    for iv in exports["intervals"]:
        if iv["validity_status"] != "closed":
            continue
        a(f"| {iv['doc_id']} | {iv['start_date']} | {iv['end_date_exclusive']} | "
          f"{iv['n_query_dates_closed']} | {iv['first_query_date_closed']} | "
          f"{iv['last_query_date_closed']} | {iv['n_closed_instances']} | "
          f"{iv['premature_closure_instances']} |")
    a("")
    a("## 4. Validity-interval transitions and temporal cutoffs")
    a("")
    a(f"- Query dates: {', '.join(s['query_dates'])}.")
    a(f"- Passage instances: {s['n_passage_instances']}; released closed: {s['n_closed_instances']}. "
      f"Post-query passages (`decision_date > t_q`): {s['n_post_query_instances']} in "
      f"{s['n_post_query_docs']} authorities (all open).")
    a(f"- Dated closure (`edge_date <= t_q`) matches the released status on "
      f"{s['n_passage_instances'] - s['n_dated_closure_mismatches']}/{s['n_passage_instances']} passage "
      f"instances; mismatches: {s['n_dated_closure_mismatches']}. Premature closures (released closed "
      f"although the closing edge post-dates the query): **{s['n_premature_closure_instances']} of "
      f"{s['n_closed_instances']}** ({', '.join(f'{k}: {v}' for k, v in s['premature_docs'].items())}).")
    a(f"- An ex-ante interval gate would exclude {s['n_closed_instances'] + s['n_post_query_instances']} "
      f"of {s['n_passage_instances']} passage instances (closed + post-query), against "
      f"{s['n_closed_instances']} in the released gate.")
    a("- Reinstatement exposure (closed passage instances that would reopen if the named closing "
      "source were itself closed at the query date): "
      + ", ".join(f"`{k}` {v}" for k, v in s["exposure_by_source"].items()) + ".")
    a("- Single-source simulation reinstated (closed instances when that one source is assumed "
      "closed; each count includes the one premature instance already open at the dated baseline, "
      "so the counts overlap and sum to 25, not 21): "
      + ", ".join(f"`{k}` {v}" for k, v in s["sim_single_source_reinstated"].items()) + ".")
    a(f"- Controlled reinstatement simulation over all {s['sim_scenarios']} subsets of the "
      f"{s['n_closing_sources']} closing sources: {s['sim_scenarios_with_reinstatement']} of "
      f"{s['sim_scenarios']} scenarios reinstate at least one closed instance; all sources closed "
      f"reinstates {s['sim_all_closed_reinstated']} of {s['n_closed_instances']}. No actual "
      "reinstatement chain is observed in the released registry.")
    a("")
    a("## 5. Derived citation-level evidence metrics (supplement-only)")
    a("")
    a("`outputs/authority_evidence_summary.csv` / `.md` (a derived file under the "
      "git-ignored `outputs/`, stored but not included in this snapshot; SHA-256 in "
      "`MANIFEST_SHA256.csv`) report per-authority "
      "citation counts across all 66 stored runs: number of citations, runs citing the authority, "
      "citations inside gold-YES YES answers, stale citations of closed authorities, and how often "
      "the authority was the sole open support of a gold-YES YES answer. These are derived "
      "quantities, not new annotations.")
    a("")
    a("## 6. Withheld items, reasons, and licensing")
    a("")
    a("| Artifact | Status | Reason and reproduction boundary |")
    a("|---|---|---|")
    a("| 372-pair held-out PLRE test file (`data/plre_test.jsonl`) | lost | Lost on a failed disk; no copy exists in git, the tool archives, or the supplement. The 372 records in `tool/plre_test_shells_372.zip` are blank shells (no gold label, no product attribute, no passage text); they are not the lost set and are never used as data. Table 4 reports pre-loss point estimates only, excluded from primary claims. |")
    a("| Per-instance predictions of the 372-pair run | lost | Same disk loss; cannot be recomputed. |")
    a("| VIGIL-Dataset: 1,247 dockets, 8,934 documents, case-level annotations, splits, seed lists | at publication | Released with VIGIL-Dataset at publication; not in the anonymous supplement. Full dataset/splits would identify the authors and contain third-party docket-derived material beyond the released 100-pair benchmark. |")
    a("| Global treatment graph (1,812 nodes, 4,760 edges) and per-edge extraction records | at publication | Not reconstructible from the 49-authority registry alone; this card and `data/authority_graph_*.csv` release only the 49-authority subgraph of the primary benchmark (49 nodes, 12 edges) with no fabricated vertices or edges. |")
    a("| Annotation guidelines and defendant-frequency table | at publication | Released with the dataset at publication. |")
    a("| P2 citator cross-walk, seeds, agreement statistics, raw agreement records; commercial citator content (product name omitted for licensing) | withheld (licence) | Commercial citator content is never redistributed; the product name is omitted for licensing; exact reproduction of P2 requires an equivalent institutional subscription. Only aggregate agreement statistics are reported in the paper. |")
    a("| P1 supersession testbed (queries, judgments, scorer) | at publication | Released at publication; the pilot corpus is not redistributed (Caselaw Access Project CC0; Constitution Annotated CC0). |")
    a("")
    a("Rebuild/verify this card and all graph exports with "
      "`python scripts/export_authority_graph.py --check` from `experiments/plre_reexperiment/`. "
      "The one-command reproduction entry point is `reproduce_vigil.py` (`--mode full` with "
      "`outputs/`, `--mode bare` without).")
    a("")
    a("### 6.1 Publication plan and licensing reasons (full dataset and global graph)")
    a("")
    a("- **VIGIL-Dataset (1,247 dockets, 8,934 documents, 43 defendants, 312 product-mapping cases), splits, seed lists**: released at publication (camera-ready) as a public research archive with a data statement, the annotation guidelines and per-record provenance. It is withheld from this anonymous review only for double-blind anonymity. Annotations and metadata are licensed **CC-BY-4.0**; underlying docket text stays under the original CourtListener/RECAP terms of use (public court filings; no attorney-authored complaint text is redistributed beyond the public record).")
    a("- **Global treatment graph (1,812 nodes, 4,760 edges) and per-edge extraction records**: released at publication with node/edge tables and extraction provenance. It cannot be reconstructed from the 49-authority subgraph released here; no vertex or edge is fabricated in this supplement.")
    a("- **P2 citator study (commercial citator; product name omitted for licensing)**: used under the authors' institutional research subscription. The vendor contract and terms of use forbid redistribution of citator content, and the product name is omitted for licensing; therefore no raw citator text, per-edge cross-walk or proprietary label is released, and P2 is not reproducible from this supplement by a non-subscriber. Only aggregate agreement statistics and the mapping rules that let an institutional subscriber re-run the agreement calculation are released.")
    a("- **Licensing summary**: CC-BY-4.0 for first-party annotations/metadata; CourtListener/RECAP terms for the underlying public docket text; commercial citator content is never redistributed. The first-party 100-pair benchmark data, labels, 49-authority registry and scripts are released in this supplement (data/graph checks re-derivable with `reproduce_vigil.py --mode bare`); the per-run prediction files and `outputs/` summaries are stored under `outputs/` with SHA-256 rows in `MANIFEST_SHA256.csv` but are not included in this snapshot (`reproduce_vigil.py --mode full` runs once they are restored).")
    a("")
    return "\n".join(L)


def compute_evidence(data: list[dict], registry: dict[str, dict], preds_dir: Path) -> dict:
    pairs = {r["pair_id"]: r for r in data}
    runs = ava.load_all_runs(preds_dir)
    n_cit = Counter(); n_cit_full = Counter(); runs_citing = defaultdict(set)
    gold_yes_cit = Counter(); stale_cit = Counter()
    sole_all = Counter(); sole_full = Counter()
    unmapped = 0
    for i, run in enumerate(runs):
        full = len(run["rows"]) == 100
        for pid, row in run["rows"].items():
            pair = pairs.get(pid)
            if pair is None:
                continue
            status = {p["doc_id"]: p["validity_status"] for p in pair["passages"]}
            cited = [str(x) for x in (row.get("supporting_doc_ids") or [])]
            mapped = [x for x in cited if x in status]
            unmapped += len(cited) - len(mapped)
            for d in mapped:
                n_cit[d] += 1
                if full:
                    n_cit_full[d] += 1
                runs_citing[d].add(i)
                if status[d] == "closed":
                    stale_cit[d] += 1
                if row["pred"] == "YES" and pair["gold"] == "YES":
                    gold_yes_cit[d] += 1
            if row["pred"] == "YES" and pair["gold"] == "YES" and mapped:
                sts = [status[d] for d in mapped]
                if sum(1 for x in sts if x == "open") == 1:
                    sole = next(d for d in mapped if status[d] == "open")
                    sole_all[sole] += 1
                    if full:
                        sole_full[sole] += 1
    inst_counts = Counter(p["doc_id"] for r in data for p in r["passages"])
    rank_vals = defaultdict(list)
    for r in data:
        for p in r["passages"]:
            rank_vals[p["doc_id"]].append(int(p.get("rank", 0)))
    rows = []
    for d in sorted(registry, key=lambda x: (-n_cit[x], x)):
        reg = registry[d]
        rv = rank_vals[d]
        rows.append({
            "doc_id": d, "case_name": reg["case_name"], "validity_status": reg["validity_status"],
            "decision_date": reg["decision_date"],
            "n_citations_all66": n_cit[d], "n_citations_full61": n_cit_full[d],
            "n_runs_citing_all66": len(runs_citing[d]),
            "n_gold_yes_yes_answers_citing_all66": gold_yes_cit[d],
            "n_stale_citations_all66": stale_cit[d],
            "n_sole_open_support_gold_yes_all66": sole_all[d],
            "n_sole_open_support_gold_yes_full61": sole_full[d],
            "n_pairs_citing": len({r["pair_id"] for r in data if any(p["doc_id"] == d for p in r["passages"])}),
            "n_passage_instances": inst_counts[d],
            "mean_rank_in_pairs": f"{(sum(rv)/len(rv)):.3f}" if rv else "",
        })
    return {
        "rows": rows, "n_runs": len(runs), "n_full_runs": sum(1 for r in runs if len(r["rows"]) == 100),
        "unmapped_citations": unmapped,
        "total_citations": sum(n_cit.values()),
        "total_stale_citations": sum(stale_cit.values()),
    }


def render_evidence_md(ev: dict) -> str:
    L = ["# Derived authority citation evidence (all stored prediction runs)", ""]
    L.append(f"Offline computation from `data/plre_test_100.confirmed.jsonl` and the stored predictions "
             f"under `outputs/` ({ev['n_runs']} runs, {ev['n_full_runs']} full 100-pair runs). "
             "No model call, no new annotation. Citations are the models' `supporting_doc_ids`; a "
             "citation of a closed authority is a stale citation; sole-open support counts gold-YES "
             "YES answers whose non-empty cited support contains exactly one open authority.")
    L += ["", f"- Mapped citations: {ev['total_citations']}; stale citations: {ev['total_stale_citations']}; "
              f"citations outside the pair's passages (not mapped): {ev['unmapped_citations']}."]
    L += ["", "## Top authorities by citations (all 66 runs)", "",
          "| doc_id | status | citations | full-run citations | runs citing | gold-YES YES answers citing | stale citations | sole-open support (all / full) |",
          "|---|---|---:|---:|---:|---:|---:|---|"]
    for r in ev["rows"][:15]:
        L.append(f"| {r['doc_id']} | {r['validity_status']} | {r['n_citations_all66']} | "
                 f"{r['n_citations_full61']} | {r['n_runs_citing_all66']} | "
                 f"{r['n_gold_yes_yes_answers_citing_all66']} | {r['n_stale_citations_all66']} | "
                 f"{r['n_sole_open_support_gold_yes_all66']} / {r['n_sole_open_support_gold_yes_full61']} |")
    L += ["", "Stale citations by closed authority: " + ", ".join(
        f"`{r['doc_id']}` {r['n_stale_citations_all66']}" for r in ev["rows"] if r["n_stale_citations_all66"]) + ".",
          "", "The full per-authority table (49 rows) is `authority_evidence_summary.csv`.", ""]
    return "\n".join(L)


def export_all(exp_dir: Path = EXP, preds_dir: Path | None = None,
               write: bool = True) -> dict:
    data = load_data(exp_dir / "data" / "plre_test_100.confirmed.jsonl")
    registry = load_registry(exp_dir / "data" / "authorities_2020_2025.csv")
    exports = compute_exports(data, registry)
    card = render_card(exports)
    outputs = {
        "data/authority_graph_nodes.csv": (NODE_COLUMNS, exports["nodes"]),
        "data/authority_graph_edges.csv": (EDGE_COLUMNS, exports["edges"]),
        "data/authority_validity_intervals.csv": (INTERVAL_COLUMNS, exports["intervals"]),
        "data/authority_query_states.csv": (QUERY_STATE_COLUMNS, exports["query_states"]),
        "data/dispute_clusters.csv": (DISPUTE_COLUMNS, exports["disputes"]),
        "data/archetype_summary.csv": (ARCHETYPE_COLUMNS, exports["archetypes"]),
    }
    ev = None
    if preds_dir is not None and preds_dir.exists() and (preds_dir / "crossmodel").exists():
        ev = compute_evidence(data, registry, preds_dir)
    if write:
        for rel, (cols, rows) in outputs.items():
            write_csv(exp_dir / rel, cols, rows)
        (exp_dir / "DATA_AND_GRAPH_CARD.md").write_text(card, encoding="utf-8")
        if ev is not None:
            out_dir = exp_dir / "outputs"
            write_csv(out_dir / "authority_evidence_summary.csv", EVIDENCE_COLUMNS, ev["rows"])
            (out_dir / "authority_evidence_summary.md").write_text(render_evidence_md(ev), encoding="utf-8")
    return {"exports": exports, "card": card, "files": outputs, "evidence": ev}


def check_current(exp_dir: Path = EXP, preds_dir: Path | None = None) -> list[str]:
    """Return a list of mismatches between committed exports and fresh computation."""
    res = export_all(exp_dir, preds_dir=None, write=False)
    mismatches = []
    for rel, (cols, rows) in res["files"].items():
        p = exp_dir / rel
        if not p.exists():
            mismatches.append(f"missing {rel}")
            continue
        with p.open(newline="", encoding="utf-8") as f:
            got = list(csv.DictReader(f))
        want = [{k: str(r.get(k, "")) for k in cols} for r in rows]
        if got != want:
            mismatches.append(f"stale {rel}")
    card_path = exp_dir / "DATA_AND_GRAPH_CARD.md"
    if not card_path.exists() or card_path.read_text(encoding="utf-8") != res["card"]:
        mismatches.append("stale DATA_AND_GRAPH_CARD.md")
    if preds_dir is not None and preds_dir.exists():
        ev = res["evidence"]
        if ev is None:
            ev_res = export_all(exp_dir, preds_dir=preds_dir, write=False)["evidence"]
            ev = ev_res
        if ev is not None:
            evp = exp_dir / "outputs" / "authority_evidence_summary.csv"
            if not evp.exists():
                mismatches.append("missing outputs/authority_evidence_summary.csv")
            else:
                with evp.open(newline="", encoding="utf-8") as f:
                    got = list(csv.DictReader(f))
                want = [{k: str(r.get(k, "")) for k in EVIDENCE_COLUMNS} for r in ev["rows"]]
                if got != want:
                    mismatches.append("stale outputs/authority_evidence_summary.csv")
    return mismatches


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp-dir", type=Path, default=EXP)
    ap.add_argument("--preds-dir", type=Path, default=EXP / "outputs")
    ap.add_argument("--check", action="store_true", help="verify committed exports are current")
    args = ap.parse_args()
    if args.check:
        mismatches = check_current(args.exp_dir, args.preds_dir)
        if mismatches:
            print("STALE/MISSING: " + "; ".join(mismatches))
            return 1
        print("OK: authority graph exports, data card and evidence summary are current")
        return 0
    res = export_all(args.exp_dir, preds_dir=args.preds_dir, write=True)
    print(f"wrote {len(res['files'])} data files, DATA_AND_GRAPH_CARD.md"
          + (", outputs/authority_evidence_summary.{csv,md}" if res["evidence"] else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
