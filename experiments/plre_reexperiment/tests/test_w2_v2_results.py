"""Checks for the pre-registered W2 improved Stage A extractor v2 outputs
(offline, no network). File checks skip when the W2 outputs are absent."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
W2 = HERE / "outputs" / "w2_v2"


def _cmp():
    p = W2 / "w2_comparison.json"
    if not p.exists():
        pytest.skip("W2 outputs not present")
    return json.loads(p.read_text(encoding="utf-8"))


def test_w2_decision_and_headline_numbers():
    d = _cmp()
    assert d["baseline"]["edges"]["f1"] == pytest.approx(0.0760, abs=5e-4)
    assert d["baseline"]["status"]["accuracy"] == pytest.approx(0.3457, abs=5e-4)
    g = d["v2_gated"]["edges"]
    assert g["n_predicted_edges"] == 131
    assert g["tp_kind_consistent"] == 6
    assert g["f1"] == pytest.approx(0.0839, abs=5e-4)
    assert d["v2_gated"]["status"]["accuracy"] == pytest.approx(0.4568, abs=5e-4)
    assert d["v2_raw"]["edges"]["n_predicted_edges"] == 138
    assert d["v2_raw"]["edges"]["f1"] == pytest.approx(0.0800, abs=5e-4)
    dec = d["decision"]
    assert dec["h_w2_a_improved_f1"] is True       # nominal: 0.0839 > 0.076
    assert dec["h_w2_b_status_accuracy_ge_0.50"] is False
    assert dec["stage_b_followup_recommended"] is False
    assert d["n_records"] == 1170


def test_w2_records_gate_counts_if_present():
    p = W2 / "edge_extractions_v2.jsonl"
    if not p.exists():
        pytest.skip("W2 records not present")
    rows = [json.loads(line) for line in p.open(encoding="utf-8") if line.strip()]
    assert len(rows) == 1170
    assert sum(1 for r in rows if r["accepted"]) == 131
    assert sum(1 for r in rows if not r["schema_valid"]) == 39
    assert sum(1 for r in rows if r["abstain"]) == 0
    assert all(r["model"] == "Qwen/Qwen2.5-7B-Instruct" for r in rows)
