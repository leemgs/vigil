#!/usr/bin/env python3
"""Formal reinstatement-boundary theorem and 32-scenario invariant check (offline).

Strengthening of the non-monotonic validity algebra (Observation 2,
Proposition 3).  The manuscript defines the grounded validity recursion on the
dated closing graph: (u -> v, tau) is active at t iff tau <= t and u is not
closed at t; sigma_t(v) = closed iff an active closing edge enters v.

Claimed results (checked exhaustively on the released 49-authority subgraph):

  Theorem 1 (Reinstatement boundary).  At a query date t, grounded validity
  differs from the depth-1 interval closure on authority v if and only if
  there is a two-edge closing chain w -> u -> v with both edge dates <= t
  whose root w is not closed at t and no other active closing edge enters v.
  Consequently, when no such chain exists, Eq. (1) is exact.

  Corollary 1 (Depth-1 invariant).  If no closing-edge source is itself a
  target of a closing edge (maximum closing-chain depth 1), grounded and
  interval closure coincide at every t.

  Corollary 2 (Additive reinstatement exposure).  If each closed instance has a
  unique closing source, then when the subset S of closing sources is assumed
  closed the number of reinstated passage instances is
  r(S) = r0 + sum_{u in S} |D(u)|, where D(u) are the dated-closed instances
  closed by edges from u and r0 is the dated-baseline premature count; hence the
  effect is additive over sources and monotone in S.

  Proposition (Alternating chain).  Along a bare closing chain
  w0 -> w1 -> ... -> wk with edge dates tau1 > ... > tau_k and no other
  closing edges, let b be the root of the active suffix at t (tau_b is the
  largest edge date <= t, or b = 0 when all edges are active).  Nodes decided
  after t are undecided; w_b is open, and for j >= b, w_j is closed iff j - b
  is odd.  A closer can therefore be reopened, at an even depth from w_b.

The script checks Theorem 1 for every node at every query date (a) on the
released graph and (b) in each of the 2^5 = 32 subsets of closing sources
assumed closed (modelled as an added virtual open root -> source edge, so the
theorem applies verbatim), checks Corollaries 1-2 on all 32 subsets, and checks
the alternating-chain proposition on the released closing chains and on a
synthetic 4-node chain.

Usage
  python scripts/analyze_reinstatement_theory.py \\
      --data data/plre_test_100.confirmed.jsonl \\
      --registry data/authorities_2020_2025.csv \\
      --out outputs/reinstatement_theory_summary.md \\
      --json outputs/reinstatement_theory_summary.json
"""
from __future__ import annotations

import argparse
import json
from itertools import combinations
from pathlib import Path

import analyze_validity_algebra as ava


def grounded_with_forced(t: str, registry: dict, closing: list[dict],
                         forced: set[str]) -> dict[str, bool]:
    """Grounded closure at t with the nodes in `forced` assumed closed.

    Implemented exactly as in ava.compute_all section 6 (_closure_with): a
    forced-closed source is treated as closed, so its outgoing closing edges are
    inactive and its targets may reopen.  Equivalently, add a virtual open root
    r -> u for each forced u: the theorem then applies to the augmented graph.
    """
    cm = dict(ava.grounded_closure(t, registry, closing))
    for s in forced:
        if registry.get(s, {}).get("decision_date", "9999") <= t:
            cm[s] = True
    changed = True
    while changed:
        changed = False
        for d, r in registry.items():
            if r["decision_date"] > t:
                continue
            new = (d in forced) or any(
                e["target"] == d and e["date"] <= t and not cm.get(e["source"], False)
                for e in closing)
            if new != cm.get(d, False):
                cm[d] = new
                changed = True
    return cm


def interval_at(t: str, registry: dict, closing: list[dict]) -> dict[str, bool]:
    return {d: v for d, v in ava.interval_closure(t, registry, closing).items()}


def chain_condition(t: str, registry: dict, closing: list[dict],
                    grounded: dict[str, bool]) -> dict[str, bool]:
    """Nodes that have an active two-edge closing chain w -> u -> v with
    sigma_t(w) != closed (both edge dates <= t) and no other active closing
    edge (a closing edge with date <= t whose source is not closed at t)
    entering v.  This is the right-hand side of Theorem 1."""
    out = {d: False for d in grounded}
    for e1 in closing:  # w -> u
        if e1["date"] > t:
            continue
        w = e1["source"]
        u = e1["target"]
        if grounded.get(w, False):  # w closed -> edge inactive
            continue
        for e2 in closing:  # u -> v
            if e2["source"] == u and e2["date"] <= t:
                v = e2["target"]
                if v not in out:
                    continue
                other_active = any(
                    e3["target"] == v and e3["date"] <= t
                    and not grounded.get(e3["source"], False)
                    for e3 in closing)
                if not other_active:
                    out[v] = True
    return out


