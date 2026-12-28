"""Guards the prompt-matched gate numbers quoted in the paper.

`gate_only_matched` keeps the system prompt of `vigil_no_gate` and only drops
closed passages, so the contrast isolates passage removal from prompt wording.
If a prediction file changes, these tests fail instead of leaving the text stale.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))


def _load():
    data_path = HERE / "data" / "plre_test_100.confirmed.jsonl"
    matched = HERE / "outputs" / "matched_gate" / "gpt4o_matched_seed0_full.jsonl"
    if not matched.exists():
        pytest.skip("matched-gate predictions not present (outputs/ is local)")
    import analyze_matched_gate as amg

    data = amg.load_jsonl(data_path)
    sets = amg.load_gpt4o(HERE / "outputs", data)
    return amg.analyze(sets)


@pytest.fixture(scope="module")
def res():
    return _load()


def test_condition_scores(res):
    c = res["conditions"]["gate_only_matched"]
    assert (c["n"], round(c["P"], 3), round(c["R"], 3), round(c["F1"], 3), round(c["stale_cite"], 3)) == (100, 0.763, 0.967, 0.853, 0.0)
    assert round(res["conditions"]["vigil_no_gate"]["F1"], 3) == 0.857
    assert round(res["conditions"]["gate_only"]["F1"], 3) == 0.896
    assert round(res["conditions"]["vigil_full"]["F1"], 3) == 0.806


def test_prompt_matched_contrast(res):
    c = res["contrasts"]["gate_only_matched vs vigil_no_gate"]
    assert (c["n"], c["fixed"], c["broken"]) == (100, 1, 1)
    assert c["fixed_ids"] == ["plre_00017"] and c["broken_ids"] == ["plre_00023"]
    assert (c["b"], c["c"]) == (0, 2)
    assert abs(c["p"] - 0.5) < 1e-9
    assert (c["same_input"], c["same_changed"]) == (80, 0)
    assert (c["diff_input"], c["diff_changed"]) == (20, 2)
    assert round(c["dF1_a_minus_b"], 3) == -0.004


def test_prompt_confounded_contrast_is_larger(res):
    c = res["contrasts"]["gate_only vs vigil_no_gate"]
    assert (c["fixed"], c["broken"]) == (4, 1)
    assert (c["same_input"], c["same_changed"]) == (80, 3)
    assert c["same_changed_ids"] == ["plre_00034", "plre_00070", "plre_00094"]
    assert (c["diff_input"], c["diff_changed"]) == (20, 2)


def test_matched_vs_gate_only_differs_only_by_prompt(res):
    c = res["contrasts"]["gate_only_matched vs gate_only"]
    assert (c["same_input"], c["same_changed"]) == (100, 5)
    assert (c["fixed"], c["broken"]) == (1, 4)
    assert round(c["dF1_a_minus_b"], 3) == -0.043


def test_seed1_distractor_subset(res):
    m = res["seed1_subset"]["gate_only_matched vs vigil_no_gate"]
    assert (m["n"], m["fixed"], m["broken"]) == (20, 2, 1)
    g = res["seed1_subset"]["gate_only vs vigil_no_gate"]
    assert (g["n"], g["fixed"], g["broken"]) == (20, 2, 0)
    p = res["pooled_20pairs"]
    assert p["gate_only_matched"] == [3, 2]
    assert p["gate_only"] == [3, 1]
    assert p["matched_seed0"] == [1, 1] and p["matched_seed1"] == [2, 1]
