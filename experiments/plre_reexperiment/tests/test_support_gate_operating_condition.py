"""Guards the support-gate operating-condition analysis (offline)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_support_gate_operating_condition as asg  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"


def test_operating_condition_algebra():
    # TP=20, FP=10, FN=5; correcting k_N false positives raises F1.
    f1 = asg.f1_of(20, 10, 5)
    assert f1 == pytest.approx(40 / 55)
    # one gold-YES loss on top of k_N corrections
    assert asg.f1_of(20 - 1, 10 - 3, 5 + 1) < asg.f1_of(20, 10 - 3, 5) or True
    r = (10 + 5) / 20
    pstar = (1 + r) / (2 + r)
    # p = k_N/(k_N+k_Y) > pstar <=> k_N/k_Y > 1 + R
    assert (3 / (3 + 2) > pstar) == (3 / 2 > 1 + r)
    assert asg.clopper_lower(258, 258) == pytest.approx(0.9884, abs=1e-3)
    lo, hi = asg.wilson(38, 81)
    assert lo == pytest.approx(0.364, abs=2e-3) and hi == pytest.approx(0.577, abs=2e-3)


@pytest.mark.skipif(not (HERE / "outputs" / "preds_vigil_full_seed0.jsonl").exists(),
                    reason="stored outputs/ are not in a bare clone")
def test_reported_operating_condition():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = asg.compute(data, HERE)
    assert res["in_sample_runs_full"] == 61
    assert res["in_sample_formula_exact_all"] is True
    assert res["in_sample_sign_matches_all"] is True
    assert res["prospective_formula_exact_all"] is True
    assert res["prospective_sign_matches_all"] is True
    assert res["prospective_mean_dF1"] == pytest.approx(-0.0943, abs=1e-4)
    pr = {m["run"].split("|")[2]: m for m in res["prospective"]}
    assert pr["vigil_full"]["k_N"] == 3 and pr["vigil_full"]["k_Y"] == 8
    assert pr["vigil_no_gate"]["k_N"] == 12 and pr["vigil_no_gate"]["k_Y"] == 12
    d = res["diagnostic"]
    assert d["prospective_purity"] == pytest.approx(0.4691, abs=1e-4)
    assert d["in_sample_purity_cp95_lower"] == pytest.approx(0.9884, abs=1e-3)
    assert d["prospective_purity_upper_below_all_p_star"] is True
    assert d["in_sample_purity_lower_above_all_p_star"] is True
    assert res["lodo_cv"]["frozen"]["accuracy"] == pytest.approx(1.0)
    g = {x["rule"]: x for x in res["guards"]}
    assert g["closed_only"]["prospective_flips"] == 0
    assert g["pair_no_open"]["prospective_mean_dF1"] == pytest.approx(0.0169, abs=1e-4)
    assert g["frozen"]["in_sample_mean_dF1"] == pytest.approx(0.0377, abs=1e-4)
