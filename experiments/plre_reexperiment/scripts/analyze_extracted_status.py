#!/usr/bin/env python3
"""Extracted-status analysis: Stage A extraction-layer fidelity and Stage B extracted-status end-to-end.

Pre-registration: experiments/plre_reexperiment/extracted_status_protocol.md
(offline, deterministic; reads only committed data and the stored extracted-status outputs).

Stage A (descriptive, H3):
  * 1,170 ordered pairs scored by openai/gpt-4o-2024-08-06 (T=0, seed 0);
  * predicted negative-treatment edges vs the 12 released gold edges
    (9 closing + 3 weakening): pair match (L1), kind-consistent (L2, primary),
    exact relation (L3), P/R/F1 with Wilson 95% CIs;
  * 243 passage instances: extracted status(v, t_q) vs oracle passage
    validity_status: accuracy (Wilson 95% CI), confusion matrix, per-class recall;
  * 1,274 query-state cells: 4-class and closed-binary agreement (descriptive).

Stage B (confirmatory endpoint E1 + H2):
  E1  pooled GPT-4o seeds 0-1, extracted gate_only_matched vs vigil_no_gate:
      dispute-cluster bootstrap (27 disputes, 10,000 resamples, seed 20261224)
      95% and 90% CI, TOST at delta = 0.08 (90% CI inside +/-0.08 = PASS),
      exact pair McNemar, dispute sign-flip p, smallest supported margin.
  H2  extracted gate_only_matched vs oracle gate_only_matched (GPT-4o seed 0,
      100 pairs): 95% one-sided upper bound of dF1(extracted - oracle) <= 0.
  Exploratory: extracted gate_only, vigil_full; Gemini 3.5 Flash-Lite replication.

Usage (from experiments/plre_reexperiment/):
  python scripts/analyze_extracted_status.py
"""
from __future__ import annotations

import csv
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

import analyze_dispute_clustered as adc
import analyze_equivalence_tost as aet
import analyze_inference as ai
import compute_metrics as cm

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
OUT = HERE / "outputs"
EXT = OUT / "extracted_status"
CROSS = OUT / "crossmodel"

GEMINI = "gemini-3.5-flash-lite"
CLOSING_RELATIONS = ("reverses", "vacates", "supersedes", "not_followed")
NARROWING_RELATIONS = ("narrows",)
CAUTIONARY_RELATIONS = ("distinguishes",)
NEGATIVE_RELATIONS = CLOSING_RELATIONS + NARROWING_RELATIONS + CAUTIONARY_RELATIONS
STATUSES = ("open", "narrowed", "cautionary", "closed")
DELTA_MARGIN = 0.08
N_BOOT = 10000
SEED = aet.SEED  # 20261224
Z95 = 1.959963984540054


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_preds(path: Path) -> dict[str, dict]:
    return {r["pair_id"]: r for r in load_jsonl(path) if r.get("pair_id")}


def wilson(k: int, n: int, z: float = Z95) -> list[float]:
    if n == 0:
        return [float("nan"), float("nan")]
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, centre - half), 6), round(min(1.0, centre + half), 6)]


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": p, "recall": r, "f1": f1}


def kind_of(relation: str) -> str | None:
    if relation in CLOSING_RELATIONS:
        return "closing"
    if relation in NARROWING_RELATIONS:
        return "weakening"
    if relation in CAUTIONARY_RELATIONS:
        return "weakening"
    return None


