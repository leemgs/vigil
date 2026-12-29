"""Guards the support-gate sensitivity sweep, calibration curve and frozen-rule hash.

The hash test runs on the committed rule file (bare-clone safe); the
integration tests run only when the stored predictions under outputs/ are
present (they are the authors' internal stored outputs, not included in the supplementary archive).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_support_gate_sensitivity as sgs  # noqa: E402

RULE_FILE = HERE / "data" / "support_gate_frozen_rule.json"
RULE_SHA = "4953d2040070d7776dd4a1d0a4796ae16e2c83317f6397dadde10dfe35efe582"
PROTO_SHA = "d19641de9e8f88b2b82e96baf783d3ad043e321a04c635afba96f6bd578e4130"


def test_frozen_rule_hash_is_verifiable_on_bare_clone():
    doc = sgs.load_frozen_rule(RULE_FILE)
    assert doc["_verified"] is True
    assert doc["frozen_rule_sha256"] == RULE_SHA
    assert doc["prospective_protocol_sha256"] == PROTO_SHA
    assert doc["frozen_rule"]["rule_id"] == "VIGIL-SUPPORT-GATE-v1"
    assert doc["prospective_protocol"]["status"].startswith("pre-registered")
    # the hash is a pure function of the canonical JSON (sorted keys, compact)
    assert sgs.canonical_sha256(doc["frozen_rule"]) == RULE_SHA


def test_abstain_status_unit():
    base = {"pred": "YES", "o": 0, "w": 0, "c": 0, "n": 2}
    assert sgs._abstain_status(base, "current") == "NO"
    assert sgs._abstain_status({**base, "o": 1}, "current") == "YES"
    assert sgs._abstain_status({**base, "o": 1}, "theta2") == "NO"
    assert sgs._abstain_status({**base, "n": 0}, "current") == "YES"
    assert sgs._abstain_status({**base, "n": 0}, "current_plus_empty") == "NO"
    assert sgs._abstain_status({**base, "pred": "NO", "o": 0}, "current") == "NO"
    # single open plus a closed authority: conservative extension abstains
    assert sgs._abstain_status({**base, "o": 1, "c": 1, "n": 2},
                               "current_plus_single_open_closed") == "NO"


@pytest.fixture(scope="module")
def result():
    preds = HERE / "outputs"
    if not (preds / "preds_vigil_full_seed0.jsonl").exists():
        pytest.skip("stored predictions not present (outputs/ is local)")
    data = [json.loads(l) for l in
            (HERE / "data" / "plre_test_100.confirmed.jsonl").read_text(encoding="utf-8").splitlines()
            if l.strip()]
    return sgs.compute_all(data, preds, RULE_FILE)


def test_policy_sweep(result):
    pol = {p["policy"]: p for p in result["policies"]}
    cur = pol["current"]
    assert (cur["flips_full61"], cur["gold_no_flips_full61"], cur["gold_yes_flips_full61"]) == (257, 257, 0)
    assert cur["mean_df1"] == pytest.approx(0.0377, abs=1e-4)
    assert cur["runs_negative"] == 0
    assert pol["current_plus_single_open_closed"]["flips_full61"] == 262
    assert pol["current_plus_single_open_closed"]["gold_yes_flips_full61"] == 0
    assert pol["theta2"]["gold_yes_flips_full61"] == 1064
    assert pol["theta2"]["mean_df1"] == pytest.approx(-0.2927, abs=1e-4)
    assert pol["theta2"]["runs_negative"] == 61
    assert pol["share_2_3"]["gold_yes_flips_full61"] == 54
    assert pol["share_1"]["gold_yes_flips_full61"] == 55
    assert pol["current_plus_empty"]["gold_yes_flips_full61"] == 16


def test_calibration_curve(result):
    cal = {c["stratum"]: c for c in result["calibration"]}
    assert cal["o=0"]["n"] == 258 and cal["o=0"]["p_gold_no"] == 1.0
    assert cal["o=1"]["gold_yes"] == 1104 and cal["o=1"]["gold_no"] == 692
    assert cal["o=1"]["p_gold_no"] == pytest.approx(0.385, abs=1e-3)
    assert cal["o=2"]["n"] == 692 and cal["o=3"]["n"] == 45


def test_stability_and_weakening(result):
    ld = result["lodo"]
    assert ld["min"]["dispute"] == "d_walters" and ld["min"]["mean_df1"] == pytest.approx(0.0146, abs=1e-3)
    assert ld["max"]["dispute"] == "d_bartz" and ld["max"]["mean_df1"] == pytest.approx(0.0417, abs=1e-3)
    assert ld["gold_yes_flips_total"] == 0
    pe = result["pair_exclusion"]
    assert pe["min"]["authority"] == "d_moffatt_2024" and pe["n_negative"] == 0
    neg = [w["authority"] for w in result["weakening"] if w["mean_df1"] < 0]
    assert neg == ["t_bartz_2025"]
    wk = {w["authority"]: w for w in result["weakening"]}
    assert wk["t_bartz_2025"]["gold_yes_flips"] == 155
    assert wk["d_garcia_2025"]["mean_df1"] == pytest.approx(0.0132, abs=1e-3)


def test_prospective_power_grid(result):
    pw = {(p["n_pairs"], p["n_disputes"], int(p["rate"] * 100)): p for p in result["power"]}
    assert pw[(100, 27, 20)]["acc_pair_pp"] == 12.0
    assert pw[(100, 27, 20)]["acc_cluster_pp"] == 14.0
    assert pw[(200, 54, 20)]["acc_cluster_pp"] == 10.0
    assert pw[(400, 108, 20)]["acc_cluster_pp"] == 8.0
