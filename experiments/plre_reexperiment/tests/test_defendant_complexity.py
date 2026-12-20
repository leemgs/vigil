"""Guards the top-3 defendant vs complexity decomposition quoted in Appendix K.11
and Limitations ("Extractor quality, transfer, and raters").

Every value is recomputed offline from the confirmed 100-pair file, the
passage metadata, outputs/courtlistener_audit.json and the published
predictions under outputs/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_defendant_complexity as dc  # noqa: E402
import analyze_error_anatomy as aea  # noqa: E402
import analyze_inference as ai  # noqa: E402


@pytest.fixture(scope="module")
def result():
    preds = HERE / "outputs"
    cross = preds / "crossmodel"
    if not (cross / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    data = aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    strata = ai.load_strata(preds, cross)
    audit_path = preds / "courtlistener_audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.exists() else None
    return dc.compute_all(data, strata, audit)


def test_covariate_balance(result):
    bal = {r["covariate"]: r for r in result["balance"]}
    assert bal["has_weak"]["top3_mean"] == pytest.approx(0.5, abs=1e-9)
    assert bal["has_weak"]["other_mean"] == pytest.approx(0.2857, abs=0.001)
    assert bal["has_weak"]["p"] < 0.05
    assert bal["has_closed"]["p"] < 0.05
    assert bal["dispute_size"]["diff"] == pytest.approx(4.026, abs=0.01)
    assert bal["dispute_size"]["p"] < 0.001
    assert bal["gold_yes"]["p"] < 0.05
    assert bal["n_passages"]["p"] > 0.1
    assert result["cite"]["p"] > 0.5
    assert result["cite"]["corr_b"] == pytest.approx(0.054, abs=0.01)


def test_label_shift_by_defendant_group(result):
    g = {r["group"]: r for r in result["groups"]}
    assert g["all pairs"]["b"] == 25 and g["all pairs"]["c"] == 11
    assert g["top-3 defendants"]["b"] == 14 and g["top-3 defendants"]["c"] == 3
    assert g["top-3 defendants"]["pairs_with_b"] == 9
    assert g["Google"]["b"] == 12 and g["Google"]["c"] == 1
    assert g["Meta Platforms"]["b"] == 2 and g["Meta Platforms"]["c"] == 0
    assert g["Anthropic"]["b"] == 0 and g["Anthropic"]["c"] == 2
    assert g["other defendants"]["b"] == 11 and g["other defendants"]["c"] == 8
    f = result["fisher"]
    assert (f["a"], f["b"], f["c"], f["d"]) == (9, 35, 5, 51)
    assert f["p"] == pytest.approx(0.1461, abs=1e-3)


def test_stratified_decomposition_and_permutation(result):
    cells = {(r["gold"], r["weak"]): r for r in result["strata_cells"]}
    no_weak = cells[("NO", True)]
    assert (no_weak["n_pairs"], no_weak["n_top3"], no_weak["n_other"]) == (30, 19, 11)
    assert (no_weak["b_top3"], no_weak["c_top3"], no_weak["b_other"], no_weak["c_other"]) == (13, 1, 0, 4)
    no_open = cells[("NO", False)]
    assert (no_open["b_top3"], no_open["c_top3"], no_open["b_other"], no_open["c_other"]) == (1, 2, 9, 2)
    perm = result["perm"]
    assert perm["observed"] == 14
    assert perm["expected"] == pytest.approx(11.99, abs=0.05)
    assert 0.2 < perm["p"] < 0.35
    assert result["perm_strata"]["n_strata"] == 19
    assert result["perm_strata"]["movable_pairs"] == 69


def test_authority_attribution(result):
    auth = {r["authority"]: r for r in result["authority"]}
    gb = auth["t_google_books_2015"]
    assert gb["n_pairs"] == 20
    assert gb["n_top3"] == 14 and gb["n_other"] == 6
    assert gb["b_top3"] == 10 and gb["c_top3"] == 1
    assert gb["b_other"] == 0 and gb["c_other"] == 0
    assert gb["pairs_b"] == ["plre_00015", "plre_00016", "plre_00017", "plre_00032", "plre_00034", "plre_00036"]
    gh = auth["t_doe_github_2024"]
    assert gh["n_pairs"] == 12 and gh["b_top3"] == 3
    s = result["status_split"]
    assert (s["weak_pairs"]["n"], s["weak_pairs"]["b"], s["weak_pairs"]["c"], s["weak_pairs"]["pairs_b"]) == (38, 13, 5, 8)
    assert (s["open_pairs"]["n"], s["open_pairs"]["b"], s["open_pairs"]["c"], s["open_pairs"]["pairs_b"]) == (62, 12, 6, 6)
    assert len(s["pairs_with_b"]) == 14 and len(s["pairs_with_c"]) == 6


def test_per_dispute_counts(result):
    d = {r["dispute_id"]: r for r in result["disputes"]}
    assert (d["d_oracle"]["b"], d["d_oracle"]["c"]) == (8, 1)
    assert (d["d_google_books"]["b"], d["d_google_books"]["c"]) == (4, 0)
    assert (d["d_walters"]["b"], d["d_walters"]["c"]) == (1, 6)
    assert len(result["disputes"]) == 27
