"""Guards the committed-data closure-graph edge-criticality / envelope audit.

Every number tested here is a deterministic function of the committed 100-pair
file and the committed 49-authority subgraph exports, so the tests also run on
a bare clone without outputs/.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_closure_edge_criticality as aec  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
EDGES = HERE / "data" / "authority_graph_edges.csv"
NODES = HERE / "data" / "authority_graph_nodes.csv"
QSTATES = HERE / "data" / "authority_query_states.csv"
AUDIT = HERE / "data" / "closure_edge_criticality.json"


def _compute():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(EDGES.open(encoding="utf-8")))
    nodes = list(csv.DictReader(NODES.open(encoding="utf-8")))
    qs = list(csv.DictReader(QSTATES.open(encoding="utf-8")))
    return aec.compute(data, edges, nodes, qs)


def test_four_rung_closure_ladder():
    r = _compute()["readings"]
    assert (r["literal"]["closing_edges"], r["literal"]["closed_instances"],
            r["literal"]["closed_pairs"], r["literal"]["pairs_gold_yes"],
            r["literal"]["pairs_gold_no"], r["literal"]["disputes_exposed"]) == (1, 4, 4, 0, 4, 1)
    assert (r["supersedes_reverses"]["closing_edges"], r["supersedes_reverses"]["closed_instances"],
            r["supersedes_reverses"]["closed_pairs"], r["supersedes_reverses"]["pairs_gold_yes"],
            r["supersedes_reverses"]["pairs_gold_no"],
            r["supersedes_reverses"]["disputes_exposed"]) == (5, 16, 16, 2, 14, 3)
    assert (r["broad"]["closing_edges"], r["broad"]["closed_instances"],
            r["broad"]["closed_pairs"], r["broad"]["pairs_gold_yes"],
            r["broad"]["pairs_gold_no"], r["broad"]["disputes_exposed"]) == (7, 19, 19, 5, 14, 4)
    assert (r["csl"]["closing_edges"], r["csl"]["closed_instances"],
            r["csl"]["closed_pairs"], r["csl"]["pairs_gold_yes"],
            r["csl"]["pairs_gold_no"], r["csl"]["disputes_exposed"]) == (9, 21, 20, 6, 14, 5)


def test_graph_closing_support_criticality():
    g = _compute()["graph"]
    assert g["closing_source_nodes"] == 5
    assert g["closing_target_nodes"] == 9
    assert g["targets_with_multiple_closing_edges"] == 0
    assert g["closing_sources_closed_at_any_query_date"] == 0
    assert g["grounded_equals_interval_all_query_states"] is True
    assert g["pairs_with_single_closing_passage"] == 19
    assert g["pairs_with_multiple_closing_passages"] == 1
    assert g["multiple_closing_pair_ids"] == ["plre_00020"]


def test_per_edge_and_single_edge_removal():
    res = _compute()
    pe = {e["edge_id"]: e for e in res["per_edge"]}
    assert [pe[f"E{i:02d}"]["closed_instances"] for i in range(1, 10)] == [5, 5, 1, 1, 2, 1, 4, 1, 1]
    assert pe["E09"]["other_rank_instances"] == 1 and pe["E09"]["rank1_instances"] == 0
    assert [pe[f"E{i:02d}"]["active_query_dates"] for i in range(1, 10)] == \
        [25, 25, 26, 26, 25, 25, 15, 8, 8]
    rm = {r["removed_edge_id"]: r for r in res["single_edge_removal"]}
    assert sum(r["instances_removed"] for r in rm.values()) == 21
    assert rm["E07"]["instances_removed"] == 4 and rm["E07"]["pairs_reopened"] == 3
    assert rm["E09"]["instances_removed"] == 1 and rm["E09"]["pairs_reopened"] == 0
    assert rm["E08"]["pairs_reopened"] == 1 and rm["E08"]["disputes_unexposed"] == 1
    assert all(rm[f"E{i:02d}"]["disputes_unexposed"] == 0 for i in range(1, 10) if i != 8)


def test_exposure_constrained_envelopes():
    e = _compute()["exposure_envelopes"]["by_reading"]
    assert (e["literal"]["f1_min"], e["literal"]["f1_max"]) == (0.8108, 0.9091)
    assert (e["supersedes_reverses"]["f1_min"], e["supersedes_reverses"]["f1_max"]) == (0.6829, 1.0)
    assert (e["broad"]["f1_min"], e["broad"]["f1_max"]) == (0.6329, 1.0)
    assert (e["csl"]["f1_min"], e["csl"]["f1_max"]) == (0.6154, 1.0)
    assert e["literal"]["non_trivial_upper_bound"] is True
    assert e["broad"]["non_trivial_upper_bound"] is False
    assert e["csl"]["non_trivial_upper_bound"] is False


def test_contested_steps_temporal_and_gold_balance():
    res = _compute()
    cs = res["contested_step_additions"]
    assert cs["vacates_step_broad_minus_supersedes_reverses"]["passage_instances"] == 3
    assert cs["vacates_step_broad_minus_supersedes_reverses"]["gold_yes"] == 3
    nf = cs["not_followed_step_csl_minus_broad"]
    assert nf["all_passage_instances"] == 2 and nf["new_pair_instances"] == 1
    assert nf["extra_instances_in_existing_pairs"] == 1
    assert cs["not_followed_existing_pair_ids"] == ["plre_00020"]
    t = res["temporal"]
    assert t["released_sum"] == 21 and t["dated_sum"] == 20
    assert t["dates_with_closed_instances_released"] == 11
    assert t["max_released_closed_instances_at_a_date"] == 4
    assert t["max_released_dates"] == ["2024-09-01", "2024-12-01"]
    assert t["dated_closed_instances_by_query_date"]["2024-12-01"] == 3
    gb = res["exposure_gold_balance"]
    assert gb["csl_exposed_gold_yes"] == 6 and gb["csl_exposed_n"] == 20
    assert gb["csl_unexposed_gold_yes"] == 24 and gb["csl_unexposed_n"] == 80
    assert gb["difference"] == 0.0 and gb["fisher_exact_two_sided_p"] == 1.0


def test_committed_criticality_json_is_current():
    assert json.loads(AUDIT.read_text(encoding="utf-8")) == _compute()
