"""Guards the power curve / required sample size calculation (offline)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_power_curve as apc  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"


def _data():
    return [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]


def test_exact_pair_power_matches_mcnemar_anchor():
    # design-level MDE table (Table 52): m=20 discordant pairs at e=0.70 is above 80% power
    assert apc.exact_pair_power(20, 0.70) >= 0.90
    assert apc.exact_pair_power(20, 0.20) < 0.20
    # required discordant counts for small effects at 20% discordance
    assert apc.required_discordant(0.25) == 130
    assert apc.required_discordant(0.40) == 49
    assert apc.required_discordant(1.5) is None


@pytest.mark.skipif(not (HERE / "outputs" / "preds_vigil_no_gate_seed0.jsonl").exists(),
                    reason="stored outputs/ are not in a bare clone")
def test_reported_power_curve():
    res = apc.compute(_data())
    d = res["design"]
    assert d["pairs"] == 100 and d["disputes"] == 27
    rows = {(r["rate"], r["effect_acc_points"]): r for r in res["rows"]}
    # 5-point accuracy effect at 20% discordance -> ~700 pairs (189 disputes)
    r5 = rows[(0.20, 5)]
    assert r5["m_req"] == 130 and r5["N_req_pair"] == 700
    assert r5["disputes_req_pair"] == 189
    assert r5["N_req_cluster"] == 700 and r5["disputes_req_cluster"] == 189
    # 8-point effect at 20% discordance -> 300 pairs (pair) / 400 (cluster)
    r8 = rows[(0.20, 8)]
    assert r8["N_req_pair"] == 300 and r8["N_req_cluster"] == 400
    # 15-point effect is already powered at the current 100-pair design
    assert rows[(0.20, 15)]["N_req_pair"] == 100
    # 3-point effect needs ~1,800-2,000 pairs
    r3 = rows[(0.20, 3)]
    assert r3["N_req_pair"] == 1800 and r3["N_req_cluster"] == 2000
    # current-design anchor: m=20 is above 80% power at 15 points, below at 9 points
    a = {x["effect_acc_points"]: x for x in res["anchors_m20"]}
    assert a[15]["exact_power_at_m20"] >= 0.80
    assert a[9]["exact_power_at_m20"] < 0.80
