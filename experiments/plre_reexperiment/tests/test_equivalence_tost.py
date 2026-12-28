"""Guards the post hoc equivalence (TOST) analysis on the dispute-cluster bootstrap.

Unit tests cover the TOST helpers on synthetic bootstrap draws; the integration
test re-derives the reported summary from the committed 100-pair file and the
stored predictions under outputs/ and skips when outputs/ is absent (bare clone).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_dispute_clustered as adc  # noqa: E402
import analyze_equivalence_tost as aet  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
PREDS = HERE / "outputs" / "preds_vigil_full_seed0.jsonl"


def test_tost_p_symmetric_and_thresholded():
    # centred at -0.015 with sd 0.013: delta 0.05 is supported, 0.03 is not
    rng = np.random.default_rng(7)
    boot = -0.015 + 0.013 * rng.standard_normal(20000)
    p1, p2, p = aet.tost_p(boot, 0.05)
    assert p == max(p1, p2) and p < 0.05
    p1s, p2s, ps = aet.tost_p(boot, 0.01)
    assert ps > 0.5 and ps >= p
    # mirrored draws give the mirrored p-values
    a = aet.tost_p(boot, 0.05)
    b = aet.tost_p(-boot, 0.05)
    assert a[0] == pytest.approx(b[1], abs=0.01)


def test_min_supported_margin_and_power():
    boot = np.array([-0.04, -0.02, 0.0, 0.01, 0.005] * 1000)
    m = aet.min_supported_margin(boot)
    assert m == pytest.approx(max(abs(np.percentile(boot, 5)), abs(np.percentile(boot, 95))))
    assert aet.tost_power(0.0, 0.02) == 0.0
    assert aet.tost_power(0.10, 0.02) > aet.tost_power(0.05, 0.02) > 0
    assert aet.tost_power(0.10, 0.02) > 0.99


@pytest.mark.skipif(not PREDS.exists(), reason="stored predictions (outputs/) are not in a bare clone")
def test_reported_tost_summary_matches_recomputation():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    strata = adc.load_strata(HERE / "outputs", HERE / "outputs" / "crossmodel")
    res = aet.compute(data, strata, n_boot=10000, seed=aet.SEED)
    by = {r["id"]: r for r in res["contrasts"]}
    # point estimates equal the primary dispute-clustered point estimates
    assert by["removal_matched"]["d_f1"] == pytest.approx(-0.0153, abs=5e-4)
    assert by["announced_prompt"]["d_f1"] == pytest.approx(0.0520, abs=5e-4)
    assert by["label_display_gpt4o"]["d_f1"] == pytest.approx(-0.1077, abs=5e-4)
    assert by["full_vs_nogate"]["d_f1"] == pytest.approx(-0.0565, abs=5e-4)
    # post hoc TOST outcomes at declared margins
    assert by["removal_matched"]["tost"]["0.05"]["pass_alpha05"] is True
    assert by["removal_matched"]["tost"]["0.03"]["pass_alpha05"] is False
    assert by["announced_prompt"]["tost"]["0.05"]["pass_alpha05"] is False
    assert by["announced_prompt"]["tost"]["0.10"]["pass_alpha05"] is True
    assert by["label_display_gpt4o"]["tost"]["0.15"]["pass_alpha05"] is False
    assert by["label_display_gpt4o"]["tost"]["0.20"]["pass_alpha05"] is True
    # smallest supported margins (rounded to 2 dp for stability)
    assert round(by["removal_matched"]["min_supported_margin"], 2) == 0.04
    assert round(by["announced_prompt"]["min_supported_margin"], 2) == 0.08
    assert round(by["label_display_gpt4o"]["min_supported_margin"], 2) == 0.16
    assert round(by["full_vs_nogate"]["min_supported_margin"], 2) == 0.09
    # the stored summary (when present) agrees with the recomputation
    summ = HERE / "outputs" / "equivalence_tost_summary.json"
    if summ.exists():
        stored = {r["id"]: r for r in json.loads(summ.read_text(encoding="utf-8"))["contrasts"]}
        for cid in by:
            assert stored[cid]["d_f1"] == pytest.approx(by[cid]["d_f1"], abs=1e-6)
            assert stored[cid]["min_supported_margin"] == pytest.approx(by[cid]["min_supported_margin"], abs=1e-6)
