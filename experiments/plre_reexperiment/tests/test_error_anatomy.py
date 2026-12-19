"""Guards the error-anatomy numbers quoted in the paper (Appendix I).

Every value is derived offline from the confirmed 100-pair file and the
published predictions.  If a prediction or pair file changes, these tests fail
instead of leaving the text stale.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))


def _load():
    preds = HERE / "outputs"
    cross = preds / "crossmodel"
    matched = preds / "matched_gate" / "gpt4o_matched_seed0_full.jsonl"
    if not (cross / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl").exists() or not matched.exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    import analyze_error_anatomy as aea

    data = aea.load_data(HERE / "data" / "plre_test_100.confirmed.jsonl")
    runs = aea.load_runs(preds, cross)
    pairs = {r["pair_id"]: r for r in data}
    closed = aea.closed_anatomy(data)
    label = aea.label_anatomy(runs, pairs)
    cons = aea.consensus(runs, pairs)
    return aea, data, runs, pairs, closed, label, cons


@pytest.fixture(scope="module")
def loaded():
    return _load()


def test_closed_passage_anatomy(loaded):
    _, _, _, _, closed, _, _ = loaded
    assert (closed["n_passages"], closed["n_closed"], closed["n_pairs"]) == (243, 21, 20)
    assert (closed["n_doc_ids"], closed["n_decisions"]) == (9, 5)
    assert (closed["rank1"], closed["pairs_with_rank1"]) == (20, 20)
    assert closed["pair_count_dist"] == {1: 19, 2: 1}
    assert closed["all_distractor"] is True
    assert (closed["pre_query"], closed["post_query_closed"]) == (21, 0)
    assert (closed["post_query_passages"], closed["post_query_pairs"]) == (11, 11)
    assert closed["post_query_statuses"] == {"open": 11}
    assert closed["gold_pairs"] == {"NO": 14, "YES": 6}
    assert closed["by_archetype_pairs"] == {
        "training-data ingestion": 7, "output reproduction": 7,
        "model-weight release": 3, "deployment / product liability": 3,
    }


def test_confusion_counts_and_stale_citations(loaded):
    aea, data, runs, pairs, _, _, _ = loaded
    idx = {(r["model"], r["seed"], r["cond"]): aea.confusion(aea.annotate_rows(r, pairs)) for r in runs}
    g = idx[("gpt-4o-2024-08-06", 0, "vigil_full")]
    assert (g["tp"], g["fp"], g["fn"], g["tn"]) == (29, 13, 1, 57)
    assert (idx[("gpt-4o-2024-08-06", 0, "gate_only")]["tp"],
            idx[("gpt-4o-2024-08-06", 0, "gate_only")]["fp"]) == (30, 7)
    assert (idx[("gpt-4o-2024-08-06", 0, "gate_only_matched")]["tp"],
            idx[("gpt-4o-2024-08-06", 0, "gate_only_matched")]["fp"],
            idx[("gpt-4o-2024-08-06", 0, "gate_only_matched")]["fn"]) == (29, 9, 1)
    gem = idx[("gemini-3.5-flash-lite", 0, "vigil_full")]
    assert (gem["tp"], gem["fp"], gem["fn"], gem["tn"]) == (27, 6, 3, 64)
    # stale citations: one ungated citation per model/seed where present, none gated
    assert (idx[("gpt-4o-2024-08-06", 0, "vigil_no_gate")]["stale"], idx[("gpt-4o-2024-08-06", 0, "vigil_no_gate")]["cites"]) == (1, 107)
    assert (idx[("gemini-3.5-flash-lite", 0, "vigil_no_gate")]["stale"], idx[("gemini-3.5-flash-lite", 0, "vigil_no_gate")]["cites"]) == (1, 79)
    assert idx[("gpt-oss-20b", 0, "vigil_no_gate")]["stale"] == 1
    assert idx[("gpt-4o-2024-08-06", 0, "gate_only_matched")]["stale"] == 0
    assert idx[("gemini-3.5-flash-lite", 0, "gate_only")]["stale"] == 0


def test_label_display_anatomy(loaded):
    _, _, _, _, _, label, _ = loaded
    by = {(x["model"], x["seed"]): x for x in label}
    g0 = by[("gpt-4o-2024-08-06", 0)]
    assert (g0["fp_full"], g0["fp_gate"], g0["induced"]) == (13, 7, 7)
    assert (g0["induced_weak"], g0["induced_open_only"], g0["induced_distractor"]) == (4, 3, 3)
    assert g0["lost_tp"] == 1 and g0["label_fixed_fp"] == 1
    assert (g0["strata"]["weak"]["fp_full"], g0["strata"]["weak"]["fp_gate"]) == (7, 4)
    assert (g0["strata"]["open_only"]["fp_full"], g0["strata"]["open_only"]["fp_gate"]) == (6, 3)
    assert by[("gpt-4o-2024-08-06", 1)]["induced"] == 9
    assert by[("gemini-3.5-flash-lite", 0)]["induced"] == 1
    assert by[("gemini-3.5-flash-lite", 1)]["induced"] == 6


def test_consensus_anatomy(loaded):
    _, _, _, _, _, _, cons = loaded
    assert cons["n"] == 64
    assert (cons["unanimous"], cons["unanimous_correct"], cons["majority_correct"], cons["disagree"]) == (50, 50, 60, 14)
    assert cons["per_model"]["gpt-4o-2024-08-06"]["sole_dissent"] == 9
    assert round(cons["pairwise"]["gpt-4o-2024-08-06|qwen3.8-27b"], 3) == 0.812
    assert round(cons["pairwise"]["gemini-3.5-flash-lite|gpt-oss-120b"], 3) == 0.938
