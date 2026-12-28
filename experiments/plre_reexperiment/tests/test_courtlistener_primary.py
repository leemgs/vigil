"""Guards the primary-record check of the five closed authorities (Appendix L).

The API audit (outputs/courtlistener_audit.json) finds the closing record in
CourtListener's citation graph for 1 of 5 distinct closed decisions.  The
companion verification (outputs/courtlistener_primary_verification.json) records
what the CourtListener opinion pages themselves show: 4 of 5 closing events are
confirmed from the primary text, and the fifth is a same-district contrary
ruling rather than a formal supersession.  These tests keep the two artifacts
and the registry in agreement and protect the numbers quoted in the paper.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import verify_courtlistener_primary as vcp  # noqa: E402


def _load():
    reg_path = HERE / "data" / "authorities_2020_2025.csv"
    audit_path = HERE / "outputs" / "courtlistener_audit.json"
    ver_path = HERE / "outputs" / "courtlistener_primary_verification.json"
    if not audit_path.exists() or not ver_path.exists():
        pytest.skip("CourtListener verification outputs not present")
    with reg_path.open(newline="", encoding="utf-8") as f:
        registry = list(csv.DictReader(f))
    return registry, json.loads(audit_path.read_text()), json.loads(ver_path.read_text())


@pytest.fixture(scope="module")
def loaded():
    return _load()


def test_record_is_consistent_with_registry_and_api_audit(loaded):
    registry, audit, ver = loaded
    assert vcp.validate(registry, audit, ver) == []


def test_summary_counts(loaded):
    _, _, ver = loaded
    s = ver["summary"]
    assert s["distinct_closed_decisions"] == 5
    assert s["in_citation_graph"] == 1
    assert s["closing_event_confirmed_by_primary_text"] == 4
    assert s["same_district_conflict_not_formal_supersession"] == 1
    assert s["unresolved"] == 0


def test_five_decisions_and_relationships(loaded):
    _, _, ver = loaded
    by_cluster = {str(d["cluster_id"]): d for d in ver["decisions"]}
    assert set(by_cluster) == {"9610335", "11226234", "4481135", "7315155", "4893729"}
    assert by_cluster["4481135"]["in_citing_graph"] is True
    assert by_cluster["4481135"]["relationship"].startswith("appellate reversal")
    assert by_cluster["9610335"]["relationship"] == "same-docket order"
    assert by_cluster["9610335"]["in_citing_graph"] is False
    assert by_cluster["7315155"]["relationship"] == "appellate reversal"
    assert by_cluster["4893729"]["relationship"] == "appellate vacatur"
    assert by_cluster["4893729"]["citing_opinions_retrieved"] == 66
    raw = by_cluster["11226234"]
    assert raw["formal_supersession"] is False
    assert raw["primary_text_confirms_closing"] is False
    assert raw["in_citing_graph"] is False


def test_every_decision_has_evidence_and_gap_reason(loaded):
    _, _, ver = loaded
    for d in ver["decisions"]:
        assert d["evidence"], d["decision"]
        assert all(isinstance(q, str) and q.strip() for q in d["evidence"])
        if not d["in_citing_graph"]:
            assert d["gap_reason"].strip(), d["decision"]
        if d["formal_supersession"]:
            assert d["closing_cluster_id"] != d["cluster_id"]


def test_gap_reasons_name_the_actual_mechanism(loaded):
    _, _, ver = loaded
    by_cluster = {str(d["cluster_id"]): d for d in ver["decisions"]}
    assert "October 2023 Order" in by_cluster["9610335"]["gap_reason"]
    assert "2 F. 4th 871" in by_cluster["4893729"]["gap_reason"]
    assert "0 citing opinions" in by_cluster["7315155"]["gap_reason"]
    assert "horizontal same-district conflict" in by_cluster["11226234"]["gap_reason"]


def test_validator_catches_missing_cluster(loaded):
    registry, audit, ver = loaded
    broken = json.loads(json.dumps(ver))
    broken["decisions"] = broken["decisions"][:-1]
    problems = vcp.validate(registry, audit, broken)
    assert any("closed clusters" in p for p in problems)


def test_render_contains_summary_and_table(loaded):
    _, _, ver = loaded
    md = vcp.render_md(ver)
    assert "Closing event confirmed from the primary opinion text: 4 / 5" in md
    assert "Closing record present in the API citation graph: 1 / 5" in md
    assert "same-docket order" in md
    assert "appellate vacatur" in md
