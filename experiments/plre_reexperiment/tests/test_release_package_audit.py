"""Guards the release-package audit and the committed aggregate summary tables."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import audit_release_package as arp  # noqa: E402


def test_summary_tables_and_verification():
    span = HERE / "data" / "extractor_span_summary_stats.csv"
    p2 = HERE / "data" / "p2_citator_summary_stats.csv"
    assert span.exists() and p2.exists()
    ver = arp.verify_summaries(HERE)
    assert ver["all_ok"] is True
    assert ver["span_rows"] == 7 and ver["p2_rows"] == 28


def test_inventory_and_counts():
    inv = arp.inventory(HERE)
    assert len(inv) >= 15
    statuses = {r["status"] for r in inv}
    assert {"packaged-committed", "packaged-summary-only", "absent"} <= statuses
    reasons = {r["reason_or_category"] for r in inv}
    assert "licensing" in reasons and "withheld-publication" in reasons and "lost" in reasons
    # no artifact is labelled packaged if its evidence file does not exist for summary tables
    for r in inv:
        if r["status"] == "packaged-summary-only":
            assert (HERE / r["evidence"].split(" ")[0]).exists()
