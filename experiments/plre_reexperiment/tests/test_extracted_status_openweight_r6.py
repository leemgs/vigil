"""Checks for the R6 v2 open-weight extracted-status run (offline, no network).

File checks skip when the open-weight outputs are absent (outputs/ is local).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import run_extracted_status_stage_a_openweight_r6 as ow  # noqa: E402

EXT = HERE / "outputs" / "extracted_status"
OW = EXT / "openweight"


def test_parse_json_object_handles_fences_and_prose():
    assert ow.parse_json_object('{"relation":"reverses","action_date":"2021-04-05","quote":"q"}')["relation"] == "reverses"
    assert ow.parse_json_object('```json\n{"relation":"none","action_date":null,"quote":""}\n```')["relation"] == "none"
    assert ow.parse_json_object('Here is the answer: {"relation":"narrows","action_date":null,"quote":"x"} done')["relation"] == "narrows"
    assert ow.parse_json_object("not json at all") is None
    assert ow.parse_json_object('[1,2,3]') is None


def test_stage_a_openweight_records_if_present():
    p = EXT / "edge_extractions.jsonl"
    if not p.exists() or not p.stat().st_size:
        pytest.skip("open-weight Stage A records not present")
    rows = [json.loads(line) for line in p.open() if line.strip()]
    assert len(rows) == 1170
    assert len({(r["u"], r["v"]) for r in rows}) == 1170
    assert all(r["model"] == "Qwen/Qwen2.5-7B-Instruct" for r in rows)
    assert all(float(r.get("cost_usd") or 0.0) == 0.0 for r in rows)
    assert all(r["relation"] in ("reverses", "vacates", "supersedes", "not_followed",
                                 "narrows", "distinguishes", "none") for r in rows)


def test_openweight_summary_if_present():
    sp = OW / "extracted_status_summary.json"
    if not sp.exists():
        pytest.skip("open-weight extracted-status summary not present")
    res = json.loads(sp.read_text())
    assert res["analysis"] == "extracted_status_r6_v2_openweight"
    sa = res["stage_a"]
    assert sa["n_extraction_records"] == 1170
    assert sa["status_accuracy"]["n"] == 243
    e1 = res["confirmatory"]["E1"]
    inside = (-0.08 < e1["cluster_90ci"][0]) and (e1["cluster_90ci"][1] < 0.08)
    assert inside == e1["tost_pass_0.08"]
    h2 = res["confirmatory"]["H2"]
    if h2 is not None:
        assert h2["h2_pass_upper_le_0"] == (h2["upper95_onepoint"] <= 0.0)
    ids = {c["id"] for c in res["contrasts"]}
    assert "E1_ext_matched_vs_nogate_qwen_pooled" in ids
    assert "H2_ext_minus_oracle_matched_qwen_s0" in ids
    assert all(c.get("boot_samples_n") == 10000 for c in res["contrasts"])
