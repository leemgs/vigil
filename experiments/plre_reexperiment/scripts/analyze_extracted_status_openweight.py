#!/usr/bin/env python3
"""Open-weight extracted-status analysis: Stage A layer fidelity + extracted-status end-to-end.

Pre-registration: experiments/plre_reexperiment/extracted_status_protocol_openweight.md
All statistics are the frozen definitions of the initial protocol (imported from analyze_extracted_status):
dispute-cluster bootstrap (27 disputes, 10,000 resamples, seed 20261224), TOST at
delta = 0.08 (90% CI inside +/-0.08 = PASS), exact pair McNemar, dispute sign-flip,
H2 one-sided 95% upper bound = 95th percentile of the cluster bootstrap distribution.

Open-weight layout:
  outputs/extracted_status/edge_extractions.jsonl                  Stage A, Qwen2.5-7B-Instruct 4-bit
  data/plre_test_100.extracted_status.jsonl                         derived statuses (new data file)
  outputs/extracted_status/openweight/qwen2.5-7b-instruct/preds_*.jsonl   Stage B extracted (seeds 0-1)
  outputs/extracted_status/openweight/mistral-7b-instruct-v0.3/preds_*.jsonl  replication (seeds 0-1)
  outputs/openweight/qwen2.5-7b-instruct/preds_*.jsonl              stored ORACLE open-weight runs (seeds 0-4)
  outputs/openweight/mistral-7b-instruct-v0.3/preds_*.jsonl         stored ORACLE open-weight runs (seeds 0-4)

vigil_no_gate is status-invariant (no passage is dropped and no label is shown), so the
stored oracle no-gate predictions are the B condition (same convention as the initial protocol).

Usage (from experiments/plre_reexperiment/):
  python scripts/analyze_extracted_status_openweight.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

import analyze_dispute_clustered as adc
import analyze_extracted_status as a1
import analyze_inference as ai
import compute_metrics as cm

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
OUT = HERE / "outputs"
EXT = OUT / "extracted_status"
OW = EXT / "openweight"
QWEN = "qwen2.5-7b-instruct"
MISTRAL = "mistral-7b-instruct-v0.3"
STATUSES = ("open", "narrowed", "cautionary", "closed")


def load_preds(path: Path) -> dict[str, dict]:
    return a1.load_preds(path)


def build_strata() -> tuple[dict, dict, dict]:
    """Returns (extracted_strata, oracle_strata, five_seed_oracle_summary)."""
    ext_strata: dict = {}
    orc_strata: dict = {}
    for fam, slug, systems in (
        ("qwen", QWEN, ("gate_only_matched", "gate_only", "vigil_full")),
        ("mistral", MISTRAL, ("gate_only_matched", "vigil_full")),
    ):
        for seed in (0, 1):
            g = {}
            for c in systems:
                p = OW / slug / f"preds_{c}_seed{seed}.jsonl"
                if p.exists():
                    g[c] = load_preds(p)
            # vigil_no_gate is status-invariant: the stored oracle run is the B condition
            p = OUT / "openweight" / slug / f"preds_vigil_no_gate_seed{seed}.jsonl"
            if p.exists():
                g["vigil_no_gate"] = load_preds(p)
            if g:
                ext_strata[f"ext_{fam}_s{seed}"] = g
            o = {}
            for c in ("gate_only_matched", "gate_only", "vigil_full", "vigil_no_gate"):
                p = OUT / "openweight" / slug / f"preds_{c}_seed{seed}.jsonl"
                if p.exists():
                    o[c] = load_preds(p)
            if o:
                orc_strata[f"orc_{fam}_s{seed}"] = o
    # 5-seed oracle means for context (read from the stored summaries)
    five = {}
    for fam, slug in (("qwen", QWEN), ("mistral", MISTRAL)):
        txt = OUT / "openweight" / slug / "metrics_multiseed.txt"
        if txt.exists():
            five[fam] = txt.read_text(encoding="utf-8")
    return ext_strata, orc_strata, five


def paired_condition_scores(strata: dict, systems, closed_ids, pool_seeds=(0, 1)):
    out = {}
    for fam_keys in strata:
        pass
    return out


def main() -> None:
    OW.mkdir(parents=True, exist_ok=True)
    data = a1.load_jsonl(DATA / "plre_test_100.confirmed.jsonl")
    pairs = {r["pair_id"]: r for r in data}
    ext_data = a1.load_jsonl(DATA / "plre_test_100.extracted_status.jsonl")
    ext_pairs = {r["pair_id"]: r for r in ext_data}
    closed_oracle = cm.closed_ids_by_pair(data)
    closed_extracted = cm.closed_ids_by_pair(ext_data)

    # ---------- Stage A (same frozen evaluation as the initial protocol) ----------
    sa = a1.stage_a()
    run_meta_path = EXT / "edge_extraction_run_meta.json"
    run_meta = json.loads(run_meta_path.read_text(encoding="utf-8")) if run_meta_path.exists() else {}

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

    ext_strata, orc_strata, five_seed_txt = build_strata()

    cond_scores = {"extracted_qwen": {}, "oracle_qwen": {}, "extracted_mistral": {}, "oracle_mistral": {}}
    for fam, strata in (("qwen", ext_strata), ("mistral", ext_strata)):
        for seed in (0, 1):
            st = strata.get(f"ext_{fam}_s{seed}", {})
            for c in ("gate_only_matched", "gate_only", "vigil_full", "vigil_no_gate"):
                if c in st:
                    cond_scores[f"extracted_{fam}"][f"{c}_s{seed}"] = a1.condition_scores(
                        list(st[c].values()), closed_extracted)
    for fam, strata in (("qwen", orc_strata), ("mistral", orc_strata)):
        for seed in (0, 1):
            st = strata.get(f"orc_{fam}_s{seed}", {})
            for c in ("gate_only_matched", "gate_only", "vigil_full", "vigil_no_gate"):
                if c in st:
                    cond_scores[f"oracle_{fam}"][f"{c}_s{seed}"] = a1.condition_scores(
                        list(st[c].values()), closed_oracle)
    # pooled seeds 0-1 condition scores (extracted and oracle)
    for bucket, strata, prefix in (
        ("extracted_qwen", ext_strata, "ext_qwen"), ("extracted_mistral", ext_strata, "ext_mistral"),
        ("oracle_qwen", orc_strata, "orc_qwen"), ("oracle_mistral", orc_strata, "orc_mistral"),
    ):
        closed = closed_extracted if bucket.startswith("extracted") else closed_oracle
        for c in ("gate_only_matched", "gate_only", "vigil_full", "vigil_no_gate"):
            rows = []
            for seed in (0, 1):
                st = strata.get(f"{prefix}_s{seed}", {})
                if c in st:
                    rows.extend(st[c].values())
            if rows:
                cond_scores[bucket][f"{c}_pooled"] = a1.condition_scores(rows, closed)

    contrasts: list[dict] = []

    def add_contrast(cid, label, state, blobs, spec):
        res = a1.contrast(blobs, pairs)
        res.update({"id": cid, "label": label, "state": state, "spec": spec})
        contrasts.append(res)
        return res

    # E1 primary: extracted Qwen gate_only_matched vs no gate, seeds 0-1 pooled
    e1_blobs = adc.blobs_for(ext_strata, "gate_only_matched", "vigil_no_gate", ("ext_qwen_s0", "ext_qwen_s1"))
    e1 = add_contrast("E1_ext_matched_vs_nogate_qwen_pooled",
                      "E1: extracted gate-only matched vs no gate (Qwen2.5-7B, seeds 0-1 pooled)",
                      "confirmatory", e1_blobs, "extracted Qwen2.5-7B s0-s1")
    for seed in (0, 1):
        add_contrast(f"E1_ext_matched_vs_nogate_qwen_s{seed}",
                     f"Extracted gate-only matched vs no gate (Qwen2.5-7B seed {seed}; 100 pairs)",
                     "exploratory",
                     adc.blobs_for(ext_strata, "gate_only_matched", "vigil_no_gate", (f"ext_qwen_s{seed}",)),
                     f"extracted Qwen seed {seed}")

    # H2: extracted vs oracle gate_only_matched (Qwen), seed 0 primary, seed 1 + pooled secondary
    h2_rows = {}
    for seed in (0, 1):
        em = ext_strata[f"ext_qwen_s{seed}"].get("gate_only_matched", {})
        om = orc_strata[f"orc_qwen_s{seed}"].get("gate_only_matched", {})
        if em and om:
            h2_rows[seed] = add_contrast(
                f"H2_ext_minus_oracle_matched_qwen_s{seed}",
                f"H2: extracted minus oracle gate-only matched (Qwen2.5-7B seed {seed}, 100 pairs)",
                "confirmatory" if seed == 0 else "exploratory",
                a1.paired_blob(f"h2_qwen_s{seed}", em, om),
                f"extracted vs oracle Qwen seed {seed}")
    # pooled H2 across seeds 0-1 (paired per seed via two blobs)
    blobs_h2_pool = []
    for seed in (0, 1):
        em = ext_strata[f"ext_qwen_s{seed}"].get("gate_only_matched", {})
        om = orc_strata[f"orc_qwen_s{seed}"].get("gate_only_matched", {})
        if em and om:
            blobs_h2_pool.extend(a1.paired_blob(f"h2_qwen_s{seed}", em, om))
    if blobs_h2_pool:
        add_contrast("H2_ext_minus_oracle_matched_qwen_pooled",
                     "H2 (pooled): extracted minus oracle gate-only matched (Qwen2.5-7B seeds 0-1)",
                     "exploratory", blobs_h2_pool, "extracted vs oracle Qwen s0-s1")
    h2_primary = h2_rows.get(0)

    # Oracle Qwen matched vs no gate (seeds 0-1 pooled and per seed)
    add_contrast("oracle_matched_vs_nogate_qwen_pooled",
                 "Oracle gate-only matched vs no gate (Qwen2.5-7B, seeds 0-1 pooled)",
                 "comparison", adc.blobs_for(orc_strata, "gate_only_matched", "vigil_no_gate", ("orc_qwen_s0", "orc_qwen_s1")),
                 "oracle Qwen s0-s1")
    for seed in (0, 1):
        add_contrast(f"oracle_matched_vs_nogate_qwen_s{seed}",
                     f"Oracle gate-only matched vs no gate (Qwen2.5-7B seed {seed}; 100 pairs)",
                     "comparison", adc.blobs_for(orc_strata, "gate_only_matched", "vigil_no_gate", (f"orc_qwen_s{seed}",)),
                     f"oracle Qwen seed {seed}")

    # Exploratory extracted Qwen
    add_contrast("ext_gate_only_vs_nogate_qwen_pooled",
                 "Extracted gate-only (announced prompt) vs no gate (Qwen2.5-7B s0-s1 pooled)",
                 "exploratory", adc.blobs_for(ext_strata, "gate_only", "vigil_no_gate", ("ext_qwen_s0", "ext_qwen_s1")),
                 "extracted Qwen s0-s1")
    add_contrast("ext_full_vs_nogate_qwen_pooled",
                 "Extracted VIGIL Full vs no gate (Qwen2.5-7B s0-s1 pooled)",
                 "exploratory", adc.blobs_for(ext_strata, "vigil_full", "vigil_no_gate", ("ext_qwen_s0", "ext_qwen_s1")),
                 "extracted Qwen s0-s1")
    add_contrast("ext_full_vs_gate_only_qwen_pooled",
                 "Extracted label display: VIGIL Full vs gate only (Qwen2.5-7B s0-s1 pooled)",
                 "exploratory", adc.blobs_for(ext_strata, "vigil_full", "gate_only", ("ext_qwen_s0", "ext_qwen_s1")),
                 "extracted Qwen s0-s1")
    # Oracle exploratory Qwen
    add_contrast("oracle_gate_only_vs_nogate_qwen_pooled",
                 "Oracle gate-only (announced prompt) vs no gate (Qwen2.5-7B s0-s1 pooled)",
                 "comparison", adc.blobs_for(orc_strata, "gate_only", "vigil_no_gate", ("orc_qwen_s0", "orc_qwen_s1")),
                 "oracle Qwen s0-s1")
    add_contrast("oracle_full_vs_nogate_qwen_pooled",
                 "Oracle VIGIL Full vs no gate (Qwen2.5-7B s0-s1 pooled)",
                 "comparison", adc.blobs_for(orc_strata, "vigil_full", "vigil_no_gate", ("orc_qwen_s0", "orc_qwen_s1")),
                 "oracle Qwen s0-s1")
    add_contrast("oracle_full_vs_gate_only_qwen_pooled",
                 "Oracle label display: VIGIL Full vs gate only (Qwen2.5-7B s0-s1 pooled)",
                 "comparison", adc.blobs_for(orc_strata, "vigil_full", "gate_only", ("orc_qwen_s0", "orc_qwen_s1")),
                 "oracle Qwen s0-s1")

    # Mistral replication (extracted) + oracle counterparts
    add_contrast("ext_matched_vs_nogate_mistral_pooled",
                 "Extracted gate-only matched vs no gate (Mistral-7B-v0.3 s0-s1 pooled)",
                 "exploratory", adc.blobs_for(ext_strata, "gate_only_matched", "vigil_no_gate", ("ext_mistral_s0", "ext_mistral_s1")),
                 "extracted Mistral s0-s1")
    add_contrast("ext_full_vs_nogate_mistral_pooled",
                 "Extracted VIGIL Full vs no gate (Mistral-7B-v0.3 s0-s1 pooled)",
                 "exploratory", adc.blobs_for(ext_strata, "vigil_full", "vigil_no_gate", ("ext_mistral_s0", "ext_mistral_s1")),
                 "extracted Mistral s0-s1")
    for seed in (0, 1):
        em = ext_strata.get(f"ext_mistral_s{seed}", {}).get("gate_only_matched", {})
        om = orc_strata.get(f"orc_mistral_s{seed}", {}).get("gate_only_matched", {})
        if em and om:
            add_contrast(f"H2_ext_minus_oracle_matched_mistral_s{seed}",
                         f"Mistral: extracted minus oracle gate-only matched (seed {seed}, 100 pairs)",
                         "exploratory", a1.paired_blob(f"h2_mistral_s{seed}", em, om),
                         f"extracted vs oracle Mistral seed {seed}")
    add_contrast("oracle_matched_vs_nogate_mistral_pooled",
                 "Oracle gate-only matched vs no gate (Mistral-7B-v0.3 s0-s1 pooled)",
                 "comparison", adc.blobs_for(orc_strata, "gate_only_matched", "vigil_no_gate", ("orc_mistral_s0", "orc_mistral_s1")),
                 "oracle Mistral s0-s1")
    add_contrast("oracle_full_vs_nogate_mistral_pooled",
                 "Oracle VIGIL Full vs no gate (Mistral-7B-v0.3 s0-s1 pooled)",
                 "comparison", adc.blobs_for(orc_strata, "vigil_full", "vigil_no_gate", ("orc_mistral_s0", "orc_mistral_s1")),
                 "oracle Mistral s0-s1")

    # Input-change decomposition for E1 (extracted Qwen matched vs no gate)
    def change_decomp(blobs, cid):
        d = {"id": cid, "same_input_n": 0, "same_input_changed": 0, "diff_input_n": 0, "diff_input_changed": 0,
             "b_same": 0, "c_same": 0, "b_diff": 0, "c_diff": 0}
        for sid, ra, rb, ids in blobs:
            for pid in ids:
                a, b = ra[pid], rb[pid]
                sa = set(str(x) for x in a.get("shown_doc_ids") or [])
                sb = set(str(x) for x in b.get("shown_doc_ids") or [])
                changed = (a["pred"] == "YES") != (b["pred"] == "YES")
                if sa != sb:
                    d["diff_input_n"] += 1
                    if changed:
                        d["diff_input_changed"] += 1
                        d["b_diff" if a["pred"] == "YES" else "c_diff"] += 1
                else:
                    d["same_input_n"] += 1
                    if changed:
                        d["same_input_changed"] += 1
                        d["b_same" if a["pred"] == "YES" else "c_same"] += 1
        return d

    e1_decomp = change_decomp(e1_blobs, "E1_ext_matched_vs_nogate_qwen_pooled")
    orc_m_blobs = adc.blobs_for(orc_strata, "gate_only_matched", "vigil_no_gate", ("orc_qwen_s0", "orc_qwen_s1"))
    orc_decomp = change_decomp(orc_m_blobs, "oracle_matched_vs_nogate_qwen_pooled")

    # Token accounting (open-weight: cost_usd = 0)
    rec_ext = a1.load_jsonl(EXT / "edge_extractions.jsonl")
    tokens = {"stage_a": {"calls": len(rec_ext),
                          "tokens_in": sum(int(r.get("tokens_in") or 0) for r in rec_ext),
                          "tokens_out": sum(int(r.get("tokens_out") or 0) for r in rec_ext),
                          "cost_usd": 0.0}}
    for bucket, files in (
        ("stage_b_qwen", [OW / QWEN / f"preds_{c}_seed{s}.jsonl" for c in ("gate_only_matched", "gate_only", "vigil_full") for s in (0, 1)]),
        ("stage_b_mistral", [OW / MISTRAL / f"preds_{c}_seed{s}.jsonl" for c in ("gate_only_matched", "vigil_full") for s in (0, 1)]),
    ):
        rows = []
        for p in files:
            if p.exists():
                rows.extend(a1.load_jsonl(p))
        tokens[bucket] = {"calls": len(rows),
                          "tokens_in": sum(int(r.get("tokens_in") or 0) for r in rows),
                          "tokens_out": sum(int(r.get("tokens_out") or 0) for r in rows),
                          "cost_usd": 0.0}
    tokens["total"] = {"tokens_in": sum(v["tokens_in"] for v in tokens.values()),
                       "tokens_out": sum(v["tokens_out"] for v in tokens.values()),
                       "cost_usd": 0.0}
    run_info = {}
    for fname in ("run_info.json", "run_timing.json"):
        p = OW / fname
        if p.exists():
            run_info[fname] = json.loads(p.read_text(encoding="utf-8"))

    result = {
        "analysis": "extracted_status_openweight",
        "protocol": "experiments/plre_reexperiment/extracted_status_protocol_openweight.md",
        "model": run_meta.get("model_requested"),
        "model_commit": run_meta.get("model_commit"),
        "provider": "free open-weight (Kaggle T4 x2, $0; no paid API)",
        "stage_a": sa,
        "stage_a_run_meta": run_meta,
        "gate_mechanism": mech,
        "condition_scores": cond_scores,
        "contrasts": contrasts,
        "input_change_decomposition": {"e1_extracted_matched_vs_nogate_qwen": e1_decomp,
                                       "oracle_matched_vs_nogate_qwen": orc_decomp},
        "cost_and_tokens": tokens,
        "run_info": run_info,
        "confirmatory": {
            "E1": {k: e1[k] for k in ("d_f1", "cluster_95ci", "cluster_90ci", "tost_p_at_0.08",
                                      "tost_pass_0.08", "min_supported_margin", "signflip_p",
                                      "d_informative", "p_mcnemar", "b", "c", "fixed", "broken",
                                      "decision", "n", "cluster_boot_sd")},
            "H2": {k: h2_primary[k] for k in ("d_f1", "cluster_95ci", "cluster_90ci", "upper95_onepoint",
                                              "lower95_onepoint", "h2_pass_upper_le_0", "n", "b", "c",
                                              "fixed", "broken", "p_mcnemar", "signflip_p", "d_informative")} if h2_primary else None,
            "H3_status_accuracy": sa["status_accuracy"]["accuracy"],
            "H3_status_accuracy_wilson95": sa["status_accuracy"]["accuracy_wilson95"],
            "H3_verdict": sa["h3_verdict"],
        },
    }
    (OW / "extracted_status_summary.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    csv_rows = []

    def add_csv(section, key, metric, value, ci_low="", ci_high="", n="", note=""):
        csv_rows.append({"section": section, "key": key, "metric": metric, "value": value,
                         "ci_low": ci_low, "ci_high": ci_high, "n": n, "note": note})

    for k in ("kind_consistent", "pair_match", "exact_relation"):
        m = sa["edge_metrics_all"][k]
        add_csv("stage_a_edge", "all_12_gold", f"{k}_precision", round(m["precision"], 6),
                m["precision_wilson95"][0], m["precision_wilson95"][1], m["tp"] + m["fp"])
        add_csv("stage_a_edge", "all_12_gold", f"{k}_recall", round(m["recall"], 6),
                m["recall_wilson95"][0], m["recall_wilson95"][1], m["tp"] + m["fn"])
        add_csv("stage_a_edge", "all_12_gold", f"{k}_f1", round(m["f1"], 6), n=m["tp"])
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
            for met in ("f1", "precision", "recall", "stale_pair", "stale_cite"):
                add_csv("condition_scores", f"{bucket}:{key}", met, round(m[met], 6), n=m["n"])
    for c in contrasts:
        add_csv("contrasts", c["id"], "d_f1", round(c["d_f1"], 6),
                round(c["cluster_95ci"][0], 6), round(c["cluster_95ci"][1], 6), c["n"], c["decision"])
        add_csv("contrasts", c["id"], "cluster_90ci_low", round(c["cluster_90ci"][0], 6), n=c["n"])
        add_csv("contrasts", c["id"], "cluster_90ci_high", round(c["cluster_90ci"][1], 6), n=c["n"])
        add_csv("contrasts", c["id"], "tost_p_at_0.08", round(c["tost_p_at_0.08"], 6), n=c["n"])
        add_csv("contrasts", c["id"], "min_supported_margin", round(c["min_supported_margin"], 6), n=c["n"])
        add_csv("contrasts", c["id"], "pair_mcnemar_p", round(c["p_mcnemar"], 6), n=c["n"])
        add_csv("contrasts", c["id"], "signflip_p", round(c["signflip_p"], 6), n=c["d_informative"])
    with (OW / "extracted_status_summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["section", "key", "metric", "value", "ci_low", "ci_high", "n", "note"])
        w.writeheader()
        for r in csv_rows:
            w.writerow(r)

    md = render_md(result, five_seed_txt)
    (OW / "extracted_status_summary.md").write_text(md, encoding="utf-8")
    try:
        make_figure(result)
    except Exception as exc:  # noqa: BLE001
        print(f"figure skipped: {exc}")

    print(f"wrote {OW / 'extracted_status_summary.md'}")
    print(f"E1: dF1={e1['d_f1']:+.4f} 95%CI=[{e1['cluster_95ci'][0]:+.4f},{e1['cluster_95ci'][1]:+.4f}] "
          f"90%CI=[{e1['cluster_90ci'][0]:+.4f},{e1['cluster_90ci'][1]:+.4f}] TOST p={e1['tost_p_at_0.08']:.4f} "
          f"-> {e1['decision']}")
    if h2_primary:
        print(f"H2: dF1={h2_primary['d_f1']:+.4f} upper95={h2_primary['upper95_onepoint']:+.4f} "
              f"pass={h2_primary['h2_pass_upper_le_0']}")
    print(f"H3: status accuracy={sa['status_accuracy']['accuracy']:.3f} "
          f"[{sa['status_accuracy']['accuracy_wilson95'][0]:.3f},{sa['status_accuracy']['accuracy_wilson95'][1]:.3f}] "
          f"-> {sa['h3_verdict']}")


def render_md(res: dict, five_seed_txt: dict) -> str:
    sa = res["stage_a"]
    L: list[str] = []
    a = L.append
    a("# Open-weight extracted-status end-to-end test (VIGIL, #403)")
    a("")
    a("Pre-registered protocol: `experiments/plre_reexperiment/extracted_status_protocol_openweight.md` "
      "(the initial registered protocol `extracted_status_protocol.md` specified a paid GPT-4o/Gemini path via OpenRouter; "
      "that path was blocked at authentication, and the open-weight protocol above is the one executed). "
      "**All results below are open-weight (non-commercial, Kaggle T4×2) — not GPT-4o and not Gemini.**")
    a("")
    meta = res.get("stage_a_run_meta") or {}
    a(f"- Stage A model: `{meta.get('model_requested')}` (4-bit NF4, greedy T=0, seed 0; commit `{meta.get('model_commit')}`); "
      f"1,170 calls; {meta.get('elapsed_seconds_total', 'n/a')} s total.")
    a("- Stage B: Qwen2.5-7B-Instruct, T=0.2, seeds 0-1 (`gate_only_matched`, `gate_only`, `vigil_full`); "
      "Mistral-7B-Instruct-v0.3, T=0.2, seeds 0-1 (`gate_only_matched`, `vigil_full`). "
      "Oracle comparison rows are the stored 5-seed open-weight runs on `plre_test_100.confirmed.jsonl`.")
    a("- No oracle field was shown to the extractor; no paid API call was made (spend $0).")
    a("")
    c = res["confirmatory"]
    e1 = c["E1"]
    h2 = c["H2"]
    a("## 0. Pre-registered verdicts")
    a("")
    a(f"- **E1 (H1, confirmatory)** — extracted `gate_only_matched` vs `vigil_no_gate` (Qwen2.5-7B s0-s1 pooled): "
      f"dF1 = {e1['d_f1']:+.4f}, dispute-cluster 95% CI [{e1['cluster_95ci'][0]:+.4f}, {e1['cluster_95ci'][1]:+.4f}], "
      f"90% CI [{e1['cluster_90ci'][0]:+.4f}, {e1['cluster_90ci'][1]:+.4f}], TOST p(delta=0.08) = {e1['tost_p_at_0.08']:.4f}, "
      f"smallest supported margin = {e1['min_supported_margin']:.4f}, sign-flip p = {e1['signflip_p']:.4f} (D={e1['d_informative']}), "
      f"pair McNemar p = {e1['p_mcnemar']:.4f} (b/c = {e1['b']}/{e1['c']}; fixed/broken {e1['fixed']}/{e1['broken']}). "
      f"**Decision: {e1['decision']}.**")
    if h2:
        a(f"- **H2 (upper-bound consistency)** — extracted minus oracle `gate_only_matched` (Qwen2.5-7B seed 0, 100 pairs): "
          f"dF1 = {h2['d_f1']:+.4f}, dispute-cluster 95% CI [{h2['cluster_95ci'][0]:+.4f}, {h2['cluster_95ci'][1]:+.4f}], "
          f"one-sided 95% upper bound = {h2['upper95_onepoint']:+.4f}; **{'PASS' if h2['h2_pass_upper_le_0'] else 'FAIL'}** "
          f"(criterion: upper bound <= 0).")
    a(f"- **H3 (layer fidelity, descriptive)** — 243 passage-instance point-in-time status accuracy = "
      f"{sa['status_accuracy']['accuracy']:.3f} (95% Wilson [{sa['status_accuracy']['accuracy_wilson95'][0]:.3f}, "
      f"{sa['status_accuracy']['accuracy_wilson95'][1]:.3f}]; {sa['status_accuracy']['n_match']}/{sa['status_accuracy']['n']}); "
      f"edge kind-consistent F1 = {sa['edge_metrics_all']['kind_consistent']['f1']:.3f} against the 12 released edges. "
      f"Verdict: {sa['h3_verdict']}.")
    a("")
    a("## 1. Stage A — extracted treatment layer (open-weight Qwen2.5-7B-Instruct 4-bit)")
    a("")
    a(f"- Calls: {sa['n_extraction_records']} / 1,170 candidate ordered pairs; parse failures: {sa['n_parse_failed']}; "
      f"predicted negative-treatment edges: {sa['n_predicted_negative_edges']}.")
    a(f"- Relation counts: {json.dumps(sa['relation_counts'])}.")
    a("")
    a("### Table A1 — gold-edge detection (12 released edges: 9 closing + 3 weakening)")
    a("")
    a("| gold set | match level | TP | FP | FN | P | R | F1 | recall 95% Wilson |")
    a("|---|---|---:|---:|---:|---:|---:|---:|---|")
    for key in ("kind_consistent", "pair_match", "exact_relation"):
        v = sa["edge_metrics_all"][key]
        a(f"| all 12 | {key} (primary={'yes' if key == 'kind_consistent' else 'no'}) | {v['tp']} | {v['fp']} | {v['fn']} | "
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
        a(f"Predicted negative edges not in the 12-edge gold subgraph: n={len(sa['extra_predicted_edges'])} "
          "(first 15 shown; full list in `extracted_status_summary.json`).")
        a("")
        for u, v, rel, ad, q in sa["extra_predicted_edges"][:15]:
            a(f"- `{u} -> {v}` ({rel}, action_date={ad or '-'}): {q[:100]}")
        a("")
    acc = sa["status_accuracy"]
    a("### Table A2 — 243 passage instances: extracted status vs oracle passage status")
    a("")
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
    q = sa["query_state_cells"]
    a("### Table A3 — 1,274 query-state cells (descriptive)")
    a("")
    a(f"- 4-class agreement: {q['match_4class']}/{q['n']} = {q['accuracy_4class']:.3f} "
      f"[{q['accuracy_4class_wilson95'][0]:.3f}, {q['accuracy_4class_wilson95'][1]:.3f}].")
    a(f"- closed binary agreement vs oracle `closed_at_tq`: {q['match_closed_binary']}/{q['n']} = {q['accuracy_closed_binary']:.3f} "
      f"[{q['accuracy_closed_binary_wilson95'][0]:.3f}, {q['accuracy_closed_binary_wilson95'][1]:.3f}].")
    af = q["authority_final_status"]
    a(f"- authority registry status at {af['query_date']}: {af['match']}/{af['n']} = {af['accuracy']:.3f} "
      f"[{af['wilson95'][0]:.3f}, {af['wilson95'][1]:.3f}].")
    mech = res["gate_mechanism"]
    p2 = mech["passage_2x2"]
    a("")
    a(f"Gate mechanism: same dropped set {mech['same_dropped_set']}/100 pairs; extracted drops more "
      f"{mech['extracted_drops_more']}; extracted drops fewer {mech['extracted_drops_fewer']}. Passage 2x2: "
      f"both closed {p2['both_closed']}, oracle-closed/extracted-open {p2['oracle_closed_ext_open']}, "
      f"oracle-open/extracted-closed {p2['oracle_open_ext_closed']}, both open {p2['both_open']}.")
    a("")
    a("## 2. Stage B — end-to-end condition scores (open-weight)")
    a("")
    a("### Table B1 — Qwen2.5-7B-Instruct (`Qwen/Qwen2.5-7B-Instruct`, 4-bit, T=0.2)")
    a("")
    a("| data layer | condition | seeds | n | P | R | F1 | stale pair | stale cite |")
    a("|---|---|---|---:|---:|---:|---:|---:|---:|")
    cs = res["condition_scores"]
    for bucket, label in (("oracle_qwen", "oracle"), ("extracted_qwen", "extracted")):
        for key in sorted(cs[bucket]):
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
    for ct in res["contrasts"]:
        extras = []
        if ct["id"].startswith("H2_"):
            extras.append(f"one-sided 95% upper bound {ct['upper95_onepoint']:+.4f} -> "
                          f"{'PASS' if ct['h2_pass_upper_le_0'] else 'FAIL'} (<= 0)")
        a(f"- `{ct['id']}` [{ct['state']}]: {ct['decision']}" + ("; " + "; ".join(extras) if extras else ""))
    a("")
    a("### Table B3 — Mistral-7B-Instruct-v0.3 (`mistralai/Mistral-7B-Instruct-v0.3`, 4-bit, T=0.2)")
    a("")
    a("| data layer | condition | seeds | n | P | R | F1 | stale pair |")
    a("|---|---|---|---:|---:|---:|---:|---:|")
    for bucket, label in (("oracle_mistral", "oracle"), ("extracted_mistral", "extracted")):
        for key in sorted(cs[bucket]):
            m = cs[bucket][key]
            a(f"| {label} | {key.rsplit('_', 1)[0]} | {key.rsplit('_', 1)[1]} | {m['n']} | {m['precision']:.3f} | "
              f"{m['recall']:.3f} | {m['f1']:.3f} | {m['stale_pair']:.2f} |")
    a("")
    a("### Table B4 — input-change decomposition (Qwen, seeds 0-1 pooled)")
    a("")
    for k, d in res["input_change_decomposition"].items():
        a(f"- `{k}`: identical-input cells {d['same_input_changed']}/{d['same_input_n']} changed (b/c {d['b_same']}/{d['c_same']}); "
          f"different-input cells {d['diff_input_changed']}/{d['diff_input_n']} changed (b/c {d['b_diff']}/{d['c_diff']}).")
    a("")
    a("## 3. Compute and tokens ($0 open-weight)")
    a("")
    a("| stage | calls | tokens in | tokens out | cost USD |")
    a("|---|---:|---:|---:|---:|")
    for k in ("stage_a", "stage_b_qwen", "stage_b_mistral", "total"):
        v = res["cost_and_tokens"][k]
        a(f"| {k} | {v.get('calls', '')} | {v['tokens_in']} | {v['tokens_out']} | {v['cost_usd']:.4f} |")
    a("")
    if res.get("run_info"):
        a("Run info: `" + json.dumps(res["run_info"], ensure_ascii=False)[:900] + "`")
        a("")
    if five_seed_txt:
        a("### Stored oracle 5-seed open-weight summaries (context)")
        a("")
        for fam, txt in five_seed_txt.items():
            a(f"- {fam}: " + " / ".join(line.strip() for line in txt.splitlines()[:8] if line.strip())[:700])
        a("")
    a("## 4. Honest scope notes")
    a("")
    a("- This is an **open-weight (non-commercial) extracted-status end-to-end evaluation**, not GPT-4o and not Gemini. "
      "The paid-API path of the initial protocol was blocked (OpenRouter key was a management key returning HTTP 401 on inference; no paid call was executed).")
    a("- Stage A shows only the four non-oracle fields (case_name, court, decision_date, holding); the open-weight model "
      "may rely on parametric legal knowledge, which is the extractor's capability, not an oracle-field leak.")
    a("- The 49-authority registry is a subgraph: several oracle narrowed/cautionary statuses have no edge inside the "
      "released 12-edge subgraph, so a subgraph-only extractor cannot reproduce them. Edge F1 is over 12 gold edges "
      "(wide Wilson intervals). The 100-pair / 27-dispute design keeps its 9-18 point MDE; E1 tests equivalence within "
      "+/-0.08, not a zero effect.")
    a("- No human annotation, citation, or number was fabricated; every figure is computed from stored outputs and "
      "reproduced by `scripts/analyze_extracted_status_openweight.py`.")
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
    ax1.set_title(f"Stage A (Qwen): status confusion (acc {sa['status_accuracy']['accuracy']:.2f})")
    plt.colorbar(im, ax=ax1, fraction=0.046, pad=0.04)

    wanted = ("E1_ext_matched_vs_nogate_qwen_pooled", "oracle_matched_vs_nogate_qwen_pooled",
              "H2_ext_minus_oracle_matched_qwen_s0", "ext_gate_only_vs_nogate_qwen_pooled",
              "ext_full_vs_nogate_qwen_pooled", "ext_matched_vs_nogate_mistral_pooled")
    labels = {
        "E1_ext_matched_vs_nogate_qwen_pooled": "Qwen: extracted matched vs no gate (E1)",
        "oracle_matched_vs_nogate_qwen_pooled": "Qwen: oracle matched vs no gate",
        "H2_ext_minus_oracle_matched_qwen_s0": "Qwen: extracted - oracle matched (H2)",
        "ext_gate_only_vs_nogate_qwen_pooled": "Qwen: extracted gate-only prompt vs no gate",
        "ext_full_vs_nogate_qwen_pooled": "Qwen: extracted Full vs no gate",
        "ext_matched_vs_nogate_mistral_pooled": "Mistral: extracted matched vs no gate",
    }
    rows = [ct for ct in res["contrasts"] if ct["id"] in wanted]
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
    ax2.set_title("Stage B contrasts (open-weight)")
    fig.tight_layout()
    fig.savefig(OW / "extracted_status_openweight_figure.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
