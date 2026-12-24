"""Guards the external-baseline evaluation on the 100-pair benchmark.

Unit tests cover the metric helpers and the lexical stance heuristic; the
integration test recomputes the reported baselines from the committed pairs and
the committed pretrained-NLI score table (no outputs/ needed, no model call).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_external_baselines as aeb  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
NLI = HERE / "data" / "external_baseline_nli_scores.csv"


def test_top_k_pred_and_auroc():
    ids = [f"p{i}" for i in range(5)]
    score = {pid: float(i) for i, pid in enumerate(ids)}
    pred = aeb.top_k_pred(ids, score, k=2)
    assert [pid for pid in ids if pred[pid]] == ["p3", "p4"]
    gold = np.array([False, False, False, True, True])
    assert aeb.auroc(np.array([0.0, 0.1, 0.2, 0.9, 1.0]), gold) == pytest.approx(1.0)
    assert aeb.auroc(np.array([1.0, 0.9, 0.8, 0.1, 0.0]), gold) == pytest.approx(0.0)
    assert aeb.auroc(np.array([0.5, 0.5, 0.5, 0.5, 0.5]), gold) == pytest.approx(0.5)


def test_mcnemar_exact_and_wilson():
    a = np.array([True] * 10 + [False] * 10)
    b = np.array([True] * 10 + [True] * 10)
    # b_only=0 (a true and b false), c_only=10 (a false and b true)
    b_only, c_only, p = aeb.mcnemar_exact(a, b)
    assert (b_only, c_only) == (0, 10)
    assert p == pytest.approx(2 * 1 / 2 ** 10)
    lo, hi = aeb.wilson_ci(30, 100)
    assert 0.21 < lo < 0.23 and 0.38 < hi < 0.40


def test_rule_stance_heuristic():
    assert aeb.stance_score("The court held the copying was not fair use and the claim may proceed.") > 0
    assert aeb.stance_score("Summary judgment for the defendant: the output did not convey actual facts; no damages were shown.") <= 0


def test_nli_committed_scores_table_shape():
    with NLI.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 729  # 243 passages x 3 templates
    assert sorted({r["template"] for r in rows}) == ["P1H2", "P1H3", "P2H1"]
    pairs = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    n_pairs = 0
    seen = set()
    for r in pairs:
        for p in r["passages"]:
            seen.add((r["pair_id"], p["doc_id"]))
    assert len(seen) == 243


@pytest.fixture(scope="module")
def result():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    return aeb.compute(data, HERE, NLI)


def test_reported_external_baselines(result):
    by = {r["name"]: r for r in result["baselines"]}
    # reference + training-free baselines
    assert by["majority_no"]["F1"] == 0.0 and by["majority_no"]["Acc"] == pytest.approx(0.70)
    assert round(by["bm25_relevance"]["F1"], 3) == 0.500
    assert round(by["nli_zero_shot"]["F1"], 3) == 0.400
    assert round(by["rule_stance_sign"]["F1"], 3) == 0.429
    assert 0.52 <= by["lodo_stack"]["F1"] <= 0.54
    assert 0.64 <= by["lodo_stack_validity"]["F1"] <= 0.67
    # none of the external baselines beats the stored LLM conditions
    stored = result["stored_conditions"]
    if "vigil_no_gate" in stored:
        best = max(r["F1"] for r in result["baselines"])
        assert best < stored["vigil_no_gate"]["F1"]
        # every paired McNemar contrast is present
        for r in result["baselines"]:
            assert "vigil_no_gate" in r["mcnemar_vs_stored"]
    # recency-decay lambda sweep is non-degenerate
    sweep = {s["lambda"]: s for s in result["recency_lambda_sweep"]}
    assert sweep[0.1]["F1"] > sweep[1.0]["F1"]
    # all five oracle-validity stale rates are zero where YES is predicted
    assert by["bm25_oracle_validity"]["stale_yes_rate"] == 0.0
