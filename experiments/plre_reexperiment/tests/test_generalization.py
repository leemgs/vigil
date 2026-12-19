"""Guards the generalization and sensitivity numbers quoted in Appendix K.7,
Limitations and §5.4.

Every value is recomputed offline from the confirmed 100-pair file and the
published predictions: per-archetype P/R/F1, the leave-one-archetype-out
(LOAO) ranges of the pooled contrasts and of the condition-selection transfer,
the dispute composition (27 disputes), the top-3 defendant sensitivity
(Google 23, Meta Platforms 11, Anthropic 10 = 44 pairs), the dispute-level
sign-flip p-values, and the leave-one-dispute-out ranges.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_generalization as ag  # noqa: E402
import analyze_inference as ai  # noqa: E402


@pytest.fixture(scope="module")
def loaded():
    preds = HERE / "outputs"
    cross = preds / "crossmodel"
    if not (cross / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    data = ag.aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    pairs = {r["pair_id"]: r for r in data}
    strata = ai.load_strata(preds, cross)
    ag.annotate_defendants(data)
    return data, pairs, strata


# ---------------------------------------------------------------------------
# defendant proxy and dispute composition
# ---------------------------------------------------------------------------

def test_defendant_mapping_follows_registry_captions():
    """Every dispute has a mapping and the mapped organisation is in its registry caption."""
    cases: dict[str, set[str]] = {}
    with (HERE / "data" / "authorities_2020_2025.csv").open() as f:
        for row in csv.DictReader(f):
            cases.setdefault(row["case"], set()).add(row["case_name"])
    for slug, org in ag.DISPUTE_DEFENDANT.items():
        assert slug in cases, slug
        assert any(org in name for name in cases[slug]), (slug, org, cases[slug])


def test_dispute_and_defendant_composition(loaded):
    data, _, _ = loaded
    assert {r["dispute_id"][2:] for r in data} <= set(ag.DISPUTE_DEFENDANT)
    comp = ag.dispute_composition(data)
    assert comp["n_pairs"] == 100
    assert comp["n_disputes"] == 27
    assert comp["n_defendants"] == 22
    assert comp["top_defendants"] == [("Google", 23), ("Meta Platforms", 11), ("Anthropic", 10)]
    assert comp["top_defendant_pairs"] == 44
    assert comp["top_disputes"] == [("d_kadrey", 11), ("d_oracle", 10), ("d_bartz", 8)]
    assert comp["top_dispute_pairs"] == 29
    # per-archetype dispute counts and the largest dispute per archetype
    assert {a: c["n_disputes"] for a, c in comp["archetype"].items()} == {
        "deployment / product liability": 6,
        "model-weight release": 6,
        "output reproduction": 10,
        "privacy / publicity": 7,
        "training-data ingestion": 8,
    }
    assert comp["archetype"]["model-weight release"]["top"][0] == ("d_kadrey", 10)
    assert comp["archetype"]["deployment / product liability"]["top"][0] == ("d_walters", 7)


# ---------------------------------------------------------------------------
# per-archetype performance
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def perf(loaded):
    data, pairs, strata = loaded
    return ag.per_archetype_performance(strata, data, pairs)


def test_per_archetype_f1_values_gpt4o_seed0(perf):
    def f1(sid, cond, arch):
        return next(r["F1"] for r in perf if r["stratum"] == sid and r["condition"] == cond
                    and r["archetype"] == arch)

    archs = ["deployment / product liability", "model-weight release", "output reproduction",
             "privacy / publicity", "training-data ingestion"]
    assert [round(f1("gpt4o_s0", "vigil_full", a), 3) for a in archs] == [0.667, 1.000, 0.769, 0.857, 0.800]
    assert [round(f1("gpt4o_s0", "gate_only", a), 3) for a in archs] == [0.750, 1.000, 1.000, 0.923, 0.857]
    assert [round(f1("gpt4o_s0", "gate_only_matched", a), 3) for a in archs] == [0.706, 1.000, 0.833, 0.857, 0.923]
    assert [round(f1("gpt4o_s0", "vigil_no_gate", a), 3) for a in archs] == [0.706, 1.000, 0.923, 0.857, 0.857]
    # macro over archetypes, GPT-4o seed 0
    assert round(ag.macro_f1(perf, "gpt4o_s0", "vigil_full"), 3) == 0.819
    assert round(ag.macro_f1(perf, "gpt4o_s0", "gate_only"), 3) == 0.906
    assert round(ag.macro_f1(perf, "gpt4o_s0", "b5"), 3) == 0.910


def test_per_archetype_gemini_and_uniform_archetype(perf):
    def f1(sid, cond, arch):
        return next(r["F1"] for r in perf if r["stratum"] == sid and r["condition"] == cond
                    and r["archetype"] == arch)

    # model-weight release is perfect under every GPT-4o condition at both seeds
    for cond in ag.CONDITION_ORDER:
        for sid in ("gpt4o_s0", "gpt4o_s1"):
            hit = [r for r in perf if r["stratum"] == sid and r["condition"] == cond
                   and r["archetype"] == "model-weight release"]
            if hit:
                assert hit[0]["F1"] == 1.0, (sid, cond)
    # Gemini seed 0: vigil_full is the best condition in four of five archetypes
    assert round(f1("gemini_s0", "vigil_full", "deployment / product liability"), 3) == 0.857
    assert round(f1("gemini_s0", "gate_only", "deployment / product liability"), 3) == 0.706
    assert round(f1("gemini_s0", "vigil_full", "output reproduction"), 3) == 0.909
    assert round(ag.macro_f1(perf, "gemini_s0", "vigil_full"), 3) == 0.856
    assert round(ag.macro_f1(perf, "gemini_s0", "gate_only"), 3) == 0.797
    assert round(ag.macro_f1(perf, "gemini_s1", "gate_only"), 3) == 0.810


# ---------------------------------------------------------------------------
# LOAO
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def loao(loaded):
    data, pairs, strata = loaded
    return ag.loao_contrasts(strata, data, pairs)


def _loao(loao, family, dropped):
    return next(r for r in loao if r["family"] == family and r["dropped"] == dropped)


def test_loao_full_matches_inference_summary(loao):
    for fam, b, c, fixed, broken, p in (
        ("removal_matched", 3, 6, 3, 6, 0.5078),
        ("gate_prompt", 3, 16, 16, 3, 0.0044),
        ("label_display_gpt4o", 16, 3, 1, 18, 0.0044),
        ("label_display_gemini", 9, 8, 10, 7, 1.0),
        ("label_display_all", 25, 11, 11, 25, 0.0288),
    ):
        r = _loao(loao, fam, "(none)")
        assert (r["b"], r["c"], r["fixed"], r["broken"]) == (b, c, fixed, broken)
        assert r["p"] == pytest.approx(p, abs=1e-4)


def test_loao_ranges_quoted_in_appendix(loao):
    def rng(family, key):
        vals = [r[key] for r in loao if r["family"] == family and r["dropped"] != "(none)"]
        return min(vals), max(vals)

    # removal under the matched prompt: no correction surplus in any fold
    lo, hi = rng("removal_matched", "d_f1")
    assert (round(lo, 3), round(hi, 3)) == (-0.024, -0.002)
    lo, hi = rng("removal_matched", "p")
    assert (round(lo, 4), round(hi, 4)) == (0.5078, 0.7266)
    # announced gate-only prompt: sign holds in all five folds, p up to 0.146 without output repro.
    lo, hi = rng("gate_prompt", "d_f1")
    assert (round(lo, 3), round(hi, 3)) == (0.045, 0.056)
    lo, hi = rng("gate_prompt", "p")
    assert (round(lo, 4), round(hi, 4)) == (0.0010, 0.1460)
    assert _loao(loao, "gate_prompt", "output reproduction")["p"] == pytest.approx(0.1460, abs=1e-4)
    # GPT-4o label display: direction holds in all folds; p up to 0.057 without deployment
    lo, hi = rng("label_display_gpt4o", "d_f1")
    assert (round(lo, 3), round(hi, 3)) == (-0.127, -0.074)
    lo, hi = rng("label_display_gpt4o", "p")
    assert (round(lo, 4), round(hi, 4)) == (0.0044, 0.0574)
    # Gemini label display: the sign flips (no robust direction)
    signs = {(r["d_f1"] > 0) for r in loao if r["family"] == "label_display_gemini" and r["dropped"] != "(none)"}
    assert signs == {True, False}
    # all four replications: dF1 stays negative in every fold but p reaches 0.136
    lo, hi = rng("label_display_all", "d_f1")
    assert (round(lo, 3), round(hi, 3)) == (-0.060, -0.023)
    lo, hi = rng("label_display_all", "p")
    assert (round(lo, 4), round(hi, 4)) == (0.0066, 0.1360)


def test_loao_condition_selection_transfer(loaded):
    data, pairs, strata = loaded
    res = {r["stratum"]: r for r in ag.loao_selection(strata, data, pairs)}
    assert set(res) == {"gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0"}
    g0, g1, m0, m1, o0 = (res[k] for k in ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0"))
    assert g0["global_choice"] == "gate_only" and round(g0["global_f1"], 3) == 0.896
    assert round(g0["macro_transferred"], 3) == 0.897
    assert round(g0["macro_global_choice"], 3) == 0.906
    assert round(g0["macro_oracle"], 3) == 0.919
    assert g1["global_choice"] == "gate_only"
    assert round(g1["macro_transferred"], 3) == 0.919
    assert m0["global_choice"] == "vigil_full"
    assert round(m0["macro_transferred"], 3) == 0.856
    assert round(m0["macro_oracle"], 3) == 0.869
    assert m1["global_choice"] == "gate_only"
    assert round(m1["macro_transferred"], 3) == 0.771
    assert round(m1["macro_global_choice"], 3) == 0.810
    assert round(m1["macro_oracle"], 3) == 0.841
    assert o0["global_choice"] == "gate_only_matched"
    assert o0["n_held_out"] == 4
    assert round(o0["macro_transferred"], 3) == 0.636
    assert round(o0["macro_oracle"], 3) == 0.708


# ---------------------------------------------------------------------------
# top-3 defendant sensitivity and dispute-blocked inference
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def top3(loaded):
    data, pairs, strata = loaded
    return ag.top3_sensitivity(strata, data, pairs)


def _sub(rows, family, subset):
    return next(r for r in rows if r["family"] == family and r["subset"] == subset)


def test_top3_defendant_sensitivity(top3):
    r = _sub(top3, "removal_matched", "excl_top3")
    assert (r["n"], r["b"], r["c"], r["fixed"], r["broken"]) == (184, 1, 4, 2, 3)
    assert r["p"] == pytest.approx(0.3750, abs=1e-4)
    assert r["d_f1"] == pytest.approx(-0.010, abs=2e-3)
    r = _sub(top3, "removal_matched", "top3_only")
    assert (r["n"], r["b"], r["c"]) == (155, 2, 2)
    assert r["p"] == pytest.approx(1.0)

    r = _sub(top3, "gate_prompt", "excl_top3")
    assert (r["n"], r["b"], r["c"], r["fixed"], r["broken"]) == (168, 1, 7, 6, 2)
    assert r["p"] == pytest.approx(0.0703, abs=1e-4)
    r = _sub(top3, "gate_prompt", "top3_only")
    assert (r["n"], r["b"], r["c"], r["fixed"], r["broken"]) == (132, 2, 9, 10, 1)
    assert r["p"] == pytest.approx(0.0654, abs=1e-4)

    r = _sub(top3, "label_display_gpt4o", "excl_top3")
    assert (r["n"], r["b"], r["c"], r["fixed"], r["broken"]) == (112, 7, 2, 0, 9)
    assert r["p"] == pytest.approx(0.1797, abs=1e-4)
    r = _sub(top3, "label_display_gpt4o", "top3_only")
    assert (r["n"], r["b"], r["c"], r["fixed"], r["broken"]) == (88, 9, 1, 1, 9)
    assert r["p"] == pytest.approx(0.0215, abs=1e-4)

    # combined label display: 11/8 without the top-3, 14/3 inside them
    r = _sub(top3, "label_display_all", "excl_top3")
    assert (r["n"], r["b"], r["c"]) == (224, 11, 8)
    assert r["p"] == pytest.approx(0.6476, abs=1e-4)
    r = _sub(top3, "label_display_all", "top3_only")
    assert (r["n"], r["b"], r["c"]) == (176, 14, 3)
    assert r["p"] == pytest.approx(0.0127, abs=1e-4)

    # direction never flips for the removal contrast or the GPT-4o label contrast
    for family in ("removal_matched", "label_display_gpt4o", "full_vs_nogate_gpt4o"):
        a = _sub(top3, family, "all")["d_f1"]
        for subset in ("excl_top3", "top3_only"):
            assert (_sub(top3, family, subset)["d_f1"] > 0) == (a > 0)


def test_dispute_signflip_and_lodo(loaded):
    data, pairs, strata = loaded
    sf = {}
    loao_full = {}
    for family in ag.FAMILIES:
        _a, _b, blobs = ag.family_blobs(strata, family)
        sf[family] = ag.dispute_signflip(blobs, pairs)
        loao_full[family] = ag.point_stats(blobs, pairs)
    assert (sf["removal_matched"]["n_disputes"], round(sf["removal_matched"]["p"], 3)) == (5, 0.688)
    assert (sf["gate_prompt"]["n_disputes"], round(sf["gate_prompt"]["p"], 3)) == (8, 0.055)
    assert (sf["label_display_gpt4o"]["n_disputes"], round(sf["label_display_gpt4o"]["p"], 3)) == (7, 0.094)
    assert (sf["label_display_all"]["n_disputes"], round(sf["label_display_all"]["p"], 3)) == (10, 0.277)
    assert sf["label_display_gemini"]["p"] == pytest.approx(1.0)
    # point stats agree with the inference summary full values
    assert loao_full["removal_matched"]["p"] == pytest.approx(0.5078, abs=1e-4)
    assert loao_full["gate_prompt"]["p"] == pytest.approx(0.0044, abs=1e-4)

    lodo = {row["family"]: row for row in ag.lodo_influence(strata, data, pairs)}
    rem = [r["d_f1"] for r in lodo["removal_matched"]["rows"]]
    assert round(min(rem), 3) == -0.022 and round(max(rem), 3) == 0.000
    gate_p = [r["p"] for r in lodo["gate_prompt"]["rows"]]
    assert round(min(gate_p), 4) == 0.0013 and round(max(gate_p), 4) == 0.0213
    all_p = [r["p"] for r in lodo["label_display_all"]["rows"]]
    assert round(max(all_p), 4) == 0.2478
    # no single dispute flips the sign of any non-null contrast; only the null
    # Gemini label-display family flips (it is centred on zero)
    flipped = set()
    for family, row in lodo.items():
        base = row["full"]["d_f1"]
        if not all((r["d_f1"] > 0) == (base > 0) or abs(r["d_f1"]) < 1e-12 for r in row["rows"]):
            flipped.add(family)
    assert flipped == {"label_display_gemini"}


def test_cluster_bootstrap_is_finite_and_brackets_point(loaded):
    data, pairs, strata = loaded
    _a, _b, blobs = ag.family_blobs(strata, "removal_matched")
    point = ag.point_stats(blobs, pairs)["d_f1"]
    lo, hi = ag.cluster_bootstrap_delta_f1(blobs, pairs, n_boot=400)
    assert lo < hi
    assert lo <= point <= hi
    assert -0.1 < lo < 0 < hi < 0.1


def test_dispute_balanced_f1_and_blocked_selection(loaded):
    data, pairs, strata = loaded
    st = strata["gpt4o_s0"]
    ids = sorted(st["gate_only"])
    assert round(ag.dispute_balanced_f1(st["gate_only"], ids, pairs), 3) == 0.940
    assert round(ag.dispute_balanced_f1(st["vigil_full"], ids, pairs), 3) == 0.829
    res = {r["stratum"]: r for r in ag.dispute_blocked_selection(strata, pairs)}
    assert res["gpt4o_s0"]["n_disputes"] == 27
    assert round(res["gpt4o_s0"]["blocked_f1"], 3) == 0.857
    assert round(res["gpt4o_s0"]["global_f1"], 3) == 0.896
    assert round(res["gemini_s1"]["blocked_f1"], 3) == 0.743
    assert round(res["gemini_s1"]["global_f1"], 3) == 0.812
