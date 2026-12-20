# Blind annotation kit tests (offline, no API calls).
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import blind_annotation_kit as bak  # noqa: E402

DATA_PATH = HERE / "data" / "plre_test_100.confirmed.jsonl"


def load_rows() -> list[dict]:
    return bak.load_jsonl(DATA_PATH)


def test_export_is_stratified_50():
    rows = load_rows()
    annotator_rows, key = bak.build_kit(rows, n_pairs=50, seed=20261220)
    assert len(annotator_rows) == 50
    assert len(key["mapping"]) == 50
    ids = [r["blinded_id"] for r in annotator_rows]
    assert ids == [f"VGL-{i:03d}" for i in range(1, 51)]
    # 10 pairs per archetype, 3 YES / 7 NO in each
    arch_gold = {}
    for meta in key["mapping"].values():
        k = (meta["product_archetype"], meta["gold"])
        arch_gold[k] = arch_gold.get(k, 0) + 1
    archetypes = sorted({k[0] for k in arch_gold})
    assert len(archetypes) == 5
    for arch in archetypes:
        assert arch_gold.get((arch, "YES"), 0) == 3
        assert arch_gold.get((arch, "NO"), 0) == 7
    assert key["label_distribution"] == {"NO": 35, "YES": 15}
    assert 0 < key["distractor_count"] <= 12
    assert key["n_disputes"] >= 15


def test_annotator_csv_does_not_leak_author_or_model_labels(tmp_path):
    rows = load_rows()
    csv_path, key_path, key = bak.write_kit(rows, tmp_path, n_pairs=50, seed=7, source_path=DATA_PATH)
    with csv_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == bak.ANNOTATOR_COLUMNS
        assert not (set(reader.fieldnames) & bak.FORBIDDEN_HEADERS)
        records = list(reader)
    assert len(records) == 50
    text = csv_path.read_text(encoding="utf-8")
    by_pair = {r["pair_id"]: r for r in rows}
    for rec in records:
        assert rec["annotator_label"] == ""
        assert rec["annotator_confidence"] == ""
        assert rec["annotator_rationale"] == ""
        assert rec["validity_question"] == bak.VALIDITY_QUESTION
        assert rec["candidate_precedents"].strip()
        # no model prediction or structured validity status in the text
        assert "validity_status" not in rec["candidate_precedents"]
        assert "validity=" not in rec["candidate_precedents"]
        assert rec["blinded_id"] not in text.splitlines()[0]  # header check
    # author rationale, validity statuses, treatment notes, pair/dispute ids never appear
    for meta in key["mapping"].values():
        src = by_pair[meta["pair_id"]]
        assert src["pair_id"] not in text
        assert src["dispute_id"] not in text
        if src.get("proposal_rationale"):
            assert src["proposal_rationale"].strip() not in text
        for p in src["passages"]:
            if p.get("treatment_note"):
                note = p["treatment_note"].strip()
                if len(note) >= 12:  # short generic notes can coincide with case text
                    assert note not in text
            # doc_id and rank/score are not printed
            assert f"doc_id={p['doc_id']}" not in text
        # the CSV must not contain a gold column/value pair
        assert f',"{src["gold"]}"' not in text.splitlines()[0]
    # key json maps each blinded id to exactly one pair and gold
    loaded = json.loads(key_path.read_text(encoding="utf-8"))
    assert loaded["annotator_csv_sha256"] == key["annotator_csv_sha256"]
    assert {v["pair_id"] for v in loaded["mapping"].values()} == {r["pair_id"] for r in rows} & {
        v["pair_id"] for v in loaded["mapping"].values()
    }
    assert len({v["pair_id"] for v in loaded["mapping"].values()}) == 50


def test_export_is_deterministic_and_seed_sensitive():
    rows = load_rows()
    a, ka = bak.build_kit(rows, n_pairs=50, seed=123)
    b, kb = bak.build_kit(rows, n_pairs=50, seed=123)
    c, kc = bak.build_kit(rows, n_pairs=50, seed=124)
    assert [r["blinded_id"] for r in a] == [r["blinded_id"] for r in b]
    assert [r["blinded_id"] for r in a] == [r["blinded_id"] for r in c]
    assert [r["query_date"] for r in a] == [r["query_date"] for r in b]
    assert [r["candidate_precedents"] for r in a] == [r["candidate_precedents"] for r in b]
    assert ka["mapping"] == kb["mapping"]
    # different seed selects a different sample or ordering
    assert ka["mapping"] != kc["mapping"]
    # two seeds cannot produce the exact same CSV content
    assert [r["product_attribute"] for r in a] != [r["product_attribute"] for r in c]


