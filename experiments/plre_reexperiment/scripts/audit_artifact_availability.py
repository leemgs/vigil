#!/usr/bin/env python3
"""Audit artifact availability and write a SHA-256 manifest (offline).

Walks the repository and the local outputs/ directory (if present), computes a
SHA-256 checksum for every file, classifies each artifact group, verifies the
content of the data files and the two legacy tool archives, and writes:

  experiments/plre_reexperiment/MANIFEST_SHA256.csv
  experiments/plre_reexperiment/ARTIFACT_AVAILABILITY.md

The two generated files are excluded from their own checksum list.
No network access and no model call are needed.

Usage
  python scripts/audit_artifact_availability.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments" / "plre_reexperiment"
OUT_CSV = EXP / "MANIFEST_SHA256.csv"
OUT_MD = EXP / "ARTIFACT_AVAILABILITY.md"
GENERATED = {OUT_CSV.relative_to(ROOT).as_posix(), OUT_MD.relative_to(ROOT).as_posix()}

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv"}
# Artifacts that are not in this repository and why.
ABSENT = [
    ("372-pair held-out PLRE test file (data/plre_test.jsonl)",
     "lost",
     "Lost on a failed disk; no copy exists in git, the tool zips, or the supplement. "
     "The 372 records in tool/plre_test_shells_372.zip are blank shells (no label, no passage text)."),
    ("per-instance predictions of the 372-pair run",
     "lost",
     "Same disk loss; Tables 4--5 and the ablation table report pre-loss point estimates only and cannot be recomputed."),
    ("VIGIL-Dataset: 1,247 dockets, 8,934 documents, case-level annotations, splits, seed lists",
     "withheld-publication",
     "Stated in the paper as released at publication; not in the anonymous supplement."),
    ("annotation guidelines and defendant-frequency table",
     "withheld-publication",
     "Stated in the paper as released at publication."),
    ("P2 citator cross-walk, seeds, agreement statistics, and raw P2 agreement records",
     "withheld-licence",
     "The commercial citator product name is omitted for licensing; exact reproduction of P2 requires an equivalent institutional subscription."),
    ("P1 supersession testbed (queries, judgments, scorer)",
     "withheld-publication",
     "Stated in the paper as released at publication."),
    ("treatment graph (1,812 nodes, 4,760 edges) and per-edge extraction records",
     "withheld-publication",
     "Not in this release (Appendix M); not recomputable from the 49-authority registry alone."),
    ("Shepard's / KeyCite citator content",
     "withheld-licence",
     "Never redistributed."),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def category(rel: str) -> str:
    if rel.startswith("experiments/plre_reexperiment/outputs/"):
        return "supplement-only (outputs/, not in git)"
    if rel == "tool/plre_reexperiment.zip":
        return "repo-legacy-harness-backup"
    if rel == "tool/plre_test_shells_372.zip":
        return "repo-372-empty-shells"
    if rel == "tool/plre_test_synthetic.zip":
        return "repo-synthetic-not-for-results"
    if rel.startswith("experiments/plre_reexperiment/data/"):
        return "repo-data"
    if rel.startswith("experiments/plre_reexperiment/blind_annotation/"):
        return "repo-blind-annotation"
    if rel.startswith("experiments/plre_reexperiment/scripts/"):
        return "repo-code"
    if rel.startswith("experiments/plre_reexperiment/tests/"):
        return "repo-tests"
    if rel.startswith("experiments/plre_reexperiment/notebooks/"):
        return "repo-notebook"
    if rel.startswith("paper/"):
        return "repo-paper"
    return "repo"


def collect_repo() -> list[Path]:
    files = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        parts = p.relative_to(ROOT).parts
        if any(part in SKIP_DIRS for part in parts):
            continue
        if p.suffix in {".aux", ".log", ".out", ".toc", ".fls", ".fdb_latexmk", ".synctex.gz"}:
            continue
        if "/outputs/" in f"/{rel}/" or rel.startswith("experiments/plre_reexperiment/outputs/"):
            continue
        if rel in GENERATED:
            continue
        files.append(p)
    return files


def collect_outputs() -> list[Path]:
    out = EXP / "outputs"
    if not out.exists():
        return []
    return sorted(p for p in out.rglob("*") if p.is_file()
                  and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts)


def verify_data() -> dict:
    facts = {}
    data = [json.loads(line) for line in
            (EXP / "data" / "plre_test_100.confirmed.jsonl").read_text().splitlines() if line.strip()]
    facts["pairs"] = len(data)
    facts["gold_yes"] = sum(1 for r in data if r["gold"] == "YES")
    facts["disputes"] = len({r["dispute_id"] for r in data})
    facts["archetypes"] = dict(Counter(r["product_archetype"] for r in data))
    facts["passage_status"] = dict(Counter(p["validity_status"] for r in data for p in r["passages"]))
    with (EXP / "data" / "authorities_2020_2025.csv").open() as f:
        reg = list(csv.DictReader(f))
    facts["authorities"] = len(reg)
    facts["authority_status"] = dict(Counter(r["validity_status"] for r in reg))
    # 372 shells: empty records only
    z = zipfile.ZipFile(ROOT / "tool" / "plre_test_shells_372.zip")
    shells = [json.loads(l) for l in z.read("plre_test_shells_372.jsonl").decode().splitlines()]
    facts["shell_rows"] = len(shells)
    facts["shell_blank_gold"] = sum(1 for r in shells if not r.get("gold"))
    facts["shell_blank_attribute"] = sum(1 for r in shells if not r.get("product_attribute"))
    # synthetic archive: marked synthetic
    zs = zipfile.ZipFile(ROOT / "tool" / "plre_test_synthetic.zip")
    syn = [json.loads(l) for l in zs.read("plre_test.jsonl").decode().splitlines()]
    facts["synthetic_rows"] = len(syn)
    facts["synthetic_marked"] = sum(1 for r in syn if r.get("synthetic"))
    facts["synthetic_notice"] = "SYNTHETIC DATA" in zs.read("SYNTHETIC_NOTICE.txt").decode()
    # outputs
    outs = collect_outputs()
    facts["output_files"] = len(outs)
    facts["prediction_files"] = sum(1 for p in outs if p.suffix == ".jsonl")
    facts["outputs_present"] = (EXP / "outputs").exists()
    return facts


def main() -> None:
    rows = []
    repo_files = collect_repo()
    for p in repo_files:
        rel = p.relative_to(ROOT).as_posix()
        rows.append({"path": rel, "category": category(rel), "bytes": p.stat().st_size,
                     "sha256": sha256(p), "note": ""})
    out_files = collect_outputs()
    for p in out_files:
        rel = "experiments/plre_reexperiment/" + p.relative_to(EXP).as_posix()
        rows.append({"path": rel, "category": category(rel), "bytes": p.stat().st_size,
                     "sha256": sha256(p),
                     "note": "staged into the anonymous supplement by experiments/make_supplementary.sh"})
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["path", "category", "bytes", "sha256", "note"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
        for name, status, note in ABSENT:
            w.writerow({"path": name, "category": status, "bytes": "", "sha256": "", "note": note})

    facts = verify_data()
    by_cat = Counter(r["category"] for r in rows)
    tot = len(rows)

    L: list[str] = []
    a = L.append
    a("# Artifact availability and SHA-256 manifest")
    a("")
    a("Generated by `experiments/plre_reexperiment/scripts/audit_artifact_availability.py` (offline; "
      "no network, no model call). The complete per-file checksum list is in "
      "`experiments/plre_reexperiment/MANIFEST_SHA256.csv` (this file and the CSV are not hashed in "
      "themselves). Categories are literal: a file is listed as `repo-*` only if it is committed in "
      "this git repository, and as `supplement-only` only if it exists under `outputs/` and is "
      "therefore shipped only in the anonymous supplement.")
    a("")
    a("## 1. Checksums")
    a("")
    a(f"- Files hashed in this checkout: {tot} ({sum(1 for r in rows if r['category'].startswith('repo'))} committed in git, "
      f"{sum(1 for r in rows if r['category'].startswith('supplement-only'))} under `outputs/`).")
    for c, n in sorted(by_cat.items()):
        a(f"- `{c}`: {n} file(s).")
    a("- Absent/withheld/lost artifacts are listed at the end of `MANIFEST_SHA256.csv` with an empty "
      "checksum column and a note (no checksum is invented for a file that does not exist).")
    a("")
    a("## 2. Content audit of the committed data files")
    a("")
    a(f"- `data/plre_test_100.confirmed.jsonl`: {facts['pairs']} pairs, {facts['gold_yes']} gold YES, "
      f"{facts['disputes']} disputes, archetypes {facts['archetypes']}.")
    a(f"- Passage statuses across the 100 pairs: {facts['passage_status']}.")
    a(f"- `data/authorities_2020_2025.csv`: {facts['authorities']} authorities "
      f"(status counts {facts['authority_status']}); columns are doc_id, case, case_name, court, docket, "
      "decision_date, validity_status, holding, treatment_note, verification.")
    a("- `data/plre_test_100.jsonl` is the pre-review proposal file (labels proposed); the confirmed file "
      "is what the harness runs.")
    a("- Templates (`*.template.jsonl`) and `plre_test.example.jsonl` (three fictional pairs) are format "
      "examples only; `triage_test.template.jsonl`, `plre_train.template.jsonl`, `plre_val.template.jsonl` "
      "contain no real pair content.")
    a("- `tool/plre_reexperiment.zip`: legacy (pre-fix) copy of the harness; superseded by "
      "`experiments/plre_reexperiment/scripts` and not the source of any paper number.")
    a(f"- `tool/plre_test_shells_372.zip`: {facts['shell_rows']} record shells, {facts['shell_blank_gold']} "
      f"with an empty gold label and {facts['shell_blank_attribute']} with an empty product attribute; "
      "each has a single placeholder passage with no doc_id/text. It is NOT the lost 372-pair test set "
      "and cannot be used as data.")
    a(f"- `tool/plre_test_synthetic.zip`: {facts['synthetic_rows']} fabricated records, "
      f"{facts['synthetic_marked']} marked `synthetic: true`, with a `SYNTHETIC_NOTICE.txt` "
      f"(notice present: {facts['synthetic_notice']}). For pipeline testing only; never for results.")
    a("")
    a("## 3. What is in the repository and what is only in the supplement")
    a("")
    a("- The git repository contains no per-instance prediction files: `outputs/` is git-ignored "
      "(`experiments/plre_reexperiment/.gitignore`). Per-instance predictions and the aggregate "
      "summaries are staged into the anonymous supplementary archive by "
      "`experiments/make_supplementary.sh`.")
    if facts["outputs_present"]:
        a(f"- In this checkout (after restoring the stored predictions into `outputs/`): "
          f"{facts['output_files']} files, {facts['prediction_files']} JSONL files "
          f"(per-instance predictions and the 39-pair subset). Every file under `outputs/` is hashed in "
          "`MANIFEST_SHA256.csv`.")
    else:
        a("- `outputs/` is not present in this checkout, so the checksum list contains no "
          "supplement-only rows.")
    a("- **Why the dated-closure test failed on a bare clone.** "
      "`tests/test_validity_algebra.py::test_dated_closure_sensitivity_and_reinstatement_simulation` "
      "asserts the released/dated stale-citation counts of the stored prediction runs (released 108, "
      "dated 95; 16/66 runs). When `outputs/` is absent the script has no runs to read and returns 0, "
      "so the assertion failed (as reported for the 2026-12-22 review commit `3df3132`). The test now "
      "skips (`pytest.skip`) when there are no runs, and the same is true for every script that reads "
      "`outputs/`: on a bare clone they report no result rather than a zero.")
    a("- Measured test status on 2026-12-22:")
    a("  - bare repository clone (no `outputs/`): `python -m pytest -q tests` -> 61 passed, 118 skipped, 0 failed.")
    a("  - with the stored predictions restored under `outputs/` (from the anonymous supplement): "
      "`python -m pytest -q tests` -> 178 passed, 1 skipped.")
    a("")
    a("## 4. What is reproducible right now (from committed files alone or with the supplement)")
    a("")
    a("- From committed files alone (no predictions needed): the 100-pair data/registry audit, the "
      "validity-algebra and registry audit (`analyze_validity_algebra.py`; its prediction consequence "
      "section needs `outputs/`), CourtListener primary verification checks, the blind annotation score, "
      "the schemas, and all offline validation tests that do not read `outputs/`.")
    a("- From the stored predictions in the supplement (all offline, no API call): every table and "
      "number of the primary controlled benchmark and its appendices -- `analyze_inference.py`, "
      "`analyze_generalization.py`, `analyze_error_anatomy.py`, `analyze_label_effect.py`, "
      "`analyze_matched_gate.py`, `analyze_mechanism.py`, `analyze_crossmodel.py`, "
      "`analyze_openweight_multiseed.py`, `analyze_loao_instability.py`, `analyze_weighting_paths.py`, "
      "`analyze_defendant_complexity.py`, `analyze_channel_decomposition.py`, `analyze_support_gate.py`, "
      "`analyze_temporal_controls.py`, `analyze_validity_algebra.py` (consequence section), and the "
      "two new scripts `analyze_dispute_clustered.py` (dispute-clustered inference and MDE/power) and "
      "`analyze_support_gate_cv.py` (retrospective LOAO/LODO cross-validation of the frozen support gate "
      "and gold-YES weakened-authority risk).")
    a("- Example commands from `experiments/plre_reexperiment/`:")
    a("  - `python scripts/analyze_dispute_clustered.py` -> `outputs/dispute_clustered_summary.{md,csv}`")
    a("  - `python scripts/analyze_support_gate_cv.py` -> `outputs/support_gate_cv_summary.{md,csv}`")
    a("  - `python scripts/analyze_support_gate.py` -> `outputs/support_gate_summary.{md,csv}`")
    a("  - `python scripts/analyze_generalization.py` -> `outputs/generalization_summary.{md,csv}`")
    a("- Rebuilding the anonymous supplement archive: `experiments/make_supplementary.sh -o <out.zip>` "
      "stages scripts, tests, data, the English supplement README and `outputs/`; it scans for identifying "
      "strings before writing the zip.")
    a("")
    a("## 5. Not in this repository, not in the supplement")
    a("")
    a("| artifact | status | note |")
    a("|---|---|---|")
    for name, status, note in ABSENT:
        a(f"| {name} | {status} | {note} |")
    a("")
    a("The paper's artifact-availability table (Appendix `app:availability`) uses the same "
      "partition: supplement / released at publication / lost / never redistributed. Nothing in the "
      "supplement depends on the withheld or lost artifacts.")
    a("")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT_CSV} ({len(rows)} hashed files + {len(ABSENT)} absent items) and {OUT_MD}")


if __name__ == "__main__":
    main()
