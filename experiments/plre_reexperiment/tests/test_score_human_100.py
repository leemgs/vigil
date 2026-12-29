"""Tests for the 100-pair non-author annotation score (offline, no API calls).

The committed return ``human_eval_packet_100/returns/human_100_annotator_responses.csv``
is scored as received against the deterministic key regenerated from the committed
100-pair confirmed file.  Synthetic fixtures below exist only in memory and are
never written to disk or reported in the paper.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import score_human_100 as sh  # noqa: E402

RETURN_CSV = HERE / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv"
RETURN_SHA256 = "9e42c9eff309a1f186170a3213d75d8a51291137ac5f2bc4c2cbc401d69fb926"
CONFIRMED = HERE / "data" / "plre_test_100.confirmed.jsonl"


@pytest.fixture(scope="module")
def scored(tmp_path_factory):
    mapping, key_source = sh.load_key(CONFIRMED, None)
    rows = sh._read_csv_rows(RETURN_CSV)
    pair_ids = {str(v["pair_id"]) for v in mapping.values()}
    model_preds = sh._read_model_predictions_from_outputs(HERE / "outputs", pair_ids)
    result = sh.score(rows, mapping, model_preds=model_preds, n_boot=200, seed=0)
    return result, mapping, key_source


def test_return_file_is_the_received_raw_sheet():
    data = RETURN_CSV.read_bytes()
    assert hashlib.sha256(data).hexdigest() == RETURN_SHA256
    rows = sh._read_csv_rows(RETURN_CSV)
    assert len(rows) == 100
    assert list(rows[0].keys()) == ["blinded_id", "annotator_label", "annotator_confidence",
                                    "annotator_rationale", "annotator_notes"]
    assert [r["blinded_id"] for r in rows] == [f"VGL-{i:03d}" for i in range(1, 101)]
    # the private key stays out of the release
    assert not (HERE / "human_eval_packet_100" / "returns" / "blind_100_key.json").exists()
    assert not (HERE / "human_eval_packet_100" / "KEY_DO_NOT_OPEN").exists()


def test_key_regenerates_deterministically_from_committed_data():
    mapping, source = sh.load_key(CONFIRMED, None)
    assert "regenerated deterministically" in source
    assert len(mapping) == 100
    golds = [v["gold"] for v in mapping.values()]
    assert golds.count("YES") == 30 and golds.count("NO") == 70
    assert sum(1 for v in mapping.values() if v["is_stale_distractor"]) == 20
    assert len({v["dispute_id"] for v in mapping.values()}) == 27
    # deterministic: a second regeneration is identical
    mapping2, _ = sh.load_key(CONFIRMED, None)
    assert mapping == mapping2


def test_scored_headline_figures(scored):
    result, _, _ = scored
    assert result["n_scored"] == 100
    assert result["n_skipped_blank_or_invalid_label"] == 0
    assert result["missing_ids"] == [] and result["duplicate_ids"] == 0
    assert result["annotator_distribution"] == {"NO": 71, "YES": 29}
    assert result["gold_distribution"] == {"NO": 70, "YES": 30}
    assert result["confidence_distribution"] == {"High": 24, "Medium": 76}
    assert result["confusion"] == {"TP": 15, "FP": 14, "FN": 15, "TN": 56}
    assert abs(result["accuracy"] - 0.71) < 1e-12
    assert abs(result["cohen_kappa"] - 0.30288461538461536) < 1e-12
    assert abs(result["observed_agreement"] - 0.71) < 1e-12
    assert abs(result["expected_agreement"] - 0.584) < 1e-12
    assert result["headline_check"]["all_match"] is True
    # Wilson interval for 71/100 (closed form, human_eval_protocol.wilson_interval)
    lo, hi = result["accuracy_wilson_95ci"]
    assert round(lo, 3) == 0.615 and round(hi, 3) == 0.790


def test_confidence_strata_and_archetypes_and_stale(scored):
    result, _, _ = scored
    hs = result["confidence_strata"]
    assert (hs["High"]["n"], hs["High"]["correct"]) == (24, 23)
    assert abs(hs["High"]["accuracy"] - 23 / 24) < 1e-12
    assert round(hs["High"]["cohen_kappa"], 3) == 0.913
    assert (hs["Medium"]["n"], hs["Medium"]["correct"]) == (76, 48)
    assert abs(hs["Medium"]["accuracy"] - 48 / 76) < 1e-12
    assert round(hs["Medium"]["cohen_kappa"], 3) == 0.050
    assert hs["Low"]["n"] == 0
    # 28 of the 29 errors sit in the Medium stratum; 1 is High-confidence
    assert (hs["High"]["errors"], hs["Medium"]["errors"], hs["Low"]["errors"]) == (1, 28, 0)

    pa = result["per_archetype"]
    assert {k: (v["n"], v["correct"]) for k, v in pa.items()} == {
        "deployment / product liability": (20, 16),
        "model-weight release": (20, 14),
        "output reproduction": (20, 13),
        "privacy / publicity": (20, 15),
        "training-data ingestion": (20, 13),
    }
    st = result["stale_distractor"]
    assert (st["stale_distractor"]["n"], st["stale_distractor"]["correct"]) == (20, 13)
    assert (st["non_distractor"]["n"], st["non_distractor"]["correct"]) == (80, 58)


def test_rationale_and_notes_summary(scored):
    result, _, _ = scored
    rat = result["rationale"]
    assert rat["n_rationale_filled"] == 100
    assert rat["n_notes_filled"] == 0
    assert (rat["length_min"], rat["length_median"], rat["length_max"]) == (37, 79, 255)
    assert rat["medium_generic_rule_wording"]["n_medium"] == 76


def test_dispute_level_statistics(scored):
    result, _, _ = scored
    dl = result["dispute_level"]
    assert dl["n_disputes"] == 27
    assert dl["disputes_all_correct"] == 10
    assert dl["disputes_majority_agreement"] == 18
    assert (dl["disputes_discordant_correct_gt_wrong"],
            dl["disputes_discordant_wrong_gt_correct"],
            dl["disputes_tied"]) == (18, 7, 2)
    assert round(dl["dispute_sign_test_p"], 5) == 0.04329


def test_model_comparison_on_stored_predictions(scored):
    result, _, _ = scored
    mc = result["model_comparison"]
    if not mc["available"]:
        pytest.skip("stored predictions under outputs/ are absent (bare clone)")
    cond = mc["conditions"]
    assert round(cond["gate_only_seed0"]["vs_gold"]["accuracy"], 3) == 0.93
    assert round(cond["vigil_full_seed0"]["vs_gold"]["accuracy"], 3) == 0.86
    assert round(cond["gate_only_matched_seed0"]["vs_gold"]["accuracy"], 3) == 0.90
    assert round(cond["no_gate_seed0"]["vs_gold"]["accuracy"], 3) == 0.90
    assert round(cond["vigil_full_seed1"]["vs_gold"]["accuracy"], 3) == 0.84
    assert round(cond["gate_only_seed1"]["vs_gold"]["accuracy"], 3) == 0.94
    assert round(cond["no_gate_seed1"]["vs_gold"]["accuracy"], 3) == 0.89
    # agreement with the annotator: 57-65 / 100
    for key, v in cond.items():
        assert 57 <= v["vs_human"]["agree_n"] <= 65, key
    # every model condition beats the single annotator on gold accuracy
    for key, v in cond.items():
        mn = v["mcnemar_correctness_vs_gold"]
        assert mn["model_only_correct"] > mn["human_only_correct"], key


def test_summary_csv_rows_and_check_headline_failure(scored, tmp_path):
    result, _, _ = scored
    rows = sh.summary_rows(result)
    scopes = [(r["scope"], r["subset"]) for r in rows]
    assert ("human", "all") in scopes
    assert ("human", "confidence:High") in scopes and ("human", "confidence:Medium") in scopes
    assert ("human", "confidence:Low") not in scopes  # n = 0 rows are omitted
    assert ("human", "stale_distractor") in scopes and ("human", "non_distractor") in scopes
    assert len([s for s in scopes if s[0] == "human" and s[1].startswith("archetype:")]) == 5
    # check_headline flags a changed confusion matrix
    bad = json.loads(json.dumps(result))
    bad["confusion"]["TP"] = 16
    assert sh.check_headline(bad)["all_match"] is False


def test_synthetic_scores_and_out_csv(tmp_path):
    """Synthetic in-memory fixture (UNIT-TEST-ONLY): 4 pairs, known kappa."""
    mapping = {
        "VGL-001": {"pair_id": "p1", "dispute_id": "d1", "product_archetype": "a", "gold": "YES",
                    "is_stale_distractor": False},
        "VGL-002": {"pair_id": "p2", "dispute_id": "d1", "product_archetype": "a", "gold": "YES",
                    "is_stale_distractor": False},
        "VGL-003": {"pair_id": "p3", "dispute_id": "d2", "product_archetype": "b", "gold": "NO",
                    "is_stale_distractor": True},
        "VGL-004": {"pair_id": "p4", "dispute_id": "d2", "product_archetype": "b", "gold": "NO",
                    "is_stale_distractor": True},
    }
    rows = [
        {"blinded_id": "VGL-001", "annotator_label": "YES", "annotator_confidence": "High",
         "annotator_rationale": "UNIT-TEST-ONLY rationale", "annotator_notes": ""},
        {"blinded_id": "VGL-002", "annotator_label": "NO", "annotator_confidence": "Medium",
         "annotator_rationale": "UNIT-TEST-ONLY rationale tends YES", "annotator_notes": ""},
        {"blinded_id": "VGL-003", "annotator_label": "NO", "annotator_confidence": "High",
         "annotator_rationale": "UNIT-TEST-ONLY rationale typically NO", "annotator_notes": ""},
        {"blinded_id": "VGL-004", "annotator_label": "NO", "annotator_confidence": "Medium",
         "annotator_rationale": "UNIT-TEST-ONLY rationale", "annotator_notes": ""},
    ]
    result = sh.score(rows, mapping, model_preds=None, n_boot=50, seed=0)
    # TP 1, FP 0, FN 1, TN 2 -> accuracy 0.75, kappa 0.5
    assert result["confusion"] == {"TP": 1, "FP": 0, "FN": 1, "TN": 2}
    assert abs(result["accuracy"] - 0.75) < 1e-12
    assert abs(result["cohen_kappa"] - 0.5) < 1e-12
    assert result["model_comparison"]["available"] is False
    assert result["confidence_strata"]["High"]["correct"] == 2
    assert result["confidence_strata"]["Medium"]["correct"] == 1
    assert result["stale_distractor"]["stale_distractor"]["correct"] == 2
    assert result["headline_check"]["all_match"] is False
    assert sh.check_headline(result)["checks"]["accuracy"] is False
    assert sh.check_headline(result)["checks"]["confusion"] is False


def test_cli_on_committed_return_writes_json_csv_md(tmp_path):
    out_json, out_csv, out_md = tmp_path / "s.json", tmp_path / "s.csv", tmp_path / "s.md"
    rc = sh.main(["--annotations", str(RETURN_CSV), "--outputs-dir", str(tmp_path / "no_outputs"),
                  "--out-json", str(out_json), "--out-csv", str(out_csv),
                  "--out-md", str(out_md), "--n-boot", "50", "--check"])
    assert rc == 0
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["n_scored"] == 100 and data["headline_check"]["all_match"] is True
    assert data["model_comparison"]["available"] is False  # outputs-dir absent: skipped, not faked
    assert data["provenance"]["annotations_sha256"] == RETURN_SHA256
    assert data["provenance"]["return_sheet_schema_errors"] == 0
    with out_csv.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows[0]["scope"] == "human" and rows[0]["subset"] == "all"
    assert len(rows) >= 9
    assert "Headline check" in out_md.read_text(encoding="utf-8")
