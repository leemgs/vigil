"""Guards the weighting-operator and stale-citation entry-path numbers quoted in
Appendix K.9 and Limitations ("Unexplained weighting effect").

Every value is recomputed offline from the confirmed 100-pair file (released
retrieval scores and validity statuses) and the published predictions under
outputs/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_error_anatomy as aea  # noqa: E402
import analyze_inference as ai  # noqa: E402
import analyze_weighting_paths as aw  # noqa: E402


@pytest.fixture(scope="module")
def result():
    preds = HERE / "outputs"
    cross = preds / "crossmodel"
    if not (cross / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    data = aea.load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    runs = aea.load_runs(preds, cross)
    strata = ai.load_strata(preds, cross)
    return aw.compute_all(data, strata, runs)


def test_operator_reach_on_released_scores(result):
    sim = result["sim"]
    assert sim["n_closed_passages"] == 21
    assert sim["n_closed_pairs"] == 20
    assert sim["closed_pairs"][0]["closed_rank"] == 1
    assert sum(1 for c in sim["closed_pairs"] if c["closed_rank"] == 1) == 20
    assert sim["raw_top"].get("closed", 0) == 20
    assert sim["gate_top"].get("closed", 0) == 0
    assert sim["weak_top1_gate"] == 16
    assert sim["weak_top1_w"] == 2
    assert sim["weak_top1_w_pairs"] == ["plre_00012", "plre_00035"]
    assert sim["n_top1_changed"] == 14
    assert sim["n_order_changed"] == 15
    assert sim["gaps"] == {0.055: 143}
    assert sim["soft_threshold"] == pytest.approx(0.9 / 0.955, abs=1e-9)
    assert sim["demoted_at_threshold"] == 20
    assert sim["max_weak_weighted"] == pytest.approx(0.955 * 0.75, abs=1e-9)
    assert sim["min_open_score"] == pytest.approx(0.79, abs=1e-9)


def test_top1_changed_pairs(result):
    ids = [r["pair_id"] for r in result["sim"]["top1_changed"]]
    assert len(ids) == 14
    assert ids[0] == "plre_00014"
    assert "plre_00061" in ids and "plre_00062" in ids and "plre_00069" in ids
    statuses = {r["top_w_status"] for r in result["sim"]["top1_changed"]}
    assert statuses == {"open"}


def test_stale_citation_entries(result):
    entries = result["entries"]
    anat = result["anat"]
    assert anat["n_runs"] == 25
    assert anat["total_cites"] == 2597
    assert anat["total_stale"] == 8
    assert len(entries) == 8
    assert sum(1 for e in entries if e["rank"] == 1) == 5
    assert sum(1 for e in entries if e["rank"] == 3) == 3
    pairs = sorted({e["pair_id"] for e in entries})
    assert pairs == ["plre_00017", "plre_00018", "plre_00020"]
    conds = sorted({e["condition"] for e in entries})
    assert conds == ["b5", "date_filter", "vigil_no_gate"]
    assert all(e["condition"] not in ("vigil_full", "gate_only", "gate_only_matched", "posthoc_filter")
               for e in entries)
    assert sum(1 for e in entries if not e["correct"]) == 6
    assert all(e["distractor"] for e in entries)


def test_label_proxy_on_w_sensitive_pairs(result):
    rows = {(r["model"], r["subset"]): r for r in result["proxy"]}
    assert rows[("GPT-4o", "all")]["b"] == 16 and rows[("GPT-4o", "all")]["c"] == 3
    ws = rows[("GPT-4o", "w-sensitive")]
    assert (ws["n_pairs"], ws["b"], ws["c"], ws["fix"], ws["brk"]) == (14, 7, 0, 0, 7)
    assert ws["p"] == pytest.approx(0.015625, abs=1e-9)
    other = rows[("GPT-4o", "other")]
    assert (other["n_pairs"], other["b"], other["c"]) == (86, 9, 3)
    assert other["p"] == pytest.approx(0.14599609375, abs=1e-9)
    gm = rows[("Gemini 3.5 FL", "w-sensitive")]
    assert (gm["b"], gm["c"]) == (1, 0)


def test_channel_reach_numbers(result):
    reach = result["reach"]
    assert reach["closed_rank1"] == 20
    assert reach["stale_pairs_rank1"] == 5
    assert reach["stale_pairs_nontop"] == 3
    assert reach["stale_pairs"] == 3
    assert reach["closed_pairs_never_cited"] == 17
    assert reach["w_top1_changed"] == 14
    assert reach["w_order_changed"] == 15
    assert reach["p2_missed_rate"] == pytest.approx(33 / 162, abs=1e-9)
    assert reach["p2_false_rate"] == pytest.approx(7 / 156, abs=1e-9)
    assert reach["p2_bound"] == pytest.approx(33 / 162 + 7 / 156, abs=1e-9)
    assert reach["expected_missed_closed_gate"] == pytest.approx(21 * 33 / 162, abs=1e-9)
