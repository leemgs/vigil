"""Guards the prospective support-gate failure mechanism decomposition."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_prospective_mechanism as apm  # noqa: E402

PDATA = HERE / "data" / "prospective" / "plre_prospective_candidates.jsonl"
PPRED = HERE / "outputs" / "prospective" / "qwen2.5-7b-instruct-prospective"
DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"


def test_fire_rule_variants_on_toy():
    pair = {"passages": [
        {"doc_id": "n1", "validity_status": "narrowed"},
        {"doc_id": "o1", "validity_status": "open"},
    ]}
    row = {"pred": "YES", "supporting_doc_ids": ["n1"]}
    assert apm.fire_rule("frozen", pair, row) is True
    assert apm.fire_rule("open_or_narrowed", pair, row) is False
    assert apm.fire_rule("pair_no_open", pair, row) is False  # pair has an open authority
    pair2 = {"passages": [{"doc_id": "n1", "validity_status": "narrowed"}]}
    assert apm.fire_rule("pair_no_open", pair2, row) is True


@pytest.mark.skipif(not (PPRED / "preds_gate_only_seed0.jsonl").exists(),
                    reason="prospective predictions (outputs/) are not in a bare clone")
def test_reported_prospective_mechanism():
    pdata = [json.loads(l) for l in PDATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    primary = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = apm.compute(pdata, PPRED, primary, HERE / "outputs")
    fz = res["frozen_summary_check"]
    assert fz["mean_dF1"] == pytest.approx(-0.0943, abs=1e-4)
    assert fz["ci"] == [-0.2136, -0.0124]
    assert fz["gold_yes_flips"] == 43 and fz["gold_no_flips"] == 38
    assert fz["gold_yes_false_abstention_rate"] == pytest.approx(0.256, abs=1e-3)
    inv = res["flip_inventory"]
    assert inv["status_composition"] == {"('narrowed',)": 81}
    assert inv["distinct_pairs"] == 24
    assert inv["distinct_pairs_gold_yes"] == 12
    assert inv["gold_yes_flip_pairs_with_an_open_passage"] == 12
    assert set(inv["authority_counts"]) == {"t_google_genai_2025", "t_cengage_google_2025",
                                            "d_benavides_tesla_2025", "p_delgado_meta_2024"}
    disc = res["discrimination"]
    assert disc["flip_event_gold_no_purity"] == pytest.approx(38 / 81, abs=1e-4)
    assert disc["hypergeom_flip_pairs_gold_yes"]["two_sided_p"] == pytest.approx(0.4987, abs=5e-3)
    rv = res["rule_variants_prospective"]
    assert rv["frozen"]["criteria_met"] == 0
    assert rv["open_or_narrowed"]["flips"] == 0
    assert rv["open_or_narrowed"]["criteria_met"] == 2
    assert rv["pair_no_open"]["flips"] == 10
    assert rv["pair_no_open"]["gold_yes_flips"] == 0
    assert rv["pair_no_open"]["mean_dF1"] == pytest.approx(0.0169, abs=2e-3)
    assert rv["pair_no_open"]["criteria_met"] == 2
    # frozen primary reference: 258 flips, all gold-NO, mean dF1 +0.0377 over full runs
    pr = res["rule_variants_primary_reference"]["frozen"]
    assert pr["flips"] == 258 and pr["gold_yes_flips"] == 0
    assert pr["mean_dF1_full_runs"] == pytest.approx(0.0377, abs=5e-4)
