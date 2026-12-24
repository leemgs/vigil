"""Checks of the R6 extracted-status protocol logic (offline; no API calls).

The synthetic rule tests run on a bare clone.  File-level checks run when the
committed extracted-status data file exists; output-backed checks skip when
``outputs/extracted_status/`` is absent (outputs/ is local).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import derive_extracted_status_r6 as der  # noqa: E402
import extract_authority_edges_r6 as ex  # noqa: E402

CONFIRMED_SHA = "f642fd29879ac2768bfd2359312b64f48c73ed4dca686bc005b18cec7e8de6c6"


def test_candidate_pairs_are_1170_strict_date_ordered_pairs():
    auths = ex.load_authorities(HERE / "data" / "authorities_2020_2025.csv")
    assert len(auths) == 49
    pairs = ex.build_pairs(auths)
    assert len(pairs) == 1170
    assert all(u["decision_date"] > v["decision_date"] for u, v in pairs)
    assert all(u["doc_id"] != v["doc_id"] for u, v in pairs)
    keys = [(u["doc_id"], v["doc_id"]) for u, v in pairs]
    assert len(set(keys)) == 1170
    # sorting is deterministic
    assert pairs == ex.build_pairs(list(reversed(auths)))


def test_prompt_masks_oracle_fields_and_lists_relations():
    auths = ex.load_authorities(HERE / "data" / "authorities_2020_2025.csv")
    u, v = auths[0], auths[1]
    prompt = ex.build_user_prompt(u, v)
    for allowed in (u["case_name"], u["court"], u["decision_date"], u["holding"]):
        assert allowed in prompt
    for forbidden in ("validity_status", "treatment_note", "verification", "doc_id",
                      "docket", "closed", "narrowed", "cautionary", "oracle"):
        assert forbidden not in prompt.lower(), forbidden
    for rel in ("reverses", "vacates", "supersedes", "not_followed", "narrows", "distinguishes", "none"):
        assert rel in ex.SYSTEM_PROMPT


def test_normalize_response_validates_relation_and_date():
    ok = ex.normalize_response({"relation": "Reverses", "action_date": "2021-04-05", "quote": "q"})
    assert ok == {"relation": "reverses", "action_date": "2021-04-05", "quote": "q", "parse_ok": True}
    bad_rel = ex.normalize_response({"relation": "overrules", "action_date": "2021-04-05", "quote": "q"})
    assert bad_rel["parse_ok"] is False and bad_rel["relation"] == "none"
    bad_date = ex.normalize_response({"relation": "narrows", "action_date": "April 2021", "quote": 3})
    assert bad_date["action_date"] is None and bad_date["quote"] == "" and bad_date["parse_ok"]


def _auth(doc, date):
    return {"doc_id": doc, "decision_date": date, "case_name": doc, "court": "C", "holding": "h"}


def test_derive_status_rule_priority_and_dates():
    auth = {d: _auth(d, dt) for d, dt in (
        ("v", "2020-01-01"), ("u_close", "2022-01-01"), ("u_narrow", "2022-02-01"),
        ("u_caut", "2022-03-01"), ("late", "2025-01-01"))}
    edges = [
        {"u": "u_close", "v": "v", "relation": "reverses", "kind": "closing",
         "action_date": "2022-06-01", "edge_date": "2022-06-01"},
        {"u": "u_narrow", "v": "v", "relation": "narrows", "kind": "narrowing",
         "action_date": "", "edge_date": "2022-02-01"},
        {"u": "u_caut", "v": "v", "relation": "distinguishes", "kind": "cautionary",
         "action_date": "", "edge_date": "2022-03-01"},
    ]
    by = {}
    for e in edges:
        by.setdefault(e["v"], []).append(e)
    # before u_close takes effect: narrowing has priority over cautionary
    assert der.derive_status("v", "2022-03-01", auth, by)[0] == "narrowed"
    assert der.derive_status("v", "2022-01-15", auth, by)[0] == "open"
    # closing wins once its action date is reached
    assert der.derive_status("v", "2022-06-01", auth, by)[0] == "closed"
    # a not-yet-decided target is open
    assert der.derive_status("late", "2024-01-01", auth, by)[0] == "open"
    assert der.derive_status("late", "2025-01-01", auth, by)[0] == "open"
    # only cautionary edges -> cautionary
    only_c = {"v": edges[2:]}
    assert der.derive_status("v", "2022-05-01", auth, only_c)[0] == "cautionary"


def test_action_date_fallback_to_source_decision_date():
    auth = {"u": {"doc_id": "u", "decision_date": "2021-01-01", "case_name": "U v. X"},
            "v": {"doc_id": "v", "decision_date": "2019-01-01", "case_name": "V v. X"}}
    recs = [{"u": "u", "v": "v", "relation": "vacates", "action_date": None, "quote": "", "parse_ok": True}]
    edges = der.predicted_edges(auth, recs)
    assert len(edges) == 1 and edges[0]["edge_date"] == "2021-01-01"
    assert edges[0]["edge_date_from_state_date"] == "true"
    none = [{"u": "u", "v": "v", "relation": "none", "action_date": None, "quote": "", "parse_ok": True}]
    assert der.predicted_edges(auth, none) == []


def test_confirmed_file_is_unchanged():
    p = HERE / "data" / "plre_test_100.confirmed.jsonl"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == CONFIRMED_SHA


def test_extracted_status_file_if_present():
    ext = HERE / "data" / "plre_test_100.extracted_status.jsonl"
    if not ext.exists():
        pytest.skip("extracted-status data file not generated yet")
    conf = [json.loads(l) for l in (HERE / "data" / "plre_test_100.confirmed.jsonl").open()]
    rows = [json.loads(l) for l in ext.open()]
    assert len(rows) == len(conf) == 100
    n_inst = 0
    for a, b in zip(conf, rows):
        assert b["pair_id"] == a["pair_id"] and b["gold"] == a["gold"]
        assert b["query_date"] == a["query_date"]
        assert b["status_layer"] == "extracted_status_r6"
        assert len(b["passages"]) == len(a["passages"])
        for pa, pb in zip(a["passages"], b["passages"]):
            n_inst += 1
            assert pb["doc_id"] == pa["doc_id"] and pb["text"] == pa["text"]
            assert pb["decision_date"] == pa["decision_date"]
            assert pb["validity_status_oracle"] == pa["validity_status"]
            assert pb["validity_status"] in der.STATUSES
    assert n_inst == 243


def test_summary_consistency_if_present():
    sp = HERE / "outputs" / "extracted_status" / "extracted_status_summary.json"
    if not sp.exists():
        pytest.skip("extracted-status outputs not present (outputs/ is local)")
    res = json.loads(sp.read_text())
    sa = res["stage_a"]
    assert sa["status_accuracy"]["n"] == 243
    assert sa["n_extraction_records"] == 1170
    assert abs(sum(sa["relation_counts"].values()) - 1170) <= sa["n_parse_failed"] + 5
    e1 = res["confirmatory"]["E1"]
    # TOST and 90% CI agree by construction
    inside = -0.08 < e1["cluster_90ci"][0] and e1["cluster_90ci"][1] < 0.08
    assert inside == e1["tost_pass_0.08"]