def test_cohen_kappa_known_value():
    golds = ["YES", "YES", "NO", "NO"]
    labels = ["YES", "NO", "NO", "NO"]
    assert bak.cohen_kappa(golds, labels) == 0.5
    assert bak.cohen_kappa(golds, golds) == 1.0
    assert bak.cohen_kappa(["YES", "NO"], ["NO", "YES"]) == -1.0


def test_sign_test_two_sided():
    assert bak._sign_test((0, 0)) == 1.0
    assert abs(bak._sign_test((5, 0)) - 0.0625) < 1e-9
    assert abs(bak._sign_test((1, 1)) - 1.0) < 1e-9


def _perfect_annotations(annotator_rows, key):
    out = []
    for r in annotator_rows:
        r = dict(r)
        r["annotator_label"] = key["mapping"][r["blinded_id"]]["gold"]
        r["annotator_confidence"] = "High"
        out.append(r)
    return out


def test_score_perfect_labels():
    rows = load_rows()
    annotator_rows, key = bak.build_kit(rows, n_pairs=50, seed=99)
    scored_rows = _perfect_annotations(annotator_rows, key)
    result = bak.score_annotations(scored_rows, key, n_boot=200)
    assert result["n_scored"] == 50
    assert result["accuracy"] == 1.0
    assert result["cohen_kappa"] == 1.0
    assert result["confusion"] == {"TP": 15, "FP": 0, "FN": 0, "TN": 35}
    assert result["dispute_level"]["disputes_all_correct"] == result["dispute_level"]["n_disputes"]
    # every dispute has more correct than wrong pairs, so the sign test is significant
    assert result["dispute_level"]["disputes_discordant_correct_gt_wrong"] == result["dispute_level"]["n_disputes"]
    assert result["dispute_level"]["dispute_sign_test_p"] < 0.01
    md = bak.score_to_markdown(result)
    assert "Dispute-level stats" in md and "Cohen's kappa" in md


def test_score_handles_missing_invalid_and_unknown():
    rows = load_rows()
    annotator_rows, key = bak.build_kit(rows, n_pairs=50, seed=5)
    scored_rows = _perfect_annotations(annotator_rows[:10], key)
    # corrupt some rows
    scored_rows[0]["annotator_label"] = ""
    scored_rows[1]["annotator_label"] = "MAYBE"
    extra = dict(scored_rows[2], blinded_id="VGL-999", annotator_label="YES")
    result = bak.score_annotations(scored_rows + [extra], key, n_boot=100)
    assert result["n_scored"] == 8
    assert result["n_skipped_blank_or_invalid_label"] == 2
    assert result["unknown_ids"] == ["VGL-999"]
    assert len(result["missing_ids"]) == 40


def test_score_dispute_level_stats_and_kappa_non_perfect():
    # Synthetic key: 2 disputes, 4 pairs total
    key = {
        "kit_version": "test",
        "mapping": {
            "VGL-001": {"pair_id": "p1", "dispute_id": "d1", "product_archetype": "a", "gold": "YES", "is_stale_distractor": False},
            "VGL-002": {"pair_id": "p2", "dispute_id": "d1", "product_archetype": "a", "gold": "YES", "is_stale_distractor": False},
            "VGL-003": {"pair_id": "p3", "dispute_id": "d2", "product_archetype": "b", "gold": "NO", "is_stale_distractor": False},
            "VGL-004": {"pair_id": "p4", "dispute_id": "d2", "product_archetype": "b", "gold": "NO", "is_stale_distractor": False},
        },
    }
    rows = [
        {"blinded_id": "VGL-001", "annotator_label": "YES"},
        {"blinded_id": "VGL-002", "annotator_label": "NO"},
        {"blinded_id": "VGL-003", "annotator_label": "NO"},
        {"blinded_id": "VGL-004", "annotator_label": "NO"},
    ]
    result = bak.score_annotations(rows, key, n_boot=100)
    assert result["n_scored"] == 4
    assert result["confusion"] == {"TP": 1, "FP": 0, "FN": 1, "TN": 2}
    assert abs(result["accuracy"] - 0.75) < 1e-9
    assert result["dispute_level"]["n_disputes"] == 2
    assert result["dispute_level"]["disputes_all_correct"] == 1  # d2 all correct
    assert result["dispute_level"]["disputes_majority_agreement"] == 1  # d1 tie: gold YES, annotator TIE
    assert result["dispute_level"]["disputes_tied"] == 1
    assert result["dispute_level"]["disputes_discordant_correct_gt_wrong"] == 1  # d2
    assert result["dispute_level"]["disputes_discordant_wrong_gt_correct"] == 0
    assert result["dispute_level"]["dispute_sign_test_p"] == 1.0


