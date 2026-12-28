"""Guards the cross-model numbers quoted in the paper appendix.

The predictions live in outputs/crossmodel/ (local, git-ignored); when they
are absent the tests skip so a fresh clone still runs.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))


@pytest.fixture(scope="module")
def res():
    import analyze_crossmodel as ac

    cross = HERE / "outputs" / "crossmodel"
    if not cross.exists() or not any(cross.glob("preds_*_seed*.jsonl")):
        pytest.skip("cross-model predictions not present (outputs/ is local)")
    data = ac.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    models = ac.load_models(HERE / "outputs", cross)
    return ac.analyze(data, models)


def test_gemini_condition_scores(res):
    m0 = res["models"]["gemini-3.5-flash-lite"]["conditions"]
    assert [round(m0[c]["F1"], 3) for c in ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")] == [0.857, 0.800, 0.743, 0.761]
    m1 = res["models"]["gemini-3.5-flash-lite (seed 1)"]["conditions"]
    assert [round(m1[c]["F1"], 3) for c in ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")] == [0.806, 0.812, 0.706, 0.735]


def test_partial_groq_models(res):
    assert res["models"]["gpt-oss-120b"]["conditions"]["vigil_full"]["n"] == 64
    assert round(res["models"]["gpt-oss-120b"]["conditions"]["vigil_full"]["F1"], 3) == 0.927
    assert res["models"]["qwen3.8-27b"]["conditions"]["vigil_full"]["n"] == 75
    assert round(res["models"]["qwen3.8-27b"]["conditions"]["vigil_full"]["F1"], 3) == 0.735
    sub = res["models"]["gpt-oss-20b"]["conditions"]
    assert sub["gate_only_matched"]["n"] == 39
    assert round(sub["gate_only_matched"]["F1"], 3) == 0.897
    assert round(sub["vigil_no_gate"]["F1"], 3) == 0.897


@pytest.mark.parametrize("label,fix,broken,same_changed,same_n,diff_changed,diff_n", [
    ("gpt-4o-2024-08-06", 1, 1, 0, 80, 2, 20),
    ("gemini-3.5-flash-lite", 0, 1, 0, 80, 1, 20),
    ("gemini-3.5-flash-lite (seed 1)", 0, 2, 0, 80, 2, 20),
    ("gpt-oss-20b", 2, 2, 0, 19, 4, 20),
])
def test_prompt_matched_contrast_across_models(res, label, fix, broken, same_changed, same_n, diff_changed, diff_n):
    c = res["models"][label]["contrasts"]["gate_only_matched vs vigil_no_gate"]
    assert (c["fixed"], c["broken"]) == (fix, broken)
    assert (c["same_changed"], c["same_input"]) == (same_changed, same_n)
    assert (c["diff_changed"], c["diff_input"]) == (diff_changed, diff_n)


def test_identical_input_never_changed_under_matched_prompt(res):
    for label, m in res["models"].items():
        c = m["contrasts"].get("gate_only_matched vs vigil_no_gate")
        if c is not None:
            assert c["same_changed"] == 0


def test_gate_only_prompt_contrast(res):
    g0 = res["models"]["gemini-3.5-flash-lite"]["contrasts"]["gate_only vs vigil_no_gate"]
    assert (g0["fixed"], g0["broken"], g0["same_changed"]) == (5, 1, 3)
    g1 = res["models"]["gemini-3.5-flash-lite (seed 1)"]["contrasts"]["gate_only vs vigil_no_gate"]
    assert (g1["fixed"], g1["broken"], g1["same_changed"]) == (7, 1, 6)


def test_label_display_contrast_is_model_dependent(res):
    g0 = res["models"]["gemini-3.5-flash-lite"]["contrasts"]["vigil_full vs gate_only"]
    assert (g0["fixed"], g0["broken"]) == (5, 1)
    g1 = res["models"]["gemini-3.5-flash-lite (seed 1)"]["contrasts"]["vigil_full vs gate_only"]
    assert (g1["fixed"], g1["broken"]) == (5, 6)
    f = res["models"]["gpt-4o-2024-08-06"]["contrasts"]["vigil_full vs gate_only"]
    assert (f["fixed"], f["broken"]) == (1, 8)


def test_inter_model_agreement(res):
    ag = res["agreement"]
    a = ag["gate_only_matched|gemini-3.5-flash-lite|gpt-4o-2024-08-06"]
    assert (a["n"], round(a["agree"], 3), round(a["kappa"], 3)) == (100, 0.880, 0.748)
    b = ag["vigil_full|gemini-3.5-flash-lite|gpt-4o-2024-08-06"]
    assert (b["n"], round(b["agree"], 3), round(b["kappa"], 3)) == (100, 0.870, 0.725)
    c = ag["vigil_full|gemini-3.5-flash-lite|gpt-oss-120b"]
    assert (c["n"], round(c["agree"], 3), round(c["kappa"], 3)) == (64, 0.938, 0.855)
    d = ag["vigil_full|gpt-4o-2024-08-06|qwen3.8-27b"]
    assert (d["n"], round(d["agree"], 3), round(d["kappa"], 3)) == (75, 0.813, 0.611)
