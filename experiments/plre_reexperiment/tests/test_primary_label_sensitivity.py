"""Guards the primary 100-pair label-flip sensitivity analysis (post hoc, offline).

No label is changed, confirmed or invented: the 100 author-confirmed labels
(100/100 confirmed, 0 changed, 29 notes) are flipped in silico to bound how far
the primary conclusions depend on them.  Unit tests cover the F1 helper and
the reviewer-note classification; the integration test re-derives the baseline
and the single-label flips from the confirmed file and the stored predictions
and skips when outputs/ is absent (bare clone).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_error_anatomy as aea  # noqa: E402
import analyze_dispute_clustered as adc  # noqa: E402
import analyze_primary_label_sensitivity as apls  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
PREDS = HERE / "outputs" / "preds_vigil_full_seed0.jsonl"


def test_f1_np_matches_definition():
    tp, fp, fn = np.array([30.0, 0.0]), np.array([6.0, 0.0]), np.array([0.0, 5.0])
    f = apls.f1_np(tp, fp, fn)
    assert f[0] == pytest.approx(2 * 30 / 66)
    assert f[1] == 0.0


def test_reviewer_note_classes_and_confirmed_labels():
    data = aea.load_jsonl(DATA)
    sets, meta = apls.load_note_sets(DATA, data)
    assert len(data) == 100
    assert sorted({r["label_status"] for r in data}) == ["confirmed"]
    assert sum(1 for r in data if r["gold"] == "YES") == 30
    assert meta["note_types"].get("stale_distractor") == 20
    assert meta["note_types"].get("top_narrowed") == 8
    assert meta["note_types"].get("top_cautionary") == 1
    assert len(sets["noted_29"]) == 29
    assert len(sets["narrowed_cautionary_9"]) == 9
    assert len(sets["stale_distractor_20"]) == 20
    assert len(sets["all_100"]) == 100


@pytest.mark.skipif(not PREDS.exists(), reason="stored predictions (outputs/) are not in a bare clone")
def test_baseline_and_single_flips_recomputed():
    data = aea.load_jsonl(DATA)
    pairs = {r["pair_id"]: r for r in data}
    strata = adc.load_strata(HERE / "outputs", HERE / "outputs" / "crossmodel")
    sets, _ = apls.load_note_sets(DATA, data)
    expect = {
        "removal_matched": ("gate_only_matched", "vigil_no_gate",
                            ("gpt4o_s0", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0")),
        "gate_prompt": ("gate_only", "vigil_no_gate", ("gpt4o_s0", "gemini_s0", "gemini_s1")),
        "label_display": ("vigil_full", "gate_only", ("gpt4o_s0", "gpt4o_s1")),
        "full_vs_nogate": ("vigil_full", "vigil_no_gate", ("gpt4o_s0", "gpt4o_s1")),
        "prompt_only": ("gate_only_matched", "gate_only", ("gpt4o_s0",)),
    }
    base = {}
    for key, (a, b, sids) in expect.items():
        C = apls.Contrast(key, key, a, b, sids, strata, pairs)
        st = C.stats(C.y0)
        base[key] = st
        changed = 0
        for pid in C.distinct_pairs:
            s2 = C.stats(C.flip(C.y0, [pid]))
            if apls._ci_excl(st) != apls._ci_excl(s2):
                changed += 1
        # baseline reproduces Table 50 / Table 49 values
        if key == "removal_matched":
            assert st["dF1"] == pytest.approx(-0.0153, abs=5e-4)
            assert (st["lo"], st["hi"]) == pytest.approx((-0.0444, 0.0094), abs=1e-3)
            assert changed == 1
        elif key == "gate_prompt":
            assert st["dF1"] == pytest.approx(0.0520, abs=5e-4)
            assert changed == 6
        elif key == "label_display":
            assert st["dF1"] == pytest.approx(-0.1077, abs=5e-4)
            assert changed == 0
        elif key == "full_vs_nogate":
            assert st["dF1"] == pytest.approx(-0.0565, abs=5e-4)
            assert changed == 5
        elif key == "prompt_only":
            assert st["dF1"] == pytest.approx(-0.0426, abs=5e-4)
            assert (st["fixed"], st["broken"]) == (1, 4)
            assert changed == 1
    # flipping all 29 noted pairs keeps the matched-removal null but removes
    # the cluster-CI exclusion of the other three contrasts
    C = apls.Contrast("removal_matched", "removal", "gate_only_matched", "vigil_no_gate",
                      ("gpt4o_s0", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0"), strata, pairs)
    st29 = C.stats(C.flip(C.y0, sets["noted_29"]))
    assert st29["dF1"] == pytest.approx(0.0055, abs=5e-4)
    assert apls._ci_excl(st29) is False
    # stored summary (when present) agrees on the key numbers
    summ = HERE / "outputs" / "primary_label_sensitivity_summary.json"
    if summ.exists():
        stored = json.loads(summ.read_text(encoding="utf-8"))
        c = stored["contrasts"]
        assert c["removal_matched"]["baseline"]["dF1"] == pytest.approx(-0.015341, abs=1e-6)
        assert c["removal_matched"]["targeted_flips"]["min_k"] == 1
        assert c["removal_matched"]["targeted_flips"]["pairs"] == ["plre_00021"]
        assert c["gate_prompt"]["noise_breakpoint_eps"] == 0.10
        assert c["label_display"]["targeted_flips"]["pairs"] == ["plre_00073", "plre_00094"]
        assert c["full_vs_nogate"]["targeted_flips"]["pairs"] == ["plre_00015"]
        assert c["prompt_only"]["targeted_flips"]["pairs"] == ["plre_00012"]
        assert stored["design"]["note_types"]["stale_distractor"] == 20
