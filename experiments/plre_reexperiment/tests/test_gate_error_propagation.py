"""Guards extraction-error propagation and the extended comparator audit.

Unit tests use synthetic passage lists; the integration test checks the reported
propagation numbers and comparator rows against a recomputation from the
committed 100-pair file and skips when outputs/ is absent (bare clone).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_gate_error_propagation as agep  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
OUT_JSON = HERE / "outputs" / "gate_error_propagation_summary.json"


def _toy_data():
    return [
        {"pair_id": "p1", "query_date": "2024-06-01", "product_attribute": "model trained on scraped books",
         "risk_theory": "copyright infringement - training data",
         "passages": [
             {"doc_id": "closed1", "decision_date": "2019-01-01", "score": 0.9, "rank": 1,
              "validity_status": "closed", "text": "book training fair use closed"},
             {"doc_id": "open1", "decision_date": "2023-01-01", "score": 0.8, "rank": 2,
              "validity_status": "open", "text": "model weights release"},
         ]},
        {"pair_id": "p2", "query_date": "2022-01-01", "product_attribute": "output reproduction",
         "risk_theory": "copyright infringement - output",
         "passages": [
             {"doc_id": "open2", "decision_date": "2021-01-01", "score": 0.95, "rank": 1,
              "validity_status": "open", "text": "output reproduction infringing"},
             {"doc_id": "postq", "decision_date": "2023-05-01", "score": 0.9, "rank": 2,
              "validity_status": "open", "text": "later open decision"},
         ]},
    ]


def test_propagation_counts_on_toy_data():
    data = _toy_data()
    res = agep.propagation(data, n_draws=500, seed=1)
    assert res["status_counts"] == {"closed": 1, "open": 3}
    assert res["closed_carrying_pairs"] == 1
    ii = res["instance_independent_model"]
    p_miss = 33 / 162
    p_false = 7 / 156
    assert ii["expected_closed_cleared"] == pytest.approx(1 * (1 - p_miss), abs=1e-3)
    assert ii["expected_open_dropped"] == pytest.approx(3 * p_false, abs=1e-3)
    assert ii["prob_exact_oracle_decision"] == pytest.approx((1 - p_miss) * (1 - p_false) ** 3, abs=1e-9)


def test_extended_selector_units():
    data = _toy_data()
    import analyze_baselines_primary as abp
    sc = abp.bm25_scores(data)
    kept, ordered = agep.select_date_then_bm25(data[1], sc["p2"])
    # post-query passage is ineligible; k = #open = 2 so the one eligible passage is kept
    assert "postq" not in kept and "open2" in kept
    kept2, ordered2 = agep.select_bm25_recency(data[0], sc["p1"], 1.0)
    assert len(kept2) == 1  # k = #open passages = 1


@pytest.mark.skipif(not (HERE / "outputs" / "courtlistener_primary_verification.json").exists(),
                    reason="stored outputs/ are not in a bare clone")
def test_reported_propagation_and_comparators():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = agep.compute(data, n_draws=2000, seed=agep.SEED)
    p = res["propagation"]
    assert p["status_counts"] == {"open": 179, "narrowed": 36, "closed": 21, "cautionary": 7}
    assert p["closed_carrying_pairs"] == 20
    ii = p["instance_independent_model"]
    assert ii["expected_closed_cleared"] == pytest.approx(16.72, abs=0.01)
    assert ii["expected_open_dropped"] == pytest.approx(8.03, abs=0.01)
    assert ii["prob_exact_oracle_decision"] == pytest.approx(2.26e-6, rel=0.05)
    ce = p["closing_edge_clustered_model"]
    assert ce["closing_edges"] == 9
    assert ce["closed_instance_covered_by_closing_edges"] == 21
    assert ce["prob_all_covered_closed_cleared"] == pytest.approx((1 - 33 / 162) ** 9, abs=1e-6)
    rows = {r["selector"]: r for r in res["comparators"]["rows"]}
    # oracle is exact; no deterministic or hybrid selector is
    assert rows["Oracle validity interval (= gate only)"]["closed_inst_cleared"] == 21
    assert rows["Oracle validity interval (= gate only)"]["open_inst_dropped"] == 0
    assert rows["Date then BM25 top-k"]["closed_inst_cleared"] == 10
    assert rows["BM25 x recency (lambda=1.0)"]["closed_inst_cleared"] == 13
    for name, r in rows.items():
        if name.startswith("Oracle"):
            continue
        assert r["closed_inst_cleared"] < 21 or r["open_inst_dropped"] > 0
    if OUT_JSON.exists():
        stored = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        assert stored["propagation"]["instance_independent_model"]["expected_closed_cleared"] == pytest.approx(16.72, abs=0.01)
