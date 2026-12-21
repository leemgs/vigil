"""Guards the exact three-channel decomposition quoted in Section 5.2 and
Appendix N.

Every value is recomputed offline from the confirmed 100-pair file and the
published predictions (GPT-4o, Gemini 3.5 Flash-Lite, Qwen2.5-7B-Instruct).
Bootstrap CIs are not pinned here (they depend on the resample count); point
estimates, discordant counts and exact McNemar p-values are.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_channel_decomposition as acd  # noqa: E402
import analyze_error_anatomy as aea  # noqa: E402


@pytest.fixture(scope="module")
def result():
    preds = HERE / "outputs"
    if not (preds / "crossmodel" / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    data = aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    pairs = {r["pair_id"]: r for r in data}
    strata = acd.load_strata(preds)
    return acd.compute_all(data, strata, pairs, n_boot=2000)


def _stratum(result, sid):
    return next(s for s in result["per_stratum"] if s["stratum"] == sid)


def test_strata_and_condition_f1(result):
    assert [s["stratum"] for s in result["per_stratum"]] == [
        "gpt4o_s0", "gemini_s0", "gemini_s1", "qwen_s0", "qwen_s1",
        "qwen_s2", "qwen_s3", "qwen_s4", "gpt4o_s1_distractors20"]
    g0 = _stratum(result, "gpt4o_s0")
    assert g0["n"] == 100
    assert g0["f1"]["vigil_no_gate"] == pytest.approx(0.8571, abs=1e-3)
    assert g0["f1"]["gate_only_matched"] == pytest.approx(0.8529, abs=1e-3)
    assert g0["f1"]["gate_only"] == pytest.approx(0.8955, abs=1e-3)
    assert g0["f1"]["vigil_full"] == pytest.approx(0.8056, abs=1e-3)
    assert _stratum(result, "gpt4o_s1_distractors20")["n"] == 20


def test_gpt4o_seed0_channels(result):
    ch = _stratum(result, "gpt4o_s0")["channels"]
    assert ch["removal"]["d_f1"] == pytest.approx(-0.0042, abs=1e-3)
    assert (ch["removal"]["fixed"], ch["removal"]["broken"]) == (1, 1)
    assert (ch["removal"]["b"], ch["removal"]["c"]) == (0, 2)
    assert ch["removal"]["p"] == pytest.approx(0.5, abs=1e-9)
    assert ch["announcement"]["d_f1"] == pytest.approx(0.0426, abs=1e-3)
    assert (ch["announcement"]["fixed"], ch["announcement"]["broken"]) == (4, 1)
    assert (ch["announcement"]["b"], ch["announcement"]["c"]) == (2, 3)
    assert ch["label_display"]["d_f1"] == pytest.approx(-0.090, abs=1e-3)
    assert (ch["label_display"]["fixed"], ch["label_display"]["broken"]) == (1, 8)
    assert (ch["label_display"]["b"], ch["label_display"]["c"]) == (7, 2)
    assert ch["label_display"]["p"] == pytest.approx(0.1797, abs=1e-3)
    assert ch["total"]["d_f1"] == pytest.approx(-0.0516, abs=1e-3)


def test_other_strata_channels(result):
    g0 = _stratum(result, "gemini_s0")["channels"]
    assert g0["removal"]["d_f1"] == pytest.approx(-0.0177, abs=1e-3)
    assert g0["announcement"]["d_f1"] == pytest.approx(0.0571, abs=1e-3)
    assert g0["label_display"]["d_f1"] == pytest.approx(0.0571, abs=1e-3)
    assert g0["total"]["d_f1"] == pytest.approx(0.0966, abs=1e-3)
    g1 = _stratum(result, "gemini_s1")["channels"]
    assert g1["announcement"]["d_f1"] == pytest.approx(0.1066, abs=1e-3)
    assert g1["label_display"]["d_f1"] == pytest.approx(-0.0065, abs=1e-3)
    q0 = _stratum(result, "qwen_s0")["channels"]
    assert q0["removal"]["d_f1"] == pytest.approx(0.0, abs=1e-9)
    assert q0["label_display"]["d_f1"] == pytest.approx(-0.0758, abs=1e-3)
    assert q0["label_display"]["b"] == 0 and q0["label_display"]["c"] == 9
    d20 = _stratum(result, "gpt4o_s1_distractors20")["channels"]
    assert d20["label_display"]["d_f1"] == pytest.approx(-0.2564, abs=1e-3)


def test_pooled_and_family_means(result):
    p = result["pooled"]
    assert p["removal"]["d_f1"] == pytest.approx(-0.0054, abs=1e-3)
    assert (p["removal"]["fixed"], p["removal"]["broken"]) == (12, 14)
    assert (p["removal"]["b"], p["removal"]["c"]) == (11, 15)
    assert p["removal"]["p"] == pytest.approx(0.5572, abs=1e-3)
    assert p["announcement"]["d_f1"] == pytest.approx(0.0274, abs=1e-3)
    assert (p["announcement"]["fixed"], p["announcement"]["broken"]) == (34, 25)
    assert (p["announcement"]["b"], p["announcement"]["c"]) == (45, 14)
    assert p["announcement"]["p"] < 1e-4
    assert p["label_display"]["d_f1"] == pytest.approx(-0.0477, abs=1e-3)
    assert (p["label_display"]["fixed"], p["label_display"]["broken"]) == (22, 41)
    assert (p["label_display"]["b"], p["label_display"]["c"]) == (16, 47)
    assert p["label_display"]["p"] == pytest.approx(0.00012, abs=1e-5)
    assert p["total"]["d_f1"] == pytest.approx(-0.0257, abs=1e-3)
    assert (p["total"]["fixed"], p["total"]["broken"]) == (32, 44)
    assert p["total"]["p"] == pytest.approx(0.731, abs=1e-3)
    assert p["removal"]["n"] == 800
    fam = result["family"]
    assert fam["gpt4o"]["removal"] == pytest.approx(-0.0042, abs=1e-3)
    assert fam["gpt4o"]["label_display"] == pytest.approx(-0.090, abs=1e-3)
    assert fam["gemini"]["announcement"] == pytest.approx(0.0819, abs=1e-3)
    assert fam["gemini"]["label_display"] == pytest.approx(0.0253, abs=1e-3)
    assert fam["qwen"]["removal"] == pytest.approx(0.0028, abs=1e-3)
    assert fam["qwen"]["label_display"] == pytest.approx(-0.0692, abs=1e-3)
    # family-equal weighting: each model family counts once (Qwen is 5 of the 8 strata)
    assert result["family_seeds"] == {"gpt4o": 1, "gemini": 2, "qwen": 5}
    eq = result["family_equal_weight"]
    assert eq["removal"] == pytest.approx(-0.0084, abs=1e-3)
    assert eq["announcement"] == pytest.approx(0.0400, abs=1e-3)
    assert eq["label_display"] == pytest.approx(-0.0447, abs=1e-3)
    assert eq["total"] == pytest.approx(-0.0133, abs=1e-3)
    disc = result["family_discordant"]
    assert (disc["gpt4o"]["label_display"]["b"], disc["gpt4o"]["label_display"]["c"]) == (7, 2)
    assert (disc["gemini"]["label_display"]["b"], disc["gemini"]["label_display"]["c"]) == (9, 8)
    assert (disc["qwen"]["label_display"]["b"], disc["qwen"]["label_display"]["c"]) == (0, 37)
    assert disc["qwen"]["announcement"]["b"] == 41 and disc["qwen"]["announcement"]["c"] == 0
