"""Guards the CourtListener audit numbers quoted in the appendix.

The audit itself needs COURTLISTENER_TOKEN and network access; the tests read
the saved outputs/courtlistener_audit.csv and skip when it is not present.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import audit_courtlistener as cl  # noqa: E402


def test_docket_normalisation():
    assert cl.overlap_docket("No. 3:24-cv-05417 (Alsup, J.)", "C 24-05417 WHA")
    assert cl.overlap_docket("No. 1:20-cv-00613 (Bibas, J.)", "1:20-cv-613-SB")
    assert cl.overlap_docket("No. 24-cv-01515-JSR (Rakoff, J.)", "24-cv-1515 (JSR)")
    assert cl.overlap_docket("No. 17-cv-03144-KBF", "17–cv–3144 (KBF)")
    assert not cl.overlap_docket("No. 16-3702", "Docket 15-3885(L); 15-3886(XAP)")
    assert cl.overlap_docket("Nos. 15-3885(L), 15-3886(XAP)",
                             "Docket 15-3885(L); 15-3886(XAP); August Term, 2016")
    assert cl.overlap_docket("No. 18-15982", "18-15982")
    assert not cl.overlap_docket("No. 17-16783", "18-15982")
    assert cl.overlap_docket("Nos. 3:23-cv-03223-AMO, 3:23-cv-03416-AMO (Martinez-Olguin, J.)",
                             "3:23-cv-03416")
    assert not cl.overlap_docket("No. 18-16700", "21-1333")


def test_citation_extraction():
    m = cl.CITATION_RE.search("886 F.3d 1179 (Fed. Cir. 2018)")
    assert m and m.group(0) == "886 F.3d 1179"
    assert cl.CITATION_RE.search("124 F. Supp. 3d 325 (S.D.N.Y. 2015)")
    assert cl.CITATION_RE.search("593 U.S. 1 (2021)")
    assert cl.CITATION_RE.search("716 F. Supp. 3d 772").group(0) == "716 F. Supp. 3d 772"
    assert cl.CITATION_RE.search("785 F. Supp. 3d 1157").group(0) == "785 F. Supp. 3d 1157"
    assert not cl.CITATION_RE.search("order signed 2025-05-20, entered 2025-05-21 (Dkt. 115)")


@pytest.fixture(scope="module")
def audit_rows():
    path = HERE / "outputs" / "courtlistener_audit.csv"
    if not path.exists():
        pytest.skip("CourtListener audit output not present")
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def test_audit_counts(audit_rows):
    assert len(audit_rows) == 49
    found = [r for r in audit_rows if r["cl_found"] == "True"]
    assert len(found) == 39
    assert sum(r["match_date"] == "True" for r in found) == 39
    assert sum(r["match_court"] == "True" for r in found) == 39
    assert sum(r["match_docket"] == "True" for r in found) == 39
    closed = [r for r in audit_rows if r["validity_status"] == "closed"]
    assert len(closed) == 9 and all(r["cl_found"] == "True" for r in closed)
    clusters = {r["cl_cluster_id"] for r in closed}
    assert len(clusters) == 5
    assert {r["cl_cluster_id"] for r in closed if r["superseding_in_citing_graph"] == "True"} == {"4481135"}


def test_audit_discrepancies(audit_rows):
    by_id = {r["doc_id"]: r for r in audit_rows}
    mismatched_dockets = sorted(r["doc_id"] for r in audit_rows if r["cl_found"] == "True" and r["match_docket"] != "True")
    assert mismatched_dockets == []
    date_mismatch = [r["doc_id"] for r in audit_rows if r["cl_found"] == "True" and r["match_date"] != "True"]
    assert date_mismatch == []
    # The four citation-level corrections verified against the primary records.
    assert by_id["t_tremblay_2024"]["docket"].startswith("Nos. 3:23-cv-03223-AMO, 3:23-cv-03416-AMO")
    assert by_id["t_tremblay_2024"]["cl_citations"] == "716 F. Supp. 3d 772"
    assert by_id["t_fox_2018"]["docket"] == "Nos. 15-3885(L), 15-3886(XAP)"
    assert by_id["p_patel_2019"]["docket"] == "No. 18-15982"
    assert by_id["d_garcia_2025"]["decision_date"] == "2025-05-21"
    assert by_id["d_garcia_2025"]["cl_citations"] == "785 F. Supp. 3d 1157"
    orc = by_id["t_oracle_fedcir_2018"]
    assert orc["cl_cluster_id"] == "4481135" and orc["superseding_in_citing_graph"] == "True"
    assert orc["citing_fetched"] == "16"
    assert by_id["d_gonzalez_2021"]["citing_fetched"] == "66"


def test_audit_rows_match_current_registry(audit_rows):
    path = HERE / "data" / "authorities_2020_2025.csv"
    with path.open(newline="", encoding="utf-8") as f:
        registry = {r["doc_id"]: r for r in csv.DictReader(f)}
    assert set(registry) == {r["doc_id"] for r in audit_rows}
    for r in audit_rows:
        reg = registry[r["doc_id"]]
        for key in ("case_name", "court", "docket", "decision_date", "validity_status"):
            assert r[key] == reg[key], f"{r['doc_id']} {key}: audit output is stale"