# ---------------------------------------------------------------------------
# Stage A
# ---------------------------------------------------------------------------
def stage_a() -> dict:
    records = load_jsonl(EXT / "edge_extractions.jsonl")
    gold = list(csv.DictReader((DATA / "authority_graph_edges.csv").open(encoding="utf-8")))
    pred_neg = [r for r in records if r.get("parse_ok", True) and r["relation"] in NEGATIVE_RELATIONS]
    pred_by_pair = {(r["u"], r["v"]): r for r in pred_neg}
    rel_counts = Counter(r["relation"] for r in records)

    gold_rows = []
    for g in gold:
        rec = pred_by_pair.get((g["source_doc_id"], g["target_doc_id"]))
        matched_pair = rec is not None
        kind_ok = bool(rec is not None and kind_of(rec["relation"]) == g["kind"])
        exact = bool(rec is not None and rec["relation"] == g["relation"])
        gold_rows.append({
            "edge_id": g["edge_id"], "kind": g["kind"], "gold_relation": g["relation"],
            "u": g["source_doc_id"], "v": g["target_doc_id"], "edge_date": g["edge_date"],
            "pred_relation": rec["relation"] if rec else None,
            "pred_action_date": rec.get("action_date") if rec else None,
            "pred_quote": rec.get("quote", "")[:160] if rec else "",
            "matched_pair": matched_pair, "kind_consistent": kind_ok, "exact_relation": exact,
        })

    def edge_metrics(rows: list[dict], n_pred: int) -> dict:
        tp = sum(1 for r in rows if r["kind_consistent"])
        tp_pair = sum(1 for r in rows if r["matched_pair"])
        tp_exact = sum(1 for r in rows if r["exact_relation"])
        n_gold = len(rows)
        out = {
            "n_gold": n_gold, "n_predicted_negative_edges": n_pred,
            "kind_consistent": prf(tp, n_pred - tp, n_gold - tp),
            "pair_match": prf(tp_pair, n_pred - tp_pair, n_gold - tp_pair),
            "exact_relation": prf(tp_exact, n_pred - tp_exact, n_gold - tp_exact),
        }
        for key in ("kind_consistent", "pair_match", "exact_relation"):
            out[key]["recall_wilson95"] = wilson(out[key]["tp"], n_gold)
            out[key]["precision_wilson95"] = wilson(out[key]["tp"], n_pred) if n_pred else [float("nan")] * 2
        return out

    by_kind = {}
    for kind in ("closing", "weakening"):
        rows = [r for r in gold_rows if r["kind"] == kind]
        by_kind[kind] = edge_metrics(rows, len(pred_neg))
        # also per-kind precision: predicted edges of that kind vs gold of that kind
        pred_kind = [r for r in pred_neg if kind_of(r["relation"]) == kind]
        tp = sum(1 for r in rows if r["kind_consistent"])
        by_kind[kind]["precision_within_kind"] = prf(tp, max(0, len(pred_kind) - tp), len(rows) - tp)

    edge_all = edge_metrics(gold_rows, len(pred_neg))

    # Status accuracy on 243 passage instances
    inst = list(csv.DictReader((EXT / "extracted_status_instances.csv").open(encoding="utf-8")))
    n_inst = len(inst)
    n_match = sum(int(r["match"]) for r in inst)
    confusion = {o: {e: 0 for e in STATUSES} for o in STATUSES}
    for r in inst:
        confusion[r["oracle_status"]][r["extracted_status"]] += 1
    per_class = {}
    for s in STATUSES:
        n_o = sum(confusion[s].values())
        tp = confusion[s][s]
        pred_s = sum(confusion[o][s] for o in STATUSES)
        per_class[s] = {
            "n_oracle": n_o, "recall": (tp / n_o) if n_o else None,
            "recall_wilson95": wilson(tp, n_o) if n_o else None,
            "precision": (tp / pred_s) if pred_s else None,
            "precision_wilson95": wilson(tp, pred_s) if pred_s else None,
        }
    status_acc = {
        "n": n_inst, "n_match": n_match, "accuracy": n_match / n_inst if n_inst else 0.0,
        "accuracy_wilson95": wilson(n_match, n_inst),
        "confusion_oracle_rows_extracted_cols": confusion,
        "per_oracle_class": per_class,
        # closed-detection 2x2 (for the gate)
        "closed_tp": confusion["closed"]["closed"],
        "closed_fn": sum(confusion["closed"][e] for e in STATUSES if e != "closed"),
        "closed_fp": sum(confusion[o]["closed"] for o in STATUSES if o != "closed"),
        "closed_tn": sum(confusion[o][e] for o in STATUSES if o != "closed" for e in STATUSES if e != "closed"),
    }
    status_acc["closed_recall_wilson95"] = wilson(status_acc["closed_tp"], status_acc["closed_tp"] + status_acc["closed_fn"])
    status_acc["open_specificity"] = (confusion["open"]["open"] / per_class["open"]["n_oracle"]) if per_class["open"]["n_oracle"] else None
    if status_acc["accuracy"] >= 0.80:
        h3_verdict = "reproduces P2-level extracted layer (>= 0.80)"
    elif status_acc["accuracy"] < 0.50:
        h3_verdict = "degenerate extraction (< 0.50); Stage B read as a lower bound only"
    else:
        h3_verdict = "below P2 point estimate (0.80) but above degenerate threshold"

    # Query-state cells (1,274) descriptive
    cells = list(csv.DictReader((EXT / "extracted_query_states.csv").open(encoding="utf-8")))
    qs_acc = {
        "n": len(cells),
        "match_4class": sum(int(r["match_4class"]) for r in cells),
        "match_closed_binary": sum(int(r["match_closed_binary"]) for r in cells),
    }
    qs_acc["accuracy_4class"] = qs_acc["match_4class"] / qs_acc["n"]
    qs_acc["accuracy_4class_wilson95"] = wilson(qs_acc["match_4class"], qs_acc["n"])
    qs_acc["accuracy_closed_binary"] = qs_acc["match_closed_binary"] / qs_acc["n"]
    qs_acc["accuracy_closed_binary_wilson95"] = wilson(qs_acc["match_closed_binary"], qs_acc["n"])
    # authority-level agreement at the last query date (2025-09-01)
    last_q = max(r["query_date"] for r in cells)
    auth_rows = list(csv.DictReader((DATA / "authorities_2020_2025.csv").open(encoding="utf-8")))
    reg = {a["doc_id"]: a["validity_status"] for a in auth_rows}
    last_cells = [r for r in cells if r["query_date"] == last_q]
    auth_match = sum(int(r["extracted_status"] == reg[r["doc_id"]]) for r in last_cells)
    qs_acc["authority_final_status"] = {
        "query_date": last_q, "n": len(last_cells), "match": auth_match,
        "accuracy": auth_match / len(last_cells), "wilson95": wilson(auth_match, len(last_cells)),
    }

    extra_pred = [(r["u"], r["v"], r["relation"], r.get("action_date"), (r.get("quote") or "")[:120])
                  for r in pred_neg if (r["u"], r["v"]) not in {(g["source_doc_id"], g["target_doc_id"]) for g in gold}]

    return {
        "n_extraction_records": len(records),
        "n_parse_failed": sum(1 for r in records if not r.get("parse_ok", True)),
        "relation_counts": {k: rel_counts.get(k, 0) for k in
                            ("reverses", "vacates", "supersedes", "not_followed", "narrows", "distinguishes", "none")},
        "n_predicted_negative_edges": len(pred_neg),
        "gold_edges": gold_rows,
        "edge_metrics_all": edge_all,
        "edge_metrics_by_kind": by_kind,
        "status_accuracy": status_acc,
        "h3_verdict": h3_verdict,
        "query_state_cells": qs_acc,
        "extra_predicted_edges": extra_pred,
    }


# ---------------------------------------------------------------------------
# Stage B data loading
# ---------------------------------------------------------------------------
def load_extracted_strata() -> dict:
    strata: dict = {}
    for seed in (0, 1):
        g = {}
        for c in ("gate_only_matched", "gate_only", "vigil_full"):
            p = EXT / f"preds_{c}_seed{seed}.jsonl"
            if p.exists():
                g[c] = load_preds(p)
        p = OUT / f"preds_vigil_no_gate_seed{seed}.jsonl"
        if p.exists():
            g["vigil_no_gate"] = load_preds(p)
        if g:
            strata[f"ext_gpt4o_s{seed}"] = g
    for seed in (0, 1):
        g = {}
        for c in ("gate_only_matched", "vigil_full"):
            p = EXT / "crossmodel" / f"preds_{GEMINI}_{c}_seed{seed}.jsonl"
            if p.exists():
                g[c] = load_preds(p)
        p = CROSS / f"preds_{GEMINI}_vigil_no_gate_seed{seed}.jsonl"
        if p.exists():
            g["vigil_no_gate"] = load_preds(p)
        if g:
            strata[f"ext_gemini_s{seed}"] = g
    return strata


def load_oracle_strata() -> dict:
    strata: dict = {}
    for seed in (0, 1):
        g = {}
        for c in ("vigil_full", "gate_only", "vigil_no_gate"):
            p = OUT / f"preds_{c}_seed{seed}.jsonl"
            if p.exists():
                g[c] = load_preds(p)
        strata[f"orc_gpt4o_s{seed}"] = g
    p = OUT / "matched_gate" / "gpt4o_matched_seed0_full.jsonl"
    if p.exists():
        strata["orc_gpt4o_s0"]["gate_only_matched"] = load_preds(p)
    p = OUT / "matched_gate" / "gpt4o_matched_seed1_distractors20.jsonl"
    if p.exists():
        strata["orc_gpt4o_s1"]["gate_only_matched_subset20"] = load_preds(p)
    for seed in (0, 1):
        g = {}
        for c in ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate"):
            p = CROSS / f"preds_{GEMINI}_{c}_seed{seed}.jsonl"
            if p.exists():
                g[c] = load_preds(p)
        if g:
            strata[f"orc_gemini_s{seed}"] = g
    return strata


def condition_scores(rows: list[dict], closed_ids: dict[str, set[str]]) -> dict:
    ann = cm.annotate(rows, closed_ids)
    y = np.array([r["gold"] == "YES" for r in ann], dtype=int)
    p = np.array([r["pred"] == "YES" for r in ann], dtype=int)
    tp = int(np.sum((y == 1) & (p == 1)))
    fp = int(np.sum((y == 0) & (p == 1)))
    fn = int(np.sum((y == 1) & (p == 0)))
    m = prf(tp, fp, fn)
    cites = sum(r["n_cited"] for r in ann)
    m.update({
        "n": len(ann), "accuracy": float(np.mean(p == y)),
        "stale_pair": float(np.mean([r["stale_pair"] for r in ann])) if ann else 0.0,
        "stale_cite": (sum(r["n_stale_cited"] for r in ann) / cites) if cites else 0.0,
    })
    return m


