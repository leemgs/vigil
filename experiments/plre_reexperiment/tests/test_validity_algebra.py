"""Guards the non-monotonic validity-algebra numbers quoted in Section 2
(Observation 3, Proposition 3) and Appendix M.

Every value is recomputed offline from the confirmed 100-pair file and the
49-authority registry (no prediction file is needed for the algebra table).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_error_anatomy as aea  # noqa: E402
import analyze_validity_algebra as ava  # noqa: E402


@pytest.fixture(scope="module")
def result():
    data = aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    registry = ava.load_registry(HERE / "data" / "authorities_2020_2025.csv")
    preds = HERE / "outputs"
    runs = ava.load_all_runs(preds) if (preds / "crossmodel").exists() else []
    return ava.compute_all(data, registry, runs, preds if runs else None)


def test_registry_treatment_subgraph(result):
    g = result["graph"]
    assert g["n_nodes"] == 49
    assert g["n_closed_authorities"] == 9
    assert g["n_closing_edges"] == 9
    assert g["n_weakening_edges"] == 3
    assert g["n_closing_sources"] == 5
    assert g["max_closing_depth"] == 1
    assert g["source_statuses"] == {
        "d_gonzalez_2023": "cautionary",
        "t_andersen_2024": "open",
        "t_fox_2018": "open",
        "t_intercept_2025": "open",
        "t_oracle_scotus_2021": "open",
    }
    assert all(v == 1 for v in g["closed_depths"].values())


def test_grounded_equals_interval_on_registry(result):
    assert result["grounded_equals_interval"] is True
    assert result["reinstatement_paths"] == []
    assert result["reinstatement_dates"] == []
    assert result["query_dates"] == 26
    assert result["cautionary_closers"] == {"d_gonzalez_2023": 3}
    assert result["exposure_by_source"] == {
        "t_oracle_scotus_2021": 10,
        "t_andersen_2024": 4,
        "d_gonzalez_2023": 3,
        "t_intercept_2025": 2,
        "t_fox_2018": 2,
    }


def test_point_in_time_audit(result):
    assert result["n_instances"] == 243
    assert result["n_closed_instances"] == 21
    assert result["n_passage_instances_grounded_mismatch"] == 1
    assert result["n_passage_instances_interval_mismatch"] == 1
    assert result["n_passage_instances_ex_post_mismatch"] == 0
    assert result["closed_ok"] == 20
    pm = result["premature"]
    assert len(pm) == 1
    assert pm[0]["pair_id"] == "plre_00020"
    assert pm[0]["query_date"] == "2024-12-01"
    assert pm[0]["doc_id"] == "t_rawstory_2024b"
    assert pm[0]["closer"] == "t_intercept_2025"
    assert pm[0]["closing_edge_date"] == "2025-02-20"
    assert pm[0]["days_after_query"] == 81
    assert result["margins"] == {"min": -81, "max": 2620, "n": 21}
    assert len(result["post_query"]) == 11
    assert len(result["post_query_pairs"]) == 11
    assert "plre_00097" in result["post_query_pairs"]


def test_consequence_check(result):
    if not result["consequences"]:
        pytest.skip("prediction files not present (outputs/ is local)")
    c = result["consequences"][0]
    assert c["pair_id"] == "plre_00020"
    assert c["gold"] == "NO"
    assert c["n_runs"] == 66
    assert c["pred_counts"] == {"NO": 65, "YES": 1}
    assert c["by_condition"]["gate_only"] == {"NO": 14}
    assert c["by_condition"]["vigil_no_gate"] == {"NO": 14, "YES": 1}


def test_dated_closure_sensitivity_and_reinstatement_simulation(result):
    ds = result["dated_sensitivity"]
    if not ds.get("n_runs"):
        # released_stale / dated_stale count stale citations of the stored runs;
        # without the local outputs/ directory there are no runs to count.
        pytest.skip("prediction files not present (outputs/ is local)")
    assert ds["released_closed_instances"] == 21 and ds["dated_closed_instances"] == 20
    assert ds["changed_pairs"] == ["plre_00020"]
    assert ds["released_stale"] == 108 and ds["dated_stale"] == 95
    assert ds["released_stale"] == ds["by_group"]["api"]["released_stale"] + ds["by_group"]["openweight"]["released_stale"]
    assert ds["runs_released_stale"] == 16 and ds["runs_dated_stale"] == 15
    assert ds["ex_ante_dated"] == 31 and ds["ex_ante_released"] == 32
    sim = result["reinstatement_simulation"]
    assert sim["n_scenarios"] == 32
    assert sim["two_hop_closing_triples_in_released_registry"] == 0
    assert sim["all_closed_scenario"]["reinstated"] == 21
    assert sim["all_closed_scenario"]["closed_instances"] == 25
    assert sim["by_size"]["1"]["reinstated_min"] >= 2
    # Single-source simulation counts (Appendix M, Table 69): each adds the
    # one premature instance (already open at the dated baseline) to the
    # source's dated-closed targets, so they overlap and sum to 25, not 21.
    per_source = {k: v["reinstated"] for k, v in sim["per_source"].items()}
    assert per_source == {
        "t_oracle_scotus_2021": 11,
        "t_andersen_2024": 5,
        "d_gonzalez_2023": 4,
        "t_fox_2018": 3,
        "t_intercept_2025": 2,
    }
    assert sum(per_source.values()) == 25
    assert sum(result["exposure_by_source"].values()) == 21
