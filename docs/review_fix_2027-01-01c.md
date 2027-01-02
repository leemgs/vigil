# VIGIL — 2027-01-01c pass (baseline audit 5c62915 → released per-run predictions + reach-only closure recomputation)

<!-- at-a-glance -->
> **What this page gives you:** the 2027-01-01c pass — the stored per-run predictions restored to the release, the new reach-only closure recomputation, the text and package updates that followed, provenance of the restored files, and verification.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Baseline audit | strict IJCAI audit of `5c62915` (9-page PDF) | header |
| Items fixed | 🔧 **5** (P0-1, P1-1, P0-2, P0-3, P1-2) | What changed |
| Restored `outputs/` | **231** files (9.5 MB) | P0-1 |
| `reproduce_vigil.py --mode full` | ✅ **506/506** (no model call, no API key) | P0-1 |
| `--mode bare` (without `outputs/`) | ✅ 88/88 | P0-1 |
| Manifest | 514 hashed files (283 committed + 231 `outputs/`) + 9 absent | P0-1 |
| Tests | ✅ 303 passed · 2 skipped (with `outputs/`); 150 / 155 (without) | P0-1 |
| `paper/main.pdf` / `appendix_slim.pdf` | 9 pp. / **26 pp.** (new App. P.2) | Verification |

**Matched-prompt gate F1 under three closure readings** (GPT-4o seed 0, 100 pairs; P1-1):

```mermaid
xychart-beta
    title "Matched-prompt gate F1 by closure reading"
    x-axis [ "literal Eq. 1 (4/243)", "broad appellate (19/243)", "CSL as shipped" ]
    y-axis "F1" 0.80 --> 0.90
    bar [0.8571, 0.8696, 0.8529]
```

*No-gate reference F1: 0.8571 (same section).*

```mermaid
flowchart LR
    O["Stored outputs/<br/>231 files"] --> C{"Cell-for-cell match<br/>with Table 1?"}
    C -- yes --> F["reproduce_vigil --mode full<br/>506/506"]
    F --> Z["Anonymous ZIP rebuilt<br/>0 scan hits"]
    O --> R["Reach-only recomputation<br/>literal and broad readings"]
```

> [!NOTE]
> The recomputation is reach-only and matched-prompt only; announced-prompt runs exist only for the CSL closure. The CSL remains a curated status layer, not a formal-supersession ground truth.

---

Source: strict IJCAI 2027 Main Track audit of commit `5c6291594a6886856a9f0aa30c46cb7e7a71eb97`
(9-page PDF, SHA-256 `de2eb8a4c3543d9669aaee4bc9a2debc550ee2edbf1e7a241423e9cd19cdd4e4`).
Ethics rule: no number, label, prediction, citation or expert judgement was invented. Every new
number is a deterministic function of the released 100-pair file, the 49-authority closing-edge
table and the authors' stored prediction files that were already part of the internal research
record (they were shipped in the earlier anonymous supplement and reproduce Table 1 exactly).

## What changed

