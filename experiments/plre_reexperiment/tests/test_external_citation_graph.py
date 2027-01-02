"""Guards the R8 external CourtListener SCOTUS citation-graph audit.

Every number tested here is a deterministic function of the committed external
exports (Data in data/external_scotus_*.{csv,csv.gz,json}), so the tests run on
a bare clone without outputs/ or network access.  The exports themselves are
real CourtListener bulk data retrieved 2027-01-02 (see the provenance JSON).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_external_citation_graph as aec  # noqa: E402

DATA = HERE / "data"
AUDIT = DATA / "external_citation_graph_audit.json"

_CACHE: dict = {}


def _res() -> dict:
    if "res" not in _CACHE:
        _CACHE["res"] = aec.compute(DATA)
    return _CACHE["res"]


def test_provenance_records_real_courtlistener_sources():
    prov = _res()["provenance"]
    names = [s["name"] for s in prov["sources"]]
    assert any("citation-map-2026-12-31" in n for n in names)
    assert any("parentheticals-2026-12-31" in n for n in names)
    assert any("scotus_caption_data" in n for n in names)
    for s in prov["sources"]:
        assert "com-courtlistener-storage.s3.us-west-2.amazonaws.com" in s["url"]
        assert len(s["sha256"]) == 64
        assert s["bytes"] > 0
    assert prov["retrieved_utc_date"] == "2027-01-02"
    assert "Public Domain" in prov["license"]
    src = {s["name"]: s for s in prov["sources"]}
    assert src["citation-map-2026-12-31.csv.bz2"]["rows_total"] == 80608608
    assert src["parentheticals-2026-12-31.csv.bz2"]["rows_total"] == 6961194
    assert src["scotus_caption_data.csv"]["rows_total"] == 521306


def test_graph_scale_and_heavy_tailed_indegree():
    g = _res()["graph"]
    assert g["n_nodes"] == 45952
    assert g["n_edges"] == 309710
    assert g["n_cited_nodes"] == 32157
    d = g["indegree_distribution"]
    assert d["indegree_1"] == 8937 and d["indegree_ge2"] == 23220
    assert d["indegree_1_share"] == 0.2779
    assert d["indegree"]["max"] == 1190
    assert g["top10_hubs"][0]["case_name"] == "Gregg v. Georgia"
    assert g["top10_hubs"][1]["indegree"] == 748
    assert g["gini_indegree"] == 0.6257
    assert g["top10pct_cited_share"] == 0.4687


def test_temporal_ordering_lag_and_chain_depth():
    g = _res()["graph"]
    t = g["temporal"]
    assert t["edges_with_dates"] == 309710
    assert t["forward"] == 306521 and t["same_day"] == 2353 and t["backward"] == 836
    assert t["forward_share"] == 0.9897
    lag = t["lag_days"]
    assert lag["median"] == 5234.0
    assert lag["max"] == 86816
    assert lag["share_over_3650_days"] == 0.6004
    assert lag["within_30_days"] == 2486
    dp = g["depth_longest_chain"]
    assert dp["max_depth"] == 257
    assert dp["median"] == 48.0
    assert dp["deepest_case"] == "Calvary Chapel Dayton Valley v. Sisolak"


def test_closure_edges_mined_from_real_parentheticals():
    ca = _res()["closure_audit"]
    assert ca["n_edges"] == 72
    assert ca["n_nodes"] == 134
    assert ca["n_targets"] == 71 and ca["n_sources"] == 64
    assert ca["cue_class_counts"]["direct_overruling"] == 67
    assert ca["backed_by_direct_citation_edge"] == 71
    assert ca["landmarks_present"] == 10
    assert ca["lag_days"]["median"] == 7659.0
    assert ca["source_date_min"] == "1930-01-06" and ca["source_date_max"] == "2010-01-21"
    # one real overruling chain: Garcia (1985) -> National League of Cities (1976) -> Wirtz (1968)
    assert len(ca["reinstatement_chains"]) == 1
    assert ca["reinstatement_chains"][0]["source_case"] == "National League of Cities v. Usery"


def test_closure_edge_dates_are_strictly_forward():
    import csv
    with (DATA / "external_scotus_closure_edges.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 72
    assert all(r["source_date"] > r["target_date"] for r in rows)


def test_active_closure_fixed_point_and_min_cut():
    cc = _res()["closure_cut"]
    assert cc["active_closed_targets"] == 70
    assert cc["reinstated_targets"] == 1
    assert cc["reinstated_cases"][0]["case_name"] == "Maryland v. Wirtz"
    assert cc["cut_distribution_all_targets"] == {"0": 1, "1": 69, "2": 1}
    assert cc["cut_distribution_active_targets"] == {"1": 69, "2": 1}
    assert cc["cut1_share_of_active"] == 0.9857
    assert len(cc["cut_ge2_targets"]) == 1
    assert cc["cut_ge2_targets"][0]["target_case"] == "Kesler v. Department of Public Safety of Utah"
    assert set(cc["cut_ge2_targets"][0]["sources"]) == {"Swift & Co. v. Wickham", "Perez. v. Campbell"}


def test_blast_radius_and_reinstatement():
    bl = _res()["blast_radius"]
    one = bl["direct_citers_1hop"]
    assert one["median"] == 28 and one["min"] == 4 and one["max"] == 151 and one["sum"] == 2821
    assert bl["direct_citers_max_target"]["case_name"] == "Monroe v. Pape"
    assert bl["two_hop"]["median"] == 502
    assert bl["transitive"]["min"] == 27251 and bl["transitive"]["max"] == 27828
    r = bl["reinstatement"]
    assert r["unique_support_sources"] == 61
    assert r["reopened_targets_if_all_sources_closed"] == 69
    assert r["union_direct_citers_of_cut1_targets"] == 2081
    top = r["top_sources"][0]
    assert top["source_case"].startswith("Monell v. New York City")
    assert top["targets_reopened"] == 2 and top["direct_citers_sum"] == 234


def test_redundancy_augmentation_greedy_equals_exact():
    au = _res()["augmentation"]
    assert au["vulnerable_cut1_targets"] == 69
    assert au["candidates"] == 133
    assert au["greedy_set_cover_actions"] == 62
    assert au["greedy_set_cover_size_histogram"] == {"1": 55, "2": 6, "3": 1}
    rows = {r["B"]: r for r in au["budget_rows"]}
    assert [rows[b]["greedy_weight"] for b in (1, 2, 3)] == [234, 372, 503]
    assert all(rows[b]["greedy_equals_exact"] for b in (1, 2, 3))
    assert rows[3]["exact_evaluations"] == 383306
    assert rows[3]["greedy_evaluations"] == 399
    assert au["next_exact_budget_B4_combinations"] == 12457445
    assert au["greedy_equals_exact_all_tested"] is True


def test_parenthetical_coverage_and_parallel_citations():
    g = _res()["graph"]
    cov = g["parenthetical_coverage"]
    assert cov["opinion_edges"] == 498532
    assert cov["parenthetical_rows"] == 37443
    assert cov["unique_opinion_pairs"] == 33102
    assert cov["opinion_edge_coverage_share"] == 0.0664
    assert cov["rows_mentioning_overrul"] == 263
    assert cov["evidence_rows_committed"] == 198
    ci = g["citations"]
    assert ci["share_with_us_citation"] == 0.9536
    assert ci["share_parallel_ge2_families"] == 0.6723


def test_comparison_with_vigil_committed_subgraph():
    v = _res()["comparison"]["vigil_committed_subgraph"]
    assert v["authorities"] == 49
    assert v["edges"] == 12
    assert v["closing_edges"] == 9 and v["weakening_edges"] == 3
    assert v["closing_indegree_max"] == 1
    assert v["authority_graph_max_depth"] == 1
    assert v["pairs"] == 100 and v["disputes"] == 27 and v["gold_yes"] == 30
    assert v["r7_pair_min_cut_distribution_csl"] == {"0": 80, "1": 19, "2": 1}
    assert v["r7_quorum_k_ge_2_closed_instances"] == 0
    assert v["r7_reinstatement_blast_instances"] == 21 and v["r7_reinstatement_sources"] == 5
    assert v["r7_greedy_equals_exact"] is True


def test_committed_external_audit_json_is_current():
    assert json.loads(AUDIT.read_text(encoding="utf-8")) == _res()
