"""Tests for the Appendix E <-> Appendix L.17 false-closure cross-validation.

Instance-layer checks run on the committed data alone.  Edge-level, Stage B and
evaluator checks run when the authors' internal stored outputs/ (not in the supplementary archive) are
present and skip otherwise.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_false_closure_crossval as xv  # noqa: E402

SUMMARY_JSON = HERE / "data" / "false_closure_crossval_summary.json"


@pytest.fixture(scope="module")
def res():
    return xv.compute(HERE)


def test_committed_summary_file_matches_recompute(res):
    assert SUMMARY_JSON.exists(), "committed false_closure_crossval_summary.json missing"
    stored = json.loads(SUMMARY_JSON.read_text(encoding="utf-8"))
    assert stored["analysis"] == "false_closure_crossval"
    # instance layer is identical (edge-level blocks depend on outputs/ presence)
    assert stored["instance_layer"] == res["instance_layer"]


def test_instance_layer_closed_vs_not_counts(res):
    b = res["instance_layer"]["binary_closed_vs_not"]
    assert (b["tp"], b["fp"], b["fn"], b["tn"]) == (16, 79, 5, 143)
    assert b["n_oracle_open"] == 179
    assert b["n_oracle_nonclosed"] == 222
    assert abs(b["closed_precision"] - 16 / 95) < 1e-4
    assert abs(b["closed_recall"] - 16 / 21) < 1e-4
    assert abs(b["closed_f1"] - 2 * (16 / 95) * (16 / 21) / ((16 / 95) + (16 / 21))) < 1e-4
    assert b["exact_4class"] == 84 and abs(b["exact_4class_accuracy"] - 84 / 243) < 1e-4
    # Wilson intervals are inside [0,1] and bracket the point estimate
    for lo, hi, p in ((*b["closed_precision_wilson95"], 16 / 95),
                      (*b["closed_recall_wilson95"], 16 / 21)):
        assert 0.0 <= lo < p < hi <= 1.0


def test_false_closures_by_oracle_status_and_missed_causes(res):
    il = res["instance_layer"]
    assert il["false_closures_by_oracle_status"] == {"open": 52, "narrowed": 24, "cautionary": 3}
    m = il["missed_closures"]
    assert m["n"] == 5
    assert m["causes"] == {
        "closing_edge_read_as_narrowing": 4,
        "premature_ex_post_closure_extracted_open_temporally_correct": 1,
    }
    assert m["dated_closure_adjusted"]["n_dated_closed"] == 20
    assert abs(m["dated_closure_adjusted"]["closed_recall_dated"] - 0.8) < 1e-6
    # the premature instance is the one flagged in the registry
    assert [p["doc_id"] for p in m["premature_instances"]] == ["t_rawstory_2024b"]


def test_ci_helpers():
    assert abs(xv.cp_upper(0, 11) - 0.2384) < 1e-3  # the date-filter delta anchor of Appendix E
    lo, hi = xv.wilson(16, 21)
    assert 0.5 < lo < 16 / 21 < hi < 0.95
    assert abs(xv.cp_upper(10, 111) - 0.1480) < 1e-3


def test_false_closure_taxonomy_when_outputs_present(res):
    tx = res["false_closure_taxonomy"]
    if not tx.get("available"):
        pytest.skip("outputs/extracted_status not present (internal stored outputs only, not in the supplementary archive)")
    assert tx["n_false_closures"] == 79
    by_id = {t["type_id"]: t for t in tx["types"]}
    assert [by_id[k]["n_instances"] for k in ("T1", "T2", "T3")] == [74, 3, 2]
    assert abs(by_id["T1"]["share_of_false_closures"] - 74 / 79) < 1e-4
    assert sum(t["n_instances"] for t in tx["types"]) == 79
    # T1 is the blanket vacatur of one source (d_gonzalez_2023) over many targets
    assert by_id["T1"]["sources"] == ["d_gonzalez_2023"]
    assert by_id["T1"]["n_target_authorities"] == 13
    assert by_id["T1"]["relations"] == {"vacates": 74}
    # T2: lower court vacates a U.S. Supreme Court decision; T3: lateral supersede/reverse
    assert by_id["T2"]["sources"] == ["t_andersen_2023"]
    assert by_id["T2"]["target_authorities"] == ["d_gonzalez_2023"]
    assert by_id["T3"]["relations"] == {"supersedes": 1, "reverses": 1}
    assert tx["by_trigger_relation"] == {"vacates": 77, "supersedes": 1, "reverses": 1}
    assert tx["trigger_edge_in_gold_registry"] == 0
    assert tx["quote_content_of_trigger_edges"].get("declined_to_resolve_quote") == 72


def test_status_counterfactuals_when_outputs_present(res):
    cf = res["counterfactual_status_recompute"]
    if not cf.get("available"):
        pytest.skip("outputs/extracted_status not present")
    base = cf["baseline"]
    assert (base["tp"], base["fp"], base["fn"]) == (16, 79, 5)
    # removing the T1 edges leaves 12 false positives (shadowed spurious edges are exposed)
    assert cf["minus_T1_edges"]["fp"] == 12
    # removing all non-gold closing edges leaves the closed channel clean but 4-class accuracy low
    assert cf["minus_all_false_closing_edges"]["fp"] == 0
    assert cf["minus_all_false_closing_edges"]["closed_precision"] == 1.0
    assert cf["minus_all_false_closing_edges"]["exact_4class"] == 115
    assert abs(cf["minus_all_false_closing_edges"]["closed_f1"] - 0.8649) < 1e-3


def test_stage_b_attribution_when_outputs_present(res):
    sb = res["stage_b"]
    if not sb.get("available"):
        pytest.skip("stored open-weight extracted-status predictions not present")
    m = sb["metrics"]
    assert (m["no_gate"]["tp"], m["no_gate"]["fp"], m["no_gate"]["fn"]) == (50, 7, 10)
    assert (m["extracted_matched"]["tp"], m["extracted_matched"]["fp"], m["extracted_matched"]["fn"]) == (46, 10, 14)
    assert (m["oracle_matched"]["tp"], m["oracle_matched"]["fp"], m["oracle_matched"]["fn"]) == (50, 6, 10)
    assert abs(m["extracted_matched"]["f1"] - 0.7931) < 1e-3
    assert abs(sb["delta_f1_extracted_minus_no_gate"] - (-0.0616)) < 1e-3
    f = sb["flips_vs_no_gate"]
    assert f["n"] == 17 and f["broken"] == 12 and f["fixed"] == 5
    assert f["by_type_affecting_observation"]["T1:broken"] == 10
    d = sb["decision_differences_vs_oracle_matched"]
    assert d["n"] == 8 and d["all_from"] == ["T1"] and d["oracle_right_extracted_wrong"] == 8
    md = sb["measured_false_drop_damage"]
    assert md["base_correct_observations_with_any_added_fc"] == 111
    assert md["broken"] == 10
    assert abs(md["delta_hat"] - 10 / 111) < 1e-3
    ca = sb["stored_answer_counterfactual"]
    assert abs(ca["correct_all_false_closures"]["f1"] - 0.8621) < 1e-3
    assert abs(ca["correct_T1_edges"]["f1"] - 0.8621) < 1e-3
    assert abs(ca["correct_T2_edges"]["f1"] - 0.7931) < 1e-3
    assert abs(ca["correct_T3_edges"]["f1"] - 0.7931) < 1e-3


def test_appendix_e_l17_crosscheck(res):
    cr = res["appendix_e_l17_crosscheck"]
    assert abs(cr["p2_injected_rates"]["closing_recall_s"] - 129 / 162) < 1e-4
    assert abs(cr["p2_injected_rates"]["action_changing_false_action_rate_f"] - 7 / 156) < 1e-4
    assert abs(cr["l17_measured_rates"]["closing_recall_s_released"] - 16 / 21) < 1e-4
    assert abs(cr["l17_measured_rates"]["false_closure_rate_over_oracle_open"] - 52 / 179) < 1e-4
    ev = cr["evaluator"]
    if not ev.get("available"):
        pytest.skip("GPT-4o stored anchors not present")
    assert abs(ev["p2_point"]["delta_0238"] - 0.8299) < 1e-3   # Appendix E P2 point
    assert abs(ev["anchors"]["no_gate"] - 0.8571) < 1e-3
    assert abs(ev["anchors"]["matched_oracle"] - 0.8529) < 1e-3
    l17 = ev["l17_rates"]
    assert abs(l17["f_open_s_released_delta_0238"] - 0.7231) < 1e-3
    assert abs(l17["f_open_s_released_delta_measured"] - 0.8034) < 1e-3
    assert abs(l17["observed_extracted_matched_f1"] - 0.7931) < 1e-3
    # the delta implied by the observed F1 is below the date-filter upper bound 0.238
    assert 0.08 < l17["implied_delta_open"] < 0.15
    assert ev["p2_point"]["delta_0238"] > l17["observed_extracted_matched_f1"]