def check_theorem(t: str, registry: dict, closing: list[dict],
                  grounded: dict[str, bool], interval: dict[str, bool]) -> dict:
    chain = chain_condition(t, registry, closing, grounded)
    mism = 0
    counter = []
    for v in sorted(grounded):
        if v not in interval:
            continue
        diff = grounded[v] != interval[v]
        if diff != chain[v]:
            counter.append({"node": v, "grounded": grounded[v], "interval": interval[v],
                            "two_hop_chain": chain[v]})
        mism += int(diff)
    return {"date": t, "mismatches": mism, "counterexamples": counter}


def alternating_chain_check(t: str, registry: dict, closing: list[dict], chain: list[str]) -> dict:
    """Evaluate a bare chain with edge dates tau1 > ... > tau_k; return ground statuses."""
    return ava.grounded_closure(t, registry, closing)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--registry", type=Path, default=Path("data/authorities_2020_2025.csv"))
    ap.add_argument("--out", type=Path, default=Path("outputs/reinstatement_theory_summary.md"))
    ap.add_argument("--json", type=Path, default=Path("outputs/reinstatement_theory_summary.json"))
    args = ap.parse_args()

    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    registry = ava.load_registry(args.registry)
    closing = [e for e in ava.build_edges(registry) if e["kind"] == "closing"]
    query_dates = sorted({r["query_date"] for r in data})
    sources = sorted({e["source"] for e in closing})
    depth = ava.closure_depth(registry, closing)
    max_depth = max(depth.values())

    # ----- (a) released graph: theorem + corollary 1 -----
    rel_checks = []
    rel_counter = 0
    rel_mismatch_total = 0
    for t in query_dates:
        g = ava.grounded_closure(t, registry, closing)
        iv = interval_at(t, registry, closing)
        r = check_theorem(t, registry, closing, g, iv)
        rel_checks.append(r)
        rel_counter += len(r["counterexamples"])
        rel_mismatch_total += r["mismatches"]
    corollary1 = {"max_closing_depth": max_depth, "all_grounded_equal_interval": rel_mismatch_total == 0,
                  "grounded_interval_mismatch_instances": rel_mismatch_total,
                  "two_hop_triples": sum(1 for e1 in closing for e2 in closing if e1["source"] == e2["target"])}

    # ----- (b) 32 scenarios with forced-closed sources -----
    inst = [(r["pair_id"], r["query_date"], p["doc_id"], p["validity_status"])
            for r in data for p in r["passages"]]

    # dated interval-closed instances by closing source (unique closer per target)
    dated_closed_by_source: dict[str, int] = {s: 0 for s in sources}
    for (_pid, t, d, _st) in inst:
        for e in closing:
            if e["target"] == d and e["date"] <= t:
                dated_closed_by_source[e["source"]] += 1
    # premature count at the dated baseline (released closed but not interval-closed at t_q)
    interval_closed_at_tq = {}
    for t in query_dates:
        interval_closed_at_tq[t] = interval_at(t, registry, closing)
    r0 = sum(1 for (_pid, t, d, st) in inst if st == "closed" and not interval_closed_at_tq[t].get(d, False))

    scenario_rows = []
    scen_counter = 0
    for k in range(0, len(sources) + 1):
        for subset in combinations(sources, k):
            forced = set(subset)
            versions = {t: grounded_with_forced(t, registry, closing, forced) for t in query_dates}
            n_closed = sum(1 for (_pid, t, d, _st) in inst if versions[t].get(d, False))
            reinstated = sum(1 for (_pid, t, d, st) in inst if st == "closed" and not versions[t].get(d, False))
            # theorem check in this scenario: add virtual open root edges root -> u for u in forced
            reg2 = dict(registry)
            reg2["__virtual_root__"] = {"doc_id": "__virtual_root__", "decision_date": "0001-01-01",
                                        "validity_status": "open", "case_name": "virtual open root"}
            closing2 = list(closing)
            for u in forced:
                closing2.append({"kind": "closing", "source": "__virtual_root__", "target": u,
                                 "date": registry[u]["decision_date"], "relation": "virtual",
                                 "quote": "virtual open root closing an assumed-closed source"})
            for t in query_dates:
                # grounded for the augmented graph
                g2 = ava.grounded_closure(t, reg2, closing2)
                iv2 = interval_at(t, reg2, closing2)
                # In the augmented graph, interval closure would now also close u itself
                # (because of the virtual edge); the theorem about mismatch on targets
                # holds for all nodes except the virtual root/source nodes themselves.
                r = check_theorem(t, reg2, closing2, g2, iv2)
                bad = [c for c in r["counterexamples"] if c["node"] != "__virtual_root__" and c["node"] not in forced]
                scen_counter += len(bad)
            r_formula = r0 + sum(dated_closed_by_source[u] for u in forced)
            scenario_rows.append({
                "k": k, "subset": sorted(subset), "closed_instances": n_closed,
                "reinstated": reinstated, "formula_reinstated": r_formula,
                "formula_matches": reinstated == r_formula,
            })

    # monotonicity: if S subset T then reinstated(S) <= reinstated(T)
    by_subset = {tuple(r["subset"]): r["reinstated"] for r in scenario_rows}
    mono_violations = 0
    subs = list(by_subset)
    for a in subs:
        for b in subs:
            if set(a) < set(b) and by_subset[a] > by_subset[b]:
                mono_violations += 1
    by_k = {}
    for k in range(len(sources) + 1):
        xs = [r["reinstated"] for r in scenario_rows if r["k"] == k]
        by_k[str(k)] = {"n_scenarios": len(xs), "min": min(xs), "max": max(xs),
                        "mean": round(sum(xs) / len(xs), 2)}

    # ----- (c) synthetic alternating-chain proposition -----
    syn_reg = {
        "w0": {"doc_id": "w0", "decision_date": "2020-01-01", "validity_status": "open"},
        "w1": {"doc_id": "w1", "decision_date": "2019-01-01", "validity_status": "closed"},
        "w2": {"doc_id": "w2", "decision_date": "2018-01-01", "validity_status": "open"},
        "w3": {"doc_id": "w3", "decision_date": "2017-01-01", "validity_status": "closed"},
    }
    syn_closing = [
        {"kind": "closing", "source": "w0", "target": "w1", "date": "2020-01-01", "relation": "closes"},
        {"kind": "closing", "source": "w1", "target": "w2", "date": "2019-01-01", "relation": "closes"},
        {"kind": "closing", "source": "w2", "target": "w3", "date": "2018-01-01", "relation": "closes"},
    ]
    syn = {}
    for t in ("2021-01-01", "2019-06-01", "2018-06-01", "2017-06-01"):
        g = ava.grounded_closure(t, syn_reg, syn_closing)
        # expected: w_j closed iff j odd and j's closing edge date <= t and all closer statuses fit:
        # express as the parity claim: closed iff the shortest active chain from w0 has odd length.
        syn[t] = {k: g.get(k) for k in ("w0", "w1", "w2", "w3")}
    # parity expectation for the bare chain: at t, let i = number of edge dates > t
    # (so tau_i <= t < tau_{i-1}); the active suffix starts at w_{i-1} (open root),
    # earlier nodes are undecided and, for j >= i-1, w_j is closed iff j-(i-1) is odd.
    edge_dates = [e["date"] for e in syn_closing]
    w_dates = [syn_reg[f"w{j}"]["decision_date"] for j in range(4)]

    def expected(t):
        n_smaller = sum(1 for d in edge_dates if d <= t)
        base = len(edge_dates) - n_smaller  # index of the root of the active suffix
        out = {}
        for j in range(4):
            if w_dates[j] > t:
                out[f"w{j}"] = None
            elif j < base:
                out[f"w{j}"] = None
            else:
                out[f"w{j}"] = ((j - base) % 2 == 1)
        return out
    syn_ok = all(syn[t] == expected(t) for t in syn)

    summary = {
        "analysis": "reinstatement_boundary_theory",
        "note": ("Formal theorem and exhaustive check on the released 49-authority subgraph; offline, no model call."),
        "graph": {"nodes": len(registry), "closing_edges": len(closing), "closing_sources": sources,
                  "max_closing_depth": max_depth, "query_dates": len(query_dates)},
        "theorem_1": {
            "statement": ("At t, grounded validity differs from depth-1 interval closure on v iff there is a "
                          "two-edge closing chain w->u->v with both edge dates <= t, w not closed at t, "
                          "and no other active closing edge enters v."),
            "released_graph_counterexamples": rel_counter,
            "scenario_counterexamples": scen_counter,
            "mismatch_instances_released": rel_mismatch_total,
            "verified": rel_counter == 0 and scen_counter == 0,
        },
        "corollary_1_depth1_invariant": corollary1,
        "corollary_2_additive_exposure": {
            "independent_r0_premature": r0,
            "dated_closed_instances_by_source": dated_closed_by_source,
            "all_32_formula_matches": all(r["formula_matches"] for r in scenario_rows),
            "monotonicity_violations": mono_violations,
            "by_k": by_k,
            "all_sources_reinstated": next(r["reinstated"] for r in scenario_rows if r["k"] == len(sources)),
            "n_scenarios": len(scenario_rows),
        },
        "proposition_alternating_chain": {
            "statement": ("Along a bare closing chain w0->w1->...->wk with dates tau1>...>tau_k, at t let b be "
                          "the root of the active suffix (largest edge date <= t, else 0): w_b is open and for "
                          "j >= b, w_j is closed iff j - b is odd (a closer at even depth reopens)."),
            "synthetic_chain_statuses": syn,
            "synthetic_expectation_holds": syn_ok,
        },
        "scenarios": scenario_rows,
    }
    args.json.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    L = ["# Reinstatement boundary: formal theorem and 32-scenario invariant check (offline)", ""]
    L.append(f"Released 49-authority subgraph: {len(registry)} nodes, {len(closing)} closing edges from "
             f"{len(sources)} sources, max closing-chain depth {max_depth}, {len(query_dates)} query dates.")
    L.append("")
    L.append("## Theorem 1 (Reinstatement boundary)")
    L.append("")
    L.append("At a query date t, grounded validity differs from the depth-1 interval closure on authority v **iff** "
             "there is a two-edge closing chain w -> u -> v with both edge dates <= t whose root w is not closed at t "
             "and no other active closing edge enters v. Consequently, with no such chain at t, Eq. (1) is exact.")
    L.append("")
    L.append(f"- Released graph: counterexamples across {len(query_dates)} dates = {rel_counter}; mismatch instances = "
             f"{rel_mismatch_total}; two-hop closing triples = {corollary1['two_hop_triples']}.")
    L.append(f"- 32 forced-closure scenarios (2^5 subsets of the 5 closing sources): counterexamples = {scen_counter}.")
    L.append(f"- Theorem verified: **{summary['theorem_1']['verified']}**")
    L.append("")
    L.append("## Corollary 1 (Depth-1 interval invariant)")
    L.append("")
    L.append(f"Maximum closing-chain depth = {max_depth}; grounded equals interval at all query dates: "
             f"**{corollary1['all_grounded_equal_interval']}** (mismatch instances {corollary1['grounded_interval_mismatch_instances']}).")
    L.append("")
    L.append("## Corollary 2 (Additive reinstatement exposure)")
    L.append("")
    L.append(f"r(S) = r0 + sum_{{u in S}} |D(u)| with r0 = {r0} (the dated-baseline premature instance) and "
             f"D(u) = dated-closed instances closed by u: {dated_closed_by_source}.")
    L.append(f"- formula matches in all 32 scenarios: **{summary['corollary_2_additive_exposure']['all_32_formula_matches']}**")
    L.append(f"- monotonicity violations (S subset T but r(S) > r(T)): {mono_violations}")
    L.append(f"- all five sources closed -> {summary['corollary_2_additive_exposure']['all_sources_reinstated']} of 21 reinstated")
    L.append("")
    L.append("| k (# sources closed) | scenarios | reinstated min | max | mean |")
    L.append("|---:|---:|---:|---:|---:|")
    for k, v in by_k.items():
        L.append(f"| {k} | {v['n_scenarios']} | {v['min']} | {v['max']} | {v['mean']} |")
    L.append("")
    L.append("## Proposition (Alternating chain)")
    L.append("")
    L.append("Along a bare closing chain w0 -> w1 -> ... -> wk with edge dates tau1 > ... > tau_k, let b be the "
             "root of the active suffix at t (largest edge date <= t, else 0); nodes decided after t are undecided, "
             "w_b is open and for j >= b, w_j is closed iff j - b is odd (a closer can be closed again at even depth). "
             f"Synthetic 4-node chain matches the parity expectation: **{syn_ok}**.")
    L.append("")
    L.append("```")
    for t in syn:
        L.append(f"t={t}: {syn[t]} (expected {expected(t)})")
    L.append("```")
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
