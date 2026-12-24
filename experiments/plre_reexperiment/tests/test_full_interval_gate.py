"""Guards the exact Eq. (3) full-interval gate comparison (offline).

Unit tests cover removal-set construction on the committed 100-pair data; the
integration test checks the reported composed values (skips on a bare clone
without stored predictions under outputs/).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_full_interval_gate as afg  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"


def _data():
    return [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]


def test_removal_sets_counts():
    sets = afg.removal_sets(_data(), HERE)
    st = {k: afg.set_stats(sets, k) for k in
          ("closed_released", "closed_dated", "post_query", "full_released", "full_dated")}
    assert st["closed_released"] == {"instances": 21, "pairs": 20}
    assert st["closed_dated"] == {"instances": 20, "pairs": 20}
    assert st["post_query"] == {"instances": 11, "pairs": 11}
    assert st["full_released"] == {"instances": 32, "pairs": 31}
    assert st["full_dated"] == {"instances": 31, "pairs": 31}
    overlap = [pid for pid, v in sets.items() if v["closed_released"] and v["post_query"]]
    assert overlap == []
    assert "t_rawstory_2024b" not in sets["plre_00020"]["closed_dated"]


@pytest.mark.skipif(not (HERE / "outputs" / "preds_gate_only_seed0.jsonl").exists(),
                    reason="stored outputs/ are not in a bare clone")
def test_reported_full_interval_gate():
    res = afg.compute(_data(), HERE)
    assert res["invariance_post_query_pairs"]["gate_family_invariant_pairs"] == 11
    preds = res["invariance_post_query_pairs"]
    assert preds["gate_family_label_readings_checked"] == 77
    metrics = {r["variant"]: r for r in res["metrics"]}
    assert metrics["closed_only_released_s0"]["F1"] == pytest.approx(0.8955, abs=1e-4)
    assert metrics["full_released_s0"]["F1"] == pytest.approx(0.8955, abs=1e-4)
    assert metrics["full_dated_s0"]["F1"] == pytest.approx(0.8955, abs=1e-4)
    assert metrics["matched_full_s0"]["F1"] == pytest.approx(0.8529, abs=1e-4)
    assert metrics["full_released_s1"]["F1"] == pytest.approx(0.9091, abs=1e-4)
    assert metrics["full_released_s0"]["removed_instances"] == 32
    assert metrics["full_dated_s0"]["removed_instances"] == 31
    assert metrics["full_released_s0"]["P"] == pytest.approx(0.811, abs=1e-3)
    assert metrics["full_released_s0"]["R"] == pytest.approx(1.0, abs=1e-6)
    assert all(v == 0 for v in res["verification_full_equals_closed_only_disagreements"].values())
    comp = {(c["A"], c["B"]): c for c in res["comparisons"]}
    c = comp[("full_released_s0", "closed_only_released_s0")]
    assert c["flips"] == 0 and c["p_mcnemar_pair"] == pytest.approx(1.0)
    c2 = comp[("full_released_s0", "date_only_s0")]
    assert c2["flips"] == 2 and c2["p_mcnemar_pair"] == pytest.approx(0.5)
    c3 = comp[("full_released_s0", "no_gate_s0")]
    assert c3["b_A_yes_B_no"] == 1 and c3["c_A_no_B_yes"] == 4
    assert c3["p_signflip_dispute"] == pytest.approx(0.25)
