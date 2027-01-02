"""Guards the R7 exact power / label-flip / decision-risk audit (committed data)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_decision_risk as adr  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
EDGES = HERE / "data" / "authority_graph_edges.csv"
RATER = HERE / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv"
AUDIT = HERE / "data" / "decision_risk_audit.json"


def _compute():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(EDGES.open(encoding="utf-8")))
    return adr.compute(data, edges, RATER)


def test_reported_confusions_match_printed_f1():
    rc = _compute()["reported_confusions"]
    assert rc["f1_recompute_matches_printed"] is True
    c = rc["conditions"]
    assert c["no_gate"]["f1"] == 0.8571 and c["no_gate"]["predicted_yes"] == 40
    assert c["matched"]["f1"] == 0.8529 and c["matched"]["predicted_yes"] == 38
    assert c["gate_only"]["f1"] == 0.8955
    assert c["full"]["f1"] == 0.8056
    assert c["date_filter"]["f1"] == 0.8696


def test_exact_sign_flip_critical_counts_and_power():
    sb = _compute()["exact_sign_flip"]
    crit = sb["critical_k_by_D"]
    assert crit["5"] is None
    assert crit["6"] == 6 and crit["8"] == 8 and crit["10"] == 9
    assert crit["27"] == 20 and crit["30"] == 21
    assert sb["critical_p_by_D"]["6"] == 0.03125
    curve = {r["delta"]: r for r in sb["power_curve"]}
    assert curve[0.6]["D_for_80pct_power"] == 20
    assert curve[0.4]["D_for_80pct_power"] == 49
    assert curve[0.3]["D_for_80pct_power"] == 90
    assert curve[0.5]["power_at_D27"] == 0.6427
    assert curve[0.6]["power_at_D27"] == 0.8444
    mde = {r["D"]: r for r in sb["mde_80pct_by_D"]}
    assert mde[5]["delta_mde_80pct"] is None
    assert mde[27]["delta_mde_80pct"] == 0.575
    assert mde[54]["delta_mde_80pct"] == 0.383
    assert mde[108]["delta_mde_80pct"] == 273 / 1000
    assert mde[27]["pairs_equivalent"] == 100 and mde[108]["pairs_equivalent"] == 400


def test_adversarial_label_flip_envelopes():
    le = _compute()["label_flip_envelopes"]
    c = le["conditions"]
    assert c["no_gate"]["f1_at_k0"] == 0.8571
    assert c["no_gate"]["bounds_by_k"]["1"] == [0.8406, 0.8732]
    assert c["no_gate"]["bounds_by_k"]["10"] == [0.6667, 1.0]
    assert c["no_gate"]["min_k_for_f1_min_below"] == {"0.80": 4, "0.75": 7, "0.70": 9}
    assert c["matched"]["bounds_by_k"]["1"] == [0.8358, 0.8696]
    assert c["matched"]["min_k_for_f1_min_below"]["0.75"] == 6
    assert c["gate_only"]["min_k_for_f1_min_below"]["0.75"] == 8
    assert c["full"]["min_k_for_f1_min_below"]["0.80"] == 1


def test_joint_delta_bounds_match_vs_nogate_and_gate_only():
    le = _compute()["label_flip_envelopes"]
    m = le["matched_vs_no_gate"]
    assert m["delta_at_k0"] == -0.0042
    assert m["bounds_by_k"]["1"] == [-0.0327, 0.0251]
    assert m["bounds_by_k"]["10"] == [-0.043, 0.0256]
    assert m["first_k_with_max_delta_positive"] == 1
    assert m["max_delta_up_to_30"] == 0.0256
    g = le["gate_only_vs_no_gate"]
    assert g["delta_at_k0"] == 0.0384
    assert g["bounds_by_k"]["1"][0] == 0.0091
    assert g["bounds_by_k"]["2"][0] == -0.0193
    assert g["first_k_with_min_delta_nonpositive"] == 2


def test_cluster_correlated_label_error():
    ce = _compute()["cluster_correlated_label_error"]
    ac = ce["agreement_cluster_design"]
    assert ac["disputes"] == 27 and ac["agreement_rate"] == 0.71
    assert ac["icc"] == 0.1529 and ac["design_effect"] == 1.4016
    assert ac["effective_n"] == 71.3
    assert ac["disagreements_per_cluster_distribution"] == {"0": 10, "1": 9, "2": 5, "3": 2, "4": 1}
    assert ac["top3_share_of_disagreements"] == 0.3448
    ec = ce["exposure_conditional_agreement"]
    assert ec["exposed_accuracy"] == 0.65 and ec["unexposed_accuracy"] == 0.725
    assert ec["fisher_exact_two_sided_p"] == 0.584
    assert ec["author_yes_exposed_rater_no"] == ["plre_00021", "plre_00022", "plre_00062"]
    mc = ce["minimal_cluster_set_for_csl_zero_gold_yes"]
    assert mc["dispute_ids"] == ["d_fox", "d_gonzalez", "d_rawstory"]
    assert mc["n_clusters"] == 3 and mc["labels_flipped"] == 7
    assert mc["csl_split_after_flip"] == {"gold_yes": 0, "gold_no": 20}
    assert mc["envelope_after_flip_conditional_seed0"]["f1_min"] == 0.6667
    assert mc["compare_single_label_flips_needed"] == 6
    assert ce["pareto_set_cluster_fragility"]["min_clusters_to_break_gold_safety"] == 1


def test_decision_risk_envelopes():
    dr = _compute()["decision_risk_envelopes"]
    be = dr["break_even_tau_star"]
    assert be["literal"]["break_even_tau_star"] is None
    assert be["supersedes_reverses"]["break_even_tau_star"] == 1.0
    assert be["broad"]["break_even_tau_star"] == 0.4
    assert be["csl"]["break_even_tau_star"] == 0.3333
    assert be["pareto_minimal"]["break_even_tau_star"] is None
    assert be["pareto_minimal"]["guaranteed_non_harmful_for_all_tau"] is True
    assert be["pareto_minimal"]["gold_no_exposed"] == 14
    assert dr["observed_reported_points"]["matched_vs_no_gate"]["realized_b_over_a"] == 1.0
    assert dr["observed_reported_points"]["gate_only_vs_no_gate"]["realized_b_over_a"] is None


def test_committed_decision_risk_json_is_current():
    assert json.loads(AUDIT.read_text(encoding="utf-8")) == _compute()
