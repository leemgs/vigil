"""VIGIL W2 improved Stage A — pre-registered comparison analysis (offline).

Protocol: VIGIL-W2-EXTRACTOR-V2 (w2-improved-extractor-protocol.md, LOCK-W2.sha256)

Compares the gated v2 extractor against the frozen Stage A baseline on the same
1,170 pairs / 12 released gold edges / 243 passage instances:

  * edge metrics (kind-consistent primary; pair match; exact relation) with Wilson 95% CIs;
  * derived-status accuracy (frozen derivation rule) and closed 2x2;
  * paired exact McNemar on pair-level decision correctness (improved correct &
    baseline wrong vs. the reverse);
  * target-authority (v) cluster bootstrap 95% CI for dF1 (48 distinct v clusters among the 1,170 pairs);
  * confidence-threshold sensitivity curve (tau in 0.5..0.9; descriptive only,
    primary tau = 0.80 pre-registered);
  * evidence-type and confidence-bin breakdown of the accepted edges;
  * the pre-registered stop rule for a possible Stage B follow-up.

Deterministic: no randomness except the fixed-seed bootstrap.
"""
from __future__ import annotations

import math

import numpy as np

import w2_prompt as w2

N_BOOT = 10000
BOOT_SEED = 20261226


def mcnemar_exact(b: int, c: int) -> float:
    b, c = int(b), int(c)
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def pair_outcomes(edge_map: dict[tuple[str, str], str], gold_keys: dict[tuple[str, str], str]) -> dict:
    """Per-pair outcomes over the 1,170 pairs implied by ``gold_keys`` (gold or none)."""
    out = {}
    for k, gk in gold_keys.items():
        pr = edge_map.get(k)
        if gk is None:
            out[k] = {"gold": None, "pred": pr or "none", "correct": pr is None, "hit_kind": False}
        else:
            hit = pr is not None and w2.kind_bucket(pr) == gk
            out[k] = {"gold": gk, "pred": pr or "none", "correct": hit, "hit_kind": hit}
    return out


def compare_pair_correctness(edge_a: dict, edge_b: dict, gold_keys: dict) -> dict:
    oa = pair_outcomes(edge_a, gold_keys)
    ob = pair_outcomes(edge_b, gold_keys)
    b = sum(1 for k in gold_keys if oa[k]["correct"] and not ob[k]["correct"])
    c = sum(1 for k in gold_keys if not oa[k]["correct"] and ob[k]["correct"])
    # edge-presentation discordance (ignoring correctness)
    b_pos = sum(1 for k in gold_keys if oa[k]["pred"] != "none" and ob[k]["pred"] == "none")
    c_pos = sum(1 for k in gold_keys if oa[k]["pred"] == "none" and ob[k]["pred"] != "none")
    return {"b_correct": int(b), "c_correct": int(c),
            "p_mcnemar_correctness": float(mcnemar_exact(b, c)),
            "b_edge_present": int(b_pos), "c_edge_present": int(c_pos),
            "p_mcnemar_edge_presence": float(mcnemar_exact(b_pos, c_pos)),
            "n_pairs": len(gold_keys)}


