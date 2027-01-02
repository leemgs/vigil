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
  python scripts/audit_artifact_availability.py --csv-only

Guard (R6): when ``outputs/`` is absent from the checkout (the 2027-01-02
snapshot), the existing non-repo rows of ``MANIFEST_SHA256.csv`` -- the 231
``outputs/`` reference rows and the 9 withheld/lost rows -- are preserved
byte-for-byte instead of being dropped.  ``--csv-only`` refreshes the committed
rows of the manifest and leaves the hand-maintained ``ARTIFACT_AVAILABILITY.md``
prose untouched.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXP = ROOT / "experiments" / "plre_reexperiment"
OUT_CSV = EXP / "MANIFEST_SHA256.csv"
OUT_MD = EXP / "ARTIFACT_AVAILABILITY.md"
GENERATED = {OUT_CSV.relative_to(ROOT).as_posix(), OUT_MD.relative_to(ROOT).as_posix()}

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "dist"}
# Artifacts that are not in this repository and why.  No SHA-256 is invented for
# an artifact that is absent; the counts/schema and reproduction boundary are
# stated in WITHHELD_DETAILS below and rendered in section 5 of the audit.
ABSENT = [
    ("372-pair held-out PLRE test file (data/plre_test.jsonl)",
     "lost",
     "Lost on a failed disk; no copy exists in git, the tool zips, or the supplement (372 rows; same schema as data/plre_test.template.jsonl; SHA-256 unavailable). "
     "The 372 records in tool/plre_test_shells_372.zip are blank shells (no label, no passage text); they are not the lost set."),
    ("per-instance predictions of the 372-pair run",
     "lost",
     "Same disk loss; schema = preds_*.jsonl (pair_id, gold, pred, supporting_doc_ids, shown_doc_ids, seed); SHA-256 unavailable; Table 4 reports pre-loss point estimates only and cannot be recomputed."),
    ("VIGIL-Dataset: 1,247 dockets, 8,934 documents, case-level annotations, splits, seed lists",
     "withheld-publication",
     "Stated in the paper as released at publication; not in the anonymous supplement (1,247 dockets, 8,934 documents, 43 defendants, 312 product-mapping cases; schema: docket_id, case_name, court, filing_year, status, risk_label, defendant, document ids; no SHA-256 published)."),
    ("annotation guidelines and defendant-frequency table",
     "withheld-publication",
     "Stated in the paper as released at publication; no SHA-256 published."),
    ("P2 citator cross-walk, seeds, agreement statistics, and raw P2 agreement records",
     "withheld-licence",
     "The commercial citator product name is omitted for licensing; exact reproduction of P2 requires an equivalent institutional subscription; no SHA-256 published."),
    ("P1 supersession testbed (queries, judgments, scorer)",
     "withheld-publication",
     "Stated in the paper as released at publication; no SHA-256 published."),
    ("treatment graph (1,812 nodes, 4,760 edges) and per-edge extraction records",
     "withheld-publication",
     "Global graph not in this release (Appendix M) and not recomputable from the 49-authority registry alone; the released 49-authority subgraph (49 nodes, 9 closing + 3 weakening edges) is in data/authority_graph_*.csv; the global graph has no SHA-256 published."),
    ("600 hand-labeled gold citation spans (treatment-edge extraction reference)",
     "withheld-publication",
     "Not in the git repository or the anonymous supplement (no span table). The retained record states annotation-team hand-labeling (relation type and polarity) with disagreements adjudicated; annotator count, guideline file and IAA statistic are not recorded; released with the dataset at publication."),
    ("Commercial citator content (product name omitted for licensing)",
     "withheld-licence",
     "Never redistributed; no SHA-256 published."),
]

