"""Guards the Qwen2.5-7B-Instruct five-seed numbers cited in the paper appendix.

The predictions under outputs/openweight/qwen2.5-7b-instruct/ are the
downloaded Kaggle output of the released notebook (4 conditions x 5 seeds x
100 pairs = 2,000 calls).  When the files are absent (fresh clone) the tests
skip, so the offline suite still runs without the local outputs.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_openweight_multiseed as aom  # noqa: E402

PREDS = HERE / "outputs" / "openweight" / "qwen2.5-7b-instruct"
DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"


@pytest.fixture(scope="module")
def res():
    if not (PREDS / "preds_vigil_full_seed0.jsonl").exists():
        pytest.skip("open-weight predictions not present (outputs/ is local)")
    data = aom.load_jsonl(DATA)
    pairs = {r["pair_id"]: r for r in data}
    closed = aom.closed_ids_by_pair(data)
    seeds = [0, 1, 2, 3, 4]
    runs = aom.load_runs(PREDS, seeds, aom.CONDITIONS)
    return {
        "data": data,
        "seeds": seeds,
        "cond": aom.condition_table(runs, seeds, closed, pairs),
        "contrast": aom.contrast_table(runs, seeds, pairs),
        "nondist": aom.nondistractor_table(runs, seeds, data, pairs),
        "agree": aom.agreement_table(runs, seeds, data, HERE / "outputs", HERE / "outputs" / "crossmodel"),
    }


def test_condition_scores(res):
    c = res["cond"]
    assert round(c["vigil_full"]["F1_mean"], 3) == 0.797
    assert round(c["vigil_full"]["F1_std"], 3) == 0.021
    assert round(c["gate_only"]["F1_mean"], 3) == 0.866
    assert round(c["gate_only"]["F1_std"], 3) == 0.007
    assert round(c["gate_only_matched"]["F1_mean"], 3) == 0.871
    assert round(c["vigil_no_gate"]["F1_mean"], 3) == 0.868
    assert round(c["vigil_full"]["P_mean"], 3) == 0.824
    assert round(c["vigil_full"]["R_mean"], 3) == 0.773
    assert [round(x["F1"], 3) for x in c["gate_only"]["seeds"]] == [0.862, 0.866, 0.879, 0.862, 0.862]


def test_stale_citations(res):
    c = res["cond"]
    for cond in ("vigil_full", "gate_only", "gate_only_matched"):
        assert c[cond]["stale_total"] == 0
    ng = c["vigil_no_gate"]
    assert (ng["stale_total"], ng["cites_total"]) == (45, 773)
    assert round(ng["stale_total"] / ng["cites_total"], 3) == 0.058
    assert round(ng["stale_pair_min"], 3) == 0.080 and round(ng["stale_pair_max"], 3) == 0.090


def test_matched_removal_has_no_correction_surplus(res):
    p = res["contrast"]["removal_matched"]["pooled"]
    assert (p["fixed"], p["broken"]) == (11, 10)
    assert (p["b"], p["c"]) == (10, 11)
    assert p["p"] == pytest.approx(1.0)
    assert (p["same_ch"], p["same_in"]) == (0, 400)
    assert (p["diff_ch"], p["diff_in"]) == (21, 100)
    assert p["d_f1"] == pytest.approx(0.003, abs=0.001)


def test_announced_gate_prompt_is_a_yes_shift(res):
    p = res["contrast"]["gate_prompt"]["pooled"]
    assert (p["b"], p["c"]) == (41, 1)
    assert (p["fixed"], p["broken"]) == (18, 24)
    assert p["d_yes"] == pytest.approx(0.080, abs=0.001)
    assert p["d_f1"] == pytest.approx(-0.002, abs=0.002)


def test_label_display_shifts_qwen_toward_no(res):
    p = res["contrast"]["label_display"]["pooled"]
    assert (p["b"], p["c"]) == (0, 37)
    assert (p["fixed"], p["broken"]) == (11, 26)
    assert p["d_f1"] == pytest.approx(-0.069, abs=0.001)
    assert p["d_yes"] == pytest.approx(-0.074, abs=0.001)


def test_nondistractor_subset(res):
    nd = res["nondist"]
    assert nd["n"] == 80
    assert round(nd["conditions"]["gate_only_matched"]["mean"], 3) == 0.931
    assert round(nd["conditions"]["vigil_no_gate"]["mean"], 3) == 0.931
    assert round(nd["conditions"]["gate_only"]["mean"], 3) == 0.857
    assert round(nd["conditions"]["vigil_full"]["mean"], 3) == 0.835
    assert nd["matched_vs_nogate_changed"] == 0


def test_agreement_and_consensus(res):
    a = res["agree"]
    g = a["pairs"]["gpt-4o-2024-08-06|vigil_full"]
    assert g["n"] == 100 and round(g["agree"], 3) == 0.780 and round(g["kappa"], 3) == 0.523
    gem = a["pairs"]["gemini-3.5-flash-lite|gate_only"]
    assert round(gem["agree"], 3) == 0.860 and round(gem["kappa"], 3) == 0.692
    c = a["consensus"]
    if c is not None and c["n"] == 64 and len(c["models"]) == 5:
        assert (c["unanimous"], c["unanimous_correct"], c["majority_correct"]) == (44, 44, 60)
        assert (c["disagree"], c["disagree_with_error"]) == (20, 20)
