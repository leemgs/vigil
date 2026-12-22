"""Tests for the one-command reproduction entry point reproduce_vigil.py.

Both modes are exercised: --mode bare works without outputs/ (committed data
and manifest rows only), and --mode full runs all output-backed headline checks
when the stored predictions are present.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
sys.path.insert(0, str(HERE))

import reproduce_vigil as rv  # noqa: E402


def test_manifest_resolution_repo_and_supplement_layouts(tmp_path):
    # A manifest row under experiments/plre_reexperiment/ resolves under exp_dir/scripts
    p = rv.resolve_manifest_file(HERE, "experiments/plre_reexperiment/scripts/config.py", HERE / "outputs")
    assert p is not None and p.name == "config.py"
    # an output row resolves through --outputs-dir
    p = rv.resolve_manifest_file(HERE, "experiments/plre_reexperiment/outputs/metrics_seed0.txt", HERE / "outputs")
    assert p is None or p.parent.name == "outputs"
    in_repo_layout = HERE.name == "plre_reexperiment" and HERE.parents[1].joinpath("paper").exists()
    if in_repo_layout:
        # repository-root rows resolve to the repo root, not experiments/plre_reexperiment/
        p = rv.resolve_manifest_file(HERE, "LICENSE.md", HERE / "outputs")
        assert p is not None and p.resolve() == (HERE.parents[1] / "LICENSE.md").resolve()
    else:
        # extracted supplement: repo-root rows are absent by design and the root
        # README.md is the supplement README, not the repository README
        assert rv.resolve_manifest_file(HERE, "LICENSE.md", HERE / "outputs") is None
        assert rv.resolve_manifest_file(HERE, "README.md", HERE / "outputs") is None
        assert rv.resolve_manifest_file(
            HERE, "experiments/plre_reexperiment/README.md", HERE / "outputs") is None
        p = rv.resolve_manifest_file(
            HERE, "experiments/plre_reexperiment/reproduce_vigil.py", HERE / "outputs")
        assert p is not None and p.name == "reproduce_vigil.py"


def test_bare_mode_passes_without_touching_outputs(capsys):
    rc = rv.run("bare", HERE, HERE / "outputs")
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "checks passed" in out
    assert "Tables 4-5" in out


def test_full_mode_without_outputs_fails_clearly(tmp_path, capsys):
    rc = rv.run("full", HERE, tmp_path / "no_such_outputs")
    err = capsys.readouterr().err
    assert rc == 2
    assert "requires stored predictions" in err


def test_full_mode_passes_with_stored_outputs(capsys):
    if not (HERE / "outputs" / "preds_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    rc = rv.run("full", HERE, HERE / "outputs")
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "0 FAILED" not in out or "checks passed" in out


def test_report_eq_tolerance():
    rep = rv.Report("bare")
    assert rep.eq("g", "within tol", 0.0377, 0.0377, tol=1e-4) is True
    assert rep.eq("g", "outside tol", 0.0377, 0.0400, tol=1e-4) is False
