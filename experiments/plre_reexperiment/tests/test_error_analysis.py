"""Plumbing checks for error_analysis.py on hand-made rows (no API calls)."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import error_analysis as ea  # noqa: E402

DATA = [
    {"pair_id": "p1", "gold": "NO", "query_date": "2024-01-01", "product_attribute": "a1", "risk_theory": "t1",
     "is_stale_distractor": True,
     "passages": [{"doc_id": "c", "validity_status": "closed"}, {"doc_id": "o", "validity_status": "open"}]},
    {"pair_id": "p2", "gold": "YES", "query_date": "2024-01-01", "product_attribute": "a2", "risk_theory": "t2",
     "is_stale_distractor": False,
     "passages": [{"doc_id": "n", "validity_status": "narrowed"}]},
    {"pair_id": "p3", "gold": "YES", "query_date": "2024-01-01", "product_attribute": "a3", "risk_theory": "t3",
     "is_stale_distractor": False, "passages": [{"doc_id": "o3", "validity_status": "open"}]},
]


def pred(system, pid, gold, p, cited, shown, distractor=False):
    return {"system": system, "seed": 0, "pair_id": pid, "gold": gold, "pred": p,
            "supporting_doc_ids": cited, "shown_doc_ids": shown, "is_stale_distractor": distractor}


PREDS = [
    # p1: gate fixes a stale distractor (ungated cites the closed doc and says YES)
    pred("vigil_full", "p1", "NO", "NO", ["o"], ["o"], True),
    pred("vigil_no_gate", "p1", "NO", "YES", ["c"], ["c", "o"], True),
    # p2: gate breaks it (gated says NO on a gold YES)
    pred("vigil_full", "p2", "YES", "NO", [], ["n"]),
    pred("vigil_no_gate", "p2", "YES", "YES", ["n"], ["n"]),
    # p3: both correct -> not selected
    pred("vigil_full", "p3", "YES", "YES", ["o3"], ["o3"]),
    pred("vigil_no_gate", "p3", "YES", "YES", ["o3"], ["o3"]),
]


def test_buckets():
    rows = ea.build_rows(DATA, PREDS, "vigil_full", "vigil_no_gate", 0)
    got = sorted((r["bucket"], r["pair_id"]) for r in rows)
    assert got == [("gate_broke", "p2"), ("gate_fixed", "p1"), ("gated_fn", "p2")]


def test_gate_fixed_row_shows_what_the_gate_removed():
    row = next(r for r in ea.build_rows(DATA, PREDS, "vigil_full", "vigil_no_gate", 0) if r["bucket"] == "gate_fixed")
    assert row["removed_by_gate"] == "c" and row["ungated_cited_closed"] == "c"
    assert row["gated_cited_statuses"] == "o:open" and row["manual_label"] == ""


def test_outputs_written(tmp_path):
    rows = ea.build_rows(DATA, PREDS, "vigil_full", "vigil_no_gate", 0)
    csv_path, md_path = ea.write_outputs(rows, 3, tmp_path, 0, 5, "vigil_full", "vigil_no_gate")
    with csv_path.open() as f:
        assert len(list(csv.DictReader(f))) == 3
    md = md_path.read_text()
    assert "| gate_fixed | 1 | 1 |" in md and "| gate_broke | 1 | 0 |" in md
