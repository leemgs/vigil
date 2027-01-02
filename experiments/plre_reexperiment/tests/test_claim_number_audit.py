"""Guards the claim-number audit (paper/appendix/supplementary docs vs committed JSONs)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import audit_claim_numbers as acn  # noqa: E402

AUDIT = HERE / "data" / "claim_number_audit.json"


def test_claim_number_audit_passes_in_this_checkout():
    res = acn.compute(HERE)
    assert res["checks_failed"] == 0, res["failed_ids"]
    # Full claim set needs the paper .tex sources (repository checkout); the
    # extracted archive runs the supplementary-doc/manifest subset (>= 5).
    if res["environment"] == "repository":
        assert res["checks_total"] >= 50
    else:
        assert res["checks_total"] >= 5
    assert res["environment"] in ("repository", "supplementary")


def test_committed_claim_audit_json_is_current_when_paper_present():
    paper = HERE.parent.parent / "paper" / "110-appendix.tex"
    if not paper.exists():
        pytest.skip("paper sources are not present in the extracted supplementary archive")
    res = acn.compute(HERE)
    assert res["environment"] == "repository"
    assert json.loads(AUDIT.read_text(encoding="utf-8")) == res
