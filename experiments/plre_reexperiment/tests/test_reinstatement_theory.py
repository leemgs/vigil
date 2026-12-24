"""Guards the reinstatement-boundary theorem and 32-scenario invariant check."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]


def test_theorem_and_corollaries(tmp_path):
    out = tmp_path / "theory.md"
    js = tmp_path / "theory.json"
    proc = subprocess.run(
        [sys.executable, str(HERE / "scripts" / "analyze_reinstatement_theory.py"),
         "--data", str(HERE / "data" / "plre_test_100.confirmed.jsonl"),
         "--registry", str(HERE / "data" / "authorities_2020_2025.csv"),
         "--out", str(out), "--json", str(js)],
        cwd=str(HERE), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[-500:]
    res = json.loads(js.read_text(encoding="utf-8"))
    assert res["graph"]["closing_edges"] == 9
    assert res["graph"]["max_closing_depth"] == 1
    t1 = res["theorem_1"]
    assert t1["verified"] is True
    assert t1["released_graph_counterexamples"] == 0
    assert t1["scenario_counterexamples"] == 0
    assert res["corollary_1_depth1_invariant"]["all_grounded_equal_interval"] is True
    c2 = res["corollary_2_additive_exposure"]
    assert c2["all_32_formula_matches"] is True
    assert c2["monotonicity_violations"] == 0
    assert c2["n_scenarios"] == 32
    assert c2["all_sources_reinstated"] == 21
    assert c2["by_k"]["1"]["mean"] == 5.0
    assert c2["by_k"]["5"]["mean"] == 21.0
    assert res["proposition_alternating_chain"]["synthetic_expectation_holds"] is True
    assert out.exists()