def v_cluster_bootstrap_dF1(edge_a: dict, edge_b: dict, gold_edges: list[dict],
                            all_pairs: list[tuple[str, str]], n_boot: int = N_BOOT,
                            seed: int = BOOT_SEED) -> dict:
    """Cluster bootstrap over the target authorities (v) for dF1 = F1(a) - F1(b).

    There are 48 distinct v among the 1,170 ordered pairs (the earliest authority never
    appears as v); all pairs sharing a target v enter a resample together.
    """
    gold_keys = {(g["source_doc_id"], g["target_doc_id"]): w2.kind_bucket(w2.normalise_gold_relation(g["relation"]))
                 for g in gold_edges}
    keys = list(all_pairs)
    n = len(keys)
    vs = sorted({v for _, v in keys})
    vidx = {v: i for i, v in enumerate(vs)}
    codes = np.array([vidx[v] for _, v in keys])
    D = len(vs)
    gk = np.array([1 if (k in gold_keys) else 0 for k in keys])
    grace = np.array([gold_keys.get(k) for k in keys], dtype=object)

    def ind(edge_map):
        pos = np.array([k in edge_map for k in keys])
        kind = np.array([w2.kind_bucket(edge_map.get(k, "none")) if k in edge_map else None for k in keys],
                        dtype=object)
        hit = np.array([(k in gold_keys) and (kind[i] == grace[i]) for i, k in enumerate(keys)])
        pred = pos
        return (gk * pred * hit), ((1 - gk) * pred), (gk * (1 - pred * hit))

    def f1_from(tp, fp, fn):
        return np.where(2 * tp + fp + fn > 0, 2 * tp / np.maximum(2 * tp + fp + fn, 1e-12), 0.0)

    tp_a, fp_a, fn_a = ind(edge_a)
    tp_b, fp_b, fn_b = ind(edge_b)
    point = float(f1_from(np.array([tp_a.sum()]), np.array([fp_a.sum()]), np.array([fn_a.sum()]))[0] -
                  f1_from(np.array([tp_b.sum()]), np.array([fp_b.sum()]), np.array([fn_b.sum()]))[0])
    rng = np.random.default_rng(seed)
    vals = np.empty(n_boot)
    chunk = 1000
    done = 0
    while done < n_boot:
        m = min(chunk, n_boot - done)
        draws = rng.integers(0, D, size=(m, D))
        counts = np.zeros((m, D), dtype=np.int32)
        for i in range(m):
            counts[i] = np.bincount(draws[i], minlength=D)
        mult = counts[:, codes].astype(np.float64)
        fa = f1_from(mult @ tp_a, mult @ fp_a, mult @ fn_a)
        fb = f1_from(mult @ tp_b, mult @ fp_b, mult @ fn_b)
        vals[done:done + m] = fa - fb
        done += m
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return {"d_f1": point, "ci95": [float(lo), float(hi)], "n_clusters": D}


def gated_edge_map(records: list[dict], tau: float | None = None) -> dict[tuple[str, str], str]:
    """Re-apply the gate grid from parsed records (tau override is descriptive only)."""
    if tau is None:
        return {(r["u"], r["v"]): r["relation_gated"] for r in records if r.get("relation_gated", "none") != "none"}
    edges = {}
    for r in records:
        parsed = {"relation_raw": r.get("relation_raw", "none"), "evidence": r.get("evidence", "none"),
                  "confidence": r.get("confidence"), "abstain": r.get("abstain"),
                  "quote": r.get("quote", ""), "schema_valid": r.get("schema_valid", False)}
        g = w2.apply_gate(parsed, r.get("u_holding", ""))
        if g["accepted"] and (r.get("confidence") or 0.0) >= tau:
            edges[(r["u"], r["v"])] = g["relation_gated"]
    return edges


def threshold_curve(records: list[dict], gold_edges: list[dict]) -> list[dict]:
    rows = []
    for tau in (0.5, 0.6, 0.7, 0.8, 0.9):
        edges = gated_edge_map(records, tau=tau)
        ev = w2.evaluate_edges(edges, gold_edges)
        rows.append({"tau": tau, "n_edges": ev["n_predicted_edges"], "tp": ev["tp_kind_consistent"],
                     "precision": ev["precision"], "recall": ev["recall"], "f1": ev["f1"]})
    return rows


def evidence_breakdown(records: list[dict], gold_edges: list[dict]) -> dict:
    gold_keys = {(g["source_doc_id"], g["target_doc_id"]): w2.kind_bucket(w2.normalise_gold_relation(g["relation"]))
                 for g in gold_edges}
    out: dict[str, dict] = {}
    for r in records:
        if r.get("relation_gated", "none") == "none":
            continue
        ev = r.get("evidence", "none")
        k = (r["u"], r["v"])
        d = out.setdefault(ev, {"n_edges": 0, "tp_kind": 0, "relations": {}})
        d["n_edges"] += 1
        if k in gold_keys and w2.kind_bucket(r["relation_gated"]) == gold_keys[k]:
            d["tp_kind"] += 1
        d["relations"][r["relation_gated"]] = d["relations"].get(r["relation_gated"], 0) + 1
    for d in out.values():
        d["precision"] = d["tp_kind"] / d["n_edges"] if d["n_edges"] else 0.0
    return out


