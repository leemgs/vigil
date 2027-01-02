"""Guards the committed-data statistical precision / design / multiplicity audit."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_committed_statistics as acs  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
EDGES = HERE / "data" / "authority_graph_edges.csv"
HUMAN = HERE / "human_eval_packet_100" / "returns" / "human_100_score.json"
AUDIT = HERE / "data" / "committed_statistics_audit.json"


def _compute():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(EDGES.open(encoding="utf-8")))
    human = json.loads(HUMAN.read_text(encoding="utf-8"))
    return acs.compute(data, edges, human)


def test_interval_families():
    p = _compute()["proportion_intervals"]
    assert p["csl_instances"]["wilson95"] == [0.0572, 0.1285]
    assert p["csl_instances"]["clopper_pearson95"] == [0.0543, 0.1291]
    assert p["csl_instances"]["jeffreys95"] == [0.0559, 0.1267]
    assert p["csl_pairs"]["clopper_pearson95"] == [0.1267, 0.2918]
    assert p["csl_disputes"]["clopper_pearson95"] == [0.063, 0.3808]
    assert p["contested_share_of_csl"]["clopper_pearson95"] == [0.0822, 0.4717]


def test_cluster_design_effect():
    cd = _compute()["cluster_design"]
    assert cd["disputes"] == 27 and cd["pairs"] == 100
    assert cd["cluster_size_min"] == 1 and cd["cluster_size_max"] == 11
    assert cd["gold_yes"]["icc"] == pytest.approx(0.3428, abs=1e-4)
    assert cd["gold_yes"]["design_effect"] == pytest.approx(1.9005, abs=1e-4)
    assert cd["gold_yes"]["effective_n"] == pytest.approx(52.6, abs=0.05)
    assert cd["csl_exposure"]["icc"] == pytest.approx(0.7991, abs=1e-4)
    assert cd["csl_exposure"]["design_effect"] == pytest.approx(3.099, abs=1e-3)
    assert cd["csl_exposure"]["effective_n"] == pytest.approx(32.3, abs=0.05)
    assert cd["gold_yes"]["k0"] == pytest.approx(3.6269, abs=1e-4)


def test_sign_flip_resolution_table():
    r = _compute()["sign_flip_resolution"]
    assert r["by_D"]["1"] == 1.0
    assert r["by_D"]["5"] == 0.0625
    assert r["by_D"]["6"] == 0.03125
    assert r["by_D"]["8"] == 0.007812
    assert r["min_D_for_alpha_0.05"] == 6
    assert r["min_D_for_bonferroni_5_tests_threshold_0.01"] == 8


def test_multiplicity_sensitivity():
    m = _compute()["multiplicity_reported_cluster_tests"]
    assert [x["p"] for x in m["family"]] == [0.055, 0.094, 0.375, 0.277, 0.688]
    assert [x["holm_adjusted_p"] for x in m["family"]] == [0.275, 0.376, 0.831, 0.831, 0.831]
    assert [x["bh_q"] for x in m["family"]] == [0.235, 0.235, 0.4688, 0.4617, 0.688]
    assert m["min_uncorrected_p"] == 0.055
    assert m["any_significant_uncorrected_0.05"] is False
    assert m["any_significant_holm_0.05"] is False
    assert m["any_significant_bh_0.05"] is False


def test_label_agreement_precision():
    lab = _compute()["label_agreement_precision"]
    assert lab["accuracy_clopper_pearson95"] == [0.6107, 0.7964]
    assert lab["pabak"] == 0.42
    assert lab["pabak_from_accuracy_cp95"] == [0.2214, 0.5928]
    assert lab["high_vs_medium"]["high_correct_n"] == "23/24"
    assert lab["high_vs_medium"]["medium_correct_n"] == "48/76"
    assert lab["high_vs_medium"]["fisher_exact_two_sided_p"] == 0.0016


def test_committed_statistics_json_is_current():
    assert json.loads(AUDIT.read_text(encoding="utf-8")) == _compute()
