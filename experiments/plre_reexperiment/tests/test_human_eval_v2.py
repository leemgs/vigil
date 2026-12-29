"""Tests for the v2 structured annotation kit and its QA auto-flag scorer (offline)."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import build_human_eval_packet_v2 as bv2  # noqa: E402
import score_human_100_v2 as sh2  # noqa: E402

PKT = HERE / "human_eval_packet_v2"


def test_committed_template_is_blank_and_complete():
    res = bv2.check_template()
    assert res["n_rows"] == 100
    assert res["columns"] == sh2.V2_COLUMNS
    with (PKT / "vigil_100_response_template_v2.csv").open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert [r["blinded_id"] for r in rows] == [f"VGL-{i:03d}" for i in range(1, 101)]
    assert all((r["annotator_label"] or "") == "" for r in rows)


def test_v2_kit_files_exist_and_document_the_qa_gate():
    for name in ("annotator_GUIDELINES_v2.md", "annotator_invitation_v2.md", "vigil_100_response_template_v2.csv"):
        assert (PKT / name).exists(), name
    text = (PKT / "annotator_GUIDELINES_v2.md").read_text(encoding="utf-8")
    for token in ("operative_precedents", "discounted_precedents", "decisive_fact",
                  "time_spent_min", "ai_assistance_declared", "post_query", "closed",
                  "narrowed", "off_point", "not_binding", "short_rationale",
                  "no_precedent_citation", "rule_of_thumb_phrasing", "Low"):
        assert token in text, token


def _cases():
    return sh2.load_cases()


def _good_row(case_id: str, case: dict) -> dict:
    pa = case["product_attribute"]
    return {
        "blinded_id": case_id,
        "operative_precedents": "[P1]",
        "discounted_precedents": "[P2]:off_point",
        "decisive_fact": pa[:40],
        "annotator_label": "YES",
        "annotator_confidence": "High",
        "annotator_rationale": (
            "[P1] states the rule that reaches this practice, and the item facts (the quoted "
            "decisive fact) fall squarely within that rule; [P2] was decided on a different point."
        ),
        "annotator_notes": "",
        "time_spent_min": "2",
        "ai_assistance_declared": "none",
    }


def test_good_row_has_no_flags():
    cases = _cases()
    cid = "VGL-001"
    flags, info = sh2.analyse_row(_good_row(cid, cases[cid]), cases[cid])
    assert flags == []
    assert info["has_citation"] is True
    assert info["rationale_chars"] >= sh2.GUIDELINE_RATIONALE_CHARS


def test_bad_row_triggers_the_published_flags():
    cases = _cases()
    cid = "VGL-001"
    row = {
        "blinded_id": cid,
        "operative_precedents": "",
        "discounted_precedents": "",
        "decisive_fact": "",
        "annotator_label": "YES",
        "annotator_confidence": "Medium",
        "annotator_rationale": "Advertising without consent tends YES.",
        "annotator_notes": "",
        "time_spent_min": "",
        "ai_assistance_declared": "none",
    }
    flags, _ = sh2.analyse_row(row, cases[cid])
    for f in ("missing_operative_precedents", "missing_decisive_fact", "short_rationale",
              "no_precedent_citation", "rule_of_thumb_phrasing", "missing_time_spent"):
        assert f in flags, f


def test_other_flags_low_confidence_ai_and_reason_code():
    cases = _cases()
    cid = "VGL-001"
    row = _good_row(cid, cases[cid])
    row["annotator_confidence"] = "Low"            # notes empty -> flagged
    row["ai_assistance_declared"] = "llm"          # flagged
    row["discounted_precedents"] = "[P2]:made_up"  # invalid reason code
    row["decisive_fact"] = "not a quote from this item"
    flags, _ = sh2.analyse_row(row, cases[cid])
    for f in ("low_confidence_without_notes", "ai_assistance_not_declared_none",
              "invalid_reason_code", "decisive_fact_not_in_item"):
        assert f in flags, f


def test_score_100_good_rows_is_admissible():
    cases = _cases()
    ids = [f"VGL-{i:03d}" for i in range(1, 101)]
    responses = [_good_row(bid, cases[bid]) for bid in ids]
    res = sh2.score(responses, cases, mapping=None)
    assert res["n_rows"] == 100
    assert res["flagged_rows"] == 0
    assert res["admissible_as_evidence"] is True
    assert res["engagement"]["citation_rate"] == 1.0
    assert res["engagement"]["time_spent_median_min"] == 2


def test_score_rejects_low_engagement_return():
    cases = _cases()
    ids = [f"VGL-{i:03d}" for i in range(1, 101)]
    responses = [_good_row(bid, cases[bid]) for bid in ids]
    # make the return look like the low-engagement 100-pair return: 29 off-item rows
    for r in responses[:29]:
        r["annotator_rationale"] = "Typically NO."
        r["decisive_fact"] = ""
    res = sh2.score(responses, cases, mapping=None)
    assert res["flagged_rows"] >= 29
    assert res["admissible_as_evidence"] is False


def test_check_template_cli_entry_point():
    assert sh2.check_template()["n_rows"] == 100
