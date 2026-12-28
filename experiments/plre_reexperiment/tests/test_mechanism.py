"""Guards the date-filter and input-matched numbers reported in the paper.

Appendix I.3 (mechanism audit) quotes the counts below; if a prediction file or
the pair file changes, this test fails instead of leaving the text stale.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))


def load_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


@pytest.fixture(scope="module")
def reach():
    from analyze_mechanism import status_date_table

    return status_date_table(load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl"))


def _analyse(seed: int):
    from analyze_mechanism import SYSTEMS, analyze, load_preds

    data = load_jsonl(HERE / "data" / "plre_test_100.confirmed.jsonl")
    preds = {}
    for system in SYSTEMS:
        path = HERE / "outputs" / f"preds_{system}_seed{seed}.jsonl"
        if not path.exists():
            pytest.skip(f"missing {path.name}")
        preds[system] = load_preds(HERE / "outputs", system, seed)
    return analyze(seed, data, preds)


@pytest.fixture(scope="module")
def result0():
    return _analyse(0)


@pytest.fixture(scope="module")
def result1():
    return _analyse(1)


def test_status_date_table(reach):
    t = reach["table"]
    assert (t["open"]["total"], t["open"]["pre"], t["open"]["post"]) == (179, 168, 11)
    assert (t["narrowed"]["total"], t["narrowed"]["pre"], t["narrowed"]["post"]) == (36, 36, 0)
    assert (t["cautionary"]["total"], t["cautionary"]["pre"], t["cautionary"]["post"]) == (7, 7, 0)
    assert (t["closed"]["total"], t["closed"]["pre"], t["closed"]["post"]) == (21, 21, 0)
    assert reach["closed_passages"] == 21
    assert reach["closed_authorities"] == 9
    assert reach["closed_pairs"] == 20
    assert reach["closed_pre_query"] == 21
    assert reach["closed_post_query"] == 0
    assert reach["closed_rank1"] == 20
    assert reach["closed_rank1_pairs"] == 20
    assert reach["post_query_passages"] == 11
    assert reach["post_query_pairs"] == 11
    assert reach["removed_closed_per_pair"] == {1: 19, 2: 1}


@pytest.mark.parametrize("key,seed,expected", [
    ("removed_passages", 0, 11), ("removed_passages", 1, 11),
    ("removal_pairs", 0, 11), ("removal_pairs", 1, 11),
    ("changed_on_removal_pairs", 0, 0), ("changed_on_removal_pairs", 1, 0),
    ("changed_total", 0, 3), ("changed_total", 1, 4),
])
def test_date_filter_never_changes_a_removal_pair(result0, result1, key, seed, expected):
    res = result0 if seed == 0 else result1
    assert res["date_filter"][key] == expected


@pytest.mark.parametrize("seed,total_changed", [(0, 3), (1, 4)])
def test_date_filter_changes_only_identical_input_pairs(result0, result1, seed, total_changed):
    res = result0 if seed == 0 else result1
    df = res["date_filter"]
    assert df["removed_all_status"] == ["open"]
    assert df["removal_pairs_all_post_query"] is True
    assert df["changed_total"] == total_changed
    assert df["changed_on_identical_pairs"] == total_changed


@pytest.mark.parametrize("seed,same_changed,diff_changed,full_changed", [
    (0, 3, 2, 9),
    (1, 3, 2, 10),
])
def test_input_matched_contrasts(result0, result1, seed, same_changed, diff_changed, full_changed):
    res = result0 if seed == 0 else result1
    c = res["contrasts"]
    go = c["gate_only vs vigil_no_gate"]
    assert (go["same_input"], go["same_changed"], go["diff_input"], go["diff_changed"]) == (80, same_changed, 20, diff_changed)
    full = c["vigil_full vs gate_only"]
    assert (full["same_input"], full["same_changed"], full["diff_input"], full["diff_changed"]) == (100, full_changed, 0, 0)
    b5 = c["b5 vs vigil_no_gate"]
    assert (b5["same_input"], b5["same_changed"], b5["diff_input"], b5["diff_changed"]) == (100, 5, 0, 0)


def test_date_filter_input_matched(result0, result1):
    c0 = result0["contrasts"]["date_filter vs vigil_no_gate"]
    assert (c0["same_input"], c0["same_changed"], c0["diff_input"], c0["diff_changed"]) == (89, 3, 11, 0)
    c1 = result1["contrasts"]["date_filter vs vigil_no_gate"]
    assert (c1["same_input"], c1["same_changed"], c1["diff_input"], c1["diff_changed"]) == (89, 4, 11, 0)


@pytest.mark.parametrize("seed,fixed,broken,dist_fixed,dist_broken", [
    (0, 4, 1, 1, 1),
    (1, 5, 0, 2, 0),
])
def test_gate_only_vs_no_gate_split(result0, result1, seed, fixed, broken, dist_fixed, dist_broken):
    res = result0 if seed == 0 else result1
    go = res["gate_only"]
    assert go["removed_passages"] == 21
    assert go["removal_pairs"] == 20
    assert go["removal_matches_closed_pairs"] is True
    assert (len(go["overall_changed"]["fixed"]), len(go["overall_changed"]["broken"])) == (fixed, broken)
    assert (len(go["removal_pairs_changed"]["fixed"]), len(go["removal_pairs_changed"]["broken"])) == (dist_fixed, dist_broken)
    assert go["identical_pairs_changed"]["n"] == 3
    assert sorted(go["identical_pairs_changed"]["fixed"]) == ["plre_00034", "plre_00070", "plre_00094"]
    assert go["identical_pairs_changed"]["broken"] == []


def test_identical_call_noise_floor(result0, result1):
    n0 = result0["noise"]
    assert (n0["unregenerated_pairs"], n0["disagreements"]) == (99, 1)
    assert n0["disagreement_ids"] == ["plre_00034"]
    assert n0["regenerated_ids"] == ["plre_00018"]
    n1 = result1["noise"]
    assert (n1["unregenerated_pairs"], n1["disagreements"]) == (100, 1)
    assert n1["disagreement_ids"] == ["plre_00027"]
    assert n1["regenerated_pairs"] == 0
