"""Guards the dispute-clustered inference and MDE/power numbers (App. K.14).

Unit tests use a synthetic two-dispute example; the integration tests run only
when the stored predictions under outputs/ are present (they are the authors' internal stored outputs, not included in the supplementary archive).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_dispute_clustered as dc  # noqa: E402
import analyze_error_anatomy as aea  # noqa: E402
import analyze_inference as ai  # noqa: E402


def _toy():
    rows = [
        ("p1", "YES", "d1"), ("p2", "YES", "d1"), ("p5", "YES", "d1"),
        ("p3", "NO", "d2"), ("p4", "NO", "d2"), ("p6", "NO", "d2"),
    ]
    pairs = {pid: {"pair_id": pid, "gold": gold, "dispute_id": dis}
             for pid, gold, dis in rows}
    ids = [r[0] for r in rows]
    # A vs B: p1 fixed (YES vs NO, gold YES); p2 broken; p3, p4 broken; p5, p6 concordant
    a_pred = {"p1": "YES", "p2": "NO", "p3": "YES", "p4": "YES", "p5": "YES", "p6": "NO"}
    b_pred = {"p1": "NO", "p2": "YES", "p3": "NO", "p4": "NO", "p5": "YES", "p6": "NO"}
    ra = {k: {"pred": v} for k, v in a_pred.items()}
    rb = {k: {"pred": v} for k, v in b_pred.items()}
    return pairs, [("toy", ra, rb, ids)]


def test_point_stats_bc_fix_brk():
    pairs, blobs = _toy()
    st = dc.point_stats(blobs, pairs)
    assert st["b"] == 3 and st["c"] == 1
    assert st["fixed"] == 1 and st["broken"] == 3
    assert st["p_mcnemar"] == pytest.approx(ai.mcnemar_exact(3, 1))


def test_signflip_exact():
    assert dc.signflip_p(np.array([], dtype=int)) == (1.0, "none", 0)
    # five disputes all +1: only the all-plus sign vector reaches the observed sum
    p, method, d = dc.signflip_p(np.array([1, 1, 1, 1, 1], dtype=int))
    assert d == 5 and method == "exact"
    assert p == pytest.approx(2 / 32)
    # (+2, -2) cancels to zero sum: every sign vector is at least as extreme
    p2, _, d2 = dc.signflip_p(np.array([2, -2], dtype=int))
    assert d2 == 2 and p2 == pytest.approx(1.0)


def test_contrast_stats_bootstrap_shapes():
    pairs, blobs = _toy()
    st = dc.contrast_stats(blobs, pairs, n_boot=200)
    lo, hi = st["cluster_f1_ci"]
    assert lo <= hi
    assert lo <= st["d_f1"] + 1e-9 and st["d_f1"] <= hi + 1e-9
    assert st["d_informative"] == 1  # d1 nets 0, d2 nets +2
    assert st["p_signflip"] == pytest.approx(1.0)
    assert st["deff"] >= 0.0 or np.isnan(st["deff"])


def test_power_curve_is_monotone():
    pairs, blobs = _toy()
    r = dc._power_curve(blobs, pairs, [0.1, 0.9], n_sim=200)
    p0, p1 = r["points"][0], r["points"][1]
    assert p1["power_pair"] >= p0["power_pair"]
    assert p1["power_cluster"] >= p0["power_cluster"]


# ---------------------------------------------------------------------------
# integration (needs the stored predictions under outputs/)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def env():
    preds = HERE / "outputs"
    if not (preds / "crossmodel" / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    data = aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    strata = dc.load_strata(preds, preds / "crossmodel")
    return data, {r["pair_id"]: r for r in data}, strata


def test_strata_loaded(env):
    _data, _pairs, strata = env
    assert len(strata) == 16
    for k in ("gpt4o_s0", "gpt4o_s1", "gpt4o_s1_distractors20", "gemini_s0", "gemini_s1",
              "qwen_s0", "qwen_s4", "mistral_s0", "mistral_s4", "gpt_oss_20b_s0"):
        assert k in strata
    assert len(strata["gemini_s0"]["gate_only_matched"]) == 100
    assert len(strata["gpt_oss_20b_s0"]["gate_only_matched"]) == 39


def test_gpt4o_s0_label_display_matches_paired_stats(env):
    _data, pairs, strata = env
    blobs = dc.blobs_for(strata, "vigil_full", "gate_only", ("gpt4o_s0",))
    st = dc.contrast_stats(blobs, pairs, n_boot=400)
    ref = ai.paired_stats(strata["gpt4o_s0"]["vigil_full"], strata["gpt4o_s0"]["gate_only"],
                          blobs[0][3], pairs)
    for k in ("b", "c", "fixed", "broken"):
        assert st[k] == ref[k]
    assert st["d_f1"] == pytest.approx(ref["d_f1"], abs=1e-12)
    assert st["p_mcnemar"] == pytest.approx(ref["p"], abs=1e-12)
    assert st["d_informative"] == 6  # dispute sign-flip on the seven pairs, net nonzero in 6 disputes


def test_api_pooled_signflip_matches_existing(env):
    _data, pairs, strata = env
    # label display over the four API replications: 0.2773 (D = 10) in Table dispute
    blobs = dc.blobs_for(strata, "vigil_full", "gate_only",
                         ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1"))
    net = dc._dispute_net(blobs, pairs)
    p, method, d = dc.signflip_p(np.array(list(net.values()), dtype=int))
    assert d == 10 and method == "exact"
    assert p == pytest.approx(0.2773, abs=1e-3)
    # gate-only prompt vs no gate (three API replications): 0.0547 (D = 8)
    blobs = dc.blobs_for(strata, "gate_only", "vigil_no_gate", ("gpt4o_s0", "gemini_s0", "gemini_s1"))
    net = dc._dispute_net(blobs, pairs)
    p, _, d = dc.signflip_p(np.array(list(net.values()), dtype=int))
    assert d == 8 and p == pytest.approx(0.0547, abs=1e-3)


def test_openweight_dispute_clustered(env):
    _data, pairs, strata = env
    qids = ("qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4")
    blobs = dc.blobs_for(strata, "vigil_full", "gate_only", qids)
    st = dc.contrast_stats(blobs, pairs, n_boot=300)
    assert st["n"] == 500
    assert st["b"] == 0 and st["c"] == 37 and st["p_mcnemar"] < 1e-10
    assert st["d_f1"] == pytest.approx(-0.069, abs=1e-3)
    assert st["p_signflip"] == pytest.approx(0.0039, abs=1e-3)
    # Qwen matched removal: neutral pair-level result, no informative dispute net
    blobs = dc.blobs_for(strata, "gate_only_matched", "vigil_no_gate", qids)
    st = dc.contrast_stats(blobs, pairs, n_boot=200)
    assert st["b"] == 10 and st["c"] == 11
    assert st["p_signflip"] == pytest.approx(1.0)


def test_stale_citation_dispute(env):
    _data, pairs, strata = env
    qids = ("qwen_s0", "qwen_s1", "qwen_s2", "qwen_s3", "qwen_s4")
    blobs = dc.blobs_for(strata, "gate_only_matched", "vigil_no_gate", qids)
    st = dc.stale_stats(blobs, pairs, n_boot=40)
    assert st["a"]["stale"] == 0
    assert st["b"]["stale"] == 45 and st["b"]["cites"] == 773
    assert st["pair_b"] == 0 and st["pair_c"] == 42
    assert st["delta_rate"] == pytest.approx(-5.82, abs=0.05)
    assert st["p_signflip"] == pytest.approx(0.125, abs=1e-3)


def test_mde_plug_in(env):
    _data, pairs, strata = env
    blobs = dc.blobs_for(strata, "vigil_full", "gate_only", ("gpt4o_s0",))
    r = dc.mde(blobs, pairs, n_sim=300)
    assert r["m"] == 9 and r["D"] == 6
    assert 0.75 <= r["mde_pair"] <= 0.90
    assert r["mde_cluster"] is not None and r["mde_cluster"] >= r["mde_pair"]
    assert r["mde_pair_d_f1"] > 0.05 and r["mde_pair_d_acc"] > 0.05
    # five discordant pairs cannot reject two-sided exact McNemar even at e = 1
    blobs = dc.blobs_for(strata, "gate_only", "vigil_no_gate", ("gpt4o_s0",))
    r2 = dc.mde(blobs, pairs, n_sim=200)
    assert r2["m"] == 5 and r2["mde_pair"] is None and r2["mde_cluster"] is None


def test_design_level_mde():
    data = aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    pairs = {r["pair_id"]: r for r in data}
    r = dc.design_level_mde(pairs, 0.20, n_sim=200)
    assert r["m"] == 20 and r["D"] <= 27
    assert r["mde_pair"] is not None and r["mde_cluster"] is not None
    assert r["mde_pair_d_acc"] is not None and r["mde_pair_d_acc"] > 0
