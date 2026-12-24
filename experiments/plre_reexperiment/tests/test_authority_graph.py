"""Guards the released authority-graph exports and the anonymous data/graph card.

Every number is recomputed from the two committed data files; the committed
CSVs and card must equal a fresh computation byte-for-byte (checked by
``export_authority_graph.check_current``). The derived citation-evidence table
under outputs/ is checked only when the stored predictions are present.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import export_authority_graph as eag  # noqa: E402


@pytest.fixture(scope="module")
def exports():
    data = eag.load_data(HERE / "data" / "plre_test_100.confirmed.jsonl")
    registry = eag.load_registry(HERE / "data" / "authorities_2020_2025.csv")
    return eag.compute_exports(data, registry)


def test_committed_exports_and_card_are_current():
    mism = eag.check_current(HERE, preds_dir=None)
    assert mism == [], f"run scripts/export_authority_graph.py: {mism}"


def test_committed_exports_and_evidence_current_with_outputs():
    if not (HERE / "outputs" / "crossmodel").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    mism = eag.check_current(HERE, preds_dir=HERE / "outputs")
    assert mism == []


def test_benchmark_stats(exports):
    s = exports["stats"]
    assert s["n_pairs"] == 100
    assert (s["gold_yes"], s["gold_no"]) == (30, 70)
    assert s["n_archetypes"] == 5
    assert [r["n_pairs"] for r in exports["archetypes"]] == [20] * 5
    assert s["n_disputes"] == 27
    assert s["n_defendants"] == 22
    assert s["n_stale_distractors"] == 20
    assert s["n_passage_instances"] == 243
    assert s["passage_status"] == {"open": 179, "narrowed": 36, "closed": 21, "cautionary": 7}
    assert s["passages_per_pair"] == {2: 61, 3: 35, 4: 4}
    assert s["n_query_dates"] == 26
    assert s["query_dates"][0] == "2020-06-01" and s["query_dates"][-1] == "2025-09-01"
    assert sum(int(r["n_pairs"]) for r in exports["disputes"]) == 100
    assert len(exports["disputes"]) == 27


def test_authority_graph_structure(exports):
    s = exports["stats"]
    assert s["n_authorities"] == 49
    assert s["authority_status"] == {"open": 32, "narrowed": 6, "closed": 9, "cautionary": 2}
    assert s["n_closing_edges"] == 9 and s["n_weakening_edges"] == 3
    assert s["n_closing_sources"] == 5 and s["max_closing_depth"] == 1
    assert s["n_reinstatement_paths"] == 0
    assert s["grounded_equals_interval"] is True
    assert len(exports["edges"]) == 12
    assert sum(1 for e in exports["edges"] if e["kind"] == "closing") == 9
    assert sum(1 for e in exports["edges"] if e["kind"] == "weakening") == 3
    assert sum(int(n["n_passage_instances"]) for n in exports["nodes"]) == 243
    assert sum(int(n["n_pairs_rank1"]) for n in exports["nodes"]) == 100
    # every closing target has an interval end date and a closing source
    for n in exports["nodes"]:
        if n["validity_status"] == "closed":
            assert n["interval_end_date"] and n["closing_source"]
        else:
            assert n["interval_end_date"] == ""


def test_intervals_query_states_and_temporal_cutoffs(exports):
    s = exports["stats"]
    assert len(exports["query_states"]) == 49 * 26 == 1274
    assert sum(int(r["n_instances_at_tq"]) for r in exports["query_states"]) == 243
    assert s["n_closed_instances"] == 21
    assert s["n_premature_closure_instances"] == 1
    assert s["premature_docs"] == {"t_rawstory_2024b": 1}
    assert s["n_post_query_instances"] == 11
    assert s["n_dated_closure_mismatches"] == 1
    assert s["sim_scenarios"] == 32
    assert s["sim_scenarios_with_reinstatement"] == 32
    assert s["sim_all_closed_reinstated"] == 21
    assert s["exposure_by_source"] == {
        "d_gonzalez_2023": 3, "t_andersen_2024": 4, "t_fox_2018": 2,
        "t_intercept_2025": 2, "t_oracle_scotus_2021": 10}
    assert s["sim_single_source_reinstated"] == {
        "d_gonzalez_2023": 4, "t_andersen_2024": 5, "t_fox_2018": 3,
        "t_intercept_2025": 2, "t_oracle_scotus_2021": 11}
    assert sum(s["exposure_by_source"].values()) == 21
    assert sum(s["sim_single_source_reinstated"].values()) == 25
    for r in exports["intervals"]:
        if r["doc_id"] == "t_rawstory_2024b":
            assert r["premature_closure_instances"] == 1
            assert r["end_date_exclusive"] == "2025-02-20"


def test_edge_quotes_are_in_registry_notes(exports):
    registry = eag.load_registry(HERE / "data" / "authorities_2020_2025.csv")
    for e in exports["edges"]:
        note = registry[e["target_doc_id"]]["treatment_note"]
        quote = e["quote"].replace(".", " ").split()
        note_norm = " ".join(note.replace(".", " ").split())
        assert " ".join(quote).lower() in note_norm.lower()


def test_derived_evidence_summary():
    if not (HERE / "outputs" / "crossmodel").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    data = eag.load_data(HERE / "data" / "plre_test_100.confirmed.jsonl")
    registry = eag.load_registry(HERE / "data" / "authorities_2020_2025.csv")
    ev = eag.compute_evidence(data, registry, HERE / "outputs")
    assert ev["n_runs"] == 66 and ev["n_full_runs"] == 61
    assert ev["total_stale_citations"] == 108
    assert len(ev["rows"]) == 49
    top = {r["doc_id"]: r for r in ev["rows"]}
    assert top["w_kadrey_2023"]["n_citations_all66"] == 612
    assert top["d_garcia_2025"]["n_sole_open_support_gold_yes_full61"] == 145
    assert top["t_bartz_2025"]["n_sole_open_support_gold_yes_all66"] == 160