def test_committed_completed_annotation_score_matches_paper():
    """The returned blind annotation scores to the numbers reported in the paper."""
    labeled = HERE / "blind_annotation" / "blind_50_annotator_labeled.csv"
    key_path = HERE / "blind_annotation" / "blind_50_key.json"
    if not labeled.exists() or not key_path.exists():
        import pytest
        pytest.skip("completed annotation or private key not present")
    key = json.loads(key_path.read_text(encoding="utf-8"))
    rows = bak._read_csv_rows(labeled)
    result = bak.score_annotations(rows, key, n_boot=2000, seed=0)
    assert result["n_scored"] == 50
    assert result["n_skipped_blank_or_invalid_label"] == 0
    assert result["missing_ids"] == []
    assert result["confusion"] == {"TP": 15, "FP": 1, "FN": 0, "TN": 34}
    assert abs(result["accuracy"] - 0.98) < 1e-12
    assert abs(result["cohen_kappa"] - 0.9532710280373832) < 1e-9
    assert abs(result["precision_yes"] - 0.9375) < 1e-12
    assert result["recall_yes"] == 1.0
    assert abs(result["f1_yes"] - 0.967741935483871) < 1e-12
    assert result["bootstrap_ci_pairs"]["accuracy_95ci"] == [0.94, 1.0]
    assert abs(result["bootstrap_ci_pairs"]["kappa_95ci"][0] - 0.8407643312101909) < 1e-9
    cl = result["dispute_level"]
    assert cl["n_disputes"] == 20
    assert cl["disputes_all_correct"] == 19
    assert cl["disputes_majority_agreement"] == 20
    assert cl["disputes_discordant_correct_gt_wrong"] == 20
    assert cl["disputes_discordant_wrong_gt_correct"] == 0
    assert abs(cl["dispute_sign_test_p"] - 1.9073486328125e-06) < 1e-15
    assert abs(cl["cluster_bootstrap_ci_95"]["kappa"][0] - 0.8404627427195968) < 1e-9
    arch = result["per_archetype"]
    assert abs(arch["deployment / product liability"]["accuracy"] - 0.9) < 1e-12
    assert abs(arch["deployment / product liability"]["kappa"] - 0.782608695652174) < 1e-9
    for name in ("model-weight release", "output reproduction", "privacy / publicity", "training-data ingestion"):
        assert arch[name]["accuracy"] == 1.0 and arch[name]["kappa"] == 1.0
    # Committed score outputs agree with the recomputation above.
    score_json = HERE / "blind_annotation" / "blind_50_score.json"
    if score_json.exists():
        saved = json.loads(score_json.read_text(encoding="utf-8"))
        assert saved["confusion"] == result["confusion"]
        assert abs(saved["accuracy"] - result["accuracy"]) < 1e-12
        assert abs(saved["cohen_kappa"] - 0.9532710280373832) < 1e-9


def test_cli_score_writes_json_and_md(tmp_path):
    rows = load_rows()
    csv_path, key_path, key = bak.write_kit(rows, tmp_path, n_pairs=50, seed=42, source_path=DATA_PATH)
    with csv_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        records = list(reader)
    for rec in records:
        rec["annotator_label"] = key["mapping"][rec["blinded_id"]]["gold"]
    labeled = tmp_path / "blind_50_annotator_labeled.csv"
    with labeled.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(records)
    out_json = tmp_path / "score.json"
    out_md = tmp_path / "score.md"
    rc = bak.main(["score", "--annotations", str(labeled), "--key", str(key_path),
                   "--out-json", str(out_json), "--out-md", str(out_md), "--n-boot", "100"])
    assert rc == 0
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["accuracy"] == 1.0 and data["cohen_kappa"] == 1.0
    assert "VIGIL blind annotation score" in out_md.read_text(encoding="utf-8")