def confidence_bins(records: list[dict], gold_edges: list[dict]) -> list[dict]:
    """Raw (ungated) relation != none, by stated confidence: n and kind-consistent hits."""
    gold_keys = {(g["source_doc_id"], g["target_doc_id"]): w2.kind_bucket(w2.normalise_gold_relation(g["relation"]))
                 for g in gold_edges}
    bins = [(0.0, 0.5), (0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.001)]
    rows = []
    for lo, hi in bins:
        sel = [r for r in records if r.get("relation_raw", "none") != "none"
               and r.get("confidence") is not None and lo <= r["confidence"] < hi]
        hit = sum(1 for r in sel if (r["u"], r["v"]) in gold_keys and
                  w2.kind_bucket(r["relation_raw"]) == gold_keys[(r["u"], r["v"])])
        rows.append({"lo": lo, "hi": hi, "n_raw_edges": len(sel), "tp_kind": hit,
                     "precision": hit / len(sel) if sel else 0.0})
    return rows


def full_comparison(records: list[dict], authorities: dict[str, dict], gold_edges: list[dict],
                    instances: list[dict], baseline_edges: dict[tuple[str, str], str],
                    baseline_action_dates: dict[tuple[str, str], str], all_pairs: list[tuple[str, str]]) -> dict:
    """The complete W2 comparison object (baseline vs. v2 raw vs. v2 gated)."""
    gold_keys = {(g["source_doc_id"], g["target_doc_id"]): w2.kind_bucket(w2.normalise_gold_relation(g["relation"]))
                 for g in gold_edges}
    for k in all_pairs:
        gold_keys.setdefault(k, None)

    base_eval = w2.evaluate_edges(baseline_edges, gold_edges)
    base_status = w2.status_accuracy(
        w2.build_derived_edges(baseline_edges, authorities, baseline_action_dates), authorities, instances)

    v2_gated, gate_info = w2.decide_edges_from_records(records, authorities, use_gate=True)
    v2_raw, _ = w2.decide_edges_from_records(records, authorities, use_gate=False)
    action_dates = {(r["u"], r["v"]): r.get("action_date") for r in records}
    gated_eval = w2.evaluate_edges(v2_gated, gold_edges)
    raw_eval = w2.evaluate_edges(v2_raw, gold_edges)
    gated_status = w2.status_accuracy(
        w2.build_derived_edges(v2_gated, authorities, action_dates), authorities, instances)

    pair_cmp = compare_pair_correctness(v2_gated, baseline_edges, gold_keys)
    boot = v_cluster_bootstrap_dF1(v2_gated, baseline_edges, gold_edges, all_pairs)
    curve = threshold_curve(records, gold_edges)
    evid = evidence_breakdown(records, gold_edges)
    cbin = confidence_bins(records, gold_edges)

    improved = gated_eval["f1"] > base_eval["f1"]
    nondegenerate = gated_status["accuracy"] >= 0.50
    decision = {
        "h_w2_a_improved_f1": bool(improved),
        "h_w2_b_status_accuracy_ge_0.50": bool(nondegenerate),
        "stage_b_followup_recommended": bool(improved and nondegenerate),
        "statement": ("v2 gated F1 vs baseline F1: %.4f vs %.4f; status accuracy %.3f vs 0.346; "
                      "Stage B follow-up %s" % (gated_eval["f1"], base_eval["f1"], gated_status["accuracy"],
                                                "RECOMMENDED" if (improved and nondegenerate) else "NOT run")),
    }
    return {
        "baseline": {"edges": base_eval, "status": {k: v for k, v in base_status.items() if k != "per_instance"}},
        "v2_gated": {"edges": gated_eval, "status": {k: v for k, v in gated_status.items() if k != "per_instance"}},
        "v2_raw": {"edges": raw_eval},
        "gate_info": gate_info,
        "pair_comparison": pair_cmp,
        "v_cluster_bootstrap": boot,
        "threshold_curve": curve,
        "evidence_breakdown": evid,
        "confidence_bins": cbin,
        "decision": decision,
        "n_records": len(records),
    }
