"""Guards the retrospective cross-validation of the frozen support gate (App. N).

The unit tests use synthetic counts; the integration test runs only when the
stored predictions under outputs/ are present (they are the authors' internal stored outputs, not included in
the supplementary archive).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_error_anatomy as aea  # noqa: E402
import analyze_support_gate_cv as sgcv  # noqa: E402


def test_f1_and_break_even_units():
    assert sgcv.f1_counts(30, 6, 0) == pytest.approx(2 * 30 / (60 + 6))
    assert sgcv.f1_counts(0, 0, 0) == 0.0
    # gate turns two false positives into true negatives: F1 rises; losing one
    # correct gold-YES answer (TP -> FN) erases the gain
    tp_b, fp_b, fn_b = 30, 6, 0
    tp_g, fp_g, fn_g = 30, 4, 0
    k = sgcv.break_even_k(tp_b, fp_b, fn_b, tp_g, fp_g, fn_g)
    assert k >= 1
    assert sgcv.f1_counts(tp_g - k, fp_g, fn_g + k) <= sgcv.f1_counts(tp_b, fp_b, fn_b)
    assert sgcv.f1_counts(tp_g - (k - 1), fp_g, fn_g + (k - 1)) > sgcv.f1_counts(tp_b, fp_b, fn_b)
    # no gain -> break-even is zero
    assert sgcv.break_even_k(30, 6, 0, 30, 6, 0) == 0


@pytest.fixture(scope="module")
def result():
    preds = HERE / "outputs"
    if not (preds / "crossmodel" / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    data = aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    return sgcv.compute_all(data, preds)


def test_frozen_rule_totals(result):
    t = result["totals"]
    assert t["n_runs"] == 66 and t["n_full_runs"] == 61
    assert t["flips"] == 258 and t["gold_yes_flips"] == 0
    assert t["runs_with_flip"] == 62 and t["pairs_flipped"] == 15
    assert result["baseline"]["mean_df1"] == pytest.approx(0.0377, abs=1e-3)


def test_loao_folds(result):
    rows = result["loao"]
    assert len(rows) == 5
    flips = {r["archetype"]: r["fold_flips"] for r in rows}
    assert flips == {
        "deployment / product liability": 142,
        "model-weight release": 0,
        "output reproduction": 52,
        "privacy / publicity": 0,
        "training-data ingestion": 63,
    }
    assert sum(flips.values()) == 257  # all full-run flips
    assert all(r["fold_gold_yes_flips"] == 0 for r in rows)
    for r in rows:
        assert r["complement_flips"] + r["fold_flips"] == 257
    dep = next(r for r in rows if r["archetype"] == "deployment / product liability")
    assert dep["fold_df1"] == pytest.approx(0.0915, abs=2e-3)


def test_lodo(result):
    s = result["lodo"]["summary"]
    assert s["n_folds"] == 27 and s["folds_gold_yes_flip"] == 0
    assert s["df1_min"] == pytest.approx(0.0146, abs=2e-3)
    assert s["df1_max"] == pytest.approx(0.0417, abs=2e-3)
    assert s["flips_by_dispute"] == {
        "d_walters": 142, "d_oracle": 60, "d_google_books": 50,
        "d_doe_github": 5, "d_gonzalez": 1,
    }
    assert s["flips_min"] == 116 and s["flips_max"] == 257


def test_corrected_cluster_checks(result):
    cb = result["cluster_bootstrap"]
    assert cb["n_disputes"] == 27 and cb["resamples"] == 2000
    assert cb["observed_mean_df1"] == pytest.approx(0.0377, abs=1e-3)
    assert cb["bootstrap_mean"] == pytest.approx(0.0381, abs=2e-3)
    assert 0.0 <= cb["ci95"][0] <= 0.002 and 0.085 <= cb["ci95"][1] <= 0.095
    assert cb["share_positive"] >= 0.99
    cv = result["dispute_blocked_cv"]
    assert cv["splits"] == 200
    assert cv["held_out_mean_df1"] == pytest.approx(0.0402, abs=2e-3)
    assert cv["held_out_min"] == pytest.approx(0.0, abs=1e-4)
    assert cv["held_out_max"] == pytest.approx(0.0889, abs=2e-3)
    assert cv["held_out_flips_mean"] == pytest.approx(143.62, abs=0.05)
    assert cv["gold_yes_flips_held_out"] == 0 and cv["gold_yes_flips_discovery"] == 0
    assert cv["splits_with_any_held_out_flip"] == 197
    assert result["flip_purity"]["cp95_lower"] == pytest.approx(0.9885, abs=1e-3)


def test_gold_yes_weakened_authority_risk(result):
    gr = result["gold_yes_risk"]
    assert gr["n_gold_yes"] == 30
    assert gr["gold_yes_open_counts"] == {1: 3, 2: 18, 3: 9}
    assert gr["single_open_gold_yes_pairs"] == ["plre_00061", "plre_00062", "plre_00063"]
    assert set(gr["sole_doc"].values()) == {"d_garcia_2025"}
    assert gr["cited_open_hist_all66"] == {0: 17, 1: 1104, 2: 577, 3: 44}
    assert gr["zero_reasons_all66"] == {"citation_not_in_pair_passages": 6, "empty_citation": 11}
    assert gr["single_open_per_full_run"] == {"min": 8, "median": 18, "max": 24}
    cf = gr["counterfactual"]["pair_restricted_single_open"]
    assert cf["gold_yes_flips"] == 145
    assert cf["mean_df1"] == pytest.approx(-0.0035, abs=2e-3)
    assert cf["runs_negative"] == 36
    gl = gr["counterfactual"]["global_authority"]
    assert gl["gold_yes_flips"] == 145
    assert gl["mean_df1"] == pytest.approx(0.0132, abs=2e-3)
    assert gr["break_even_dist"] == {"1": 11, "2": 14, "3": 21, "4": 11, "5": 4}
    assert gr["break_even_min"] == 1 and gr["break_even_median"] == 3 and gr["break_even_max"] == 5
