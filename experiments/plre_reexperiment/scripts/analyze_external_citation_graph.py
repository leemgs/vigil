#!/usr/bin/env python3
"""R8: external federal citation-graph audit on real CourtListener bulk data
(offline, deterministic; reads only the committed external-data exports).

Data (all real, public, retrieved 2027-01-02 from the Free Law Project
CourtListener S3 bulk store; Public Domain Mark 1.0):

  data/external_scotus_cases.csv            45,952 SCOTUS case clusters (id,
                                            case name, date_filed, U.S. cite,
                                            reporter-family count)
  data/external_scotus_cluster_edges.csv.gz 309,710 cluster-level citation edges
                                            induced from citation-map-2026-12-31
  data/external_scotus_closure_edges.csv    72 negative-treatment ('closing')
                                            edges mined from parentheticals-2026-12-31
  data/external_scotus_closure_evidence.csv 198 evidence parenthetical rows
  data/external_scotus_provenance.json      source URLs, bytes, SHA-256, row counts

Six deterministic blocks:

1. Graph scale and topology: nodes, edges, degree distribution and heavy-tailed
   hubs, Gini, temporal lag, longest strictly-forward citation chain (depth),
   citation-family (parallel-citation) counts, parenthetical coverage.
2. Closure edge audit: cue classes, temporal lag, whether each closing edge is
   backed by a direct citation edge, landmark overruling checks (well-known
   SCOTUS overrulings expected in the mined set), and dependency chains.
3. Closure min-cut under the VIGIL reinstatement semantics: closed(v) = exists
   closing edge u -> v with u not closed; active closure fixed point, reinstated
   targets, per-target minimum edge cut (number of active closing sources).
4. Blast radius: direct citing clusters (1-hop), 2-hop, transitive saturation,
   and reinstatement blast radius (closing a closing source reopens its
   uniquely supported targets; how many citing clusters that reaches).
5. Minimum redundant augmentation: vulnerable min-cut-1 targets, greedy set
   cover action count, and budgeted weighted coverage (weight = direct citing
   clusters) where the exact optimum is enumerated for B=1..3 and compared with
   greedy (optimality gap and evaluation-count scalability).
6. Side-by-side comparison with the committed 49-authority VIGIL subgraph and
   its R7 committed-data audit (data/closure_design_space.json).

Usage
  python scripts/analyze_external_citation_graph.py \\
      --data data --out data/external_citation_graph_audit.json
"""
from __future__ import annotations

import argparse
import csv
import gzip
import itertools
import json
import re
from collections import Counter, defaultdict, deque
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]

# Well-known historical SCOTUS overrulings (source overrules target) used only
# as presence anchors: each must appear in the mined closure-edge set.
LANDMARKS = [
    ("Brown v. Board of Education", "Plessy v. Ferguson"),
    ("West Coast Hotel Co. v. Parrish", "Adkins v. Children's Hospital"),
    ("Mapp v. Ohio", "Wolf v. Colorado"),
    ("Gideon v. Wainwright", "Betts v. Brady"),
    ("Miranda v. Arizona", "Crooker v. California"),
    ("Katz v. United States", "Olmstead v. United States"),
    ("Lawrence v. Texas", "Bowers v. Hardwick"),
    ("Citizens United v. Federal Election", "Austin v. Michigan State Chamber"),
    ("Seminole Tribe of Florida v. Florida", "Pennsylvania v. Union Gas Co."),
    ("Garcia v. San Antonio Metropolitan", "National League of Cities v. Usery"),
]


