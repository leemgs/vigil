"""Guards the R7 committed-data closure-design-space / fault-tolerance audit.

Every number tested here is a deterministic function of the committed 100-pair
file, the committed 49-authority subgraph exports and the committed single
non-author annotation return, so the tests also run on a bare clone without
outputs/.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_closure_design_space as acd  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
EDGES = HERE / "data" / "authority_graph_edges.csv"
NODES = HERE / "data" / "authority_graph_nodes.csv"
QSTATES = HERE / "data" / "authority_query_states.csv"
RATER = HERE / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv"
AUDIT = HERE / "data" / "closure_design_space.json"


def _compute():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(EDGES.open(encoding="utf-8")))
    nodes = list(csv.DictReader(NODES.open(encoding="utf-8")))
    qs = list(csv.DictReader(QSTATES.open(encoding="utf-8")))
    return acd.compute(data, edges, nodes, qs, RATER)


def test_design_space_pareto_frontier():
    ds = _compute()["design_space"]
    po = ds["pareto_optimal"]
    assert ds["subsets_enumerated"] == 512
    assert po["minimal"]["edge_ids"] == ["E01", "E02", "E07"]
    assert po["minimal"]["closed_pairs"] == 14
    assert po["minimal"]["gold_yes"] == 0 and po["minimal"]["gold_no"] == 14
    assert po["minimal"]["disputes_exposed"] == 2
    assert po["minimal"]["envelope_conditional_seed0"]["f1_min"] == 0.7143
    assert po["max_instances"]["edge_ids"] == ["E01", "E02", "E07", "E09"]
    assert po["max_instances"]["closed_instances"] == 15
    assert po["gold_yes_exposure_edges"] == {"E03": 1, "E04": 1, "E05": 2, "E06": 1, "E08": 1}
    assert ds["counts"]["subsets_with_zero_gold_yes"] == 16
    assert ds["counts"]["rungs_pareto_optimal"] == 0
    assert ds["counts"]["rungs_dominated_by_pareto"] == 4
    cells = {(c["gold_yes_exposed"], c["gold_no_exposed"]): c["subset_count"]
             for c in ds["achievable_cells"]}
    assert cells[(0, 14)] == 2
    assert sum(cells.values()) == 512


def test_fault_tolerance_min_cuts():
    ft = _compute()["fault_tolerance"]
    assert ft["pair_min_cut_distribution_csl"] == {"0": 80, "1": 19, "2": 1}
    cuts = {r["pair_id"]: r["min_cut"] for r in ft["pair_min_cuts_csl"]}
    assert cuts["plre_00020"] == 2
    assert all(cuts[p] == 1 for p in cuts if p != "plre_00020")
    dc = {r["dispute_id"]: r for r in ft["dispute_min_cuts_csl"]}
    assert dc["d_andersen"]["min_removals_to_unexpose_all"] == 2
    assert dc["d_oracle"]["min_removals_to_unexpose_all"] == 2
    assert dc["d_fox"]["min_removals_to_unexpose_all"] == 2
    assert dc["d_gonzalez"]["min_removals_to_unexpose_all"] == 2
    assert dc["d_rawstory"]["min_removals_to_unexpose_all"] == 1
    assert all(v["min_removals_to_reduce"] == 1 for v in dc.values())


def test_redundancy_augmentation_exact_vs_greedy():
    ra = _compute()["fault_tolerance"]["redundancy_augmentation"]
    assert ra["target_single_support_pair_counts"] == {
        "E01": 5, "E02": 5, "E07": 3, "E05": 2, "E03": 1, "E04": 1, "E06": 1, "E08": 1, "E09": 0}
    assert ra["min_additions_all_9_targets_min_cut_2"] == 9
    assert ra["min_additions_all_csl_pairs_min_cut_2"] == 8
    assert ra["min_additions_pareto_pairs_min_cut_2"] == 3
    by_budget = {b["budget"]: b["exact_max_pairs_min_cut_ge_2"] for b in ra["optimum_by_budget"]}
    assert by_budget[0] == 1 and by_budget[1] == 6 and by_budget[3] == 14
    assert by_budget[8] == 20 and by_budget[9] == 20
    assert ra["greedy_equals_exact_all_budgets"] is True


def test_aggregation_stress_tests():
    agg = _compute()["aggregation_rules"]
    assert agg["treatment_status_counts"] == {"open": 179, "narrowed": 36, "cautionary": 7, "closed": 21}
    assert agg["post_query_instances"] == 11 and agg["post_query_pairs"] == 11
    assert agg["rank1_status"] == {"open": 71, "narrowed": 8, "cautionary": 1, "closed": 20}
    assert agg["quorum_k_of_m"]["max_closing_in_degree"] == 1
    assert agg["quorum_k_of_m"]["k_ge_2"]["closed_instances"] == 0
    assert agg["quorum_k_of_m"]["k_ge_2"]["closed_pairs"] == 0
    ss = agg["strict_vs_soft_on_exposed_pairs"]
    assert ss["n_exposed_pairs"] == 20
    assert ss["hard_gate_mean_normalized_weight"] == 0.8313
    assert ss["soft_weight_mean_normalized_weight"] == 0.5479
    assert ss["mean_normalized_weight_gap"] == 0.2833
    splits = agg["pareto_requires_edge_level_selection"]
    assert any(s["relation"] == "reverses" for s in splits["minimal"])
    assert any(s["relation"] == "not followed" for s in splits["max_instances"])


def test_reinstatement_blast_radius_and_temporal_margin():
    ft = _compute()["fault_tolerance"]
    blast = {b["source_doc_id"]: b for b in ft["reinstatement_blast_radius"]}
    assert len(blast) == 5
    assert blast["t_oracle_scotus_2021"]["pairs"] == 10
    assert blast["t_andersen_2024"]["pairs"] == 4
    assert sum(b["closed_instances"] for b in blast.values()) == 21
    # per-source pair counts sum to 21 because plre_00020 is exposed through two
    # sources (E07 t_andersen_2024 and E09 t_intercept_2025); unique pairs = 20
    assert sum(b["pairs"] for b in blast.values()) == 21
    tm = ft["temporal_margin"]
    assert tm["n_closed_instances"] == 21
    assert len(tm["negative_instances"]) == 1
    assert tm["negative_instances"][0]["margin_days"] == -81
    assert tm["min_positive_days"] == 20
    assert tm["median_positive_days"] == 1077.0
    assert tm["within_30_days"] == 1 and tm["within_180_days"] == 5
    ef = {r["failure_p"]: r for r in ft["expected_failure_curve"]}
    assert ef[0.1]["csl_expected_exposed_gold_no"] == 12.69
    assert ef[0.1]["pareto_plus_3_aug_expected_gold_no"] == 13.86
    assert ef[0.1]["csl_expected_exposed_gold_yes"] == 5.4
    assert ef[0.1]["pareto_expected_exposed_gold_yes"] == 0.0


def test_rater_label_sensitivity_changes_gold_safe_set():
    r = _compute()["rater_label_sensitivity"]
    assert r["rater_disagreements_with_author"] == 29
    assert r["csl_exposure_split_author"] == {"yes": 6, "no": 14}
    assert r["csl_exposure_split_rater"] == {"yes": 7, "no": 13}
    assert r["author_yes_exposed_pairs_rater_confirmed_yes"] == ["plre_00023", "plre_00061", "plre_00063"]
    assert r["author_yes_exposed_pairs_rater_no"] == ["plre_00021", "plre_00022", "plre_00062"]
    rp = r["rater_pareto"]
    assert rp["edge_ids"] == ["E03", "E04", "E06", "E09"]
    assert rp["closed_pairs"] == 4 and rp["rater_yes_exposed"] == 0
    assert rp["any_shared_solution_with_author_pareto"] is False
    assert r["edge_set_overlap_with_author_pareto"] == []


def test_committed_design_space_json_is_current():
    assert json.loads(AUDIT.read_text(encoding="utf-8")) == _compute()
