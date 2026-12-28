"""Guards the LOAO condition-selection decomposition quoted in Appendix K.10
and Limitations ("Split structure").

Every value is recomputed offline from the confirmed 100-pair file and the
published predictions under outputs/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_error_anatomy as aea  # noqa: E402
import analyze_inference as ai  # noqa: E402
import analyze_loao_instability as al  # noqa: E402


@pytest.fixture(scope="module")
def result():
    preds = HERE / "outputs"
    cross = preds / "crossmodel"
    if not (cross / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    data = aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    pairs = {r["pair_id"]: r for r in data}
    strata = ai.load_strata(preds, cross)
    return al.compute_all(data, strata, pairs)


def test_gemini_seed1_selection_margins(result):
    r = result["by_stratum"]["gemini_s1"]
    assert r["global_choice"] == "gate_only"
    assert r["global_f1"] == pytest.approx(0.8125, abs=1e-9)
    assert r["global_margin_pairs"] == pytest.approx(0.653, abs=0.01)
    assert r["macro_transferred"] == pytest.approx(0.7712, abs=1e-4)
    assert r["macro_global_choice"] == pytest.approx(0.8104, abs=1e-4)
    assert r["macro_oracle"] == pytest.approx(0.8414, abs=1e-4)
    assert r["gap"] == pytest.approx(0.0392, abs=1e-4)
    assert r["n_switched_folds"] == 3
    folds = {f["held_out"]: f for f in r["folds"]}
    # the three folds that switch: chosen on the other four with a one-pair lead
    for arch, margin, loss in (("output reproduction", 0.57, 0.0641),
                               ("privacy / publicity", 0.65, 0.0659),
                               ("training-data ingestion", 0.65, 0.0659)):
        f = folds[arch]
        assert f["chosen"] == "vigil_full"
        assert f["train_margin_pairs"] == pytest.approx(margin, abs=0.01)
        assert f["loss_vs_global"] == pytest.approx(loss, abs=1e-3)
    # the other two keep gate_only and lose nothing
    assert folds["deployment / product liability"]["chosen"] == "gate_only"
    assert folds["deployment / product liability"]["loss_vs_global"] == pytest.approx(0.0, abs=1e-9)
    assert folds["model-weight release"]["chosen"] == "gate_only"
    assert folds["model-weight release"]["loss_vs_global"] == pytest.approx(0.0, abs=1e-9)


def test_gemini_seed1_per_archetype_confusion(result):
    conf = {r["archetype"]: r for r in result["conf"]["gemini_s1"]}

    def cm(row, cond):
        c = row[cond]
        return (c["tp"], c["fp"], c["fn"], c["tn"])

    assert cm(conf["deployment / product liability"], "full") == (6, 3, 0, 11)
    assert cm(conf["deployment / product liability"], "gate") == (6, 5, 0, 9)
    assert cm(conf["model-weight release"], "full") == (4, 1, 2, 13)
    assert cm(conf["model-weight release"], "gate") == (3, 0, 3, 14)
    assert cm(conf["output reproduction"], "full") == (5, 2, 1, 12)
    assert cm(conf["output reproduction"], "gate") == (5, 1, 1, 13)
    assert cm(conf["privacy / publicity"], "full") == (6, 2, 0, 12)
    assert cm(conf["privacy / publicity"], "gate") == (6, 1, 0, 13)
    assert cm(conf["training-data ingestion"], "full") == (6, 2, 0, 12)
    assert cm(conf["training-data ingestion"], "gate") == (6, 1, 0, 13)
    assert conf["deployment / product liability"]["f1_diff"] == pytest.approx(0.094, abs=0.002)
    assert conf["output reproduction"]["f1_diff"] == pytest.approx(-0.064, abs=0.002)
    flips = [f for row in result["conf"]["gemini_s1"] for f in row["flips"]]
    assert len(flips) == 11
    assert sum(1 for f in flips if f["better"] == "full") == 5
    assert sum(1 for f in flips if f["better"] == "gate") == 6


def test_stable_and_gpt_oss_replications(result):
    g0 = result["by_stratum"]["gpt4o_s0"]
    assert g0["global_choice"] == "gate_only"
    assert g0["macro_transferred"] == pytest.approx(0.8972, abs=1e-4)
    assert g0["macro_global_choice"] == pytest.approx(0.9060, abs=1e-4)
    assert g0["n_switched_folds"] == 1
    assert g0["gap"] == pytest.approx(0.0088, abs=1e-4)
    g1 = result["by_stratum"]["gpt4o_s1"]
    assert g1["gap"] == pytest.approx(0.0, abs=1e-9) and g1["n_switched_folds"] == 0
    m0 = result["by_stratum"]["gemini_s0"]
    assert m0["global_choice"] == "vigil_full" and m0["gap"] == pytest.approx(0.0, abs=1e-9)
    o0 = result["by_stratum"]["gpt_oss_20b_s0"]
    assert o0["global_choice"] == "gate_only_matched"
    assert o0["macro_transferred"] == pytest.approx(0.6356, abs=1e-4)
    assert o0["macro_global_choice"] == pytest.approx(0.6580, abs=1e-4)
    assert o0["n_switched_folds"] == 2
    assert o0["gap"] == pytest.approx(0.0224, abs=1e-4)
