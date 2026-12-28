"""Tests for the frozen 100-pair independent human-adjudication protocol.

Every row built in this file is a synthetic in-memory unit-test fixture only
(labeled ``UNIT-TEST-ONLY``): it is not data, not an annotation, and is never
written to disk or reported in the paper.  The frozen blind packet is committed
under ``human_eval_packet_100/`` (no key, response columns empty by design); its
hashes are checked against Table 74.  The deterministic-export check reads only
the committed confirmed 100-pair file.
"""
from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import human_eval_protocol as hep  # noqa: E402

PACKET = HERE / "human_eval_packet_100"
PACKET_HASHES = {
    "vigil_100_blind_cases.csv": "125d29bafe3095f0d540d0b0009e0dad79fce42d24fd588d0890f42c977a2e6e",
    "vigil_100_blind_cases.xlsx": "eaf6eb293077219bfda4f9afd92a1c6f8c8a6bdc015d6c4c6954512d659bc4a1",
    "vigil_100_response_template.csv": "317ec5e529b2e6c4f554e40a78ae85b134410aed8fe9f0b1a1400bb69ec691d6",
    "annotator_GUIDELINES.md": "eef5cd9710935cc328f3acb6c61d8e563cdff10cbe6d571a593f7c27ef07f347",
}


def _blank_cases_fixture():
    """Synthetic 100-row in-memory unit-test fixture of the blind case schema."""
    rows = []
    for i in range(1, 101):
        rows.append(
            {
                "blinded_id": f"VGL-{i:03d}",
                "query_date": "UNIT-TEST-ONLY date",
                "product_attribute": f"UNIT-TEST-ONLY product {i}",
                "risk_theory": "UNIT-TEST-ONLY theory",
                "candidate_precedents": "[P1] UNIT-TEST-ONLY precedent",
                "validity_question": "UNIT-TEST-ONLY validity question",
            }
        )
    return rows


def _blank_responses_fixture():
    return [
        {
            "blinded_id": f"VGL-{i:03d}",
            "annotator_label": "",
            "annotator_confidence": "",
            "annotator_rationale": "",
            "annotator_notes": "",
        }
        for i in range(1, 101)
    ]


def test_design_summary_matches_the_paper_numbers():
    s = hep.design_summary()
    assert (s["n_pairs"], s["n_disputes"], s["pairs_per_dispute"]) == (100, 27, 3.704)
    assert s["wilson_half_width_by_p"] == {
        "0.50": 0.096,
        "0.70": 0.088,
        "0.85": 0.07,
        "0.90": 0.06,
    }
    assert s["kappa_ci95_half_width"]["prevalence_0.5"] == {
        "kappa_0.6": 0.157,
        "kappa_0.7": 0.14,
        "kappa_0.8": 0.118,
        "kappa_0.9": 0.085,
    }
    assert s["kappa_ci95_half_width"]["prevalence_0.7"] == {
        "kappa_0.6": 0.172,
        "kappa_0.7": 0.154,
        "kappa_0.8": 0.129,
        "kappa_0.9": 0.094,
    }
    mde = s["mcnemar_exact_mde"]
    assert mde["discordant_rate_0.1"]["delta"] == 0.885
    assert mde["discordant_rate_0.2"]["delta"] == 0.64
    assert mde["discordant_rate_0.2"]["implied_rate_difference"] == 0.128
    assert mde["discordant_rate_0.3"]["delta"] == 0.53
    assert mde["discordant_rate_0.3"]["implied_rate_difference"] == 0.159
    dc = s["dispute_clusters"]
    assert dc["icc_0.00"] == {
        "design_effect": 1.0,
        "effective_n": 100.0,
        "wilson_half_width_p_0.7": 0.088,
        "wilson_half_width_p_0.5": 0.096,
    }
    assert dc["icc_0.10"]["design_effect"] == 1.27
    assert dc["icc_0.10"]["effective_n"] == 78.7
    assert dc["icc_0.10"]["wilson_half_width_p_0.7"] == 0.099
    assert dc["icc_0.20"]["design_effect"] == 1.541
    assert dc["icc_0.20"]["effective_n"] == 64.9
    assert dc["icc_0.20"]["wilson_half_width_p_0.7"] == 0.109
    assert dc["icc_0.30"]["design_effect"] == 1.811
    assert dc["icc_0.30"]["effective_n"] == 55.2
    assert dc["icc_0.30"]["wilson_half_width_p_0.7"] == 0.118
    assert s["cluster_paired_mde_sd"] == 0.539
    assert s["min_one_way_discordant_clusters_for_sign_test"] == 6


def test_wilson_and_kappa_helpers_are_consistent():
    lo, hi = hep.wilson_interval(70, 100)
    assert round(lo, 3) == 0.604 and round(hi, 3) == 0.781
    assert abs((hi - lo) / 2 - hep.wilson_half_width(100, 0.7)) < 1e-3
    for k in (0.6, 0.7, 0.8, 0.9):
        for p in (0.5, 0.7):
            cells = hep.kappa_symmetric_cells(p, k)
            assert abs(hep.kappa_from_cells(cells) - k) < 1e-12
            eps = 1e-6
            for i in range(4):
                up, dn = list(cells), list(cells)
                up[i] += eps
                dn[i] -= eps
                fd = (hep.kappa_from_cells(tuple(up)) - hep.kappa_from_cells(tuple(dn))) / (2 * eps)
                assert abs(fd - hep.kappa_grad(cells)[i]) < 1e-5


