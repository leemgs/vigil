"""Guards the prospective label-uncertainty sensitivity analysis (post hoc).

The prospective labels stay proposed (no confirmation was recorded and none is
invented here).  Unit tests cover the F1 helper; the integration test
re-derives the baseline, the exhaustive helpful-subset enumeration and the most
favourable relabeling from the frozen prospective set and stored predictions and
skips when outputs/ is absent (bare clone).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_prospective_label_sensitivity as apls  # noqa: E402

DATA = HERE / "data" / "prospective" / "plre_prospective_candidates.jsonl"
PREDS = HERE / "outputs" / "prospective" / "qwen2.5-7b-instruct-prospective" / "preds_vigil_full_seed0.jsonl"


def test_f1_np_matches_definition():
    tp, fp, fn = np.array([30., 0.]), np.array([6., 0.]), np.array([0., 5.])
    f = apls.f1_np(tp, fp, fn)
    assert f[0] == pytest.approx(2 * 30 / 66)
    assert f[1] == 0.0


def test_prospective_labels_remain_proposed():
    rows = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(rows) == 100
    assert all(r["label_status"] == "proposed" for r in rows)
    assert sum(1 for r in rows if r["gold"] == "YES") == 42
    assert sum(1 for r in rows if r["gold"] == "NO") == 58


@pytest.mark.skipif(not PREDS.exists(), reason="stored prospective predictions (outputs/) are not in a bare clone")
def test_label_sensitivity_recomputation():
    ps = apls.Prospective(DATA, PREDS.parent)
    res = apls.compute(ps, n_boot=2000, seed=apls.SEED, n_noise=2000)
    b = res["baseline"]
    # baseline reproduces the pre-registered single-look result
    assert b["mean_dF1"] == pytest.approx(-0.0943, abs=5e-4)
    assert (b["gold_yes_flips"], b["gold_yes_total"]) == (43, 168)
    assert b["gold_yes_fa"] == pytest.approx(0.2560, abs=5e-4)
    assert b["calibration_gold_yes_flips"] == 9
    assert b["dispute_signflip_p"] == pytest.approx(0.875, abs=1e-6)
    assert b["informative_disputes"] == 4
    # helpful subset pool and minimal relabel counts
    assert len(res["helpful_subset_enumeration"]["pool"]) == 12
    mk = res["helpful_subset_enumeration"]["min_k"]
    assert mk["dF1_gt_0"] == 5
    assert mk["fa_le_2pct"] == 11
    assert mk["cal_zero"] == 3
    assert mk["all_three"] == 12
    # single-label flips never recover any criterion
    s = res["single_label_flip_summary"]
    assert s["n_dF1_gt_0"] == 0 and s["n_fa_le_2pct"] == 0 and s["n_cal_zero"] == 0
    # most favourable relabeling: all 12 flipped gold-YES -> NO
    ext = res["most_favourable_relabeling"]
    assert ext["n_relabelled"] == 12
    assert ext["mean_dF1"] == pytest.approx(0.1511, abs=5e-4)
    assert ext["gold_yes_fa"] == 0.0 and ext["calibration_gold_yes_flips"] == 0
    assert ext["informative_disputes"] == 5
    assert ext["dispute_signflip_p"] == pytest.approx(0.0625, abs=1e-6)
    assert ext["all_four_pass"] is False
    # stored summary (when present) agrees on the headline numbers
    summ = HERE / "outputs" / "prospective_label_sensitivity_summary.json"
    if summ.exists():
        stored = json.loads(summ.read_text(encoding="utf-8"))
        assert stored["baseline"]["mean_dF1"] == pytest.approx(b["mean_dF1"], abs=1e-6)
        assert stored["helpful_subset_enumeration"]["min_k"] == mk
