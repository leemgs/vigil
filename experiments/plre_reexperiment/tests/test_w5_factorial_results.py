"""Checks for the pre-registered W5 2x2 factorial outputs (offline, no network).

File checks skip when the W5 outputs are absent (outputs/ is local).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
W5 = HERE / "outputs" / "w5_factorial"


def _summary():
    p = W5 / "w5_summary.json"
    if not p.exists():
        pytest.skip("W5 outputs not present")
    return json.loads(p.read_text(encoding="utf-8"))


def _supported(r):
    lo, hi = r["f1_ci"]
    return r["p_signflip_holm"] < 0.05 and (lo > 0 or hi < 0)


def test_w5_primary_family_not_supported_on_both_models():
    d = _summary()
    q = d["models"]["qwen2.5-7b-instruct"]["primary"]["combo"]
    m = d["models"]["mistral-7b-instruct-v0.3"]["primary"]["combo"]
    for name in ("P1_main_A_removal", "P2_main_B_cue", "P3_interaction_AxB"):
        assert not _supported(q[name]), name
        assert not _supported(m[name]), name
    # Qwen cue main effect points negative; removal and interaction near zero
    assert abs(q["P2_main_B_cue"]["d_f1"] - (-0.116)) < 1e-3
    assert abs(q["P1_main_A_removal"]["d_f1"] - 0.011) < 1e-3
    assert abs(q["P3_interaction_AxB"]["d_f1"] - 0.022) < 1e-3
    assert abs(m["P1_main_A_removal"]["d_f1"] - 0.012) < 1e-3
    assert abs(m["P2_main_B_cue"]["d_f1"] - 0.003) < 1e-3
    assert abs(m["P3_interaction_AxB"]["d_f1"] - (-0.019)) < 1e-3
    assert q["P2_main_B_cue"]["p_signflip_holm"] == 0.1875


def test_w5_prediction_files_and_noise_floor():
    s = _summary()
    files = sorted(W5.glob("preds_*.jsonl"))
    if not files:
        pytest.skip("W5 predictions not present")
    assert len(files) == 14  # Qwen 8 (6 cells + 2 noise) + Mistral 6
    rows = 0
    for f in files:
        n = sum(1 for line in f.open(encoding="utf-8") if line.strip())
        assert n == 100, (f.name, n)
        rows += n
    assert rows == 1400
    nf = s["models"]["qwen2.5-7b-instruct"]["noise_floor"]
    assert nf["N1_T0.2_s0_vs_s1"]["n_answer_flips"] == 3
    assert nf["N2_greedy_vs_T0.2_s0"]["n_answer_flips"] == 0
    meta = json.loads((W5 / "run_meta.json").read_text(encoding="utf-8"))
    assert meta["protocol"] == "VIGIL-W5-2X2-FACTORIAL-v1"
