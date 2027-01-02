"""Guards the committed-data gate-exposure audit (no prediction file read).

Every number tested here is a deterministic function of the committed 100-pair
file and the committed 49-authority closing-edge table, so the tests also run
on a bare clone without outputs/.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_gate_exposure as age  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
EDGES = HERE / "data" / "authority_graph_edges.csv"
AUDIT = HERE / "data" / "gate_exposure_audit.json"


def _compute():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(EDGES.open(encoding="utf-8")))
    return age.compute(data, edges)


def test_exposure_ladder_counts():
    rd = _compute()["readings"]
    assert (rd["literal"]["closing_edges"], rd["literal"]["closed_instances"],
            rd["literal"]["closed_pairs"]) == (1, 4, 4)
    assert (rd["broad"]["closing_edges"], rd["broad"]["closed_instances"],
            rd["broad"]["closed_pairs"]) == (7, 19, 19)
    assert (rd["csl"]["closing_edges"], rd["csl"]["closed_instances"],
            rd["csl"]["closed_pairs"]) == (9, 21, 20)


def test_exposed_gold_split_and_disputes():
    rd = _compute()["readings"]
    assert (rd["literal"]["pairs_gold_no"], rd["literal"]["pairs_gold_yes"],
            rd["literal"]["disputes_exposed"]) == (4, 0, 1)
    assert (rd["broad"]["pairs_gold_no"], rd["broad"]["pairs_gold_yes"],
            rd["broad"]["disputes_exposed"]) == (14, 5, 4)
    assert (rd["csl"]["pairs_gold_no"], rd["csl"]["pairs_gold_yes"],
            rd["csl"]["disputes_exposed"]) == (14, 6, 5)
    assert rd["csl"]["dispute_pair_counts"] == {
        "d_andersen": 4, "d_fox": 2, "d_gonzalez": 3, "d_oracle": 10, "d_rawstory": 1}


def test_csl_closed_pairs_are_the_stale_distractor_pairs():
    res = _compute()
    csl = res["readings"]["csl"]
    assert res["csl_closed_pairs_equal_stale_distractor_pairs"] is True
    assert csl["exposed_pairs_flagged_stale_distractor"] == 20
    assert csl["all_exposed_pairs_flagged_stale_distractor"] is True
    assert csl["instances_rank1"] == 20 and csl["instances_other_rank"] == 1
    assert res["nested"] == {"literal_subset_of_broad": True, "broad_subset_of_csl": True}


def test_post_query_disjoint_and_gold_yes_keep_open_passage():
    res = _compute()
    assert (res["post_query_instances"], res["post_query_pairs"],
            res["pairs_with_both_closed_and_post_query"]) == (11, 11, 0)
    assert len(res["exposed_gold_yes_after_removal"]) == 6
    assert res["all_exposed_gold_yes_keep_an_open_passage"] is True
    for d in res["exposed_gold_yes_after_removal"]:
        assert d["n_passages"] == 3 and d["n_dropped_closed"] == 1
        assert "open" in d["remaining_statuses"]


def test_cluster_bootstrap_and_wilson_intervals():
    rd = _compute()["readings"]
    assert rd["csl"]["instance_wilson95"] == [pytest.approx(0.0572, abs=1e-4),
                                              pytest.approx(0.1285, abs=1e-4)]
    assert rd["csl"]["pair_wilson95"] == [pytest.approx(0.1334, abs=1e-4),
                                          pytest.approx(0.2888, abs=1e-4)]
    assert rd["csl"]["instance_cluster_boot95"] == [pytest.approx(0.0158, abs=1e-4),
                                                    pytest.approx(0.1603, abs=1e-4)]
    assert rd["csl"]["pair_cluster_boot95"] == [pytest.approx(0.0353, abs=1e-4),
                                                pytest.approx(0.3976, abs=1e-4)]
    assert rd["csl"]["instance_cluster_boot95"][0] < rd["csl"]["instance_wilson95"][0]
    assert rd["csl"]["pair_cluster_boot95"][1] > rd["csl"]["pair_wilson95"][1]


def test_sign_flip_resolution_floor():
    rd = _compute()["readings"]
    assert rd["literal"]["two_sided_exact_sign_flip_floor_at_exposed_clusters"] == 1.0
    assert rd["broad"]["two_sided_exact_sign_flip_floor_at_exposed_clusters"] == 0.125
    assert rd["csl"]["two_sided_exact_sign_flip_floor_at_exposed_clusters"] == 0.0625


def test_committed_exposure_json_is_current():
    assert json.loads(AUDIT.read_text(encoding="utf-8")) == _compute()