WITHHELD_DETAILS = [
    {
        "artifact": "372-pair held-out PLRE test file (data/plre_test.jsonl)",
        "status": "lost",
        "counts_schema": "372 rows x the confirmed-pair JSONL schema (pair_id, dispute_id, split, gold, product_attribute, risk_theory, query_date, product_archetype, is_stale_distractor, year, passages[doc_id, decision_date, text, validity_status, rank, score]); 372 blank shells exist in tool/plre_test_shells_372.zip (empty gold, empty attribute, empty text).",
        "sha256": "unavailable (file lost; the blank-shell archive itself is hashed in MANIFEST_SHA256.csv)",
        "boundary": "Table 4 and the ablation table are pre-loss point estimates only; no archive can reproduce them.",
    },
    {
        "artifact": "per-instance predictions of the 372-pair run",
        "status": "lost",
        "counts_schema": "preds_*.jsonl (pair_id, gold, pred, confidence, supporting_doc_ids, shown_doc_ids, seed) for the 372 pairs.",
        "sha256": "unavailable (lost with the same disk)",
        "boundary": "Cannot be recomputed; not part of the 100-pair primary benchmark.",
    },
    {
        "artifact": "VIGIL-Dataset (1,247 dockets, 8,934 documents, case-level annotations, splits, seed lists)",
        "status": "withheld-publication",
        "counts_schema": "1,247 dockets; 8,934 documents; 43 defendants; 312 product-mapping GT cases; status counts Initial 298 / Active 695 / Settled 148 / Dismissed 106; fields include docket_id, case_name, court, filing_year, status, risk_label, defendant, document ids, split, seed; 400 human-reviewed + 847 pre-labels.",
        "sha256": "not published (absent from the anonymous supplement; no checksum invented)",
        "boundary": "Released with VIGIL-Dataset at publication; not used for the primary 100-pair controlled benchmark of this supplement.",
    },
    {
        "artifact": "Global treatment graph (1,812 nodes, 4,760 edges) and per-edge extraction records",
        "status": "withheld-publication",
        "counts_schema": "1,812 nodes / 4,760 edges; node fields (doc_id, case_name, court, decision_date, validity_status); edge fields (source_doc_id, target_doc_id, relation, edge_date, confidence, evidence span, extraction record). The released subgraph in data/authority_graph_edges.csv has 49 nodes and 12 edges (9 closing + 3 weakening) transcribed only where the registry treatment_note names the source decision.",
        "sha256": "not published (global graph absent; not reconstructible from the 49-authority registry alone)",
        "boundary": "No vertex or edge of the global graph is fabricated here. Only the 49-authority primary-benchmark subgraph, its intervals, the 1,274 query-state rows (49 authorities x 26 query dates) and 27 dispute clusters are released.",
    },
    {
        "artifact": "Annotation guidelines and defendant-frequency table",
        "status": "withheld-publication",
        "counts_schema": "Study guidelines for the 400-case review and the defendant-frequency table over the 1,247-docket dataset.",
        "sha256": "not published (no checksum invented)",
        "boundary": "Released with the dataset at publication.",
    },
    {
        "artifact": "P2 citator cross-walk, seeds, agreement statistics, raw P2 records; commercial citator content",
        "status": "withheld-licence",
        "counts_schema": "Protocol P2: cross-walk, sampling seeds, agreement statistics and raw agreement records; commercial citator content is never redistributed.",
        "sha256": "not published (no checksum invented)",
        "boundary": "Citator product name omitted for licensing; exact reproduction of P2 requires an equivalent institutional subscription; only aggregate agreement statistics are reported in the paper.",
    },
    {
        "artifact": "P1 supersession testbed (queries, judgments, scorer)",
        "status": "withheld-publication",
        "counts_schema": "P1 pilot queries, judgments and scorer; sources are Caselaw Access Project (CC0) and the Constitution Annotated table (CC0); the corpus/table are not redistributed.",
        "sha256": "not published (no checksum invented)",
        "boundary": "Released at publication; not needed for any primary 100-pair number.",
    },
    {
        "artifact": "600 hand-labeled gold citation spans (treatment-edge extraction reference)",
        "status": "withheld-publication",
        "counts_schema": "600 citation spans with per-relation gold labels (Cites, Distinguishes, Narrows, Supersedes, Overrules); retained record: hand-labeled by the annotation team (relation type and polarity), disagreements adjudicated; no annotator count, guideline file or IAA statistic recorded.",
        "sha256": "not published (no span table in the repository or the supplement)",
        "boundary": "Table 7 (treatment-edge extraction accuracy) reports aggregate results only and cannot be independently recomputed from this release; spans, per-span labels and label procedure released with the dataset at publication.",
    },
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
    if rel.startswith("experiments/plre_reexperiment/human_eval_packet_100/"):
        return "repo-human-eval-packet"
    if rel.startswith("experiments/plre_reexperiment/human_eval_packet_v2/"):
        return "repo-human-eval-packet"
    if rel.startswith("experiments/plre_reexperiment/scripts/"):
        return "repo-code"
    if rel.startswith("experiments/plre_reexperiment/tests/"):
        return "repo-tests"
    if rel.startswith("experiments/plre_reexperiment/notebooks/"):
        return "repo-notebook"
    if rel == "experiments/plre_reexperiment/reproduce_vigil.py":
        return "repo-code"
    if rel == "experiments/plre_reexperiment/DATA_AND_GRAPH_CARD.md":
        return "repo-data"
    if rel.startswith("paper/"):
        return "repo-paper"
    return "repo"


def split_preserved_lines(text: str) -> list[str]:
    """Return raw CSV lines for non-repo rows (outputs reference + absent rows).

    Preserves the original line endings so the 231 outputs rows and 9
    absent rows stay byte-identical across a manifest refresh.
    """
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    for ln in lines[1:]:
        try:
            rec = next(csv.reader([ln]))
        except Exception:
            continue
        if len(rec) < 2:
            continue
        path, cat = rec[0], rec[1]
        if path.startswith("experiments/plre_reexperiment/outputs/") or not cat.startswith("repo"):
            out.append(ln)
    return out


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
        reg_rows = list(csv.DictReader(f))
    reg = {r["doc_id"]: r for r in reg_rows}
    facts["authorities"] = len(reg_rows)
    facts["authority_status"] = dict(Counter(r["validity_status"] for r in reg_rows))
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
    # Released authority-graph exports, data card and reproduction script.
    try:
        import export_authority_graph as eag
        ex = eag.compute_exports(data, reg)
        facts["graph_nodes"] = len(ex["nodes"])
        facts["graph_edges"] = len(ex["edges"])
        facts["graph_closing_edges"] = sum(1 for e in ex["edges"] if e["kind"] == "closing")
        facts["graph_weakening_edges"] = sum(1 for e in ex["edges"] if e["kind"] == "weakening")
        facts["graph_query_states"] = len(ex["query_states"])
        facts["graph_disputes"] = len(ex["disputes"])
        facts["graph_archetypes"] = len(ex["archetypes"])
        facts["graph_exports_current"] = not [m for m in eag.check_current(EXP, preds_dir=None)
                                               if not m.startswith("outputs/")]
    except Exception as exc:  # pragma: no cover - audit must report, not crash
        facts["graph_error"] = str(exc)
    facts["card_present"] = (EXP / "DATA_AND_GRAPH_CARD.md").exists()
    facts["reproduce_present"] = (EXP / "reproduce_vigil.py").exists()
    facts["evidence_present"] = (EXP / "outputs" / "authority_evidence_summary.csv").exists()
    return facts


def main() -> None:
    ap = argparse.ArgumentParser(description="Audit artifact availability and write a SHA-256 manifest")
    ap.add_argument("--csv-only", action="store_true",
                    help="refresh MANIFEST_SHA256.csv only; leave ARTIFACT_AVAILABILITY.md untouched")
    args = ap.parse_args()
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
    # R6 guard: preserve existing outputs/ reference rows and absent rows when
    # outputs/ is not on disk (byte-for-byte).
    preserved: list[str] = []
    if OUT_CSV.exists() and not out_files:
        with OUT_CSV.open("r", encoding="utf-8", newline="") as f:
            preserved = split_preserved_lines(f.read())
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=["path", "category", "bytes", "sha256", "note"])
    w.writeheader()
    for r in rows:
        w.writerow(r)
    if preserved:
        buf.write("".join(preserved))
    else:
        for name, status, note in ABSENT:
            w.writerow({"path": name, "category": status, "bytes": "", "sha256": "", "note": note})
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        f.write(buf.getvalue())
    if args.csv_only:
        print(f"wrote {OUT_CSV} ({len(rows)} fresh repo rows, {len(preserved)} preserved non-repo lines)")
        return

    facts = verify_data()
    has_out = facts["output_files"] > 0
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
      "stored under outputs/ (not committed to git).")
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
    a("- `tool/plre_reexperiment.zip`: legacy copy of the harness; superseded by "
      "`experiments/plre_reexperiment/scripts` and not the source of any paper number.")
    a(f"- `tool/plre_test_shells_372.zip`: {facts['shell_rows']} record shells, {facts['shell_blank_gold']} "
      f"with an empty gold label and {facts['shell_blank_attribute']} with an empty product attribute; "
      "each has a single placeholder passage with no doc_id/text. It is NOT the lost 372-pair test set "
      "and cannot be used as data.")
    a(f"- `tool/plre_test_synthetic.zip`: {facts['synthetic_rows']} fabricated records, "
      f"{facts['synthetic_marked']} marked `synthetic: true`, with a `SYNTHETIC_NOTICE.txt` "
      f"(notice present: {facts['synthetic_notice']}). For pipeline testing only; never for results.")
    if "graph_nodes" in facts:
        a(f"- Released authority subgraph: {facts['graph_nodes']} nodes, {facts['graph_edges']} edges "
          f"({facts['graph_closing_edges']} closing + {facts['graph_weakening_edges']} weakening), "
          f"{facts['graph_query_states']} query-state rows (49 authorities x 26 query dates), "
          f"{facts['graph_disputes']} dispute clusters, {facts['graph_archetypes']} archetypes; "
          f"exports and DATA_AND_GRAPH_CARD.md current: {facts['graph_exports_current']}.")
        a("- New committed data files: `data/authority_graph_nodes.csv`, `data/authority_graph_edges.csv`, "
          "`data/authority_validity_intervals.csv`, `data/authority_query_states.csv`, "
          "`data/dispute_clusters.csv`, `data/archetype_summary.csv`; generated deterministically from the "
          "two committed source files by `scripts/export_authority_graph.py` (quotes verified against the registry notes). "
          "`DATA_AND_GRAPH_CARD.md` is the anonymous data/graph card; `reproduce_vigil.py` is the one-command reproduction script.")
    else:
        a(f"- Authority graph export audit failed: {facts.get('graph_error')}")
    if facts.get("evidence_present"):
        a("- `outputs/authority_evidence_summary.{csv,md}`: derived per-authority citation evidence over the 66 stored runs "
          "(supplement-only; not committed).")
    if facts["output_files"] > 0:
        a("- Frozen prospective set (`data/prospective/`): 100 candidate pairs with proposed labels (42 YES / 58 NO), "
          "28 dispute clusters, 30 CourtListener-verified authorities (22 open, 5 narrowed, 2 cautionary, 1 closed), "
          "protocol and freeze manifest; the four prospective prediction files, summary and analysis script are in "
          "`outputs/prospective/qwen2.5-7b-instruct-prospective/` (supplement-only).")
    else:
        a("- Frozen prospective set (`data/prospective/`): 100 candidate pairs with proposed labels (42 YES / 58 NO), "
          "28 dispute clusters, 30 CourtListener-verified authorities (22 open, 5 narrowed, 2 cautionary, 1 closed), "
          "protocol and freeze manifest; its prospective prediction files and summaries are internal "
          "stored outputs that are **not** included in the archive (`outputs/` is empty in this checkout).")
    a("")
    a("## 3. What is in the repository and what is only in the supplement")
    a("")
    a("- The git repository contains no per-instance prediction files: `outputs/` is git-ignored "
      "(`experiments/plre_reexperiment/.gitignore`). Per-instance predictions and the aggregate "
      "summaries are staged into the anonymous supplementary archive by "
      "`experiments/make_supplementary.sh` only if they exist under `outputs/`.")
    if facts["output_files"] > 0:
        a(f"- In this checkout (after restoring the stored predictions into `outputs/`): "
          f"{facts['output_files']} files, {facts['prediction_files']} JSONL files "
          f"(per-instance predictions and the 39-pair subset). Every file under `outputs/` is hashed in "
          "`MANIFEST_SHA256.csv`.")
    else:
        a("- `outputs/` is present but empty in this checkout (0 files), so the checksum list contains no "
          "supplement-only rows generated from disk in this run and the anonymous archive contains no "
          "`outputs/` directory and no `preds_*.jsonl` files. Prediction-dependent numbers are reported "
          "only in the appendix tables (paper §4.3, Table 1 caption, Limitations) and cannot be "
          "re-derived from the archive without restoring outputs/.")
    a("- **Why the dated-closure test failed on a bare clone.** "
      "`tests/test_validity_algebra.py::test_dated_closure_sensitivity_and_reinstatement_simulation` "
      "asserts the released/dated stale-citation counts of the stored prediction runs (released 108, "
      "dated 95; 16/66 runs). When `outputs/` is absent the script has no runs to read and returns 0, "
      "so the assertion failed (as reported for the 2026-12-22 review commit `3df3132`). The test now "
      "skips (`pytest.skip`) when there are no runs, and the same is true for every script that reads "
      "`outputs/`: on a bare clone they report no result rather than a zero.")
    if has_out:
        a("- Measured test status on 2027-01-01. With the stored predictions under `outputs/`: "
          "in the repository working tree (`notebooks/` present) `python -m pytest -q tests` -> "
          "303 passed, 2 skipped, 0 failed; in the extracted anonymous archive (`notebooks/` absent) -> "
          "302 passed, 3 skipped, 0 failed (the skips need the private blind-annotation key or a GPU); "
          "`python reproduce_vigil.py --mode full` -> 506/506 checks passed. "
          "On a clone without `outputs/` (the git repository, `notebooks/` present): `python -m pytest -q tests` -> "
          "150 passed, 155 skipped, 0 failed; `python reproduce_vigil.py --mode bare` -> 88/88 checks passed.")
    else:
        a("- Measured test status on 2027-01-01 (a clone without `outputs/`, `notebooks/` present): "
          "`python -m pytest -q tests` -> 150 passed, 155 skipped, 0 failed; "
          "`python reproduce_vigil.py --mode bare` -> 88/88 checks passed.")
    a("")
    a("## 4. What is reproducible right now (from committed files alone or with the supplement)")
    a("")
    a("- **Derived summaries (two-command prerequisite for full mode).** Four aggregate summaries "
      "are deterministic derived outputs that are not stored in git: "
      "`outputs/baselines_primary_summary.{csv,md}` and "
      "`outputs/support_gate_sensitivity_summary.{csv,md}`. If `outputs/` is restored with the "
      "internal stored predictions but without them, generate them first from "
      "`experiments/plre_reexperiment/` (offline, no API key) and then run the full check: "
      "`python scripts/analyze_baselines_primary.py`, "
      "`python scripts/analyze_support_gate_sensitivity.py`, "
      "`python reproduce_vigil.py --mode full` (or pass `--generate-derived`, which runs the two "
      "generator scripts first; without them the full check prints this exact hint and fails).")
    if has_out:
        a("- One-command verification: `python reproduce_vigil.py --mode full` (with the released "
          "predictions restored under `outputs/` (not included in the snapshot): verifies every manifest hash including "
          "`outputs/`, and recomputes and asserts the prediction-dependent headline numbers -- Table 1/3, "
          "label-induced FPs, matched control and the reach-only closure sensitivity, support-gate CV and "
          "gold-YES risk, LOAO/LODO ranges, open-weight 5-seed means, MDE/power, CourtListener checks). "
          "`python reproduce_vigil.py --mode bare` is the mode for a clone without `outputs/`: it verifies "
          "the committed manifest rows and the data/graph/unit checks and lists the output-backed tables.")
    else:
        a("- One-command verification: `python reproduce_vigil.py --mode bare` (this checkout: verifies "
          "all committed manifest hashes and data/graph/unit checks and lists the prediction-backed tables "
          "that need the stored predictions under `outputs/`); `python reproduce_vigil.py --mode full` "
          "(requires `outputs/`; recomputes the prediction-dependent headline numbers -- Table 1/3, "
          "label-induced FPs, matched control, support-gate CV and gold-YES risk, LOAO/LODO ranges, "
          "open-weight 5-seed means, MDE/power, CourtListener checks -- and asserts each against the paper claim).")
    a("- Committed authority-graph exports and data card: `python scripts/export_authority_graph.py --check` "
      "recomputes `data/authority_graph_{nodes,edges}.csv`, `data/authority_validity_intervals.csv`, "
      "`data/authority_query_states.csv`, `data/dispute_clusters.csv`, `data/archetype_summary.csv` and "
      "`DATA_AND_GRAPH_CARD.md` and verifies they are current.")
    a("- From committed files alone (no predictions needed): the 100-pair data/registry audit, the "
      "validity-algebra and registry audit (`analyze_validity_algebra.py`; its prediction consequence "
      "section needs `outputs/`), the released 49-authority subgraph and card, CourtListener primary verification "
      "checks, the 50-pair LLM (Claude) label-consistency score (not human annotation), the committed 100-pair blind packet hashes (equal to Table 75), "
      "the schemas, and all offline validation tests that do not read `outputs/`.")
    a("- With the stored predictions restored under `outputs/` (not included in the snapshot, git-ignored "
      "in the repository; offline, no API call), the analysis scripts recompute "
      "every prediction-dependent table and number of the primary controlled benchmark and its "
      "appendices -- `analyze_inference.py`, "
      "`analyze_generalization.py`, `analyze_error_anatomy.py`, `analyze_label_effect.py`, "
      "`analyze_matched_gate.py`, `analyze_mechanism.py`, `analyze_crossmodel.py`, "
      "`analyze_openweight_multiseed.py`, `analyze_loao_instability.py`, `analyze_weighting_paths.py`, "
      "`analyze_defendant_complexity.py`, `analyze_channel_decomposition.py`, `analyze_support_gate.py`, "
      "`analyze_temporal_controls.py`, `analyze_validity_algebra.py` (consequence section), and the "
      "two new scripts `analyze_dispute_clustered.py` (dispute-clustered inference and MDE/power) and "
      "`analyze_support_gate_cv.py` (retrospective LOAO/LODO cross-validation of the frozen support gate "
      "and gold-YES weakened-authority risk), plus `analyze_equivalence_tost.py` (post hoc TOST), "
      "`analyze_gate_error_propagation.py` (P2 error propagation and extended comparators) and "
      "`analyze_prospective_label_sensitivity.py` (label-uncertainty sensitivity), `analyze_full_interval_gate.py` "
      "(exact full Eq. (3) interval gate), `analyze_noisy_status_sensitivity.py` (exact expected-confusion sweep), "
      "`analyze_support_gate_operating_condition.py` (support-gate operating condition and LODO CV), "
      "`analyze_closure_reach_sensitivity.py` (matched-prompt gate F1 under alternative closure readings) "
      "and `audit_release_package.py` (release-package audit).")
    a("- Example commands from `experiments/plre_reexperiment/`:")
    a("  - `python scripts/analyze_baselines_primary.py` -> `outputs/baselines_primary_summary.{md,csv}` (derived summary 1/2)")
    a("  - `python scripts/analyze_support_gate_sensitivity.py` -> `outputs/support_gate_sensitivity_summary.{md,csv}` (derived summary 2/2)")
    a("  - `python reproduce_vigil.py --mode full` -> uses the stored predictions in `outputs/` once restored (`--generate-derived` runs the two derived-summary scripts first)")
    a("  - `python scripts/analyze_closure_reach_sensitivity.py` -> `outputs/closure_reach_sensitivity_summary.{md,csv,json}`")
    a("  - `python scripts/analyze_full_interval_gate.py` -> `outputs/full_interval_gate_summary.{md,csv,json}`")
    a("  - `python scripts/analyze_noisy_status_sensitivity.py` -> `outputs/noisy_status_sensitivity_summary.{md,csv,json}`")
    a("  - `python scripts/analyze_support_gate_operating_condition.py` -> `outputs/support_gate_operating_condition_summary.{md,csv,json}`")
    a("  - `python scripts/audit_release_package.py` -> `outputs/release_package_audit.{md,csv,json}`")
    a("  - `python scripts/analyze_equivalence_tost.py` -> `outputs/equivalence_tost_summary.{md,csv,json}`")
    a("  - `python scripts/analyze_gate_error_propagation.py` -> `outputs/gate_error_propagation_summary.{md,csv,json}`")
    a("  - `python scripts/analyze_prospective_label_sensitivity.py` -> `outputs/prospective_label_sensitivity_summary.{md,csv,json}`")
    a("  - `python scripts/analyze_external_baselines.py` -> `outputs/external_baselines_summary.{md,csv,json}` (reads the committed NLI score table)")
    a("  - `python scripts/analyze_extraction_phase.py` -> `outputs/extraction_phase_summary.{md,csv,json}`")
    a("  - `python scripts/analyze_premature_sensitivity.py` -> `outputs/premature_sensitivity_summary.{md,csv,json}`")
    a("  - `python scripts/analyze_prospective_mechanism.py` -> `outputs/prospective_mechanism_summary.{md,csv,json}`")
    a("  - `python scripts/analyze_reinstatement_theory.py` -> `outputs/reinstatement_theory_summary.{md,json}`")
    a("  - `python scripts/export_authority_graph.py --check` -> graph exports and data card current")
    a("  - `python scripts/analyze_dispute_clustered.py` -> `outputs/dispute_clustered_summary.{md,csv}`")
    a("  - `python scripts/analyze_support_gate_cv.py` -> `outputs/support_gate_cv_summary.{md,csv}`")
    a("  - `python scripts/analyze_support_gate.py` -> `outputs/support_gate_summary.{md,csv}`")
    a("  - `python scripts/analyze_generalization.py` -> `outputs/generalization_summary.{md,csv}`")
    if has_out:
        a("- Rebuilding the anonymous supplement archive: `experiments/make_supplementary.sh -o <out.zip>` "
          "stages scripts, tests, data, `blind_annotation/`, `human_eval_packet_100/` (blank, key excluded), "
          "the English supplement README, `reproduce_vigil.py`, `DATA_AND_GRAPH_CARD.md`, the two appendix "
          "PDFs (`appendix_slim.pdf` and `appendix_moved/appendix_moved.pdf`) and the stored per-run "
          "predictions and summaries under `outputs/` (staged from this checkout); it scans text files and "
          "xlsx XML parts for identifying strings before writing the zip.")
    else:
        a("- Rebuilding the anonymous supplement archive: `experiments/make_supplementary.sh -o <out.zip>` "
          "stages scripts, tests, data, `blind_annotation/`, `human_eval_packet_100/` (blank, key excluded), the English supplement README, `reproduce_vigil.py`, `DATA_AND_GRAPH_CARD.md`, "
          "the two appendix PDFs (`appendix_slim.pdf` and `appendix_moved/appendix_moved.pdf`) "
          "and `outputs/` only if present (it is empty in this checkout, so the built archive has no "
          "`outputs/` directory); it scans text files and xlsx XML parts for identifying strings before writing the zip.")
    a("")
    a("## 5. Not in this repository, not in the supplement")
    a("")
    a("Two released subgraphs are reproducible: the 49-authority subgraph of the primary 100-pair benchmark "
      "(49 nodes, 9 closing + 3 weakening edges, intervals, query-date states) and the prospective 30-authority "
      "set (100 pairs, 28 disputes, protocol, freeze manifest; its prospective predictions are "
      + ("released under `outputs/prospective/`). The global " if has_out else
         "internal stored outputs and are not in the archive). The global ")
      + "1,812-node/4,760-edge treatment graph is withheld for publication and is not reconstructed or invented here. "
      "The 372 blank shells in `tool/plre_test_shells_372.zip` are not data.")
    a("")
    a("| artifact | status | note |")
    a("|---|---|---|")
    for name, status, note in ABSENT:
        a(f"| {name} | {status} | {note} |")
    a("")
    a("### Withheld artifacts: schema, counts, checksum status and reproduction boundary")
    a("")
    a("| artifact | status | counts / schema | SHA-256 | reproduction boundary |")
    a("|---|---|---|---|---|")
    for d in WITHHELD_DETAILS:
        a(f"| {d['artifact']} | {d['status']} | {d['counts_schema']} | {d['sha256']} | {d['boundary']} |")
    a("")
    a("The paper's artifact-availability table (Appendix `app:availability`) uses the same "
      "partition: supplement / released at publication / lost / never redistributed. Nothing in the "
      "supplement depends on the withheld or lost artifacts.")
    a("")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT_CSV} ({len(rows)} hashed files + {len(ABSENT)} absent items) and {OUT_MD}")


if __name__ == "__main__":
    main()
