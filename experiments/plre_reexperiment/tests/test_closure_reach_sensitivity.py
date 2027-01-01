"""Guards the reach-only closure sensitivity from the released predictions (offline).

The unit test checks the reading-specific removal sets on the committed
100-pair data and closing-edge table; the integration test checks the reported
values (skips on a bare clone without stored predictions under outputs/).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_closure_reach_sensitivity as acrs  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
EDGES = HERE / "data" / "authority_graph_edges.csv"


def _data():
    return [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]


def _edges():
    return list(csv.DictReader(EDGES.open(encoding="utf-8")))


def _removal(data, edges, relations):
    targets = acrs.closing_targets(edges, relations)
    inst = pairs = 0
    for r in data:
        drop = [p["doc_id"] for p in r["passages"]
                if p.get("validity_status") == "closed" and p["doc_id"] in targets]
        inst += len(drop)
        pairs += int(bool(drop))
    return inst, pairs


def test_removal_set_counts():
    data, edges = _data(), _edges()
    assert _removal(data, edges, acrs.READINGS["csl"]["relations"]) == (21, 20)
    assert _removal(data, edges, acrs.READINGS["literal"]["relations"]) == (4, 4)
    assert _removal(data, edges, acrs.READINGS["broad"]["relations"]) == (19, 19)
    targets = acrs.closing_targets(edges, acrs.READINGS["literal"]["relations"])
    assert targets == {"t_andersen_2023"}


@pytest.mark.skipif(not (HERE / "outputs" / "preds_vigil_no_gate_seed0.jsonl").exists(),
                    reason="stored outputs/ are not in a bare clone")
def test_reported_closure_reach_sensitivity():
    res = acrs.compute(_data(), HERE)
    v = res["verification"]
    assert v["csl_reading_equals_stored_matched_disagreements"] == 0
    assert v["pairs_without_drop"] == 80
    assert v["same_prompt_two_runs_agree"] == 80
    assert res["no_gate_s0"]["F1"] == pytest.approx(0.8571, abs=1e-4)
    assert res["matched_csl_s0"]["F1"] == pytest.approx(0.8529, abs=1e-4)
    lit = res["readings"]["literal"]
    assert lit["removed_instances"] == 4 and lit["removed_pairs"] == 4
    assert lit["resolved_pairs"] == 99 and len(lit["unresolved"]) == 1
    assert lit["metrics_resolved"]["F1"] == pytest.approx(0.8571, abs=1e-4)
    assert lit["F1_range_over_unresolved"] == [pytest.approx(0.8451, abs=1e-4), pytest.approx(0.8571, abs=1e-4)]
    assert lit["changed_vs_no_gate"] == []
    brd = res["readings"]["broad"]
    assert brd["removed_instances"] == 19 and brd["removed_pairs"] == 19
    assert brd["resolved_pairs"] == 99 and len(brd["unresolved"]) == 1
    assert brd["metrics_resolved"]["F1"] == pytest.approx(0.8696, abs=1e-4)
    assert brd["F1_range_over_unresolved"] == [pytest.approx(0.8571, abs=1e-4), pytest.approx(0.8696, abs=1e-4)]
    assert brd["changed_vs_no_gate"] == ["plre_00017"]
    csl = res["readings"]["csl"]
    assert csl["resolved_pairs"] == 100 and csl["metrics_resolved"]["F1"] == pytest.approx(0.8529, abs=1e-4)