| Item | Status | What changed / evidence |
|---|---|---|
| P0-1. Per-run prediction files were absent from the release, so prediction-dependent numbers could not be re-derived from the archive (Reproducibility: CREDIBLE, not CONVINCING) | **Fixed** | The internal stored `outputs/` tree (231 files, 9.5 MB: GPT-4o seeds 0–1, prompt-matched gate, cross-model, five-seed open-weight, prospective, extracted-status, W2 v2 and W5 factorial runs plus every aggregate summary) was restored to `experiments/plre_reexperiment/outputs/` and is now staged into the anonymous supplement by `experiments/make_supplementary.sh`. With it, `python reproduce_vigil.py --mode full` recomputes and asserts every prediction-dependent number offline: **506/506 checks passed** (no model call, no API key). The CSL reading of the stored runs reproduces Table 1 exactly (VIGIL Full 0.806, gate only 0.896, matched 0.853, no gate 0.857, date filter 0.870). `MANIFEST_SHA256.csv` regenerated: 514 hashed files (283 committed + 231 `outputs/`) + 9 absent items; `--mode bare` on a clone without `outputs/` still passes **88/88**. `pytest -q tests`: **303 passed, 2 skipped** with `outputs/`; **150 passed, 155 skipped** without. |
| P1-1. §2/§4.3/Limitations said gate F1 under the literal Eq. (1) and broad appellate closure readings "cannot be recomputed" | **Fixed (new, real recomputation)** | New script `scripts/analyze_closure_reach_sensitivity.py` (+ `tests/test_closure_reach_sensitivity.py`) composes the matched-prompt gate from the released predictions: a pair whose reading-specific drop set equals the stored matched drop set uses the stored matched label (same prompt); a pair that drops nothing uses the stored no-gate label (same prompt; the two stored runs agree 80/80 such pairs); only `plre_00020` has no stored input for its exact drop set (two CSL-closed passages, one closed under either reading), so its two answers bound the reading's F1. Results (GPT-4o seed 0, 100 pairs): **literal Eq. (1) closure (4/243 instances, 4 gold-NO pairs) F1 0.8571 [0.8451, 0.8571], no decision change vs. no gate (0.8571); broad appellate closure (19/243 instances, 19 pairs) F1 0.8696 [0.8571, 0.8696], one false positive removed (`plre_00017`)**; CSL reading = stored matched run, 0 disagreements (`0.8529`). Announced-prompt runs exist only for the CSL closure. Text updated in §2, §4.3, Table 1 caption, Limitations and new Appendix P.2 (`app:closure_reach`). |
| P0-2. Paper/appendix/docs described the archive as containing no `outputs/` | **Fixed** | Body: `020-problem.tex`, `040-dataset.tex` (§4.3 + audit matrix), `050-experiments.tex` (Table 1 caption), `090-limitations.tex`. Appendix: `110-appendix.tex` (claim–evidence table cells `tables only` → `yes`; definition paragraph; availability section; Tables availability/repro-scope/package; 12 in-text statements) and regenerated `110-appendix-slim.tex`; `appendix_moved/` (`S1`, `S2`, `appendix_moved.tex`, `guide.tex`, `ijcai_trimmed_from_main.tex` audit-matrix row). Docs: `README.md`, `experiments/SUPPLEMENTARY_README_EN.md`, `ARTIFACT_AVAILABILITY.md` (regenerated), `DATA_AND_GRAPH_CARD.md` (regenerated), `reproduce_vigil.py` help, `audit_release_package.py` inventory (predictions row → `packaged-archive`/`released-archive`) and `audit_artifact_availability.py` prose. |
| P0-3. Page budget after the text edits (10 pages on first rebuild with Tectonic) | **Fixed** | Prose compressed without dropping any number (release sentence and the two label-disclosure sentences in §4.2/§4.3, Table 1 caption tail); `paper/main.pdf` is **9 pages** again (body + Limitations end p. 7, Ethical Statement p. 7–8, Use of AI p. 8, References p. 8–9), 0 overfull, 0 `??`. |
| P1-2. Package manifest / reproducibility audit described predictions as absent | **Fixed** | `scripts/audit_release_package.py` inventory row for per-instance predictions is now `packaged-archive` / `released-archive`; `reproduce_vigil.py` asserts that the inventory contains exactly one `packaged-archive` row (new check), `absent` stays 6 (spans, global graph, P2 raw records, VIGIL-Dataset, 372-pair file, independent labels). Regenerated `outputs/release_package_audit.*`. |

## Isolated outputs restored (provenance)

- Source: the internal stored `outputs/` tree kept in the authors' working copies of the repository
  (byte-identical in two independent copies; comparison done before restoring).
- Authenticity check: the restored seed-0 prediction files reproduce Table 1 cell-for-cell
  (P/R/F1, YES counts, TP/FP) and the 66-run counts reported in the appendix; `reproduce_vigil.py
  --mode full` passes 506/506 on them, including the CourtListener, extracted-status, W5/W2 and
  prospective checks. No file was edited.
- Anonymity: the documented `ANON_PATTERNS` scan of the rebuilt ZIP (now including `outputs/`)
  reports 0 hits; the single PNG under `outputs/extracted_status/openweight/` was checked for
  metadata separately.

## What was NOT changed (and why)

- Independent blind legal-expert labels/IAA (W2), P2-quality end-to-end extractor (W5), more
  disputes/seeds (W6), the lost 372-pair file, withheld gold spans/global graph/VIGIL-Dataset/P2
  citator content: these need new human data, new model runs or non-redistributable sources; no
  number was invented.
- The CSL remains a curated benchmark-specific status layer, not a formal-supersession ground
  truth; the new recomputation is reach-only and matched-prompt only (announced-prompt runs exist
  only for the CSL closure), and it is labelled as such.
- ChairingTool submission `#679` was not touched (author-side re-upload).

## Verification record (2027-01-01, Tectonic 0.15.0, `SOURCE_DATE_EPOCH=1798588800`)

- `paper/main.pdf`: 9 pp., SHA-256 in the commit message; body ends p. 7; 0 overfull, 0 `??`/undefined;
  `/TemplateVersion (IJCAI.2027.1)`; empty Title/Author; fixed CreationDate.
- `paper/appendix_slim.pdf`: 26 pp. (new Appendix P.2 added); 0 overfull, 0 `??`.
- `paper/appendix_moved/appendix_moved.pdf`: 36 pp.; 0 overfull, 0 `??`; tables 118–123 unchanged,
  no table number shared with the slim PDF.
- `python3 paper/make_slim_appendix.py --check`: PASS; `python3 scripts/export_authority_graph.py --check`: OK.
- `python3 reproduce_vigil.py --mode full`: 506/506 (with `outputs/`); `--mode bare`: 88/88.
- `python3 -m pytest -q tests`: 303 passed, 2 skipped (with `outputs/`); 150 passed, 155 skipped (without).
- `experiments/dist/supplementary_anonymous.zip` rebuilt with the documented `ANON_PATTERNS`
  command; exact byte size / SHA-256 in the task report and commit message.
