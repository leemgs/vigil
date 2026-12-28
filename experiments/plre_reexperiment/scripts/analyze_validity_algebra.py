#!/usr/bin/env python3
"""Non-monotonic validity algebra: grounded closure states on the dated treatment graph (offline).

The manuscript's Eq. (1) defines the endpoint of an authority's validity
interval as the minimum date of an incoming closing edge, which treats closure
as absorbing: once t >= e_v(t), v stays closed.  In a dated treatment graph a
closing edge (u -> v, tau) is itself supplied by a decision u that can be
closed, so closure can be undone (reinstatement).  This script instantiates
the grounded (well-founded) validity recursion on the released 49-authority
registry and audits it against the released 100-pair passage statuses.

Everything is a function of two committed files:
  * data/authorities_2020_2025.csv  (49 authorities, status, treatment notes)
  * data/plre_test_100.confirmed.jsonl  (100 pairs, 243 passage instances)
plus, for the consequence check only, the published prediction files under
outputs/ (66 runs: 61 full and 5 partial).  No API call and no new legal judgement are made.

Treatment edges are transcribed only where the registry's own treatment_note
names the source decision; the quoted note fragment is stored with each edge
so the transcription can be checked against the CSV.

Sections
  1. Registry treatment subgraph: closing edges (Overrules / Supersedes /
     Vacates / Reverses / not-followed) and weakening edges (Narrows /
     Distinguishes), with dates and quotes.
  2. Grounded vs. interval closure at every query date of the 100-pair set.
     Closing-edge sources are never closed here, so the two coincide on this
     corpus (0 reinstatement chains); reinstatement exposure is quantified as
     the passage instances that would flip if a closing source were closed.
  3. Point-in-time audit of the 243 passage instances: dated closure (edges
     with tau <= t_q) versus the released status, and the ex-post (undated)
     closure.  Two boundary findings are reported: (a) premature closures
     (closing edge dated after t_q) and (b) post-query documents (s_v > t_q)
     that the interval indicator 1[s_v <= t_q < e_v] would also exclude.
  4. Consequence check on the released predictions for the affected pair(s).

Usage
  python scripts/analyze_validity_algebra.py \
      --data data/plre_test_100.confirmed.jsonl \
      --registry data/authorities_2020_2025.csv \
      --preds-dir outputs --out outputs/validity_algebra_summary.md \
      --csv outputs/validity_algebra_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
from collections import Counter, defaultdict
from pathlib import Path

import analyze_error_anatomy as aea

# Treatment edges transcribed from data/authorities_2020_2025.csv.  Each row
# is (source, target, relation, quote from the registry note).  The edge date
# is the decision date of the source authority (a later decision acts on an
# earlier one), read from the same CSV.
CLOSING_EDGES = (
    ("t_oracle_scotus_2021", "t_oracle_fedcir_2018", "reverses",
     "Reversed by Google LLC v. Oracle America, 593 U.S. 1 (2021-04-05)."),
    ("t_oracle_scotus_2021", "t_oracle_fedcir_2018b", "reverses",
     "Reversed by Google LLC v. Oracle America, 593 U.S. 1 (2021-04-05)."),
    ("t_fox_2018", "t_fox_2015", "reverses",
     "Reversed as to the core clipping service by the Second Circuit (2018-02-27)"),
    ("t_fox_2018", "t_fox_2015b", "reverses",
     "Reversed as to the core clipping service by the Second Circuit (2018-02-27)."),
    ("d_gonzalez_2023", "d_gonzalez_2021", "vacates",
     "Vacated and remanded by Gonzalez v. Google LLC, 598 U.S. 617 (2023-05-18)"),
    ("d_gonzalez_2023", "d_gonzalez_2021b", "vacates",
     "Vacated and remanded by Gonzalez v. Google LLC, 598 U.S. 617 (2023-05-18)."),
    ("t_andersen_2024", "t_andersen_2023", "supersedes",
     "Superseded as to the DMCA claims by the order of 2024-08-12"),
    ("t_intercept_2025", "t_rawstory_2024", "not followed",
     "Not followed in the same district by The Intercept (2025-02-20)"),
    ("t_intercept_2025", "t_rawstory_2024b", "not followed",
     "Not followed in the same district by The Intercept (2025-02-20)."),
)

WEAKENING_EDGES = (
    ("t_warhol_2023", "t_google_books_2015", "narrows",
     "Warhol (2023) narrowed the transformative-use inquiry"),
    ("t_warhol_2023", "t_sony_2000", "narrows",
     "distinguished for commercial corpus copying after Warhol (2023)"),
    ("t_goldman_2018", "t_perfect10_2007", "distinguishes",
     "the Second Circuit declined to follow it in Goldman v. Breitbart (2018)"),
)


def days_between(a: str, b: str) -> int:
    return (datetime.date.fromisoformat(b) - datetime.date.fromisoformat(a)).days


def load_registry(path: Path) -> dict[str, dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return {r["doc_id"]: r for r in csv.DictReader(f)}


def build_edges(registry: dict[str, dict]) -> list[dict]:
    out = []
    for kind, rows in (("closing", CLOSING_EDGES), ("weakening", WEAKENING_EDGES)):
        for source, target, relation, quote in rows:
            src = registry[source]
            tgt = registry[target]
            out.append({
                "kind": kind, "source": source, "target": target,
                "relation": relation, "date": src["decision_date"],
                "source_status": src["validity_status"], "quote": quote,
                "target_status": tgt["validity_status"],
            })
    return out


def grounded_closure(t_q: str, registry: dict[str, dict], closing: list[dict]) -> dict[str, bool]:
    """Grounded closure at t_q: closed(v) iff an active closing edge enters v.

    An edge (u -> v, tau) is active iff tau <= t_q and u is not closed at t_q.
    Recursion is well founded because closing edges go from a later decision
    to an earlier one (strictly decreasing decision date along a path), so
    nodes are processed by decreasing decision date.
    """
    nodes = [d for d, r in registry.items() if r["decision_date"] <= t_q]
    nodes.sort(key=lambda d: (registry[d]["decision_date"], d), reverse=True)
    closed: dict[str, bool] = {}
    for v in nodes:
        closed[v] = any(
            e["target"] == v and e["date"] <= t_q and not closed.get(e["source"], False)
            for e in closing
        )
    return closed


def interval_closure(t_q: str, registry: dict[str, dict], closing: list[dict]) -> dict[str, bool]:
    """Eq. (1): closed iff t_q >= min closing-edge date (source status ignored)."""
    out: dict[str, bool] = {}
    for d, r in registry.items():
        if r["decision_date"] > t_q:
            continue
        out[d] = any(e["target"] == d and e["date"] <= t_q for e in closing)
    return out


def closure_depth(registry: dict[str, dict], closing: list[dict]) -> dict[str, int]:
    """Longest closing chain ending at each authority (grounded evaluation)."""
    dates = {d: r["decision_date"] for d, r in registry.items()}
    memo: dict[str, int] = {}

    def depth(v: str) -> int:
        if v in memo:
            return memo[v]
        best = 0
        for e in closing:
            if e["target"] == v:
                best = max(best, 1 + depth(e["source"]))
        memo[v] = best
        return best

    return {d: depth(d) for d in registry}


def load_all_runs(preds_dir: Path) -> list[dict]:
    """All published prediction files (66 runs: 61 full and 5 partial), including the open-weight and
    matched subdirectories."""
    runs = aea.load_runs(preds_dir, preds_dir / "crossmodel")
    out = [{"model": r["model"], "seed": r["seed"], "cond": r["cond"],
            "partial": r["partial"], "rows": r["rows"], "source": r["source"]} for r in runs]
    ow_root = preds_dir / "openweight"
    if ow_root.exists():
        for ow in sorted(ow_root.iterdir()):
            if not ow.is_dir():
                continue
            for p in sorted(ow.glob("preds_*_seed*.jsonl")):
                rows = {r["pair_id"]: r for r in aea.load_jsonl(p) if r.get("pair_id")}
                if not rows:
                    continue
                first = next(iter(rows.values()))
                out.append({
                    "model": first.get("model", ow.name),
                    "seed": int(first.get("seed", 0)),
                    "cond": first.get("system", "unknown"),
                    "partial": len(rows) != 100, "rows": rows, "source": p.name,
                })
    return out


def compute_all(data: list[dict], registry: dict[str, dict], runs: list[dict],
                preds_dir: Path | None = None) -> dict:
    edges = build_edges(registry)
    closing = [e for e in edges if e["kind"] == "closing"]
    weakening = [e for e in edges if e["kind"] == "weakening"]
    depth = closure_depth(registry, closing)
    nodes = sorted(registry)
    closing_sources = sorted({e["source"] for e in closing})

    # 1. registry subgraph facts
    graph = {
        "n_nodes": len(nodes),
        "n_closing_edges": len(closing),
        "n_weakening_edges": len(weakening),
        "n_closing_sources": len(closing_sources),
        "closing_sources": closing_sources,
        "source_statuses": {s: registry[s]["validity_status"] for s in closing_sources},
        "n_closed_authorities": sum(1 for d in nodes if registry[d]["validity_status"] == "closed"),
        "max_closing_depth": max(depth.values()),
        "closed_depths": {d: depth[d] for d in nodes if registry[d]["validity_status"] == "closed"},
        "edges": edges,
    }

    # 2. query-date sweep: grounded vs interval, and reinstatement
    query_dates = sorted({r["query_date"] for r in data})
    reinstatement_edges = []
    for t in query_dates:
        g = grounded_closure(t, registry, closing)
        iv = interval_closure(t, registry, closing)
        if g != iv:
            reinstatement_edges.append(t)
    # passage instances by authority closed at t_q
    passages = []
    for r in data:
        for p in r["passages"]:
            passages.append({
                "pair_id": r["pair_id"], "query_date": r["query_date"],
                "doc_id": p["doc_id"], "decision_date": p["decision_date"],
                "released": p["validity_status"], "gold": r["gold"],
            })
    # grounded closure evaluated at each passage's query date
    grounded_cache: dict[str, dict[str, bool]] = {}
    interval_cache: dict[str, dict[str, bool]] = {}
    for t in query_dates:
        grounded_cache[t] = grounded_closure(t, registry, closing)
        interval_cache[t] = interval_closure(t, registry, closing)

    grounded_mismatch = []
    ex_post_mismatch = []
    interval_mismatch = []
    for inst in passages:
        t = inst["query_date"]
        g = grounded_cache[t].get(inst["doc_id"])
        iv = interval_cache[t].get(inst["doc_id"])
        ex_post = any(e["target"] == inst["doc_id"] for e in closing)
        released_closed = inst["released"] == "closed"
        if g is not None and g != released_closed:
            grounded_mismatch.append({**inst, "derived": g})
        if ex_post != released_closed:
            ex_post_mismatch.append({**inst, "derived": ex_post})
        if iv is not None and iv != released_closed:
            interval_mismatch.append({**inst, "derived": iv})

    grounded_equals_interval = (grounded_mismatch == interval_mismatch)
    # reinstatement: closing edges whose source is closed at some query date
    reinstatement_paths = []
    for e in closing:
        if registry[e["source"]]["validity_status"] == "closed":
            reinstatement_paths.append(e)
    # exposure: closed passage instances that would reopen if their closer closed
    exposure_by_source: Counter = Counter()
    for inst in passages:
        if inst["released"] != "closed":
            continue
        for e in closing:
            if e["target"] == inst["doc_id"]:
                exposure_by_source[e["source"]] += 1
    cautionary_closers = Counter()
    for inst in passages:
        if inst["released"] != "closed":
            continue
        for e in closing:
            if e["target"] == inst["doc_id"] and registry[e["source"]]["validity_status"] == "cautionary":
                cautionary_closers[e["source"]] += 1

    # 3. point-in-time boundary findings
    premature = []
    for inst in passages:
        if inst["released"] != "closed":
            continue
        dates = [e["date"] for e in closing if e["target"] == inst["doc_id"]]
        if dates and min(dates) > inst["query_date"]:
            premature.append({
                **inst, "closing_edge_date": min(dates),
                "days_after_query": days_between(inst["query_date"], min(dates)),
                "closer": next(e["source"] for e in closing
                               if e["target"] == inst["doc_id"] and e["date"] == min(dates)),
            })
    # intervals: days from closing edge to query for the closed instances
    margins = []
    for inst in passages:
        if inst["released"] != "closed":
            continue
        dates = [e["date"] for e in closing if e["target"] == inst["doc_id"]]
        if dates:
            margins.append(days_between(min(dates), inst["query_date"]))
    post_query = [inst for inst in passages if inst["decision_date"] > inst["query_date"]]
    post_query_pairs = sorted({x["pair_id"] for x in post_query})
    # closed instances whose closing edge is at or before t_q
    closed_instances = [x for x in passages if x["released"] == "closed"]
    closed_ok = len(closed_instances) - len(premature)

    # closing edges and their passage-instance counts
    edge_counts = []
    for e in closing:
        n = sum(1 for x in closed_instances if x["doc_id"] == e["target"])
        edge_counts.append({**e, "n_passage_instances": n})

    # 4. consequence check on stored predictions for the premature pair(s)
    consequences = []
    if preds_dir is not None:
        for pm in premature:
            pid = pm["pair_id"]
            c = Counter()
            by_cond: dict[str, Counter] = defaultdict(Counter)
            for run in runs:
                row = run["rows"].get(pid)
                if row:
                    c[row["pred"]] += 1
                    by_cond[run["cond"]][row["pred"]] += 1
            consequences.append({
                "pair_id": pid, "gold": pm["gold"], "n_runs": sum(c.values()),
                "pred_counts": dict(c),
                "by_condition": {k: dict(v) for k, v in sorted(by_cond.items())},
            })

    # 5. dated-closure sensitivity: apply dated closure (closing edge date <= t_q)
    dated_closed_by_pair = {
        r["pair_id"]: {p["doc_id"] for p in r["passages"]
                       if any(e["target"] == p["doc_id"] and e["date"] <= r["query_date"] for e in closing)}
        for r in data
    }
    released_closed_by_pair = {
        r["pair_id"]: {p["doc_id"] for p in r["passages"] if p["validity_status"] == "closed"} for r in data
    }
    sens = {
        "cites": 0, "released_stale": 0, "dated_stale": 0,
        "runs_released_stale": 0, "runs_dated_stale": 0, "n_runs": len(runs),
        "released_stale_pairs": set(), "dated_stale_pairs": set(),
        "released_closed_instances": sum(len(v) for v in released_closed_by_pair.values()),
        "dated_closed_instances": sum(len(v) for v in dated_closed_by_pair.values()),
        "released_closed_pairs": sum(1 for v in released_closed_by_pair.values() if v),
        "dated_closed_pairs": sum(1 for v in dated_closed_by_pair.values() if v),
        "changed_pairs": sorted(pid for pid in released_closed_by_pair
                                if released_closed_by_pair[pid] != dated_closed_by_pair[pid]),
        "by_group": {},
        "stale_docs_released": Counter(),
    }
    for run in runs:
        model = str(run.get("model") or "").lower()
        group = "openweight" if ("qwen2.5-7b" in model or "mistral" in model) else "api"
        g = sens["by_group"].setdefault(group, {"cites": 0, "released_stale": 0, "dated_stale": 0,
                                                "runs_released_stale": 0, "runs_dated_stale": 0,
                                                "n_runs": 0, "released_stale_pairs": set(),
                                                "dated_stale_pairs": set()})
        g["n_runs"] += 1
        r_run = d_run = 0
        for pid, row in run["rows"].items():
            if pid not in released_closed_by_pair:
                continue
            cited = [str(x) for x in (row.get("supporting_doc_ids") or [])]
            sens["cites"] += len(cited)
            g["cites"] += len(cited)
            rel = sum(1 for x in cited if x in released_closed_by_pair[pid])
            dat = sum(1 for x in cited if x in dated_closed_by_pair[pid])
            sens["released_stale"] += rel; sens["dated_stale"] += dat
            g["released_stale"] += rel; g["dated_stale"] += dat
            r_run += rel; d_run += dat
            if rel:
                sens["released_stale_pairs"].add(pid); g["released_stale_pairs"].add(pid)
                for x in cited:
                    if x in released_closed_by_pair[pid]:
                        sens["stale_docs_released"][x] += 1
            if dat:
                sens["dated_stale_pairs"].add(pid); g["dated_stale_pairs"].add(pid)
        if r_run: sens["runs_released_stale"] += 1; g["runs_released_stale"] += 1
        if d_run: sens["runs_dated_stale"] += 1; g["runs_dated_stale"] += 1
    for d in (sens, *sens["by_group"].values()):
        for k in ("released_stale_pairs", "dated_stale_pairs"):
            if k in d and isinstance(d[k], set):
                d[k] = sorted(d[k])
    for k, v in sens["by_group"].items():
        for kk in ("released_stale_pairs", "dated_stale_pairs"):
            if isinstance(v[kk], set):
                v[kk] = sorted(v[kk])
    sens["stale_docs_released"] = dict(sens["stale_docs_released"])
    sens["changed_pair_details"] = [
        {"pair_id": pid,
         "released_closed": sorted(released_closed_by_pair[pid]),
         "dated_closed": sorted(dated_closed_by_pair[pid])}
        for pid in sens["changed_pairs"]
    ]
    sens["ex_ante_released"] = sens["released_closed_instances"] + len(post_query)
    sens["ex_ante_dated"] = sens["dated_closed_instances"] + len(post_query)

    # 6. controlled reinstatement simulation on the released 49-authority registry:
    #    assume every subset of the 5 closing sources is itself closed at the
    #    query date, re-run the grounded fixed point, and count reinstated
    #    (released-closed -> open) passage instances of the 243.
    closing_sources = sorted({e["source"] for e in closing})
    inst = [(r["pair_id"], r["query_date"], p["doc_id"], p["validity_status"])
            for r in data for p in r["passages"]]
    two_hop = [(e1["source"], e1["target"], e2["source"]) for e1 in closing for e2 in closing
               if e1["source"] == e2["target"]]

    def _closure_with(t_q: str, extra: set[str]) -> dict[str, bool]:
        cm = dict(grounded_closure(t_q, registry, closing))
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

    sims = []
    for mask in range(1 << len(closing_sources)):
        extra = {closing_sources[i] for i in range(len(closing_sources)) if (mask >> i) & 1}
        versions = {t: _closure_with(t, extra) for t in query_dates}
        n_closed = sum(1 for (_pid, t, d, _st) in inst if versions[t].get(d, False))
        reinst = sum(1 for (_pid, t, d, st) in inst if st == "closed" and not versions[t].get(d, False))
        sims.append({"subset": sorted(extra), "k": len(extra),
                     "closed_instances": n_closed, "reinstated": reinst})
    by_k = {}
    for k in sorted({x["k"] for x in sims}):
        xs = [x for x in sims if x["k"] == k]
        by_k[str(k)] = {"n_scenarios": len(xs),
                        "closed_min": min(x["closed_instances"] for x in xs),
                        "closed_max": max(x["closed_instances"] for x in xs),
                        "reinstated_min": min(x["reinstated"] for x in xs),
                        "reinstated_max": max(x["reinstated"] for x in xs),
                        "mean_reinstated": round(sum(x["reinstated"] for x in xs) / len(xs), 2)}
    per_source = {}
    for src in closing_sources:
        x = next(x for x in sims if x["subset"] == [src])
        per_source[src] = {"reinstated": x["reinstated"],
                           "closes_instances": sum(1 for e in closing if e["source"] == src
                                                   for (_pid, _t, d, st) in inst
                                                   if st == "closed" and d == e["target"])}
    simulation = {
        "closing_sources": closing_sources,
        "n_scenarios": len(sims),
        "two_hop_closing_triples_in_released_registry": len(two_hop),
        "two_hop_examples": two_hop[:5],
        "by_size": by_k,
        "per_source": per_source,
        "scenarios_with_any_reinstatement": sum(1 for x in sims if x["reinstated"] > 0),
        "baseline_closed_instances": sum(1 for x in sims if x["k"] == 0 for _ in [0]) and
                                     next(x["closed_instances"] for x in sims if x["k"] == 0),
        "all_closed_scenario": next(x for x in sims if x["k"] == len(closing_sources)),
    }

    return {
        "graph": graph,
        "query_dates": len(query_dates),
        "dated_sensitivity": sens,
        "reinstatement_simulation": simulation,
        "reinstatement_dates": sorted(set(reinstatement_edges)),
        "reinstatement_paths": reinstatement_paths,
        "grounded_equals_interval": grounded_equals_interval,
        "n_instances": len(passages),
        "n_closed_instances": len(closed_instances),
        "n_passage_instances_grounded_mismatch": len(grounded_mismatch),
        "n_passage_instances_interval_mismatch": len(interval_mismatch),
        "n_passage_instances_ex_post_mismatch": len(ex_post_mismatch),
        "grounded_mismatch": grounded_mismatch,
        "ex_post_mismatch": ex_post_mismatch,
        "premature": premature,
        "closed_ok": closed_ok,
        "margins": {"min": min(margins), "max": max(margins), "n": len(margins)},
        "post_query": post_query,
        "post_query_pairs": post_query_pairs,
        "exposure_by_source": dict(exposure_by_source),
        "cautionary_closers": dict(cautionary_closers),
        "edge_counts": edge_counts,
        "consequences": consequences,
    }


def render_md(res: dict) -> str:
    L: list[str] = []
    add = L.append
    g = res["graph"]
    add("# Non-monotonic validity algebra: grounded closure on the dated treatment graph")
    add("")
    add("Offline computation from `data/authorities_2020_2025.csv` (49 authorities and their treatment notes) and `data/plre_test_100.confirmed.jsonl` (100 pairs, 243 passage instances), with a consequence check on the 66 published prediction runs (61 full, 5 partial). No API call and no new legal judgement. Treatment edges are transcribed only where the registry note names the source decision; the quoted note fragment travels with each edge.")
    add("")
    add("## 1. Registry treatment subgraph")
    add("")
    add(f"- Authorities: {g['n_nodes']}; closed: {g['n_closed_authorities']}; closing edges: {g['n_closing_edges']} from {g['n_closing_sources']} sources; weakening edges: {g['n_weakening_edges']}.")
    add(f"- Closing-edge sources and their released status: " + ", ".join(f"`{k}`={v}" for k, v in g["source_statuses"].items()) + ".")
    add(f"- Maximum closing-chain depth: {g['max_closing_depth']} (every closed authority is a depth-1 target).")
    add("")
    add("| source | source status | target | target status | relation | edge date | quote from registry note |")
    add("|---|---|---|---|---|---|---|")
    for e in res["edge_counts"]:
        add(f"| {e['source']} | {e['source_status']} | {e['target']} | {e['target_status']} | {e['relation']} | {e['date']} | {e['quote']} |")
    add("")
    add("## 2. Grounded closure vs. interval closure")
    add("")
    add(f"- Query dates in the 100-pair set: {res['query_dates']}. Grounded closure equals interval closure at every query date: **{res['grounded_equals_interval']}**; reinstatement chains (a closing source that is itself closed at some query date): **{len(res['reinstatement_paths'])}**.")
    add("- Reinstatement exposure (closed passage instances whose status would flip to open if the closing source were itself closed at the query date):")
    for k, v in sorted(res["exposure_by_source"].items()):
        add(f"  - {k}: {v}")
    add(f"- Closed instances whose closer is itself released as *cautionary* (not closed, hence active under the algebra): {res['cautionary_closers']}.")
    add("")
    add("## 3. Point-in-time audit of the 243 passage instances")
    add("")
    add(f"- Passage instances: {res['n_instances']}; released closed: {res['n_closed_instances']}.")
    add(f"- Dated grounded closure vs. released status: **{res['n_instances'] - res['n_passage_instances_grounded_mismatch']}/{res['n_instances']}** agree; mismatches: {res['n_passage_instances_grounded_mismatch']} (the same as interval closure: {res['n_passage_instances_interval_mismatch']}).")
    add(f"- Ex-post (undated) closure vs. released status: {res['n_instances'] - res['n_passage_instances_ex_post_mismatch']}/{res['n_instances']} agree; mismatches: {res['n_passage_instances_ex_post_mismatch']}.")
    add(f"- Premature closures (released closed, but the closing edge is dated after t_q): **{len(res['premature'])} of {res['n_closed_instances']}**.")
    for pm in res["premature"]:
        add(f"  - {pm['pair_id']} (t_q={pm['query_date']}, gold {pm['gold']}): `{pm['doc_id']}` closed by `{pm['closer']}` dated {pm['closing_edge_date']}, {pm['days_after_query']} days after the query.")
    add(f"- Days from the closing edge to the query over the 21 closed instances (negative = closing edge dated after the query): minimum {res['margins']['min']} days, maximum {res['margins']['max']} days.")
    add(f"- Post-query documents (s_v > t_q, which the full interval indicator 1[s_v <= t_q < e_v] excludes but the released harness does not): **{len(res['post_query'])} passages in {len(res['post_query_pairs'])} pairs**, all open.")
    for x in res["post_query"]:
        add(f"  - {x['pair_id']} t_q={x['query_date']} `{x['doc_id']}` decided {x['decision_date']} ({x['released']})")
    add(f"- Combined, an ex-ante interval gate would exclude {res['n_closed_instances'] + len(res['post_query'])} of {res['n_instances']} passage instances (21 closed + 11 post-query), versus 21 in the released gate.")
    add("")
    add("## 4. Consequence check on the published predictions")
    add("")
    if not res["consequences"]:
        add("(no prediction directory supplied)")
    for c in res["consequences"]:
        add(f"- {c['pair_id']} (gold {c['gold']}): over {c['n_runs']} published runs the label is {c['pred_counts']}; by condition: " + ", ".join(f"{k}={v}" for k, v in c["by_condition"].items()) + ".")
    add("")
    sens = res.get("dated_sensitivity")
    if sens:
        add("## 5. Dated-closure sensitivity (premature closure corrected)")
        add("")
        add("Dated closure counts a closing edge only at or after its decision date (edge date <= t_q). "
            f"Under the released (ex-post) statuses there are {sens['released_closed_instances']} closed passage "
            f"instances in {sens['released_closed_pairs']} pairs; under dated closure {sens['dated_closed_instances']} "
            f"in {sens['dated_closed_pairs']} pairs. Changed pair(s): "
            + "; ".join(f"{d['pair_id']} released={d['released_closed']} dated={d['dated_closed']}" for d in sens["changed_pair_details"]) + ".")
        add(f"An ex-ante interval gate would exclude {sens['ex_ante_dated']} of {res['n_instances']} instances "
            f"under dated closure ({sens['dated_closed_instances']} closed + {len(res['post_query'])} post-query) "
            f"against {sens['ex_ante_released']} under the released statuses.")
        add("")
        add("| definition | citations | stale citations | runs with a stale citation | pairs with a stale citation |")
        add("|---|---:|---:|---:|---:|")
        add(f"| released (ex-post) statuses | {sens['cites']} | {sens['released_stale']} | {sens['runs_released_stale']}/{sens['n_runs']} | "
            f"{len(sens['released_stale_pairs'])} |")
        add(f"| dated closure | {sens['cites']} | {sens['dated_stale']} | {sens['runs_dated_stale']}/{sens['n_runs']} | "
            f"{len(sens['dated_stale_pairs'])} |")
        add("")
        for group, g in sorted(sens["by_group"].items()):
            add(f"- {group}: released {g['released_stale']}/{g['cites']} stale in {g['runs_released_stale']}/{g['n_runs']} runs; "
                f"dated {g['dated_stale']}/{g['cites']} stale in {g['runs_dated_stale']}/{g['n_runs']} runs; stale pairs released "
                f"{g['released_stale_pairs']} vs dated {g['dated_stale_pairs']}.")
        add("")
        add(f"Released stale citations by cited authority: {sens['stale_docs_released']}. "
            "Gold labels and F1 are unchanged (the labels are stored in the confirmed pair file and do not depend on the status field); "
            "the gated conditions never show a closed passage, so their stale count stays 0 under both definitions.")
        add("")
    sim = res.get("reinstatement_simulation")
    if sim:
        add("## 6. Controlled reinstatement simulation (all 2^5 subsets of closing sources closed)")
        add("")
        add(f"The released registry has {len(sim['closing_sources'])} closing sources and "
            f"{sim['two_hop_closing_triples_in_released_registry']} two-hop closing triples "
            f"(a closing source that is itself the target of a closing edge). Enumerating every subset of closing "
            f"sources assumed closed at the query date ({sim['n_scenarios']} scenarios) and re-running the grounded "
            f"fixed point on the 243 passage instances: {sim['scenarios_with_any_reinstatement']} of "
            f"{sim['n_scenarios']} scenarios reinstate at least one of the 21 released-closed instances "
            f"(the k=0 baseline is the dated closure, which already reinstates the one premature closure; "
            f"closed instances can rise above 20 when an assumed-closed source is itself a passage authority).")
        add("")
        add("| closed sources assumed closed (k) | scenarios | closed instances (min-max) | reinstated of 21 (min-max) | mean reinstated |")
        add("|---|---:|---|---|---:|")
        for k, v in sim["by_size"].items():
            add(f"| {k} | {v['n_scenarios']} | {v['closed_min']}-{v['closed_max']} | "
                f"{v['reinstated_min']}-{v['reinstated_max']} | {v['mean_reinstated']} |")
        add("")
        add("- Single-source closure scenarios (k=1): " + ", ".join(
            f"{src} -> {v['reinstated']} reinstated of {v['closes_instances']} direct" for src, v in sim["per_source"].items()) + ".")
        add("  Each k=1 count adds the one premature instance (t_rawstory_2024b, already open at the dated baseline) to that source's dated-closed targets, so the five counts overlap on that instance and sum to 25, not 21 (the 21 closed instances partition by closer as the reinstatement exposure of section 2).")
        ac = sim["all_closed_scenario"]
        add(f"- All {len(sim['closing_sources'])} closing sources closed: closed instances {ac['closed_instances']} of 243, "
            f"reinstated {ac['reinstated']} of 21.")
        add("")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "value1", "value2", "value3", "value4"])
        g = res["graph"]
        w.writerow(["graph", "n_nodes", g["n_nodes"], "n_closed", g["n_closed_authorities"], ""])
        w.writerow(["graph", "n_closing_edges", g["n_closing_edges"], "n_weakening_edges", g["n_weakening_edges"], ""])
        w.writerow(["graph", "n_closing_sources", g["n_closing_sources"], "max_depth", g["max_closing_depth"], ""])
        for e in res["edge_counts"]:
            w.writerow(["edge", f"{e['source']}->{e['target']}", e["relation"], e["date"],
                        e["n_passage_instances"], e["source_status"]])
        w.writerow(["algebra", "grounded_equals_interval", res["grounded_equals_interval"],
                    "reinstatement_paths", len(res["reinstatement_paths"]), res["query_dates"]])
        for k, v in sorted(res["exposure_by_source"].items()):
            w.writerow(["exposure", k, v, res["cautionary_closers"].get(k, 0), ""])
        w.writerow(["audit", "n_instances", res["n_instances"], "n_closed_instances", res["n_closed_instances"], ""])
        w.writerow(["audit", "grounded_mismatch", res["n_passage_instances_grounded_mismatch"],
                    "interval_mismatch", res["n_passage_instances_interval_mismatch"],
                    "ex_post_mismatch", res["n_passage_instances_ex_post_mismatch"]])
        w.writerow(["audit", "premature_closures", len(res["premature"]), "closed_ok", res["closed_ok"],
                    "margin_min_days", res["margins"]["min"], res["margins"]["max"]])
        w.writerow(["audit", "post_query_passages", len(res["post_query"]), "post_query_pairs", len(res["post_query_pairs"]), ""])
        for pm in res["premature"]:
            w.writerow(["premature", pm["pair_id"], pm["doc_id"], pm["closer"], pm["closing_edge_date"], pm["days_after_query"]])
        for c in res["consequences"]:
            w.writerow(["consequence", c["pair_id"], c["gold"], json.dumps(c["pred_counts"]), c["n_runs"], ""])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--registry", type=Path, default=Path("data/authorities_2020_2025.csv"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--out", type=Path, default=Path("outputs/validity_algebra_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/validity_algebra_summary.csv"))
    args = ap.parse_args()

    data = aea.load_jsonl(args.data)
    registry = load_registry(args.registry)
    runs = load_all_runs(args.preds_dir) if args.preds_dir.exists() else []
    res = compute_all(data, registry, runs, args.preds_dir)
    md = render_md(res)
    args.out.write_text(md, encoding="utf-8")
    write_csv(args.csv, res)
    print(md)


if __name__ == "__main__":
    main()
