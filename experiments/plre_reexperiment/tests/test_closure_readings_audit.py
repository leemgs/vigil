"""Guards the committed-data closure-reading ladder and agreement diagnostics.

Every number tested here is a deterministic function of committed files
(100-pair file, closing-edge table, returned single non-author annotation), so
the tests also run on a bare clone without outputs/.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_closure_readings_audit as acra  # noqa: E402
import score_human_100 as sh100  # noqa: E402

DATA = HERE / "data" / "plre_test_100.confirmed.jsonl"
EDGES = HERE / "data" / "authority_graph_edges.csv"
ANNOT = HERE / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv"
AUDIT = HERE / "data" / "closure_readings_audit.json"


def _compute():
    data = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(EDGES.open(encoding="utf-8")))
    mapping, _ = sh100.load_key(DATA, None)
    annotations = sh100._read_csv_rows(ANNOT)
    return acra.compute(data, edges, annotations, mapping)


def test_closure_reading_ladder():
    cr = _compute()["closure_readings"]
    assert (cr["literal"]["closing_edges"], cr["literal"]["closed_instances"],
            cr["literal"]["closed_pairs"]) == (1, 4, 4)
    assert (cr["broad"]["closing_edges"], cr["broad"]["closed_instances"],
            cr["broad"]["closed_pairs"]) == (7, 19, 19)
    assert (cr["csl"]["closing_edges"], cr["csl"]["closed_instances"],
            cr["csl"]["closed_pairs"]) == (9, 21, 20)
    assert cr["literal"]["closed_instances"] + 15 == cr["broad"]["closed_instances"]
    assert cr["broad"]["closed_instances"] + 2 == cr["csl"]["closed_instances"]
    assert cr["contested"]["closed_instances"] == 5
    assert cr["contested"]["share_of_csl_closed"] == pytest.approx(5 / 21, abs=1e-4)
    assert cr["contested"]["wilson95"] == [pytest.approx(0.106, abs=1e-3), pytest.approx(0.451, abs=1e-3)]
    assert cr["literal"]["instance_wilson95"] == [pytest.approx(0.0064, abs=1e-3),
                                                  pytest.approx(0.0416, abs=1e-3)]


def test_literal_reading_prediction_free_bound():
    lb = _compute()["closure_readings"]["literal_bound"]
    assert lb["flippable_pairs"] == 4
    assert lb["base_f1"] == pytest.approx(0.8571, abs=1e-4)
    assert lb["best_f1"] == pytest.approx(0.9091, abs=1e-4)   # 30 TP, 6 FP, 0 FN
    assert lb["worst_f1"] == pytest.approx(0.8108, abs=1e-4)  # 30 TP, 14 FP, 0 FN
    assert lb["best_delta"] == pytest.approx(0.052, abs=1e-3)


def test_agreement_diagnostics():
    ag = _compute()["agreement"]
    a = ag["all"]
    assert a["confusion"] == {"TP": 15, "FP": 14, "FN": 15, "TN": 56}
    assert a["cohen_kappa"] == pytest.approx(0.3029, abs=1e-4)
    assert a["pabak"] == pytest.approx(0.42, abs=1e-4)
    assert a["gwet_ac1"] == pytest.approx(0.5035, abs=1e-3)
    assert a["prevalence_index"] == pytest.approx(0.41, abs=1e-4)
    assert a["bias_index"] == pytest.approx(0.01, abs=1e-4)
    assert a["mcnemar_exact_p"] == pytest.approx(1.0, abs=1e-9)
    med = ag["strata"]["Medium"]
    assert (med["n"], med["cohen_kappa"]) == (76, pytest.approx(0.05, abs=1e-3))
    assert med["pabak"] == pytest.approx(0.2632, abs=1e-3)
    assert med["gwet_ac1"] == pytest.approx(0.3982, abs=1e-3)
    high = ag["strata"]["High"]
    assert (high["n"], high["pabak"]) == (24, pytest.approx(0.9167, abs=1e-3))


def test_committed_audit_json_is_current():
    assert json.loads(AUDIT.read_text(encoding="utf-8")) == _compute()
