"""Guards the support-gate (validity-consistent abstention) numbers quoted in
Section 3.4, Section 5.2 and Appendix N.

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
import analyze_support_gate as sg  # noqa: E402


@pytest.fixture(scope="module")
def result():
    preds = HERE / "outputs"
    if not (preds / "crossmodel" / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    data = aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    return sg.compute_all(data, preds)


def test_totals(result):
    assert result["n_runs"] == 66
    assert result["n_full_runs"] == 61
    assert result["total_flips"] == 258
    assert result["gold_yes_flips"] == 0
    assert result["changed_runs"] == 62
    assert result["flip_pairs"] == {
        "plre_00071": 52, "plre_00072": 46, "plre_00078": 44, "plre_00027": 7,
        "plre_00012": 3, "plre_00036": 11, "plre_00016": 20, "plre_00018": 20,
        "plre_00040": 20, "plre_00014": 10, "plre_00015": 10, "plre_00034": 4,
        "plre_00035": 5, "plre_00038": 5, "plre_00069": 1,
    }
    assert all("open" not in k for d in result["flip_support"].values() for k in d)
    bd = result["boundaries"]
    yes = bd["yes_answers"]
    assert yes.get("YES:empty_citation", 0) == 11 and yes.get("NO:empty_citation", 0) == 0
    assert yes.get("NO:citation_not_in_pair_passages", 0) == 8
    assert yes.get("YES:citation_not_in_pair_passages", 0) == 6
    assert yes.get("NO:flipped_no_open_cited_authority", 0) == 258
    assert yes.get("YES:flipped_no_open_cited_authority", 0) == 0
    assert bd["gold_yes_pairs_with_open_authority"] == 30 and bd["gold_yes_pairs"] == 30
    assert bd["pairs_with_no_open_authority"] == ["plre_00012", "plre_00035"]
    assert bd["pairs_with_no_open_authority_gold"] == {"plre_00012": "NO", "plre_00035": "NO"}


def test_rule_edges(result):
    # an empty citation set is left unchanged: plre_00045 is the gold-YES pair
    # answered YES without citations by GPT-4o.
    assert "plre_00045" not in result["flip_pairs"]
    # every changed decision is gold NO and every run with a flip contains only gold-NO flips
    for r in result["runs"]:
        assert r["flips_gold_yes"] == 0
        assert all(f["gold"] == "NO" for f in r["flips"])


def _run(result, family, cond, seed):
    return next(r for r in result["runs"]
                if r["family"] == family and r["cond"] == cond and r["seed"] == seed and not r["partial"])


def test_gpt4o_seed0_conditions(result):
    expected = {
        "vigil_full": (0.8056, 0.8406, 3),
        "gate_only": (0.8955, 0.9375, 3),
        "gate_only_matched": (0.8529, 0.8788, 2),
        "vigil_no_gate": (0.8571, 0.8824, 2),
        "date_filter": (0.8696, 0.9091, 3),
        "posthoc_filter": (0.8696, 0.8955, 2),
        "b5": (0.8955, 0.9231, 2),
    }
    for cond, (base, gated, n) in expected.items():
        r = _run(result, "gpt-4o", cond, 0)
        assert r["base"]["F1"] == pytest.approx(base, abs=1e-3)
        assert r["gated"]["F1"] == pytest.approx(gated, abs=1e-3)
        assert r["n_flips"] == n


def test_family_condition_means(result):
    fc = {(r["family"], r["cond"]): r for r in result["fam_cond"]}
    assert fc[("gpt-4o", "gate_only")]["base_f1"] == pytest.approx(0.9023, abs=1e-3)
    assert fc[("gpt-4o", "gate_only")]["gated_f1"] == pytest.approx(0.9375, abs=1e-3)
    assert fc[("gpt-4o", "vigil_full")]["base_f1"] == pytest.approx(0.7947, abs=1e-3)
    assert fc[("gpt-4o", "vigil_full")]["gated_f1"] == pytest.approx(0.8346, abs=1e-3)
    assert fc[("gemini-3.5-flash-lite", "gate_only")]["base_f1"] == pytest.approx(0.80625, abs=1e-3)
    assert fc[("gemini-3.5-flash-lite", "gate_only")]["gated_f1"] == pytest.approx(0.8456, abs=1e-3)
    assert fc[("qwen2.5-7b-instruct", "gate_only")]["base_f1"] == pytest.approx(0.8658, abs=1e-3)
    assert fc[("qwen2.5-7b-instruct", "gate_only")]["gated_f1"] == pytest.approx(0.9073, abs=1e-3)
    assert fc[("qwen2.5-7b-instruct", "vigil_full")]["base_f1"] == pytest.approx(0.7966, abs=1e-3)
    assert fc[("qwen2.5-7b-instruct", "vigil_full")]["gated_f1"] == pytest.approx(0.8249, abs=1e-3)


def test_dispute_level_checks(result):
    dc = result["dispute_checks"]
    cb = dc["cluster_bootstrap"]
    assert cb["n_disputes"] == 27 and cb["resamples"] == 2000
    assert cb["observed_mean_df1"] == pytest.approx(0.0377, abs=1e-3)
    assert cb["bootstrap_mean"] == pytest.approx(0.0381, abs=2e-3)
    assert 0.0 <= cb["ci95"][0] <= 0.002 and 0.08 <= cb["ci95"][1] <= 0.10
    assert cb["share_resamples_positive"] >= 0.99
    cv = dc["dispute_blocked_cv"]
    assert cv["splits"] == 200
    assert cv["held_out_gold_yes_flips"] == 0 and cv["train_gold_yes_flips"] == 0
    assert cv["held_out_df1_mean"] == pytest.approx(0.0402, abs=2e-3)
    assert cv["held_out_df1_min"] == pytest.approx(0.0, abs=1e-4)
    assert cv["held_out_df1_max"] == pytest.approx(0.0889, abs=2e-3)
    assert cv["splits_with_any_flip"] >= 190
    lo = dc["leave_one_dispute_out"]
    assert lo["n_folds"] == 27 and lo["folds_with_gold_yes_flip"] == 0
    assert lo["df1_min"] == pytest.approx(0.0146, abs=2e-3)
    assert lo["df1_max"] == pytest.approx(0.0417, abs=2e-3)
    fp = dc["flip_purity"]
    assert fp["gold_no"] == fp["total"] == 258 and fp["cp95_lower"] > 0.98
