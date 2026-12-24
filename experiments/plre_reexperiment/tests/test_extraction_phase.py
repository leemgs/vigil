"""Guards the noisy-extraction phase boundary and error-injected simulation.

Unit tests cover the normal CDF and a tiny Monte Carlo; the integration test
recomputes the reported phase-boundary numbers from the committed data and
stored predictions (skips when outputs/ is absent, i.e. a bare clone).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_extraction_phase as aep  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"


def test_norm_cdf_and_f1_vec():
    assert aep.norm_cdf(0.0) == pytest.approx(0.5)
    assert aep.norm_cdf(-1.0) == pytest.approx(0.1587, abs=1e-4)
    gold = np.array([True, True, False, False])
    pred = np.array([[True, True, True, False], [True, False, False, False]], dtype=bool)
    f1 = aep.f1_vec(pred, gold)
    assert f1[0] == pytest.approx(2 * 2 / (2 * 2 + 1 + 0))
    assert f1[1] == pytest.approx(2 * 1 / (2 * 1 + 0 + 1))


def test_simulate_extremes():
    si = {
        "ids": ["a", "b"], "gold": np.array([True, False]),
        "targets": ["d1"], "inc": np.array([[True], [False]]),
        "n_open": np.array([1, 1]),
        "preds": {"no_gate": np.array([True, False]), "matched": np.array([True, False]),
                  "gate_only": np.array([True, False]), "date_filter": np.array([True, False])},
    }
    r0 = aep.simulate(si, 0.0, 0.0, 0.0, n_draws=50, seed=1)
    r1 = aep.simulate(si, 1.0, 0.0, 0.0, n_draws=50, seed=1)
    assert r0["f1_mean"] == pytest.approx(1.0)
    assert r1["f1_mean"] == pytest.approx(1.0)
    rd = aep.simulate(si, 0.0, 1.0, 1.0, n_draws=200, seed=1)
    assert rd["f1_mean"] < 1.0  # false closure damage flips the correct YES


@pytest.mark.skipif(not (HERE / "outputs" / "preds_vigil_full_seed0.jsonl").exists(),
                    reason="stored outputs/ are not in a bare clone")
def test_reported_phase_boundary():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = aep.compute(data, HERE)
    kp = res["end_to_end_curves"]["key_points"]
    assert kp["oracle_matched_s1_delta0"] == pytest.approx(0.8529, abs=1e-3)
    assert kp["no_removal_s0_delta0"] == pytest.approx(0.8571, abs=1e-3)
    assert kp["p2_rates_delta0"] == pytest.approx(0.8538, abs=2e-3)
    assert kp["p2_rates_delta_upper"] == pytest.approx(0.830, abs=3e-3)
    ann = res["announcement_boundary"]
    assert ann["delta_announcement"] == pytest.approx(0.0426, abs=1e-3)
    assert ann["crossover_exists_matched_prompt_alpha0"] is False
    assert ann["alpha_star_range"][0] == pytest.approx(0.292, abs=5e-3)
    assert ann["alpha_star_range"][1] == pytest.approx(0.390, abs=5e-3)
    de = res["date_error_channel"]
    assert de["n_closed_instances"] == 21
    assert de["expected_extra_missed_instances_due_to_date_error"] == pytest.approx(0.227, abs=2e-3)
    assert de["min_positive_gap_days"] == 20
    rows = {r["selector"]: r for r in res["retrieval_phase_boundary"]}
    rec = rows["Recency-decay (lambda=1, top-k)"]
    assert (rec["closed_inst_cleared"], rec["open_inst_dropped"]) == (17, 13)
    assert rec["sensitivity_star"] == pytest.approx(17 / 21, abs=1e-3)
    assert "mixed" in rec["p2_status"]
    assert rows["Exact-date filter"]["p2_status"] == "gate dominates"
    assert rows["Oracle validity interval (= gate only)"]["p2_status"] == "gate dominated"
    # both comparators still come from the released data
    assert res["simulation_design"]["closed_instances"] == 21
    assert res["simulation_design"]["closing_edges"] == 9
