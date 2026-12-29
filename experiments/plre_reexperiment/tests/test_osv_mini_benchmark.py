"""Tests for the frozen OSV/GHSA public reproducibility mini-benchmark (offline)."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))

import build_osv_mini_benchmark as bmb  # noqa: E402
import evaluate_osv_mini_benchmark as emb  # noqa: E402

DATA = HERE / "data" / "osv_mini_benchmark"


def test_frozen_freeze_checks_pass():
    res = bmb.check_freeze(DATA)
    assert res["n_pairs"] == 60
    assert res["strata"] == {"operative": 20, "withdrawn": 20, "post_query": 10, "fixed_version": 10}
    assert res["gold"] == {"YES": 20, "NO": 40}


def test_frozen_rows_carry_provenance_license_and_snapshot_hash():
    rows = [json.loads(l) for l in (DATA / bmb.FROZEN_JSONL).read_text().splitlines() if l.strip()]
    assert len({r["advisory_id"] for r in rows}) == 60
    for r in rows:
        assert r["advisory_id"].startswith("GHSA-")
        assert r["license"] == "CC BY 4.0 (GitHub Advisory Database)"
        assert len(r["source_snapshot_sha256"]) == 64
        assert r["source_url"].endswith(r["advisory_id"])
        assert r["retrieved_at"] == bmb.RETRIEVED_AT
        assert "not independent expert labels" in r["label_source"]
    man = json.loads((DATA / bmb.MANIFEST_JSON).read_text())
    assert man["n_pairs"] == 60
    assert man["gold_counts"] == {"YES": 20, "NO": 40}
    assert "CC BY 4.0" in man["license"]
    assert set(man["snapshots"]) == {"PyPI/all.zip", "NuGet/all.zip", "RubyGems/all.zip"}


def test_label_rule_is_derived_from_the_public_fields():
    rows = [json.loads(l) for l in (DATA / bmb.FROZEN_JSONL).read_text().splitlines() if l.strip()]
    assert Counter(r["gold"] for r in rows) == Counter({"YES": 20, "NO": 40})
    for r in rows:
        assert bmb.derive_gold(r) == r["gold"]
    # the withdrawn stratum is the closed-authority / stale-distractor analogue
    withdrawn = [r for r in rows if r["stratum"] == "withdrawn"]
    assert all(r["withdrawn"] and r["gold"] == "NO" and r["version_in_affected_list"] for r in withdrawn)


def test_criteria_evaluation_headline_values():
    summary = emb.evaluate(DATA)
    assert emb.check(summary) == []
    crit = summary["criteria"]
    assert crit["date_filter"]["accuracy"] == 0.5
    assert crit["date_filter"]["withdrawn_cleared"] == 0        # date filter keeps every withdrawn record
    assert crit["interval_gate"]["withdrawn_cleared"] == 20     # interval gate clears all withdrawn records
    assert crit["date_filter_version"]["accuracy"] == 0.6666666666666666
    assert crit["interval_gate_version"]["accuracy"] == 1.0     # by construction (same rule as the label)
    assert crit["always_yes"]["accuracy"] == 0.3333333333333333


def test_committed_summary_matches_fresh_evaluation():
    saved = json.loads((DATA / emb.SUMMARY).read_text())
    fresh = emb.evaluate(DATA)
    assert saved == fresh
