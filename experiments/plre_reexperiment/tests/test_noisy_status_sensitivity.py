"""Guards the noisy-status end-to-end sensitivity sweep (offline)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_noisy_status_sensitivity as anss  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"


def _data():
    return [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]


def test_implied_f_and_thresholds_module():
    assert anss.implied_f(0.83, 0.80) == pytest.approx((21 * 0.80 * (1 - 0.83) / 0.83) / 179, abs=1e-6)
    assert anss.implied_f(1.0, 0.8) == 0.0
    assert anss.implied_f(0.0, 0.8) == 1.0


@pytest.mark.skipif(not (HERE / "outputs" / "preds_vigil_no_gate_seed0.jsonl").exists(),
                    reason="stored outputs/ are not in a bare clone")
def test_reported_noisy_status_sensitivity():
    res = anss.compute(_data(), HERE)
    d = res["deterministic_evaluator"]
    assert d["s0_f0_d0"] == pytest.approx(0.8571, abs=1e-3)
    assert d["s1_f0_d0"] == pytest.approx(0.8529, abs=1e-3)
    assert d["p2_point_d0"] == pytest.approx(0.8538, abs=1e-3)
    assert d["p2_point_d238"] == pytest.approx(0.8299, abs=1e-3)
    assert d["p2_point_d05"] == pytest.approx(0.8038, abs=1e-3)
    # exact evaluator agrees with the 10k-draw Monte Carlo cross-check at the P2 point
    assert abs(d["p2_point_d0"] - res["monte_carlo_crosscheck"]["p2_point_d0"]) < 0.002
    assert abs(d["p2_point_d238"] - res["monte_carlo_crosscheck"]["p2_point_d238"]) < 0.002
    rd = res["reading"]
    assert rd["matched_never_helps_vs_no_gate"] is True
    assert rd["matched_never_helps_vs_date_filter"] is True
    assert rd["announced_helps_vs_date_filter_at_p2_d0"] is True
    assert rd["announced_helps_vs_date_filter_at_p2_d238"] is True
    assert rd["announced_helps_vs_date_filter_at_p2_d05"] is False
    assert res["recall_monotone_nonincreasing"] is True
    # false-closure tolerance at delta=0.238 and P2 recall
    fmax = [m for m in res["max_false_closure"] if m["delta"] == 0.238 and m["recall_point"] == "p2_recall"][0]
    assert fmax["f_max_vs_date_filter_announced"] == pytest.approx(0.0504, abs=1e-3)
    # announcement strength needed at the P2 point
    a = {x["delta"]: x for x in res["announcement_strength_needed_at_p2"]}
    assert a[0.238]["alpha_star_vs_date_filter"] == pytest.approx(0.933, abs=5e-3)
    assert a[0.5]["alpha_star_vs_date_filter"] > 1.0
