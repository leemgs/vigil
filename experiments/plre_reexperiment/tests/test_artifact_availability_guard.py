"""Guards the R6 manifest-refresh guard in audit_artifact_availability.py.

On a snapshot without outputs/ the 231 outputs/ reference rows and the 9
absent/withheld rows must survive a manifest refresh byte-for-byte.
"""
from __future__ import annotations

import csv
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SCRIPT = HERE / "scripts" / "audit_artifact_availability.py"
MANIFEST = HERE / "MANIFEST_SHA256.csv"


def _module():
    spec = importlib.util.spec_from_file_location("audit_artifact_availability_guard", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_split_preserves_outputs_and_absent_rows_byte_for_byte():
    mod = _module()
    raw = MANIFEST.open(encoding="utf-8", newline="").read()
    preserved = mod.split_preserved_lines(raw)
    outputs = [ln for ln in preserved if "experiments/plre_reexperiment/outputs/" in ln.split(",")[0]]
    absent = [ln for ln in preserved if ln not in outputs]
    assert len(outputs) == 231
    assert len(absent) == 9
    # every preserved line appears verbatim in the original text
    for ln in preserved:
        assert ln in raw
    # no committed repo row is preserved
    for ln in preserved:
        rec = next(csv.reader([ln]))
        if rec[0].startswith("experiments/plre_reexperiment/outputs/"):
            assert rec[1].startswith("supplement-only")
        else:
            assert not rec[1].startswith("repo")


def test_fresh_rows_plus_preserved_lines_round_trip_counts():
    mod = _module()
    raw = MANIFEST.open(encoding="utf-8", newline="").read()
    preserved = mod.split_preserved_lines(raw)
    old_rows = list(csv.DictReader(raw.splitlines()))
    fresh_repo = [r for r in old_rows if r["category"].startswith("repo")]
    # simulate a refresh with one repo row changed: outputs/absent lines stay identical
    import io
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=["path", "category", "bytes", "sha256", "note"])
    w.writeheader()
    for r in fresh_repo:
        w.writerow(r)
    buf.write("".join(preserved))
    new_rows = list(csv.DictReader(buf.getvalue().splitlines()))
    assert len(new_rows) == len(fresh_repo) + 240
    new_outputs = [r for r in new_rows if r["path"].startswith("experiments/plre_reexperiment/outputs/")]
    new_absent = [r for r in new_rows if not r["path"].startswith("experiments/plre_reexperiment/outputs/")
                  and not r["category"].startswith("repo")]
    assert len(new_outputs) == 231 and len(new_absent) == 9
    old_outputs = [r for r in old_rows if r["path"].startswith("experiments/plre_reexperiment/outputs/")]
    old_absent = [r for r in old_rows if not r["path"].startswith("experiments/plre_reexperiment/outputs/")
                  and not r["category"].startswith("repo")]
    assert new_outputs == old_outputs
    assert new_absent == old_absent
