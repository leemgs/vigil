"""Guards the exhaustive released-vs-dated premature-closure sensitivity table."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_premature_sensitivity as aps  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"


@pytest.mark.skipif(not (HERE / "outputs" / "preds_gate_only_seed0.jsonl").exists(),
                    reason="stored outputs/ are not in a bare clone")
def test_reported_premature_sensitivity():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = aps.compute(data, HERE)
    sd = res["status_definitions"]
    assert sd["released"]["closed_instances"] == 21
    assert sd["dated"]["closed_instances"] == 20
    assert sd["instances_agreeing"] == 242 and sd["instances_total"] == 243
    assert sd["ex_ante_interval_excluded_released"] == 32
    assert sd["ex_ante_interval_excluded_dated"] == 31
    assert len(sd["changed_instances"]) == 1
    ch = sd["changed_instances"][0]
    assert (ch["pair_id"], ch["doc_id"], ch["gap_days"]) == ("plre_00020", "t_rawstory_2024b", -81)
    # no correctness value changes under the dated replay
    for r in res["metric_sensitivity"]:
        assert r["dF1"] == 0.0
        assert r["prediction_changes_under_dated_replay"] == 0
    # stale counts: B5 loses one stale citation under dated closure (both seeds)
    st = {(r["condition"], r["seed"]): r for r in res["stale_sensitivity"]}
    assert st[("b5", 0)]["stale_cites_released"] == 2
    assert st[("b5", 0)]["stale_cites_dated"] == 1
    assert st[("b5", 1)]["stale_cites_released"] == 2
    assert st[("b5", 1)]["stale_cites_dated"] == 1
    assert res["stale_totals"]["delta"] == 2
    # leave-one-pair-out leaves F1 unchanged because plre_00020 is a true negative
    for r in res["leave_one_pair_out_plre_00020"]:
        assert r["dF1_excl"] == 0.0