def contrast(blobs: list[tuple], pairs: dict, n_boot: int = N_BOOT) -> dict:
    ps = adc.point_stats(blobs, pairs)
    boot = aet.cluster_boot_samples(blobs, pairs, n_boot=n_boot, seed=SEED)
    lo95, hi95 = np.percentile(boot, [2.5, 97.5])
    lo90, hi90 = np.percentile(boot, [5.0, 95.0])
    sd = float(np.std(boot, ddof=1))
    p1, p2, p_tost = aet.tost_p(boot, DELTA_MARGIN)
    smallest = aet.min_supported_margin(boot)
    net = adc._dispute_net(blobs, pairs)
    vals = np.array(list(net.values()), dtype=int)
    p_sf, sf_method, d_inf = adc.signflip_p(vals)
    pb = adc._boot(blobs, pairs, n_boot=n_boot, seed=101, cluster=False)
    out = dict(ps)
    out.update({
        "d_f1": float(ps["d_f1"]),
        "pair_boot_95ci": [float(pb["f1_ci"][0]), float(pb["f1_ci"][1])],
        "cluster_95ci": [float(lo95), float(hi95)],
        "cluster_90ci": [float(lo90), float(hi90)],
        "cluster_boot_sd": sd,
        "cluster_boot_mean": float(boot.mean()),
        "tost_p_at_0.08": float(p_tost),
        "tost_p_lower": float(p1),
        "tost_p_upper": float(p2),
        "tost_pass_0.08": bool(p_tost < 0.05),
        "min_supported_margin": float(smallest),
        "signflip_p": float(p_sf), "signflip_method": sf_method, "d_informative": int(d_inf),
        "upper95_onepoint": float(hi90),
        "lower95_onepoint": float(lo90),
        "boot_samples_n": n_boot, "boot_seed": SEED,
    })
    if out["tost_pass_0.08"]:
        out["decision"] = "PASS (90% cluster CI within +/-0.08)"
    elif lo95 > 0:
        out["decision"] = "positive effect (95% CI above 0; outside the +/-0.08 band)"
    elif hi95 < 0:
        out["decision"] = "negative effect (95% CI below 0; outside the +/-0.08 band)"
    else:
        out["decision"] = "inconclusive (90% CI not within +/-0.08, 95% CI includes 0)"
    out["h2_pass_upper_le_0"] = bool(hi90 <= 0.0)
    return out


def paired_blob(sid: str, ra: dict, rb: dict) -> list[tuple]:
    ids = sorted(set(ra) & set(rb))
    if not ids:
        return []
    return [(sid, ra, rb, ids)]


