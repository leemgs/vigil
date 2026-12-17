"""Guards the numbers reported for the label-display counterfactual.

The paper's Appendix I quotes these counts; if a prediction file or the pair
file changes, this test fails instead of leaving the text stale.  The seed-0
block pins the numbers of Table~\ref{tab:label_pairs}; the seed-1 block pins the
replication that §5.4 and App.~I report.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))


def load_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


@pytest.fixture(scope="module")
def result():
    return _analyse_seed(0)


def _analyse_seed(seed: int):
    from analyze_label_effect import OTHER_SYSTEMS, analyse

    data = load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    preds = {}
    for system in ("vigil_full", "gate_only", *OTHER_SYSTEMS):
        path = HERE / "outputs" / f"preds_{system}_seed{seed}.jsonl"
        if not path.exists():
            pytest.skip(f"missing {path.name}")
        preds[system] = {row["pair_id"]: row for row in load_jsonl(path)}
    return analyse(data, preds, seed)


@pytest.fixture(scope="module")
def result_seed1():
    return _analyse_seed(1)


def test_set_shape(result):
    assert result["n"] == 100
    assert result["n_pos"] == 30
    assert result["n_neg"] == 70


def test_condition_scores(result):
    full, gate = result["counts"]["vigil_full"], result["counts"]["gate_only"]
    assert (full["tp"], full["fp"], full["fn"], full["tn"]) == (29, 13, 1, 57)
    assert (gate["tp"], gate["fp"], gate["fn"], gate["tn"]) == (30, 7, 0, 63)
    assert round(full["f1"], 3) == 0.806
    assert round(gate["f1"], 3) == 0.896


def test_false_positive_decomposition(result):
    assert len(result["fps"]) == 13
    assert len(result["label_induced"]) == 7
    assert len(result["both_wrong"]) == 6
    assert result["weak_induced"] == 4
    assert result["open_only_induced"] == 3
    assert result["non_distractor_label_induced"] == 4


def test_flips_and_mcnemar(result):
    assert result["a_yes_b_no"] == 7
    assert result["a_no_b_yes"] == 2
    assert abs(result["mcnemar_p"] - 0.1797) < 0.001


def test_strata(result):
    weak, open_only = result["strata"]
    assert (weak["n_vigil_full"], weak["fp_vigil_full"]) == (30, 7)
    assert (open_only["n_vigil_full"], open_only["fp_vigil_full"]) == (40, 6)
    assert (weak["fp_gate_only"], open_only["fp_gate_only"]) == (4, 3)


def test_single_false_negative_is_a_gating_cost(result):
    assert result["fn_pairs"] == ["plre_00023"]
    assert all(v == "YES" for v in result["fn_other"]["plre_00023"].values())


def test_gate_gain_against_no_gate(result):
    vu = result["vs_ungated"]
    assert len(vu["fixed"]) == 4
    assert vu["broken"] == ["plre_00012"]
    assert abs(vu["mcnemar_p"] - 0.375) < 0.001


# --- seed 1: the replication reported in §5.4 and App. I -------------------


def test_seed1_condition_scores(result_seed1):
    full, gate = result_seed1["counts"]["vigil_full"], result_seed1["counts"]["gate_only"]
    assert (full["tp"], full["fp"], full["fn"], full["tn"]) == (29, 15, 1, 55)
    assert (gate["tp"], gate["fp"], gate["fn"], gate["tn"]) == (30, 6, 0, 64)
    assert round(full["f1"], 3) == 0.784
    assert round(gate["f1"], 3) == 0.909


def test_seed1_false_positive_decomposition(result_seed1):
    assert len(result_seed1["fps"]) == 15
    assert len(result_seed1["label_induced"]) == 9
    assert len(result_seed1["both_wrong"]) == 6
    assert result_seed1["weak_induced"] == 5
    assert result_seed1["open_only_induced"] == 4
    assert result_seed1["non_distractor_label_induced"] == 6


def test_seed1_flips_and_mcnemar(result_seed1):
    assert result_seed1["a_yes_b_no"] == 9
    assert result_seed1["a_no_b_yes"] == 1
    assert abs(result_seed1["mcnemar_p"] - 0.0215) < 0.001


def test_seed1_strata(result_seed1):
    weak, open_only = result_seed1["strata"]
    assert (weak["n_vigil_full"], weak["fp_vigil_full"]) == (30, 8)
    assert (open_only["n_vigil_full"], open_only["fp_vigil_full"]) == (40, 7)
    assert (weak["fp_gate_only"], open_only["fp_gate_only"]) == (3, 3)


def test_seed1_gate_gain_against_no_gate(result_seed1):
    vu = result_seed1["vs_ungated"]
    assert len(vu["fixed"]) == 5
    assert vu["broken"] == []
    assert abs(vu["mcnemar_p"] - 0.0625) < 0.001


# --- per-archetype ordering: the claim of App. I.1 --------------------------


def test_label_penalty_holds_in_every_archetype(result, result_seed1):
    """App. I.1 states the label-carrying condition is below gate only in four
    of five archetypes and equal in the fifth, at both seeds."""
    for res in (result, result_seed1):
        arch = res["archetypes"]
        assert len(arch) == 5
        assert all(row["n"] == 20 and row["n_pos"] == 6 for row in arch)
        below = [row for row in arch if row["f1_vigil_full"] < row["f1_gate_only"] - 1e-9]
        assert len(below) == 4
        equal = {row["archetype"] for row in arch} - {row["archetype"] for row in below}
        assert equal == {"model-weight release"}
