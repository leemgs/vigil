"""Guards the paired-inference numbers quoted in the abstract, §5.4 and Appendix K.6.

Every value is recomputed offline from the confirmed 100-pair file and the
published predictions.  The tests pin the mechanism asymmetry: removal under
the matched prompt has no correction surplus (pooled 3 corrected vs 6 broken,
p = 0.51), the prompt-confounded gate-only contrast corrects 16 vs 3
(p = 0.004), and label display shifts GPT-4o toward YES (16 vs 3, p = 0.004;
dYES +0.065) while Gemini does not replicate it (9 vs 8, p = 1.0).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_inference as ai  # noqa: E402


def test_clopper_pearson_matches_exact_binomial_limits():
    lo, hi = ai.clopper_pearson(0, 2)
    assert lo == 0.0 and abs(hi - 0.8419) < 1e-3
    lo, hi = ai.clopper_pearson(3, 9)
    assert abs(lo - 0.0749) < 1e-3 and abs(hi - 0.7007) < 1e-3
    lo, hi = ai.clopper_pearson(16, 19)
    assert abs(lo - 0.6042) < 1e-3 and abs(hi - 0.9662) < 1e-3
    lo, hi = ai.clopper_pearson(2, 2)
    assert abs(lo - 0.1581) < 1e-3 and hi == 1.0


def test_mcnemar_exact_values():
    assert ai.mcnemar_exact(0, 2) == pytest.approx(0.5)
    assert ai.mcnemar_exact(7, 2) == pytest.approx(0.1797, abs=1e-3)
    assert ai.mcnemar_exact(9, 1) == pytest.approx(0.0215, abs=1e-3)
    assert ai.mcnemar_exact(16, 3) == pytest.approx(0.0044, abs=1e-3)
    assert ai.mcnemar_exact(0, 0) == 1.0


@pytest.fixture(scope="module")
def loaded():
    preds = HERE / "outputs"
    cross = preds / "crossmodel"
    if not (cross / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    data = ai.aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    pairs = {r["pair_id"]: r for r in data}
    strata = ai.load_strata(preds, cross)
    return data, pairs, strata


@pytest.fixture(scope="module")
def pooled(loaded):
    _, pairs, strata = loaded
    return {r["family"]: r for r in ai.compute_pooled(strata, pairs)}


def test_matched_removal_pooled_has_no_correction_surplus(pooled):
    r = pooled["removal_matched"]
    assert (r["n"], r["n_strata"], r["b"], r["c"], r["fixed"], r["broken"]) == (339, 4, 3, 6, 3, 6)
    assert r["p"] == pytest.approx(0.5078, abs=1e-4)
    assert r["d_f1"] == pytest.approx(-0.0153, abs=1e-3)
    assert r["d_f1_ci"][0] < 0 < r["d_f1_ci"][1]
    assert r["d_acc_ci"][0] < 0 < r["d_acc_ci"][1]
    # the upper end bounds any removal benefit well below the prompt contrast
    assert r["d_f1_ci"][1] < 0.02


def test_gate_only_prompt_pooled_is_a_prompt_effect(pooled):
    r = pooled["gate_prompt"]
    assert (r["n"], r["b"], r["c"], r["fixed"], r["broken"]) == (300, 3, 16, 16, 3)
    assert r["p"] == pytest.approx(0.0044, abs=1e-4)
    assert r["d_f1"] == pytest.approx(0.052, abs=1e-3)
    assert r["d_f1_ci"][0] > 0
    assert r["d_yes"] == pytest.approx(-0.0433, abs=1e-3)


def test_label_display_is_gpt4o_specific(pooled):
    g = pooled["label_display_gpt4o"]
    assert (g["n"], g["b"], g["c"], g["fixed"], g["broken"]) == (200, 16, 3, 1, 18)
    assert g["p"] == pytest.approx(0.0044, abs=1e-4)
    assert g["d_yes"] == pytest.approx(0.065, abs=1e-3)
    assert g["d_yes_ci"][0] > 0
    assert g["d_f1"] == pytest.approx(-0.1077, abs=1e-3)
    assert g["d_f1_ci"][1] < 0
    m = pooled["label_display_gemini"]
    assert (m["n"], m["b"], m["c"]) == (200, 9, 8)
    assert m["p"] == pytest.approx(1.0)
    assert m["d_yes_ci"][0] < 0 < m["d_yes_ci"][1]


def test_prompt_alone_at_fixed_passages(pooled):
    r = pooled["matched_vs_gate_gpt4o"]
    assert (r["n"], r["b"], r["c"], r["fixed"], r["broken"]) == (100, 3, 2, 1, 4)
    assert r["d_f1"] == pytest.approx(-0.043, abs=2e-3)
    assert r["p"] == pytest.approx(1.0)


def test_gpt4o_seed0_matched_contrast(loaded):
    _, pairs, strata = loaded
    st = strata["gpt4o_s0"]
    ids = ai._common_ids(st, "gate_only_matched", "vigil_no_gate")
    r = ai.paired_stats(st["gate_only_matched"], st["vigil_no_gate"], ids, pairs, n_boot=2000)
    assert (r["n"], r["fixed"], r["broken"], r["b"], r["c"]) == (100, 1, 1, 0,2)
    assert r["p"] == pytest.approx(0.5)
    assert r["d_f1"] == pytest.approx(-0.0042, abs=1e-3)


def test_archetype_decomposition_sums(loaded):
    data, pairs, strata = loaded
    arch = ai.archetype_breakdown(strata, data, pairs)
    assert [a["archetype"] for a in arch] == sorted(a["archetype"] for a in arch)
    assert all(a["n"] == 20 and a["n_pos"] == 6 for a in arch)
    assert {a["archetype"]: (a["n_dist"], a["n_closed"]) for a in arch} == {
        "deployment / product liability": (3, 3),
        "model-weight release": (3, 3),
        "output reproduction": (7, 7),
        "privacy / publicity": (0, 0),
        "training-data ingestion": (7, 8),
    }
    li = {sid: sum(a["by_stratum"][sid]["label_induced_fp"] for a in arch)
          for sid in ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1")}
    assert li == {"gpt4o_s0": 7, "gpt4o_s1": 9, "gemini_s0": 1, "gemini_s1": 6}
    # label-induced false positives appear in four of five archetypes on GPT-4o s0
    n_arch = sum(1 for a in arch if a["by_stratum"]["gpt4o_s0"]["label_induced_fp"])
    assert n_arch == 4
    mf = sum(a["by_stratum"]["gpt4o_s0"]["matched_fix"] for a in arch)
    mb = sum(a["by_stratum"]["gpt4o_s0"]["matched_brk"] for a in arch)
    assert (mf, mb) == (1, 1)
    gf = sum(a["by_stratum"]["gpt4o_s0"]["gate_fix"] for a in arch)
    gb = sum(a["by_stratum"]["gpt4o_s0"]["gate_brk"] for a in arch)
    assert (gf, gb) == (4, 1)


def test_25_full_runs_summary(loaded):
    data, pairs, _ = loaded
    full = ai.full_runs_summary(HERE / "outputs", HERE / "outputs" / "crossmodel", pairs)
    assert full["n_runs"] == 25
    assert full["n_pair_decisions"] == 2317
    assert full["recall_ge_0867"] == 21
    assert full["stale_total"] == 8 and full["cites_total"] == 2597
    assert (round(full["recall_min"], 3), round(full["recall_max"], 3)) == (0.750, 1.000)
    assert (round(full["precision_min"], 3), round(full["precision_max"], 3)) == (0.632, 1.000)