def main() -> None:
    EXT.mkdir(parents=True, exist_ok=True)
    data = load_jsonl(DATA / "plre_test_100.confirmed.jsonl")
    pairs = {r["pair_id"]: r for r in data}
    ext_data = load_jsonl(DATA / "plre_test_100.extracted_status.jsonl")
    ext_pairs = {r["pair_id"]: r for r in ext_data}
    closed_oracle = cm.closed_ids_by_pair(data)
    closed_extracted = cm.closed_ids_by_pair(ext_data)

    # --- Stage A ---
    sa = stage_a()

    # --- gate mechanism descriptives ---
    mech = {"n_pairs": 0, "same_dropped_set": 0, "extracted_drops_more": 0, "extracted_drops_fewer": 0,
            "passage_2x2": {"both_closed": 0, "oracle_closed_ext_open": 0,
                            "oracle_open_ext_closed": 0, "both_open": 0}}
    for r in data:
        mech["n_pairs"] += 1
        o_drop = {str(p["doc_id"]) for p in r["passages"] if p["validity_status"] == "closed"}
        e_drop = {str(p["doc_id"]) for p in ext_pairs[r["pair_id"]]["passages"]
                  if p["validity_status"] == "closed"}
        if o_drop == e_drop:
            mech["same_dropped_set"] += 1
        elif e_drop > o_drop:
            mech["extracted_drops_more"] += 1
        else:
            mech["extracted_drops_fewer"] += 1
        for p in r["passages"]:
            doc = str(p["doc_id"])
            oc = p["validity_status"] == "closed"
            ec = doc in e_drop
            if oc and ec:
                mech["passage_2x2"]["both_closed"] += 1
            elif oc and not ec:
                mech["passage_2x2"]["oracle_closed_ext_open"] += 1
            elif (not oc) and ec:
                mech["passage_2x2"]["oracle_open_ext_closed"] += 1
            else:
                mech["passage_2x2"]["both_open"] += 1

    # --- Stage B strata ---
    ext_strata = load_extracted_strata()
    orc_strata = load_oracle_strata()

    # Condition scores (extracted and oracle, per seed)
    cond_scores = {"extracted_gpt4o": {}, "extracted_gemini": {}, "oracle_gpt4o": {}, "oracle_gemini": {}}
    for key, strata, bucket, prefix in (
        ("ext_gpt4o", ext_strata, "extracted_gpt4o", "ext_"),
        ("orc_gpt4o", orc_strata, "oracle_gpt4o", "orc_"),
    ):
        for seed in (0, 1):
            sid = f"{key}_s{seed}"
            st = strata.get(sid, {})
            for c in ("gate_only_matched", "gate_only", "vigil_full", "vigil_no_gate"):
                if c in st:
                    rows = list(st[c].values())
                    closed = closed_extracted if bucket.startswith("extracted") else closed_oracle
                    cond_scores[bucket][f"{c}_s{seed}"] = condition_scores(rows, closed)
            # oracle seed 1 matched subset20
            if key == "orc_gpt4o" and "gate_only_matched_subset20" in st:
                cond_scores[bucket]["gate_only_matched_s1_subset20"] = condition_scores(
                    list(st["gate_only_matched_subset20"].values()), closed_oracle)
    for seed in (0, 1):
        st = ext_strata.get(f"ext_gemini_s{seed}", {})
        for c in ("gate_only_matched", "vigil_full", "vigil_no_gate"):
            if c in st:
                cond_scores["extracted_gemini"][f"{c}_s{seed}"] = condition_scores(
                    list(st[c].values()), closed_extracted)
        st = orc_strata.get(f"orc_gemini_s{seed}", {})
        for c in ("gate_only_matched", "gate_only", "vigil_full", "vigil_no_gate"):
            if c in st:
                cond_scores["oracle_gemini"][f"{c}_s{seed}"] = condition_scores(
                    list(st[c].values()), closed_oracle)
    # pooled (seeds 0-1) extracted & oracle condition scores (GPT-4o)
    for bucket, strata, prefix in (("extracted_gpt4o", ext_strata, "ext_gpt4o"),
                                   ("oracle_gpt4o", orc_strata, "orc_gpt4o")):
        closed = closed_extracted if bucket.startswith("extracted") else closed_oracle
        for c in ("gate_only_matched", "gate_only", "vigil_full", "vigil_no_gate"):
            if bucket == "oracle_gpt4o" and c == "gate_only_matched":
                continue  # oracle seed-1 matched exists only on the 20-pair subset; see gate_only_matched_s0
            rows = []
            for seed in (0, 1):
                st = strata.get(f"{prefix}_s{seed}", {})
                if c in st:
                    rows.extend(st[c].values())
            if rows:
                cond_scores[bucket][f"{c}_pooled"] = condition_scores(rows, closed)

    # --- Contrasts ---
    contrasts = []

    def add_contrast(cid: str, label: str, state: str, blobs: list[tuple], spec: str) -> dict:
        res = contrast(blobs, pairs)
        res.update({"id": cid, "label": label, "state": state, "spec": spec})
        contrasts.append(res)
        return res

    # E1 primary: extracted gate_only_matched vs no_gate (GPT-4o s0-s1 pooled)
    e1_blobs = adc.blobs_for(ext_strata, "gate_only_matched", "vigil_no_gate", ("ext_gpt4o_s0", "ext_gpt4o_s1"))
    e1 = add_contrast("E1_ext_matched_vs_nogate_gpt4o_pooled",
                      "E1: extracted gate-only matched vs no gate (GPT-4o s0-s1 pooled)",
                      "confirmatory", e1_blobs, "API pooled (extracted GPT-4o s0-s1)")

    # per-seed E1
    for seed in (0, 1):
        b = adc.blobs_for(ext_strata, "gate_only_matched", "vigil_no_gate", (f"ext_gpt4o_s{seed}",))
        add_contrast(f"E1_ext_matched_vs_nogate_gpt4o_s{seed}",
                     f"Extracted gate-only matched vs no gate (GPT-4o seed {seed}; 100 pairs)",
                     "exploratory", b, f"extracted GPT-4o seed {seed}")

    # H2: extracted vs oracle gate_only_matched (seed 0 full 100 pairs; seed 1 20-pair subset)
    em0 = ext_strata["ext_gpt4o_s0"].get("gate_only_matched", {})
    om0 = orc_strata["orc_gpt4o_s0"].get("gate_only_matched", {})
    h2_s0 = add_contrast("H2_ext_minus_oracle_matched_gpt4o_s0",
                         "H2: extracted minus oracle gate-only matched (GPT-4o seed 0, 100 pairs)",
                         "confirmatory", paired_blob("h2_s0", em0, om0),
                         "extracted vs oracle, GPT-4o seed 0")
    em1 = ext_strata["ext_gpt4o_s1"].get("gate_only_matched", {})
    om1 = orc_strata["orc_gpt4o_s1"].get("gate_only_matched_subset20", {})
    if em1 and om1:
        add_contrast("H2_ext_minus_oracle_matched_gpt4o_s1_subset20",
                     "H2 (descriptive): extracted minus oracle gate-only matched (GPT-4o seed 1, 20-pair distractor subset)",
                     "exploratory", paired_blob("h2_s1_sub20", em1, om1),
                     "extracted vs oracle, GPT-4o seed 1, 20 pairs")

    # Oracle matched vs no_gate (seed0 100 pairs; seed1 subset20) for comparison
    add_contrast("oracle_matched_vs_nogate_gpt4o_s0",
                 "Oracle gate-only matched vs no gate (GPT-4o seed 0, 100 pairs)",
                 "comparison", adc.blobs_for(orc_strata, "gate_only_matched", "vigil_no_gate", ("orc_gpt4o_s0",)),
                 "oracle GPT-4o seed 0")
    if om1:
        add_contrast("oracle_matched_vs_nogate_gpt4o_s1_subset20",
                     "Oracle gate-only matched vs no gate (GPT-4o seed 1, 20-pair subset)",
                     "comparison", adc.blobs_for(orc_strata, "gate_only_matched_subset20", "vigil_no_gate", ("orc_gpt4o_s1",)),
                     "oracle GPT-4o seed 1, 20 pairs")

    # Exploratory extracted GPT-4o contrasts
    add_contrast("ext_gate_only_vs_nogate_gpt4o_pooled",
                 "Extracted gate-only (announced prompt) vs no gate (GPT-4o s0-s1 pooled)",
                 "exploratory", adc.blobs_for(ext_strata, "gate_only", "vigil_no_gate", ("ext_gpt4o_s0", "ext_gpt4o_s1")),
                 "extracted GPT-4o s0-s1")
    add_contrast("ext_full_vs_nogate_gpt4o_pooled",
                 "Extracted VIGIL Full vs no gate (GPT-4o s0-s1 pooled)",
                 "exploratory", adc.blobs_for(ext_strata, "vigil_full", "vigil_no_gate", ("ext_gpt4o_s0", "ext_gpt4o_s1")),
                 "extracted GPT-4o s0-s1")
    add_contrast("ext_full_vs_gate_only_gpt4o_pooled",
                 "Extracted label display: VIGIL Full vs gate only (GPT-4o s0-s1 pooled)",
                 "exploratory", adc.blobs_for(ext_strata, "vigil_full", "gate_only", ("ext_gpt4o_s0", "ext_gpt4o_s1")),
                 "extracted GPT-4o s0-s1")

    # Oracle counterparts (GPT-4o pooled where available)
    add_contrast("orc_gate_only_vs_nogate_gpt4o_pooled",
                 "Oracle gate-only (announced prompt) vs no gate (GPT-4o s0-s1 pooled)",
                 "comparison", adc.blobs_for(orc_strata, "gate_only", "vigil_no_gate", ("orc_gpt4o_s0", "orc_gpt4o_s1")),
                 "oracle GPT-4o s0-s1")
    add_contrast("orc_full_vs_nogate_gpt4o_pooled",
                 "Oracle VIGIL Full vs no gate (GPT-4o s0-s1 pooled)",
                 "comparison", adc.blobs_for(orc_strata, "vigil_full", "vigil_no_gate", ("orc_gpt4o_s0", "orc_gpt4o_s1")),
                 "oracle GPT-4o s0-s1")
    add_contrast("orc_full_vs_gate_only_gpt4o_pooled",
                 "Oracle label display: VIGIL Full vs gate only (GPT-4o s0-s1 pooled)",
                 "comparison", adc.blobs_for(orc_strata, "vigil_full", "gate_only", ("orc_gpt4o_s0", "orc_gpt4o_s1")),
                 "oracle GPT-4o s0-s1")

    # Gemini replication (extracted)
    add_contrast("ext_matched_vs_nogate_gemini_pooled",
                 "Extracted gate-only matched vs no gate (Gemini 3.5 FL s0-s1 pooled)",
                 "exploratory", adc.blobs_for(ext_strata, "gate_only_matched", "vigil_no_gate",
                                              ("ext_gemini_s0", "ext_gemini_s1")),
                 "extracted Gemini s0-s1")
    add_contrast("ext_full_vs_nogate_gemini_pooled",
                 "Extracted VIGIL Full vs no gate (Gemini 3.5 FL s0-s1 pooled)",
                 "exploratory", adc.blobs_for(ext_strata, "vigil_full", "vigil_no_gate",
                                              ("ext_gemini_s0", "ext_gemini_s1")),
                 "extracted Gemini s0-s1")
    for seed in (0, 1):
        gm_e = ext_strata.get(f"ext_gemini_s{seed}", {}).get("gate_only_matched", {})
        gm_o = orc_strata.get(f"orc_gemini_s{seed}", {}).get("gate_only_matched", {})
        if gm_e and gm_o:
            add_contrast(f"H2_ext_minus_oracle_matched_gemini_s{seed}",
                         f"H2 (Gemini): extracted minus oracle gate-only matched (Gemini 3.5 FL seed {seed}, 100 pairs)",
                         "exploratory", paired_blob(f"h2_gem_s{seed}", gm_e, gm_o),
                         f"extracted vs oracle Gemini seed {seed}")
    add_contrast("orc_matched_vs_nogate_gemini_pooled",
                 "Oracle gate-only matched vs no gate (Gemini 3.5 FL s0-s1 pooled)",
                 "comparison", adc.blobs_for(orc_strata, "gate_only_matched", "vigil_no_gate",
                                             ("orc_gemini_s0", "orc_gemini_s1")),
                 "oracle Gemini s0-s1")

    # Input-change decomposition for E1 (extracted matched vs no gate)
    def change_decomp(blobs: list[tuple], cid: str) -> dict:
        same_changed = same_n = diff_changed = diff_n = 0
        b_same = c_same = b_diff = c_diff = 0
        for sid, ra, rb, ids in blobs:
            for pid in ids:
                a = ra[pid]
                b = rb[pid]
                sa = set(str(x) for x in a.get("shown_doc_ids") or [])
                sb = set(str(x) for x in b.get("shown_doc_ids") or [])
                different = sa != sb
                changed = (a["pred"] == "YES") != (b["pred"] == "YES")
                if different:
                    diff_n += 1
                    if changed:
                        diff_changed += 1
                        if a["pred"] == "YES":
                            b_diff += 1
                        else:
                            c_diff += 1
                else:
                    same_n += 1
                    if changed:
                        same_changed += 1
                        if a["pred"] == "YES":
                            b_same += 1
                        else:
                            c_same += 1
        return {"id": cid, "same_input_n": same_n, "same_input_changed": same_changed,
                "diff_input_n": diff_n, "diff_input_changed": diff_changed,
                "b_same": b_same, "c_same": c_same, "b_diff": b_diff, "c_diff": c_diff}

    e1_decomp = change_decomp(e1_blobs, "E1_ext_matched_vs_nogate_gpt4o_pooled")
    orc_m0_blobs = adc.blobs_for(orc_strata, "gate_only_matched", "vigil_no_gate", ("orc_gpt4o_s0",))
    orc_decomp = change_decomp(orc_m0_blobs, "oracle_matched_vs_nogate_gpt4o_s0")

    # --- spend / token accounting from stored records ---
    rec_ext = load_jsonl(EXT / "edge_extractions.jsonl")
    cost_tokens = {"stage_a": {"calls": len(rec_ext),
                               "tokens_in": sum(int(r.get("tokens_in") or 0) for r in rec_ext),
                               "tokens_out": sum(int(r.get("tokens_out") or 0) for r in rec_ext),
                               "cost_usd": sum(float(r.get("cost_usd") or 0.0) for r in rec_ext)}}
    for bucket, files in (
        ("stage_b_gpt4o", [EXT / f"preds_{c}_seed{s}.jsonl" for c in ("gate_only_matched", "gate_only", "vigil_full") for s in (0, 1)]),
        ("stage_b_gemini", [EXT / "crossmodel" / f"preds_{GEMINI}_{c}_seed{s}.jsonl" for c in ("gate_only_matched", "vigil_full") for s in (0, 1)]),
    ):
        rows = []
        for p in files:
            if p.exists():
                rows.extend(load_jsonl(p))
        cost_tokens[bucket] = {"calls": len(rows),
                               "tokens_in": sum(int(r.get("tokens_in") or 0) for r in rows),
                               "tokens_out": sum(int(r.get("tokens_out") or 0) for r in rows),
                               "cost_usd": sum(float(r.get("cost_usd") or 0.0) for r in rows)}
    cost_tokens["total"] = {
        "tokens_in": sum(v["tokens_in"] for v in cost_tokens.values()),
        "tokens_out": sum(v["tokens_out"] for v in cost_tokens.values()),
        "cost_usd": sum(v["cost_usd"] for v in cost_tokens.values()),
    }

    # --- outputs ---
    result = {
        "analysis": "extracted_status",
        "protocol": "experiments/plre_reexperiment/extracted_status_protocol.md",
        "stage_a": sa,
        "gate_mechanism": mech,
        "condition_scores": cond_scores,
        "contrasts": contrasts,
        "input_change_decomposition": {"e1_extracted_matched_vs_nogate": e1_decomp,
                                       "oracle_matched_vs_nogate_gpt4o_s0": orc_decomp},
        "cost_and_tokens": cost_tokens,
        "confirmatory": {
            "E1": {k: e1[k] for k in ("d_f1", "cluster_95ci", "cluster_90ci", "tost_p_at_0.08",
                                      "tost_pass_0.08", "min_supported_margin", "signflip_p",
                                      "d_informative", "p_mcnemar", "b", "c", "fixed", "broken",
                                      "decision", "n", "cluster_boot_sd")},
            "H2": {k: h2_s0[k] for k in ("d_f1", "cluster_95ci", "cluster_90ci", "upper95_onepoint",
                                         "lower95_onepoint", "h2_pass_upper_le_0", "n", "b", "c",
                                         "fixed", "broken", "p_mcnemar", "signflip_p", "d_informative")},
            "H3_status_accuracy": sa["status_accuracy"]["accuracy"],
            "H3_status_accuracy_wilson95": sa["status_accuracy"]["accuracy_wilson95"],
            "H3_verdict": sa["h3_verdict"],
        },
    }
    (EXT / "extracted_status_summary.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # CSV (long format)
    csv_rows = []

    def add_csv(section: str, key: str, metric: str, value, ci_low="", ci_high="", n="", note=""):
        csv_rows.append({"section": section, "key": key, "metric": metric, "value": value,
                         "ci_low": ci_low, "ci_high": ci_high, "n": n, "note": note})

    for k in ("kind_consistent", "pair_match", "exact_relation"):
        m = sa["edge_metrics_all"][k]
        add_csv("stage_a_edge", "all_12_gold", f"{k}_precision", round(m["precision"], 6),
                m["precision_wilson95"][0], m["precision_wilson95"][1], m["tp"] + m["fp"])
        add_csv("stage_a_edge", "all_12_gold", f"{k}_recall", round(m["recall"], 6),
                m["recall_wilson95"][0], m["recall_wilson95"][1], m["tp"] + m["fn"])
        add_csv("stage_a_edge", "all_12_gold", f"{k}_f1", round(m["f1"], 6), n=m["tp"])
    for kind in ("closing", "weakening"):
        m = sa["edge_metrics_by_kind"][kind]["kind_consistent"]
        add_csv("stage_a_edge", f"{kind}_gold", "kind_consistent_f1", round(m["f1"], 6),
                n=m["tp"])
    add_csv("stage_a_status", "243_instances", "accuracy", round(sa["status_accuracy"]["accuracy"], 6),
            sa["status_accuracy"]["accuracy_wilson95"][0], sa["status_accuracy"]["accuracy_wilson95"][1],
            sa["status_accuracy"]["n"])
    for s in STATUSES:
        pc = sa["status_accuracy"]["per_oracle_class"][s]
        if pc["recall"] is not None:
            add_csv("stage_a_status", f"oracle_{s}", "recall", round(pc["recall"], 6),
                    pc["recall_wilson95"][0], pc["recall_wilson95"][1], pc["n_oracle"])
    add_csv("stage_a_query_states", "1274_cells", "accuracy_4class",
            round(sa["query_state_cells"]["accuracy_4class"], 6),
            sa["query_state_cells"]["accuracy_4class_wilson95"][0],
            sa["query_state_cells"]["accuracy_4class_wilson95"][1], sa["query_state_cells"]["n"])
    add_csv("stage_a_query_states", "1274_cells", "accuracy_closed_binary",
            round(sa["query_state_cells"]["accuracy_closed_binary"], 6),
            sa["query_state_cells"]["accuracy_closed_binary_wilson95"][0],
            sa["query_state_cells"]["accuracy_closed_binary_wilson95"][1], sa["query_state_cells"]["n"])
    for bucket, d in cond_scores.items():
        for key, m in d.items():
            add_csv("condition_scores", f"{bucket}:{key}", "f1", round(m["f1"], 6), n=m["n"])
            add_csv("condition_scores", f"{bucket}:{key}", "p", round(m["precision"], 6), n=m["n"])
            add_csv("condition_scores", f"{bucket}:{key}", "r", round(m["recall"], 6), n=m["n"])
            add_csv("condition_scores", f"{bucket}:{key}", "stale_pair", round(m["stale_pair"], 6), n=m["n"])
            add_csv("condition_scores", f"{bucket}:{key}", "stale_cite", round(m["stale_cite"], 6), n=m["n"])
    for c in contrasts:
        add_csv("contrasts", c["id"], "d_f1", round(c["d_f1"], 6),
                round(c["cluster_95ci"][0], 6), round(c["cluster_95ci"][1], 6), c["n"], c["decision"])
        add_csv("contrasts", c["id"], "cluster_90ci_low", round(c["cluster_90ci"][0], 6), n=c["n"])
        add_csv("contrasts", c["id"], "cluster_90ci_high", round(c["cluster_90ci"][1], 6), n=c["n"])
        add_csv("contrasts", c["id"], "tost_p_at_0.08", round(c["tost_p_at_0.08"], 6), n=c["n"])
        add_csv("contrasts", c["id"], "min_supported_margin", round(c["min_supported_margin"], 6), n=c["n"])
        add_csv("contrasts", c["id"], "pair_mcnemar_p", round(c["p_mcnemar"], 6), n=c["n"])
        add_csv("contrasts", c["id"], "signflip_p", round(c["signflip_p"], 6), n=c["d_informative"])
    with (EXT / "extracted_status_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["section", "key", "metric", "value", "ci_low", "ci_high", "n", "note"])
        w.writeheader()
        for r in csv_rows:
            w.writerow(r)

    md = render_md(result)
    (EXT / "extracted_status_summary.md").write_text(md, encoding="utf-8")
    try:
        make_figure(result)
    except Exception as exc:  # noqa: BLE001
        print(f"figure skipped: {exc}")
    print(f"wrote {EXT / 'extracted_status_summary.md'}")
    print(f"E1: dF1={e1['d_f1']:+.4f} 95%CI=[{e1['cluster_95ci'][0]:+.4f},{e1['cluster_95ci'][1]:+.4f}] "
          f"90%CI=[{e1['cluster_90ci'][0]:+.4f},{e1['cluster_90ci'][1]:+.4f}] TOST p={e1['tost_p_at_0.08']:.4f} "
          f"-> {e1['decision']}")
    print(f"H2: dF1={h2_s0['d_f1']:+.4f} upper95={h2_s0['upper95_onepoint']:+.4f} pass={h2_s0['h2_pass_upper_le_0']}")
    print(f"H3: status accuracy={sa['status_accuracy']['accuracy']:.3f} "
          f"[{sa['status_accuracy']['accuracy_wilson95'][0]:.3f},{sa['status_accuracy']['accuracy_wilson95'][1]:.3f}] "
          f"-> {sa['h3_verdict']}")


def _f(x, d=3):
    return "n/a" if x is None else f"{x:+.{d}f}" if d and isinstance(x, float) else f"{x:.{d}f}"


def render_md(res: dict) -> str:
    sa = res["stage_a"]
    L: list[str] = []
    a = L.append
    a("# Extracted-status end-to-end test (VIGIL, #403)")
    a("")
    a("Pre-registered protocol: `experiments/plre_reexperiment/extracted_status_protocol.md`. "
      "Model for Stage A: `openai/gpt-4o-2024-08-06`, temperature 0, seed 0, OpenRouter. "
      "Stage B: `openai/gpt-4o-2024-08-06` temperature 0.2 seeds 0-1 on the new "
      "`data/plre_test_100.extracted_status.jsonl`; Gemini replication `google/gemini-3.5-flash-lite` "
      "temperature 0.2 seeds 0-1. No oracle field was shown to the extractor.")
    a("")
    a("## 0. Pre-registered verdicts")
    a("")
    c = res["confirmatory"]
    e1 = c["E1"]
    h2 = c["H2"]
    a(f"- **E1 (H1, confirmatory)** — extracted `gate_only_matched` vs `vigil_no_gate` (GPT-4o s0-s1 pooled): "
      f"dF1 = {e1['d_f1']:+.4f}, dispute-cluster 95% CI [{e1['cluster_95ci'][0]:+.4f}, {e1['cluster_95ci'][1]:+.4f}], "
      f"90% CI [{e1['cluster_90ci'][0]:+.4f}, {e1['cluster_90ci'][1]:+.4f}], TOST p(delta=0.08) = {e1['tost_p_at_0.08']:.4f}, "
      f"smallest supported margin = {e1['min_supported_margin']:.4f}, sign-flip p = {e1['signflip_p']:.4f} (D={e1['d_informative']}), "
      f"pair McNemar p = {e1['p_mcnemar']:.4f} (b/c = {e1['b']}/{e1['c']}; fixed/broken {e1['fixed']}/{e1['broken']}). "
      f"**Decision: {e1['decision']}.**")
    a(f"- **H2 (upper-bound consistency)** — extracted minus oracle `gate_only_matched` (GPT-4o seed 0, 100 pairs): "
      f"dF1 = {h2['d_f1']:+.4f}, dispute-cluster 95% CI [{h2['cluster_95ci'][0]:+.4f}, {h2['cluster_95ci'][1]:+.4f}], "
      f"one-sided 95% upper bound = {h2['upper95_onepoint']:+.4f}; **{'PASS' if h2['h2_pass_upper_le_0'] else 'FAIL'}** "
      f"(criterion: upper bound <= 0).")
    a(f"- **H3 (layer fidelity, descriptive)** — 243 passage-instance point-in-time status accuracy = "
      f"{sa['status_accuracy']['accuracy']:.3f} (95% Wilson [{sa['status_accuracy']['accuracy_wilson95'][0]:.3f}, "
      f"{sa['status_accuracy']['accuracy_wilson95'][1]:.3f}]; {sa['status_accuracy']['n_match']}/{sa['status_accuracy']['n']}); "
      f"edge kind-consistent F1 = {sa['edge_metrics_all']['kind_consistent']['f1']:.3f} against the 12 released edges. "
      f"Verdict: {sa['h3_verdict']}.")
    a("")
    a("## 1. Stage A — extracted treatment layer")
    a("")
    a(f"- Calls: {sa['n_extraction_records']} / 1,170 candidate ordered pairs; parse failures: {sa['n_parse_failed']}; "
      f"predicted negative-treatment edges: {sa['n_predicted_negative_edges']}.")
    a(f"- Relation counts: {json.dumps(sa['relation_counts'])}.")
    a("")
    a("### Table A1 — gold-edge detection (12 released edges: 9 closing + 3 weakening)")
    a("")
    a("| gold set | match level | TP | FP | FN | P | R | F1 | recall 95% Wilson |")
    a("|---|---|---:|---:|---:|---:|---:|---:|---|")
    for label, m in (("all 12", sa["edge_metrics_all"]),):
        for key in ("kind_consistent", "pair_match", "exact_relation"):
            v = m[key]
            a(f"| {label} | {key} (primary={'yes' if key == 'kind_consistent' else 'no'}) | {v['tp']} | {v['fp']} | {v['fn']} | "
              f"{v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.3f} | "
              f"[{v['recall_wilson95'][0]:.3f}, {v['recall_wilson95'][1]:.3f}] |")
    for kind in ("closing", "weakening"):
        v = sa["edge_metrics_by_kind"][kind]["kind_consistent"]
        a(f"| {kind} gold (n={sa['edge_metrics_by_kind'][kind]['n_gold']}) | kind_consistent | {v['tp']} | {v['fp']} | {v['fn']} | "
          f"{v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.3f} | "
          f"[{v['recall_wilson95'][0]:.3f}, {v['recall_wilson95'][1]:.3f}] |")
    a("")
    a("Per-edge gold table:")
    a("")
    a("| edge | kind | gold relation | u -> v | predicted | kind-consistent | exact |")
    a("|---|---|---|---|---|---|---|")
    for g in sa["gold_edges"]:
        a(f"| {g['edge_id']} | {g['kind']} | {g['gold_relation']} | {g['u']} -> {g['v']} | "
          f"{g['pred_relation'] or '-'} | {'Y' if g['kind_consistent'] else 'N'} | {'Y' if g['exact_relation'] else 'N'} |")
    a("")
    if sa["extra_predicted_edges"]:
        a(f"Predicted negative edges not in the 12-edge gold subgraph (n={len(sa['extra_predicted_edges'])}; "
          "first 25 listed in `extracted_status_summary.json`):")
        a("")
        for u, v, rel, ad, q in sa["extra_predicted_edges"][:15]:
            a(f"- `{u} -> {v}` ({rel}, action_date={ad or '-'}): {q[:100]}")
        a("")
    a("### Table A2 — 243 passage instances: extracted status vs oracle passage status")
    a("")
    acc = sa["status_accuracy"]
    a(f"Overall accuracy **{acc['accuracy']:.3f}** [{acc['accuracy_wilson95'][0]:.3f}, {acc['accuracy_wilson95'][1]:.3f}] "
      f"({acc['n_match']}/{acc['n']}). Closed detection: TP {acc['closed_tp']}, FN {acc['closed_fn']}, FP {acc['closed_fp']}, "
      f"TN {acc['closed_tn']}; closed recall {acc['closed_tp']}/{acc['closed_tp'] + acc['closed_fn']} "
      f"[{acc['closed_recall_wilson95'][0]:.3f}, {acc['closed_recall_wilson95'][1]:.3f}].")
    a("")
    a("| oracle \\ extracted | open | narrowed | cautionary | closed | n | recall |")
    a("|---|---:|---:|---:|---:|---:|---|")
    conf = acc["confusion_oracle_rows_extracted_cols"]
    for o in STATUSES:
        row = conf[o]
        pc = acc["per_oracle_class"][o]
        rtxt = f"{pc['recall']:.3f}" if pc["recall"] is not None else "-"
        a(f"| {o} | {row['open']} | {row['narrowed']} | {row['cautionary']} | {row['closed']} | {sum(row.values())} | {rtxt} |")
    a("")
    a("### Table A3 — 1,274 query-state cells (descriptive)")
    a("")
    q = sa["query_state_cells"]
    a(f"- 4-class agreement: {q['match_4class']}/{q['n']} = {q['accuracy_4class']:.3f} "
      f"[{q['accuracy_4class_wilson95'][0]:.3f}, {q['accuracy_4class_wilson95'][1]:.3f}].")
    a(f"- closed binary agreement vs oracle `closed_at_tq`: {q['match_closed_binary']}/{q['n']} = {q['accuracy_closed_binary']:.3f} "
      f"[{q['accuracy_closed_binary_wilson95'][0]:.3f}, {q['accuracy_closed_binary_wilson95'][1]:.3f}].")
    af = q["authority_final_status"]
    a(f"- authority registry status at {af['query_date']}: {af['match']}/{af['n']} = {af['accuracy']:.3f} "
      f"[{af['wilson95'][0]:.3f}, {af['wilson95'][1]:.3f}].")
    a("")
    a("### Gate mechanism (extracted vs oracle closed drops over 100 pairs / 243 passages)")
    a("")
    mech = res["gate_mechanism"]
    p2 = mech["passage_2x2"]
    a(f"- Pairs with the same dropped set: {mech['same_dropped_set']}/100; extracted drops more: {mech['extracted_drops_more']}; "
      f"extracted drops fewer: {mech['extracted_drops_fewer']}.")
    a(f"- Passage 2x2: both closed {p2['both_closed']}, oracle-closed/extracted-open {p2['oracle_closed_ext_open']}, "
      f"oracle-open/extracted-closed {p2['oracle_open_ext_closed']}, both open {p2['both_open']}.")
    a("")
    a("## 2. Stage B — end-to-end condition scores")
    a("")
    a("### Table B1 — GPT-4o (`openai/gpt-4o-2024-08-06`, T=0.2)")
    a("")
    a("| data layer | condition | seeds | n | P | R | F1 | stale pair | stale cite |")
    a("|---|---|---|---:|---:|---:|---:|---:|---:|")
    cs = res["condition_scores"]
    for bucket, label in (("oracle_gpt4o", "oracle"), ("extracted_gpt4o", "extracted")):
        for key in sorted(cs[bucket]):
            if "subset20" in key:
                continue
            m = cs[bucket][key]
            a(f"| {label} | {key.rsplit('_', 1)[0]} | {key.rsplit('_', 1)[1]} | {m['n']} | {m['precision']:.3f} | "
              f"{m['recall']:.3f} | {m['f1']:.3f} | {m['stale_pair']:.2f} | {m['stale_cite']:.3f} |")
    a("")
    a("### Table B2 — contrasts (dispute-cluster bootstrap, 10,000 resamples, seed 20261224)")
    a("")
    a("| id | n | b/c | fixed/broken | dF1 | 95% cluster CI | 90% cluster CI | TOST p(0.08) | min margin | sign-flip p (D) | pair McNemar p |")
    a("|---|---:|---:|---:|---:|---|---|---:|---:|---:|---:|")
    for ct in res["contrasts"]:
        a(f"| {ct['id']} | {ct['n']} | {ct['b']}/{ct['c']} | {ct['fixed']}/{ct['broken']} | {ct['d_f1']:+.4f} | "
          f"[{ct['cluster_95ci'][0]:+.4f}, {ct['cluster_95ci'][1]:+.4f}] | "
          f"[{ct['cluster_90ci'][0]:+.4f}, {ct['cluster_90ci'][1]:+.4f}] | {ct['tost_p_at_0.08']:.4f} | "
          f"{ct['min_supported_margin']:.4f} | {ct['signflip_p']:.4f} ({ct['d_informative']}) | {ct['p_mcnemar']:.4f} |")
    a("")
    a("Decision / state per contrast:")
    a("")
    for ct in res["contrasts"]:
        extras = []
        if ct["id"].startswith("H2_"):
            extras.append(f"one-sided 95% upper bound {ct['upper95_onepoint']:+.4f} -> "
                          f"{'PASS' if ct['h2_pass_upper_le_0'] else 'FAIL'} (<= 0)")
        a(f"- `{ct['id']}` [{ct['state']}]: {ct['decision']}" + ("; " + "; ".join(extras) if extras else ""))
    a("")
    a("### Table B3 — Gemini 3.5 Flash-Lite (`google/gemini-3.5-flash-lite`, T=0.2)")
    a("")
    a("| data layer | condition | seeds | n | P | R | F1 | stale pair |")
    a("|---|---|---|---:|---:|---:|---:|---:|")
    for bucket, label in (("oracle_gemini", "oracle"), ("extracted_gemini", "extracted")):
        for key in sorted(cs[bucket]):
            m = cs[bucket][key]
            if key.startswith("gate_only_matched_s1"):
                continue
            a(f"| {label} | {key.rsplit('_', 1)[0]} | {key.rsplit('_', 1)[1]} | {m['n']} | {m['precision']:.3f} | "
              f"{m['recall']:.3f} | {m['f1']:.3f} | {m['stale_pair']:.2f} |")
    a("")
    a("### Table B4 — input-change decomposition")
    a("")
    for k, d in res["input_change_decomposition"].items():
        a(f"- `{k}`: identical-input cells {d['same_input_changed']}/{d['same_input_n']} changed (b/c {d['b_same']}/{d['c_same']}); "
          f"different-input cells {d['diff_input_changed']}/{d['diff_input_n']} changed (b/c {d['b_diff']}/{d['c_diff']}).")
    a("")
    a("## 3. Cost and tokens (OpenRouter, 2026-12-25)")
    a("")
    a("| stage | calls | tokens in | tokens out | cost USD |")
    a("|---|---:|---:|---:|---:|")
    for k in ("stage_a", "stage_b_gpt4o", "stage_b_gemini", "total"):
        v = res["cost_and_tokens"][k]
        a(f"| {k} | {v.get('calls', '')} | {v['tokens_in']} | {v['tokens_out']} | {v['cost_usd']:.4f} |")
    a("")
    a("## 4. Honest scope notes")
    a("")
    a("- Stage A shows the model only the four non-oracle registry fields (case_name, court, decision_date, holding); "
      "no validity_status, treatment_note, verification, graph edge, interval, query-state or passage label is exposed. "
      "The extractor may rely on its parametric legal knowledge, which is part of the extractor's capability, not an oracle-field leak.")
    a("- The 49-authority registry is a subgraph: several oracle narrowed/cautionary statuses (e.g., t_doe_github_2024, "
      "t_hathitrust_2014, d_moffatt_2024) have no edge inside the released 12-edge subgraph, so a subgraph-only extractor "
      "cannot reproduce them; this is a property of the available inputs and is reported, not hidden.")
    a("- Edge F1 is measured against only 12 edges (Wilson intervals are very wide). All Stage B claims inherit the 100-pair / "
      "27-dispute design's MDE of 9-18 points; E1 tests equivalence within +/-0.08, not a zero effect.")
    a("- No human annotation, citation, or number was fabricated; every figure above is computed from the stored outputs.")
    return "\n".join(L) + "\n"


def make_figure(res: dict) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.0, 1.35]})
    sa = res["stage_a"]
    conf = sa["status_accuracy"]["confusion_oracle_rows_extracted_cols"]
    mat = np.array([[conf[o][e] for e in STATUSES] for o in STATUSES], dtype=float)
    im = ax1.imshow(mat, cmap="Blues")
    ax1.set_xticks(range(4)); ax1.set_xticklabels(STATUSES, rotation=30, ha="right")
    ax1.set_yticks(range(4)); ax1.set_yticklabels(STATUSES)
    ax1.set_xlabel("extracted status"); ax1.set_ylabel("oracle status")
    for i in range(4):
        for j in range(4):
            ax1.text(j, i, int(mat[i, j]), ha="center", va="center",
                     color="white" if mat[i, j] > mat.max() * 0.6 else "black", fontsize=9)
    ax1.set_title(f"Stage A: status confusion (acc {sa['status_accuracy']['accuracy']:.2f})")
    plt.colorbar(im, ax=ax1, fraction=0.046, pad=0.04)

    rows = []
    wanted = ("E1_ext_matched_vs_nogate_gpt4o_pooled", "oracle_matched_vs_nogate_gpt4o_s0",
              "H2_ext_minus_oracle_matched_gpt4o_s0", "ext_gate_only_vs_nogate_gpt4o_pooled",
              "ext_full_vs_nogate_gpt4o_pooled", "ext_matched_vs_nogate_gemini_pooled")
    labels = {
        "E1_ext_matched_vs_nogate_gpt4o_pooled": "Extracted matched vs no gate (E1)",
        "oracle_matched_vs_nogate_gpt4o_s0": "Oracle matched vs no gate (s0)",
        "H2_ext_minus_oracle_matched_gpt4o_s0": "Extracted - oracle matched (H2)",
        "ext_gate_only_vs_nogate_gpt4o_pooled": "Extracted gate-only prompt vs no gate",
        "ext_full_vs_nogate_gpt4o_pooled": "Extracted Full vs no gate",
        "ext_matched_vs_nogate_gemini_pooled": "Gemini: extracted matched vs no gate",
    }
    for ct in res["contrasts"]:
        if ct["id"] in wanted:
            rows.append(ct)
    ys = np.arange(len(rows))
    vals = [ct["d_f1"] for ct in rows]
    lo = [ct["d_f1"] - ct["cluster_95ci"][0] for ct in rows]
    hi = [ct["cluster_95ci"][1] - ct["d_f1"] for ct in rows]
    ax2.errorbar(vals, ys, xerr=[lo, hi], fmt="o", color="#1f4e79", capsize=3)
    ax2.axvline(0, color="gray", lw=1)
    ax2.axvspan(-0.08, 0.08, color="green", alpha=0.08)
    ax2.set_yticks(ys); ax2.set_yticklabels([labels.get(ct["id"], ct["id"]) for ct in rows], fontsize=8)
    ax2.invert_yaxis()
    ax2.set_xlabel("dF1 (dispute-cluster 95% CI); green band = +/-0.08")
    ax2.set_title("Stage B contrasts")
    fig.tight_layout()
    fig.savefig(EXT / "extracted_status_figure.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
