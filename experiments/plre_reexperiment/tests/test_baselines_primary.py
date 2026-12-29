"""Guards the retrieval-stage comparator audit on the primary 100-pair set.

Unit tests use a two-pair synthetic example; the integration test runs only when
the stored predictions and the CourtListener verification under outputs/ are
present (they are the authors' internal stored outputs, not included in the supplementary archive).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_baselines_primary as abp  # noqa: E402


def _toy_pairs():
    return [
        {
            "pair_id": "p1", "gold": "NO", "query_date": "2024-06-01",
            "product_attribute": "model trained on scraped books",
            "risk_theory": "copyright infringement - training data",
            "passages": [
                {"doc_id": "closed1", "decision_date": "2019-01-01", "score": 0.9,
                 "rank": 1, "validity_status": "closed", "text": "book training fair use closed"},
                {"doc_id": "open1", "decision_date": "2023-01-01", "score": 0.8,
                 "rank": 2, "validity_status": "open", "text": "model weights release"},
            ],
        },
        {
            "pair_id": "p2", "gold": "YES", "query_date": "2022-01-01",
            "product_attribute": "output reproduction",
            "risk_theory": "copyright infringement - output",
            "passages": [
                {"doc_id": "open2", "decision_date": "2021-01-01", "score": 0.95,
                 "rank": 1, "validity_status": "open", "text": "output reproduction infringing"},
                {"doc_id": "postq", "decision_date": "2023-05-01", "score": 0.9,
                 "rank": 2, "validity_status": "open", "text": "later open decision"},
            ],
        },
    ]


def test_bm25_and_selectors_units():
    pairs = _toy_pairs()
    sc = abp.bm25_scores(pairs)
    assert set(sc) == {"p1", "p2"}
    assert all(isinstance(v, float) for v in sc["p1"].values())
    # oracle interval removes the closed passage only
    kept, ordered = abp.select_oracle_interval(pairs[0])
    assert kept == {"open1"} and ordered == ["open1"]
    # date filter removes the post-query passage (open2/postq)
    kept, ordered = abp.select_date_filter(pairs[1])
    assert kept == {"open2"} and ordered == ["open2"]
    # citation-only removes nothing here
    kept, _ = abp.select_citation_only(pairs[0], {"closed1"})
    assert kept == {"open1"}
    # recency decay top-k keeps k = #open passages
    kept, _ = abp.select_recency_topk(pairs[0], 1.0)
    assert len(kept) == 1


def test_row_metrics_counts():
    pairs = _toy_pairs()
    row = abp._row_for(pairs, abp.select_oracle_interval)
    assert row["closed_inst_total"] == 1 and row["closed_inst_cleared"] == 1
    assert row["open_inst_total"] == 3 and row["open_inst_dropped"] == 0
    row2 = abp._row_for(pairs, abp.select_date_filter)
    assert row2["closed_inst_cleared"] == 0 and row2["open_inst_dropped"] == 1


@pytest.fixture(scope="module")
def result():
    preds = HERE / "outputs"
    if not (preds / "courtlistener_primary_verification.json").exists():
        pytest.skip("stored predictions / verification not present (outputs/ is local)")
    data = [__import__("json").loads(l) for l in
            (HERE / "data" / "plre_test_100.confirmed.jsonl").read_text(encoding="utf-8").splitlines()
            if l.strip()]
    return abp.compute_all(data, preds, preds / "courtlistener_primary_verification.json")


def test_primary_selector_numbers(result):
    rows = {r["method"]: r for r in result["rows"]}
    o = rows["Oracle validity interval (= gate only)"]
    assert (o["closed_inst_cleared"], o["closed_pairs_cleared"], o["open_inst_dropped"]) == (21, 20, 0)
    d = rows["Exact-date filter"]
    assert (d["closed_inst_cleared"], d["open_inst_dropped"], d["open_pairs_dropped"]) == (0, 11, 11)
    b = rows["BM25 top-k"]
    assert (b["closed_inst_cleared"], b["closed_pairs_cleared"], b["open_inst_dropped"]) == (10, 9, 29)
    r = rows["Recency-decay (lambda=1, top-k)"]
    assert (r["closed_pairs_cleared"], r["open_inst_dropped"], r["top1_closed_pairs"]) == (16, 13, 1)
    c = rows["Citation-only (no validity)"]
    assert (c["closed_inst_cleared"], c["closed_pairs_cleared"], c["open_inst_dropped"]) == (10, 10, 0)
    assert result["graph_closed_docs"] == ["t_oracle_fedcir_2018", "t_oracle_fedcir_2018b"]


def test_sweeps_and_stored(result):
    lam = {round(r["lambda"], 2): r for r in result["lambda_sweep"]}
    assert lam[0.0]["closed_pairs_cleared"] == 1
    assert lam[5.0]["closed_pairs_cleared"] == 17 and lam[5.0]["open_pairs_dropped"] == 12
    tau = {round(r["tau"], 2): r for r in result["threshold_sweep"]}
    assert tau[0.8]["closed_pairs_cleared"] == 19 and tau[0.8]["open_pairs_dropped"] == 68
    st = {s["condition"]: s for s in result["stored"]}
    assert round(st["gate_only"]["seed0_F1"], 3) == 0.896
    assert st["gate_only"]["calls_per_pair"] == 1 and st["b5"]["calls_per_pair"] == 3
    assert st["posthoc_filter"]["calls_per_pair"] == 2
    assert round(st["b5"]["seed0_stale_rate"], 2) == 1.41