def test_exact_mcnemar_threshold_and_power():
    assert hep._two_sided_exact_crit(5) == -1
    assert hep._two_sided_exact_crit(6) == 0
    assert hep.mcnemar_exact_power(100, 0.2, 0.64) >= 0.80
    assert hep.mcnemar_min_detectable_delta(100, 0.1) == 0.885
    assert hep.mcnemar_min_detectable_delta(100, 0.2) == 0.64
    assert hep.mcnemar_min_detectable_delta(100, 0.3) == 0.53


def test_deterministic_100_pair_export_matches_the_frozen_design():
    res = hep.verify_deterministic_export()
    assert res["counts_match"] is True
    assert res["seed"] == 20261222
    assert res["n_rows"] == 100
    assert res["ids_sequential"] is True
    assert res["label_distribution"] == {"YES": 30, "NO": 70}
    assert res["archetype_counts"] == {
        "privacy / publicity": 20,
        "deployment / product liability": 20,
        "model-weight release": 20,
        "training-data ingestion": 20,
        "output reproduction": 20,
    }
    assert res["n_disputes"] == 27
    assert res["distractor_count"] == 20
    assert res["responses_blank"] is True
    assert res["forbidden_headers_in_annotator_columns"] == []


def test_blind_template_and_response_validators():
    cases = _blank_cases_fixture()
    assert hep.validate_blind_template(cases) == []
    bad = [dict(r) for r in cases]
    bad[0]["gold"] = "UNIT-TEST-ONLY"
    assert any("leaked columns" in e for e in hep.validate_blind_template(bad))
    bad = [dict(r) for r in cases]
    bad[0]["candidate_precedents"] = "UNIT-TEST-ONLY without marker"
    assert any("lacks [P1]" in e for e in hep.validate_blind_template(bad))
    assert any("expected 100 rows" in e for e in hep.validate_blind_template(cases[:2]))

    resp = _blank_responses_fixture()
    assert hep.validate_response_template(resp) == []
    bad = [dict(r) for r in resp]
    bad[0]["annotator_label"] = "YES"
    assert any("not empty" in e for e in hep.validate_response_template(bad))


def test_return_sheet_validator_requires_a_complete_answer_row():
    rows = _blank_responses_fixture()
    rows[0].update(
        {
            "annotator_label": "YES",
            "annotator_confidence": "High",
            "annotator_rationale": "UNIT-TEST-ONLY rationale",
            "annotator_notes": "UNIT-TEST-ONLY note",
        }
    )
    rows[1].update(
        {
            "annotator_label": "NO",
            "annotator_confidence": "Medium",
            "annotator_rationale": "UNIT-TEST-ONLY rationale",
        }
    )
    # rows 3..100 are still blank in this synthetic fixture, so missing labels are flagged
    errors, summary = hep.validate_return_sheet(rows)
    assert summary["n_labeled"] == 2
    assert summary["label_counts"] == {"YES": 1, "NO": 1}
    assert summary["confidence_counts"] == {"High": 1, "Medium": 1, "Low": 0}
    assert summary["n_notes_filled"] == 1
    assert any("missing annotator_label" in e for e in errors)

    # A fully completed synthetic 100-row fixture passes cleanly.
    done = _blank_responses_fixture()
    for i, r in enumerate(done):
        r.update(
            {
                "annotator_label": "YES" if i % 3 == 0 else "NO",
                "annotator_confidence": "Medium",
                "annotator_rationale": "UNIT-TEST-ONLY rationale",
            }
        )
    errors, summary = hep.validate_return_sheet(done)
    assert errors == []
    assert summary["n_labeled"] == 100

    bad = [dict(r) for r in done]
    bad[0]["annotator_label"] = "MAYBE"
    bad[0]["annotator_confidence"] = "Very high"
    errors, _ = hep.validate_return_sheet(bad)
    assert any("annotator_label" in e for e in errors)
    assert any("annotator_confidence" in e for e in errors)


def test_committed_blind_100_packet_hashes_and_schema():
    """The frozen 100-pair blind packet is anonymous, blank and matches Table 74."""
    for name, want in PACKET_HASHES.items():
        p = PACKET / name
        assert p.exists(), name
        assert hashlib.sha256(p.read_bytes()).hexdigest() == want, name
    with (PACKET / "vigil_100_blind_cases.csv").open(encoding="utf-8-sig", newline="") as f:
        cases = list(csv.DictReader(f))
    assert len(cases) == 100
    assert tuple(cases[0].keys()) == hep.BLIND_CASE_COLUMNS
    assert hep.validate_blind_template(cases) == []
    with (PACKET / "vigil_100_response_template.csv").open(encoding="utf-8-sig", newline="") as f:
        resp = list(csv.DictReader(f))
    assert len(resp) == 100
    assert tuple(resp[0].keys()) == hep.RESPONSE_COLUMNS
    assert hep.validate_response_template(resp) == []
    # zero responses: every answer column is blank
    assert all(all(str(r[c] or "") == "" for c in hep.ANSWER_COLUMNS) for r in resp)
    # the private key is never part of the release
    assert not (PACKET / "KEY_DO_NOT_OPEN").exists()
    assert not (PACKET / "blind_100_key.json").exists()
