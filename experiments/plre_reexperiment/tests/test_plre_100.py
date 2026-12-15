"""Checks on the 100-pair small PLRE evaluation set (no API calls).

These tests protect the dataset contract: shape, archetype balance, proposed-label
fields, distractor logic, agreement with the authority registry, and the state of
the author's confirmed review.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_plre_100 as validator  # noqa: E402

DATA = ROOT / "data"
ROWS_PATH = DATA / "plre_test_100.jsonl"
CONFIRMED_PATH = DATA / "plre_test_100.confirmed.jsonl"
SHEET_PATH = DATA / "label_review_sheet.csv"
AUTH_PATH = DATA / "authorities_2020_2025.csv"


def load_confirmed() -> list[dict]:
    with CONFIRMED_PATH.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_sheet() -> list[dict]:
    with SHEET_PATH.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_rows() -> list[dict]:
    with ROWS_PATH.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_authorities() -> dict[str, dict]:
    with AUTH_PATH.open(encoding="utf-8", newline="") as f:
        return {row["doc_id"]: row for row in csv.DictReader(f)}


def test_validator_passes():
    sys.argv = ["validate_plre_100.py", "--data", str(ROWS_PATH)]
    assert validator.main() == 0


def test_every_passage_doc_is_in_the_registry():
    authorities = load_authorities()
    rows = load_rows()
    missing = sorted({p["doc_id"] for r in rows for p in r["passages"]} - set(authorities))
    assert not missing, f"passages cite documents absent from the registry: {missing}"


def test_passage_metadata_matches_registry():
    authorities = load_authorities()
    for row in load_rows():
        for passage in row["passages"]:
            entry = authorities[passage["doc_id"]]
            assert passage["case_name"] == entry["case_name"]
            assert passage["court"] == entry["court"]
            assert passage["decision_date"] == entry["decision_date"]
            assert passage["validity_status"] == entry["validity_status"]


def test_labels_are_marked_as_proposed():
    rows = load_rows()
    for row in rows:
        assert row["label_status"] == "proposed"
        assert row["suggested_gold"] == row["gold"]
        assert row["proposal_rationale"].strip()


def test_confirmed_file_passes_validator():
    sys.argv = ["validate_plre_100.py", "--data", str(CONFIRMED_PATH)]
    assert validator.main() == 0


def test_confirmed_file_marks_every_row_confirmed():
    rows = load_confirmed()
    assert len(rows) == 100
    for row in rows:
        assert row["label_status"] == "confirmed"
        assert row["confirmed_gold"] in {"YES", "NO"}
        assert row["gold"] == row["confirmed_gold"]
        assert row["suggested_gold"] in {"YES", "NO"}


def test_confirmed_labels_match_the_review_sheet():
    sheet = load_sheet()
    confirmed = load_confirmed()
    assert [r["pair_id"] for r in sheet] == [r["pair_id"] for r in confirmed]
    for sheet_row, row in zip(sheet, confirmed):
        assert sheet_row["label_status"] == "confirmed"
        assert sheet_row["suggested_gold"] == row["suggested_gold"]
        assert sheet_row["confirmed_gold"] == row["gold"]
    assert sum(1 for r in sheet if r["reviewer_notes"].strip()) == 29


def test_balance():
    rows = load_rows()
    assert len(rows) == 100
    assert sum(1 for r in rows if r["gold"] == "YES") == 30
    assert sum(1 for r in rows if r["is_stale_distractor"]) == 20
    archetypes = {r["product_archetype"] for r in rows}
    assert len(archetypes) == 5


def test_non_distractor_subset_contains_both_classes_per_archetype():
    rows = [r for r in load_rows() if not r["is_stale_distractor"]]
    by_arch: dict[str, set[str]] = {}
    for row in rows:
        by_arch.setdefault(row["product_archetype"], set()).add(row["gold"])
    for arch, labels in by_arch.items():
        assert labels == {"YES", "NO"}, f"{arch} non-distractor subset misses a class"


def test_closed_passages_carry_a_treatment_note():
    authorities = load_authorities()
    for doc_id, entry in authorities.items():
        if entry["validity_status"] in {"closed", "narrowed", "cautionary"}:
            assert entry["treatment_note"].strip(), f"{doc_id} has no treatment note"


def test_apply_label_review_round_trip(tmp_path, monkeypatch):
    import apply_label_review as review

    rows = load_rows()
    review_csv = tmp_path / "review.csv"
    with review_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair_id", "confirmed_gold"])
        w.writerow([rows[0]["pair_id"], "NO" if rows[0]["gold"] == "YES" else "YES"])
        w.writerow([rows[1]["pair_id"], rows[1]["suggested_gold"]])

    out = tmp_path / "out.jsonl"
    monkeypatch.setattr(sys, "argv", [
        "apply_label_review.py",
        "--data", str(ROWS_PATH),
        "--review", str(review_csv),
        "--out", str(out),
    ])
    review.main()

    applied = [json.loads(line) for line in out.open(encoding="utf-8") if line.strip()]
    first = applied[0]
    assert first["label_status"] == "confirmed"
    assert first["gold"] == first["confirmed_gold"]
    assert first["gold"] != rows[0]["suggested_gold"]
    assert applied[2]["label_status"] == "proposed"
