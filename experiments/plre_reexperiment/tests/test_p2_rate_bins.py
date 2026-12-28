"""Guards the Protocol P2 error-rate interval propagation (offline)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_p2_rate_bins as aprb  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"


def _data():
    return [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]


def test_wilson_counts_match_appendix_c_intervals():
    lo, hi = aprb.wilson(33, 162)
    assert lo == pytest.approx(0.1489, abs=5e-4)
    assert hi == pytest.approx(0.2722, abs=5e-4)
    lo, hi = aprb.wilson(7, 156)
    assert lo == pytest.approx(0.0219, abs=5e-4)
    assert hi == pytest.approx(0.0897, abs=5e-4)
    lo, hi = aprb.wilson(129, 162)
    assert lo == pytest.approx(0.7278, abs=5e-4)
    assert hi == pytest.approx(0.8511, abs=5e-4)


@pytest.mark.skipif(not (HERE / "outputs" / "preds_vigil_no_gate_seed0.jsonl").exists(),
                    reason="stored outputs/ are not in a bare clone")
def test_reported_p2_rate_bins():
    res = aprb.compute(_data(), HERE)
    assert res["rates"]["recall"]["point"] == pytest.approx(129 / 162, abs=1e-4)
    assert res["rates"]["false_action_rate"]["point"] == pytest.approx(7 / 156, abs=1e-4)
    assert res["stored_anchors"]["no_gate"] == pytest.approx(0.8571, abs=1e-3)
    assert res["stored_anchors"]["date_filter"] == pytest.approx(0.8696, abs=1e-3)
    assert res["delta_announcement"] == pytest.approx(0.0426, abs=1e-3)
    s = res["summary"]
    # delta=0.238 grid spans [0.8071, 0.8422]; every cell below no gate and the date filter
    assert s["d238_f1_range"][0] == pytest.approx(0.8071, abs=1e-3)
    assert s["d238_f1_range"][1] == pytest.approx(0.8422, abs=1e-3)
    assert s["d238_f1_range"][1] < res["stored_anchors"]["no_gate"]
    # announced counterfactual overtakes the date filter in 6/9 cells at delta=0.238
    assert s["announced_overtakes_date_filter_cells"] == 6
    # delta=0 grid is flat in the false-closure rate (damage-only model)
    assert s["d0_f1_range"][0] == pytest.approx(0.8536, abs=1e-3)
    assert s["d0_f1_range"][1] == pytest.approx(0.8541, abs=1e-3)