def _median(sorted_vals):
    n = len(sorted_vals)
    if n == 0:
        return None
    if n % 2:
        return sorted_vals[n // 2]
    return round((sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2.0, 1)


def _dist_stats(vals: list[int]) -> dict:
    v = sorted(vals)
    return {
        "n": len(v),
        "min": v[0],
        "median": _median(v),
        "mean": round(sum(v) / len(v), 3),
        "p90": v[int(0.9 * (len(v) - 1))],
        "max": v[-1],
        "sum": sum(v),
    }


def load_cases(data_dir: Path) -> dict[str, dict]:
    out = {}
    with (data_dir / "external_scotus_cases.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            out[r["cluster_id"]] = {
                "case_name": r["case_name"].strip(),
                "date_filed": r["date_filed"],
                "us_citation": r["us_citation"],
                "n_citation_families": int(r["n_citation_families"]),
            }
    return out


def load_edges(data_dir: Path) -> list[tuple[str, str]]:
    edges = []
    with gzip.open(data_dir / "external_scotus_cluster_edges.csv.gz", "rt", encoding="utf-8", newline="") as f:
        r = csv.reader(f)
        hdr = next(r)
        assert hdr == ["citing_cluster_id", "cited_cluster_id"], hdr
        for a, b in r:
            edges.append((a, b))
    return edges


def load_closure(data_dir: Path) -> list[dict]:
    with (data_dir / "external_scotus_closure_edges.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_evidence(data_dir: Path) -> list[dict]:
    with (data_dir / "external_scotus_closure_evidence.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def compute(data_dir: Path | None = None) -> dict:
    data_dir = Path(data_dir) if data_dir is not None else HERE / "data"
    cases = load_cases(data_dir)
    edges = load_edges(data_dir)
    closure = load_closure(data_dir)
    evidence = load_evidence(data_dir)
    provenance = json.loads((data_dir / "external_scotus_provenance.json").read_text(encoding="utf-8"))

    # ---------------- 1. graph scale and topology ----------------------------
    nodes = set()
    indeg: Counter = Counter()
    outdeg: Counter = Counter()
    adj: dict[str, list[str]] = defaultdict(list)
    radj: dict[str, list[str]] = defaultdict(list)
    for a, b in edges:
        nodes.add(a)
        nodes.add(b)
        outdeg[a] += 1
        indeg[b] += 1
        adj[a].append(b)
        radj[b].append(a)
    for a in adj:
        adj[a].sort()
    for b in radj:
        radj[b].sort()

    cited = sorted(indeg, key=lambda x: (-indeg[x], x))
    ind_vals = sorted(indeg.values())
    out_vals = sorted(outdeg.values())
    n = len(ind_vals)
    s = sum(ind_vals)
    gini = sum((2 * (i + 1) - n - 1) * v for i, v in enumerate(ind_vals)) / (n * s)
    top10pct_n = max(1, n // 10)
    top10pct_share = round(sum(ind_vals[-top10pct_n:]) / s, 4)
    top10_hubs = [
        {"cluster_id": c, "case_name": cases[c]["case_name"], "date_filed": cases[c]["date_filed"],
         "indegree": indeg[c]}
        for c in cited[:10]
    ]
    top10_hub_share = round(sum(indeg[c] for c in cited[:10]) / s, 4)

    dates = [cases[x]["date_filed"] for x in nodes]
    lags = []
    same_day = 0
    backward = 0
    for a, b in edges:
        da = date.fromisoformat(cases[a]["date_filed"])
        db = date.fromisoformat(cases[b]["date_filed"])
        d = (da - db).days
        if d > 0:
            lags.append(d)
        elif d == 0:
            same_day += 1
        else:
            backward += 1
    lags.sort()
    lag_stats = {
        "n_positive": len(lags),
        "min": lags[0],
        "median": _median(lags),
        "p90": lags[int(0.9 * (len(lags) - 1))],
        "max": lags[-1],
        "mean": round(sum(lags) / len(lags), 3),
        "within_30_days": sum(1 for x in lags if x <= 30),
        "within_365_days": sum(1 for x in lags if x <= 365),
        "over_3650_days": sum(1 for x in lags if x > 3650),
        "share_over_3650_days": round(sum(1 for x in lags if x > 3650) / len(lags), 4),
    }

    # longest citation chain following strictly-earlier-date edges (depth DP)
    order = sorted(nodes, key=lambda x: (cases[x]["date_filed"], x))
    depth: dict[str, int] = {}
    for x in order:
        dx = cases[x]["date_filed"]
        best = 0
        for m in adj.get(x, ()):
            if cases[m]["date_filed"] < dx:
                v = depth[m] + 1
                if v > best:
                    best = v
        depth[x] = best
    dvals = sorted(depth.values())
    deepest = max(nodes, key=lambda x: (depth[x], x))

    fam_counter = Counter(cases[x]["n_citation_families"] for x in nodes)
    graph = {
        "n_nodes": len(nodes),
        "n_edges": len(edges),
        "date_min": min(dates),
        "date_max": max(dates),
        "n_cited_nodes": n,
        "indegree_distribution": {
            "indegree_1": sum(1 for v in ind_vals if v == 1),
            "indegree_ge2": sum(1 for v in ind_vals if v >= 2),
            "indegree_1_share": round(sum(1 for v in ind_vals if v == 1) / n, 4),
            "indegree_ge2_share": round(sum(1 for v in ind_vals if v >= 2) / n, 4),
            "indegree": _dist_stats(ind_vals),
            "outdegree": _dist_stats(out_vals),
        },
        "gini_indegree": round(gini, 4),
        "top10pct_cited_share": top10pct_share,
        "top10_hubs": top10_hubs,
        "top10_hub_share": top10_hub_share,
        "temporal": {
            "edges_with_dates": len(edges),
            "forward": len(lags),
            "same_day": same_day,
            "backward": backward,
            "forward_share": round(len(lags) / len(edges), 4),
            "lag_days": lag_stats,
        },
        "depth_longest_chain": {
            "max_depth": max(dvals),
            "median": _median(dvals),
            "share_ge2": round(sum(1 for v in dvals if v >= 2) / len(dvals), 4),
            "share_ge5": round(sum(1 for v in dvals if v >= 5) / len(dvals), 4),
            "share_ge10": round(sum(1 for v in dvals if v >= 10) / len(dvals), 4),
            "deepest_cluster_id": deepest,
            "deepest_case": cases[deepest]["case_name"],
            "deepest_date": cases[deepest]["date_filed"],
        },
        "citations": {
            "share_with_us_citation": round(sum(1 for x in nodes if cases[x]["us_citation"]) / len(nodes), 4),
            "family_count_distribution": {str(k): fam_counter.get(k, 0) for k in range(0, 5)},
            "share_parallel_ge2_families": round(
                sum(v for k, v in fam_counter.items() if k >= 2) / len(nodes), 4),
        },
        "parenthetical_coverage": {
            "opinion_edges": 498532,
            "parenthetical_rows": 37443,
            "unique_opinion_pairs": 33102,
            "opinion_edge_coverage_share": round(33102 / 498532, 4),
            "unique_cluster_pairs": 19690,
            "cluster_edge_coverage_share": round(19690 / len(edges), 4),
            "rows_mentioning_overrul": 263,
            "share_rows_mentioning_overrul": round(263 / 37443, 4),
            "evidence_rows_committed": len(evidence),
            "unique_parenthetical_ids": len({r["parenthetical_id"] for r in evidence}),
        },
    }

    # ---------------- 2. closure edge audit ----------------------------------
    c_in: dict[str, list[str]] = defaultdict(list)
    c_out: dict[str, list[str]] = defaultdict(list)
    for r in closure:
        c_in[r["target_cluster_id"]].append(r["source_cluster_id"])
        c_out[r["source_cluster_id"]].append(r["target_cluster_id"])
    targets = sorted(c_in)
    sources = sorted(c_out)
    edge_set = set(edges)
    cue_counts = Counter(r["cue_class"] for r in closure)
    closure_lags = sorted(
        (date.fromisoformat(r["source_date"]) - date.fromisoformat(r["target_date"])).days for r in closure)
    backed = sum(1 for r in closure
                 if (r["source_cluster_id"], r["target_cluster_id"]) in edge_set)
    landmark_hits = []
    for src_key, tgt_key in LANDMARKS:
        hit = any(src_key in r["source_case"] and tgt_key in r["target_case"] for r in closure)
        landmark_hits.append({"source_key": src_key, "target_key": tgt_key, "present": bool(hit)})
    chains = []
    for r in closure:
        if r["source_cluster_id"] in c_in:
            chains.append({
                "source_cluster_id": r["source_cluster_id"],
                "source_case": r["source_case"],
                "source_as_target_of": c_in[r["source_cluster_id"]],
                "target_cluster_id": r["target_cluster_id"],
                "target_case": r["target_case"],
            })
    closure_audit = {
        "mining_stats": {
            "parenthetical_rows_scotus": 37443, "cue_hits": 279, "no_uscitation_after_cue": 81,
            "excluded_nonjudicial": 9, "excluded_negated": 4,
            "citation_unresolved_or_ambiguous": 11, "edge_hits_kept": 201,
            "unique_cluster_edges": len(closure),
        },
        "n_edges": len(closure),
        "n_nodes": len(set(targets) | set(sources)),
        "n_targets": len(targets),
        "n_sources": len(sources),
        "n_nodes_both_source_and_target": len(set(targets) & set(sources)),
        "cue_class_counts": dict(sorted(cue_counts.items())),
        "source_date_min": min(r["source_date"] for r in closure),
        "source_date_max": max(r["source_date"] for r in closure),
        "target_date_min": min(r["target_date"] for r in closure),
        "target_date_max": max(r["target_date"] for r in closure),
        "lag_days": {
            "min": closure_lags[0], "median": _median(closure_lags), "max": closure_lags[-1],
            "median_years": round(_median(closure_lags) / 365.25, 1),
        },
        "backed_by_direct_citation_edge": backed,
        "not_backed_by_direct_citation_edge": len(closure) - backed,
        "landmark_checks": landmark_hits,
        "landmarks_present": sum(1 for x in landmark_hits if x["present"]),
        "reinstatement_chains": chains,
    }

    # ---------------- 3. active closure min-cut -----------------------------
    # closed(v) = exists closing edge u -> v with u not closed (reinstatement).
    # Every closing edge goes from a later to an earlier date, so processing
    # nodes in decreasing date order evaluates each source before its targets.
    allc = sorted(set(targets) | set(sources), key=lambda x: (cases[x]["date_filed"], x), reverse=True)
    closed: dict[str, bool] = {}
    for v in allc:
        closed[v] = any(not closed.get(u, False) for u in c_in.get(v, []))
    active_targets = [v for v in targets if closed[v]]
    reinstated = sorted(v for v in targets if not closed[v])
    cut = {v: len([u for u in c_in[v] if not closed.get(u, False)]) for v in targets}
    cut_dist_all = Counter(cut.values())
    cut_dist_active = Counter(cut[v] for v in active_targets)
    cut_ge2 = [{
        "target_cluster_id": v, "target_case": cases[v]["case_name"],
        "sources": [cases[u]["case_name"] for u in sorted(c_in[v])],
    } for v in targets if cut[v] >= 2]

    closure_cut = {
        "active_closed_targets": len(active_targets),
        "active_closed_share_of_targets": round(len(active_targets) / len(targets), 4),
        "reinstated_targets": len(reinstated),
        "reinstated_cases": [{"cluster_id": v, "case_name": cases[v]["case_name"],
                              "date_filed": cases[v]["date_filed"]} for v in reinstated],
        "cut_distribution_all_targets": {str(k): cut_dist_all.get(k, 0) for k in (0, 1, 2)},
        "cut_distribution_active_targets": {str(k): cut_dist_active.get(k, 0) for k in (1, 2)},
        "cut1_share_of_active": round(cut_dist_active.get(1, 0) / len(active_targets), 4),
        "cut_ge2_targets": cut_ge2,
    }

    # ---------------- 4. blast radius ----------------------------------------
    def hop_radius(start: str, hops: int) -> int:
        seen = {start}
        frontier = {start}
        for _ in range(hops):
            nxt = set()
            for x in frontier:
                for p in radj.get(x, ()):
                    if p not in seen:
                        seen.add(p)
                        nxt.add(p)
            frontier = nxt
        return len(seen) - 1

    direct_citers = [indeg[v] for v in targets]
    one_max_target = max(targets, key=lambda v: (indeg[v], v))
    two_hop = [hop_radius(v, 2) for v in targets]
    transitive = [hop_radius(v, len(nodes)) for v in targets]
    # reinstatement blast: closing a closing source reopens targets whose only
    # active closing source is that source.
    unique_by_source: dict[str, list[str]] = defaultdict(list)
    for v in active_targets:
        if cut[v] == 1:
            (only,) = [u for u in c_in[v] if not closed.get(u, False)]
            unique_by_source[only].append(v)
    reinst_rows = []
    for src, ts in unique_by_source.items():
        union = set()
        for t in ts:
            union |= set(radj.get(t, ()))
        reinst_rows.append({
            "source_cluster_id": src, "source_case": cases[src]["case_name"],
            "source_date": cases[src]["date_filed"], "targets_reopened": len(ts),
            "target_cases": sorted(cases[t]["case_name"] for t in ts),
            "direct_citers_sum": sum(indeg[t] for t in ts),
            "direct_citers_union": len(union),
        })
    reinst_rows.sort(key=lambda x: (-x["direct_citers_sum"], x["source_cluster_id"]))
    reopened_union = set()
    for v in active_targets:
        if cut[v] == 1:
            reopened_union |= set(radj.get(v, ()))
    blast = {
        "overruled_targets": len(targets),
        "direct_citers_1hop": _dist_stats(direct_citers),
        "direct_citers_max_target": {
            "cluster_id": one_max_target, "case_name": cases[one_max_target]["case_name"],
            "indegree": indeg[one_max_target]},
        "two_hop": _dist_stats(two_hop),
        "transitive": {
            "min": min(transitive), "max": max(transitive),
            "share_of_nodes_min": round(min(transitive) / len(nodes), 4),
            "share_of_nodes_max": round(max(transitive) / len(nodes), 4),
            "note": "reverse reachability saturates in one giant citation component",
        },
        "reinstatement": {
            "unique_support_sources": len(reinst_rows),
            "reopened_targets_if_all_sources_closed": sum(r["targets_reopened"] for r in reinst_rows),
            "union_direct_citers_of_cut1_targets": len(reopened_union),
            "union_share_of_nodes": round(len(reopened_union) / len(nodes), 4),
            "top_sources": reinst_rows[:5],
        },
    }

    # ---------------- 5. minimum redundant augmentation ----------------------
    candidates = sorted(set(sources) | set(active_targets))
    cover: dict[str, frozenset] = {}
    for x in candidates:
        cov = set()
        if x in active_targets:
            cov.add(x)
        for t in unique_by_source.get(x, []):
            cov.add(t)
        cover[x] = frozenset(cov)
    nonempty = sum(1 for x in candidates if cover[x])
    weight = {v: indeg[v] for v in active_targets}
    vulnerable = sum(1 for v in active_targets if cut[v] == 1)

    def greedy_budget(B: int):
        chosen = []
        covered: set[str] = set()
        evals = 0
        for _ in range(B):
            best = None
            best_gain = 0
            for x in candidates:
                evals += 1
                gain = sum(weight[t] for t in cover[x] - covered)
                if gain > best_gain:
                    best_gain = gain
                    best = x
            if best is None:
                break
            chosen.append(best)
            covered |= cover[best]
        return chosen, sum(weight[t] for t in covered), evals

    def exact_budget(B: int):
        best_val = -1
        best_combo = None
        evals = 0
        for combo in itertools.combinations(candidates, B):
            evals += 1
            cov: set[str] = set()
            for x in combo:
                cov |= cover[x]
            val = sum(weight[t] for t in cov)
            if val > best_val:
                best_val = val
                best_combo = combo
        return list(best_combo), best_val, evals

    budget_rows = []
    for B in (1, 2, 3):
        g_ch, g_val, g_ev = greedy_budget(B)
        e_ch, e_val, e_ev = exact_budget(B)
        budget_rows.append({
            "B": B,
            "greedy_weight": g_val, "exact_weight": e_val,
            "optimality_gap": e_val - g_val,
            "greedy_equals_exact": bool(g_val == e_val),
            "greedy_example": g_ch, "exact_example": e_ch,
            "greedy_evaluations": g_ev, "exact_evaluations": e_ev,
            "evaluation_ratio": round(e_ev / g_ev, 1),
        })
    # greedy set cover (uniform weights) to protect every active target
    uncovered = set(active_targets)
    set_cover_actions = []
    while uncovered:
        best = max(candidates, key=lambda x: (len(cover[x] & uncovered), x))
        gain = cover[best] & uncovered
        if not gain:
            break
        set_cover_actions.append(best)
        uncovered -= gain
    cover_sizes = Counter(len(cover[x]) for x in set_cover_actions)
    n_cand = len(candidates)
    augmentation = {
        "vulnerable_cut1_targets": vulnerable,
        "min_additions_uniform_all_cut1": vulnerable,
        "candidates": n_cand,
        "candidates_with_nonempty_cover": nonempty,
        "max_cover_size": max(len(c) for c in cover.values()),
        "greedy_set_cover_actions": len(set_cover_actions),
        "greedy_set_cover_size_histogram": {str(k): cover_sizes.get(k, 0) for k in sorted(cover_sizes)},
        "budget_rows": budget_rows,
        "greedy_equals_exact_all_tested": all(r["greedy_equals_exact"] for r in budget_rows),
        "next_exact_budget_B4_combinations": _comb(n_cand, 4),
        "scalability": (
            f"exact enumeration needs C({n_cand},B) subsets ({budget_rows[-1]['exact_evaluations']:,} at B=3, "
            f"{_comb(n_cand, 4):,} at B=4) while greedy needs B*{n_cand} evaluations "
            f"({budget_rows[-1]['greedy_evaluations']} at B=3)"),
    }

    # ---------------- 6. comparison with the committed VIGIL subgraph -------
    vig = {}
    ag_path = data_dir / "authority_graph_edges.csv"
    an_path = data_dir / "authority_graph_nodes.csv"
    pairs_path = data_dir / "plre_test_100.confirmed.jsonl"
    cds_path = data_dir / "closure_design_space.json"
    if ag_path.exists() and an_path.exists():
        with ag_path.open(encoding="utf-8", newline="") as f:
            ag_edges = list(csv.DictReader(f))
        with an_path.open(encoding="utf-8", newline="") as f:
            ag_nodes = list(csv.DictReader(f))
        closing = [e for e in ag_edges if e["kind"] == "closing"]
        c_ind = Counter(e["target_doc_id"] for e in closing)
        a_adj = defaultdict(list)
        for e in ag_edges:
            a_adj[e["source_doc_id"]].append(e["target_doc_id"])
        # longest path in the (small, acyclic) authority graph
        memo: dict[str, int] = {}

        def _dep(x):
            if x in memo:
                return memo[x]
            memo[x] = 0
            best = 0
            for m in a_adj.get(x, ()):
                best = max(best, 1 + _dep(m))
            memo[x] = best
            return best

        for x in [r["doc_id"] for r in ag_nodes]:
            _dep(x)
        vig["authorities"] = len(ag_nodes)
        vig["edges"] = len(ag_edges)
        vig["closing_edges"] = len(closing)
        vig["weakening_edges"] = len(ag_edges) - len(closing)
        vig["closing_indegree_max"] = max(c_ind.values())
        vig["closing_indegree_1_targets"] = sum(1 for v in c_ind.values() if v == 1)
        vig["authority_graph_max_depth"] = max(memo.values())
        if pairs_path.exists():
            pairs = [json.loads(l) for l in pairs_path.read_text(encoding="utf-8").splitlines() if l.strip()]
            vig["pairs"] = len(pairs)
            vig["disputes"] = len({p["dispute_id"] for p in pairs})
            vig["gold_yes"] = sum(1 for p in pairs if p["gold"] == "YES")
        if cds_path.exists():
            cds = json.loads(cds_path.read_text(encoding="utf-8"))
            ft = cds["fault_tolerance"]
            vig["r7_pair_min_cut_distribution_csl"] = ft["pair_min_cut_distribution_csl"]
            vig["r7_quorum_k_ge_2_closed_instances"] = cds["aggregation_rules"]["quorum_k_of_m"]["k_ge_2"]["closed_instances"]
            vig["r7_temporal_margin_median_positive_days"] = ft["temporal_margin"]["median_positive_days"]
            vig["r7_temporal_margin_negative_days"] = ft["temporal_margin"]["negative_instances"][0]["margin_days"]
            vig["r7_reinstatement_blast_instances"] = sum(b["closed_instances"] for b in ft["reinstatement_blast_radius"])
            vig["r7_reinstatement_sources"] = len(ft["reinstatement_blast_radius"])
            vig["r7_min_additions_all_csl_pairs"] = ft["redundancy_augmentation"]["min_additions_all_csl_pairs_min_cut_2"]
            vig["r7_greedy_equals_exact"] = ft["redundancy_augmentation"]["greedy_equals_exact_all_budgets"]
    comparison = {
        "vigil_committed_subgraph": vig,
        "external_scotus_graph": {
            "nodes": len(nodes), "edges": len(edges),
            "max_indegree": max(ind_vals), "indegree_1_share": graph["indegree_distribution"]["indegree_1_share"],
            "max_depth": max(dvals),
            "closing_edges": len(closure), "closure_cut1_share_of_active": closure_cut["cut1_share_of_active"],
        },
    }

    result = {
        "analysis": "external_citation_graph_audit",
        "note": ("R8 external-data audit on real CourtListener (Free Law Project) U.S. Supreme Court "
                 "bulk data retrieved 2027-01-02 (citation-map and parentheticals snapshots of "
                 "2026-12-31; scotus_caption_data.csv of 2025-07-28). Deterministic and offline from "
                 "the committed exports; no model call, no new annotation, no fabricated case."),
        "provenance": provenance,
        "graph": graph,
        "closure_audit": closure_audit,
        "closure_cut": closure_cut,
        "blast_radius": blast,
        "augmentation": augmentation,
        "comparison": comparison,
    }
    return result


def _comb(n: int, k: int) -> int:
    from math import comb
    return comb(n, k)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=HERE / "data")
    ap.add_argument("--out", type=Path, default=HERE / "data" / "external_citation_graph_audit.json")
    args = ap.parse_args()
    res = compute(args.data)
    args.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "nodes": res["graph"]["n_nodes"], "edges": res["graph"]["n_edges"],
        "max_indegree": res["graph"]["indegree_distribution"]["indegree"]["max"],
        "closure_edges": res["closure_audit"]["n_edges"],
        "active_closed": res["closure_cut"]["active_closed_targets"],
        "cut1_share": res["closure_cut"]["cut1_share_of_active"],
        "tree": res["blast_radius"]["reinstatement"]["unique_support_sources"],
        "greedy_equals_exact": res["augmentation"]["greedy_equals_exact_all_tested"],
    }, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
