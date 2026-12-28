"""Guards the pre-registered prospective single-look test of the support gate (App. S).

The data/freeze checks run on a bare clone (the frozen prospective set and rule
are committed).  The integration test re-derives the reported summary from the
stored predictions under outputs/prospective/qwen2.5-7b-instruct-prospective/
and skips when those local outputs are absent.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import analyze_prospective_gate as apg  # noqa: E402

PROSP = HERE / "data" / "prospective"
PREDS = HERE / "outputs" / "prospective" / "qwen2.5-7b-instruct-prospective"
RULE_PATH = HERE / "data" / "support_gate_frozen_rule.json"
PRIMARY_100 = HERE / "data" / "plre_test_100.confirmed.jsonl"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _canonical_sha(obj) -> str:
    s = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def test_freeze_manifest_and_rule_hashes_unchanged():
    man = json.loads((PROSP / "prospective_freeze_manifest.json").read_text(encoding="utf-8"))
    for fname, sha in man["files"].items():
        assert _sha(PROSP / fname) == sha, fname
    doc = json.loads(RULE_PATH.read_text(encoding="utf-8"))
    assert _canonical_sha(doc["frozen_rule"]) == doc["frozen_rule_sha256"] == man["frozen_rule_sha256"]
    assert _canonical_sha(doc["prospective_protocol"]) == doc["prospective_protocol_sha256"] == man["prospective_protocol_sha256"]
    assert _sha(RULE_PATH) == man["support_gate_frozen_rule_file_sha256"]
    assert _sha(PRIMARY_100) == man["primary_100_pairs_file_sha256"]


def test_candidate_set_counts_and_proposed_labels():
    rows = [json.loads(l) for l in (PROSP / "plre_prospective_candidates.jsonl").open(encoding="utf-8") if l.strip()]
    assert len(rows) == 100
    assert len({r["dispute_id"] for r in rows}) == 28
    assert sum(1 for r in rows if r["gold"] == "YES") == 42
    assert sum(1 for r in rows if r["gold"] == "NO") == 58
    assert all(r["label_status"] == "proposed" for r in rows)
    assert sum(1 for r in rows if r["prospective_split"] == "calibration") == 20
    # no closed stale-distractor pair in the prospective set
    assert not any(r.get("is_stale_distractor") for r in rows)
    assert not any(all(p["validity_status"] == "closed" for p in r["passages"]) for r in rows)


def test_apply_gate_frozen_rule_units():
    pair = {"passages": [
        {"doc_id": "a", "validity_status": "open"},
        {"doc_id": "b", "validity_status": "narrowed"},
        {"doc_id": "c", "validity_status": "closed"},
    ]}
    # an open cited authority keeps YES
    assert apg.apply_gate(pair, {"pred": "YES", "supporting_doc_ids": ["a"]}) == ("YES", False)
    assert apg.apply_gate(pair, {"pred": "YES", "supporting_doc_ids": ["a", "b"]}) == ("YES", False)
    # narrowed-only support is abstained
    assert apg.apply_gate(pair, {"pred": "YES", "supporting_doc_ids": ["b"]}) == ("NO", True)
    # empty citation set and out-of-pair ids are unchanged
    assert apg.apply_gate(pair, {"pred": "YES", "supporting_doc_ids": []}) == ("YES", False)
    assert apg.apply_gate(pair, {"pred": "YES", "supporting_doc_ids": ["zzz"]}) == ("YES", False)
    # one-directional: NO is never changed
    assert apg.apply_gate(pair, {"pred": "NO", "supporting_doc_ids": ["b"]}) == ("NO", False)


def test_f1_counts_matches_prf_formula():
    # the dispute-cluster bootstrap recomputes F1 from TP/FP/FN counts after
    # resampling disputes; check the helper against the vigil_full base numbers
    # (TP 32, FP 11, FN 10 on 100 pairs -> F1 0.7529)
    assert round(apg.f1_counts(32, 11, 10), 4) == 0.7529
    assert apg.f1_counts(0, 0, 0) == 0.0


def test_signflip_p_exact_small():
    # |sum|=5 over four informative disputes: 14 of 16 assignments reach |s|>=5
    p, method = apg.signflip_p([7, -6, -9, 3])
    assert method == "exact(4)"
    assert p == pytest.approx(0.875)


@pytest.fixture(scope="module")
def summary():
    if not (PREDS / "preds_vigil_full_seed0.jsonl").exists():
        pytest.skip("prospective predictions not present (outputs/ is local)")
    return json.loads((PREDS / "prospective_gate_summary.json").read_text(encoding="utf-8"))


def test_prospective_summary_numbers(summary):
    assert summary["freeze_verified"] is True
    assert summary["n_runs"] == 4 and summary["pairs"] == 100 and summary["disputes"] == 28
    assert round(summary["mean_dF1"], 4) == -0.0943
    # Pre-registered primary endpoint: dispute-cluster bootstrap 95% CI of mean
    # dF1 (F1 recomputed in each resample; corrected 2026-12-23 -- the earlier
    # interval [-0.0750, 0.0463] was the CI of mean dAccuracy, kept as a
    # descriptive statistic below).
    ci = summary["dispute_cluster_bootstrap_95ci"]
    assert [round(x, 4) for x in ci] == [-0.2136, -0.0124]
    assert ci[0] <= summary["mean_dF1"] <= ci[1]
    assert ci[1] < 0
    assert round(summary["mean_daccuracy_change"], 4) == -0.0125
    assert [round(x, 4) for x in summary["accuracy_change_bootstrap_95ci"]] == [-0.0750, 0.0463]
    assert summary["dispute_signflip_p"] == pytest.approx(0.875)
    assert summary["informative_disputes"] == 4
    assert summary["gold_yes_total"] == 168 and summary["gold_yes_flips"] == 43
    assert round(summary["gold_yes_false_abstention_rate"], 4) == 0.2560
    assert summary["calibration_gold_yes_flips"] == 9
    assert summary["acceptance_met"] is False
    assert summary["acceptance_criteria"] == {
        "cluster_ci_lower_gt_0": False,
        "signflip_p_lt_0.05_with_D_ge_8": False,
        "gold_yes_false_abstention_le_2pct": False,
        "calibration_split_zero_gold_yes_false_abstention": False,
        "registry_statuses_frozen_before_scoring": True,
    }
    runs = {r["system"]: r for r in summary["runs"]}
    assert set(runs) == {"vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate"}
    assert (round(runs["vigil_full"]["base"]["F1"], 4), round(runs["vigil_full"]["gated"]["F1"], 4)) == (0.7529, 0.6486)
    assert runs["vigil_full"]["n_flips"] == 11 and runs["vigil_full"]["gold_yes_flips"] == 8
    assert (round(runs["gate_only"]["base"]["F1"], 4), round(runs["gate_only"]["gated"]["F1"], 4)) == (0.6923, 0.6098)
    assert runs["gate_only"]["n_flips"] == 22
    for s in ("gate_only_matched", "vigil_no_gate"):
        assert (round(runs[s]["base"]["F1"], 4), round(runs[s]["gated"]["F1"], 4)) == (0.6667, 0.5714)
        assert runs[s]["n_flips"] == 24
    assert len(summary["flips"]) == 81


def test_prospective_analysis_reproduces_summary(summary, tmp_path):
    out_md = tmp_path / "summary.md"
    out_json = tmp_path / "summary.json"
    cmd = [sys.executable, str(HERE / "scripts" / "analyze_prospective_gate.py"),
           "--data", str(PROSP / "plre_prospective_candidates.jsonl"),
           "--preds-dir", str(PREDS), "--seeds", "0",
           "--out", str(out_md), "--out-json", str(out_json),
           "--n-boot", "10000"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    got = json.loads(out_json.read_text(encoding="utf-8"))
    for key in ("mean_dF1", "dispute_cluster_bootstrap_95ci", "dispute_signflip_p",
                "informative_disputes", "gold_yes_flips", "calibration_gold_yes_flips",
                "acceptance_met", "acceptance_criteria", "mean_daccuracy_change",
                "accuracy_change_bootstrap_95ci"):
        assert got[key] == summary[key], key
