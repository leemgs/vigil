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
    assert "Table 4" in out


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


def test_missing_derived_summaries_hint_gives_exact_two_commands(tmp_path, capsys):
    # An outputs/ without the four derived summaries is the reviewer case: the
    # full-mode hint must name the two generator commands and the re-run command.
    missing = rv.missing_derived_outputs(tmp_path)
    assert missing == [
        "baselines_primary_summary.csv", "baselines_primary_summary.md",
        "support_gate_sensitivity_summary.csv", "support_gate_sensitivity_summary.md",
    ]
    hint = rv.derived_hint(missing, tmp_path)
    assert "python scripts/analyze_baselines_primary.py" in hint
    assert "python scripts/analyze_support_gate_sensitivity.py" in hint
    assert "python reproduce_vigil.py --mode full" in hint
    assert "--generate-derived" in hint
    assert rv.derived_generation_commands(missing) == [
        "scripts/analyze_baselines_primary.py", "scripts/analyze_support_gate_sensitivity.py"]
    # --generate-derived is a full-mode option only: bare mode refuses it cleanly.
    rc = rv.run("bare", HERE, HERE / "outputs", generate_derived=True)
    assert rc == 2
    assert "--generate-derived requires --mode full" in capsys.readouterr().err


def test_generate_derived_recreates_missing_summaries_byte_identical(tmp_path):
    real_out = HERE / "outputs"
    if not (real_out / "preds_vigil_full_seed0.jsonl").exists():
        pytest.skip("prediction files not present (outputs/ is local)")
    out = tmp_path / "outputs"
    out.mkdir()
    for p in real_out.rglob("*"):
        if p.is_dir():
            continue
        rel = p.relative_to(real_out)
        if rel.parent == Path(".") and rel.name in rv.DERIVED_OUTPUTS:
            continue  # leave the four derived summaries out
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.symlink_to(p)
    assert rv.missing_derived_outputs(out) == list(rv.DERIVED_OUTPUTS)
    exp = tmp_path / "exp"
    exp.mkdir()
    (exp / "data").symlink_to(HERE / "data")
    (exp / "scripts").symlink_to(HERE / "scripts")
    (exp / "outputs").symlink_to(out)
    rep = rv.Report("full")
    rv.generate_derived_outputs(rep, exp, out)
    assert rep.failed == 0
    assert rv.missing_derived_outputs(out) == []
    rows = {r["path"].split("/outputs/", 1)[1]: r["sha256"]
            for r in rv.read_manifest(HERE) if "/outputs/" in r["path"]}
    for name in rv.DERIVED_OUTPUTS:
        assert rv._sha256(out / name) == rows[name]
