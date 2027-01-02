# Review fix pass 2027-01-02 (g / R5): manifest refresh + gate-exposure audit

<!-- at-a-glance -->
> **What this page gives you:** the R5 pass after the `713d4cf` docs-visualization commit — the stale-hash manifest regression it left at HEAD is repaired, a committed-data gate-exposure audit is added (Table 2 columns, App. P.3, JSON, tests, 8 new `--mode bare` checks), and the main PDF, slim appendix and anonymous ZIP are rebuilt. No result number changed.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Starting `origin/main` | `713d4cf` (docs at-a-glance commit) | header |
| Regression found at HEAD | `--mode bare` **94/96 (2 FAILED)**, `pytest` **1 failed** — 10 `docs/*.md` manifest rows stale, `docs/README.md` not listed | What changed |
| New analysis | gate exposure from committed files only (pairs/disputes a gate can touch; sign-flip floor 2^(1−D)) | What changed |
| Result numbers changed | ❌ none (prediction-dependent numbers untouched) | header |
| `reproduce_vigil.py --mode bare` | ✅ **103/103** (88 + 15 committed-data checks) | Verification |
| Tests | ✅ **161 passed · 155 skipped · 0 failed** (repo) · 160 / 156 in the extracted ZIP | Verification |
| `--mode full` | ⏸️ not run (needs the 231 `outputs/` files, absent) | Verification |
| `paper/main.pdf` | **9 pp.**, 177,374 B, SHA-256 `e4421cdb792dc1a465026d415c218963360eff05979e418e71a730bb3df560da` | Verification |
| `paper/appendix_slim.pdf` | **26 pp.**, 335,301 B, SHA-256 `38eb5ac6c6c63e74bcf3689005a01ce16ddb015f191409a15b1ec0b10c7da8e1` | Verification |
| `MANIFEST_SHA256.csv` | **536 rows** = 296 committed + 231 `outputs/` reference + 9 absent | Verification |

```mermaid
flowchart LR
    A["713d4cf HEAD<br/>docs at-a-glance edit"] --> B["bare 94/96<br/>10 stale docs hashes"]
    B --> C["refresh committed manifest rows<br/>+ add docs/README.md"]
    C --> D["gate-exposure audit<br/>script · JSON · tests · 8 checks"]
    D --> E["main 9 pp. · slim 26 pp.<br/>rebuild + pdflatex cross-check"]
    E --> F["anonymous ZIP rebuilt<br/>scan clean"]
    F --> G["bare 103/103<br/>pytest 161 passed"]
```

> [!NOTE]
> The pass reads only committed files (`plre_test_100.confirmed.jsonl`, `authority_graph_edges.csv`); no prediction file, model call, or new annotation is used, and no reported result number is changed.

---

## What changed

- **Manifest regression at `713d4cf` (P0).** The docs-visualization commit prepended at-a-glance blocks to ten `docs/*.md` files and added `docs/README.md` without refreshing `MANIFEST_SHA256.csv`. At HEAD, `reproduce_vigil.py --mode bare` reported `committed 281/291 ok; mismatches 10` (94/96, 2 FAILED) and `pytest` failed `test_bare_mode_passes_without_touching_outputs`. Committed manifest rows were refreshed for every changed file and `docs/README.md` plus the new R5 files were added; the 231 `outputs/` rows and 9 absent rows are preserved unchanged (external-verification reference only).
- **New committed-data gate-exposure audit.** `scripts/analyze_gate_exposure.py` → `data/gate_exposure_audit.json` computes, from the committed 100-pair file and closing-edge table only:
  - exposed pairs per closure reading (literal 4 / broad 19 / CSL 20 of 100) with gold split (4 NO–0 YES / 14–5 / 14–6), exposed dispute clusters (1 / 4 / 5 of 27), and nested exposure sets;
  - CSL details: the 20 CSL-closed pairs are exactly the 20 pairs flagged `is_stale_distractor`; 20 of 21 closed instances are rank-1 (one rank-3, post-query `t_rawstory_2024b` in `plre_00020`); closed and post-query instances share no pair (0/100); every exposed gold-YES pair (6) drops 1 of 3 passages and keeps an open passage;
  - shares with Wilson 95% CIs and dispute-cluster bootstrap 95% CIs (27 disputes resampled with replacement, 10,000 resamples, seed 20270102): CSL instances 21/243 = 8.6% [5.7, 12.8]% / cluster [1.6, 16.0]%; pairs 20/100 = 20.0% [13.3, 28.9]% / cluster [3.5, 39.8]%; dispute exposure 5/27 = 18.5% [8.2, 36.7]%;
  - resolution floor: a matched gate changes only exposed clusters, so the exact two-sided dispute-level sign-flip test over D informative clusters has smallest attainable p = 2^(1−D): 1.0 / 0.125 / 0.0625 at D = 1 / 4 / 5; at D=5 the test cannot reach α=0.05 whatever the effect.
- **Paper main text** (`paper/050-experiments.tex`, `040-dataset.tex`, `090-limitations.tex`, `005-abstract.tex`, `010-introduction.tex`, `100-conclusion.tex`): Table 2 gains `Pairs N/Y` and `Disp.` columns (and the CSL Wilson upper bound is corrected from 12.9 to 12.8%, exact 12.849%); §5.1 states that the dispute-level sign-flip test is on accuracy (net discordant count), not ΔF1; Limitations adds the exposure sentence and D=5 floor (App. P); small trims kept the body at p.7 and the PDF at 9 pp.
- **Appendices** (`paper/110-appendix.tex`, `paper/appendix_moved/guide.tex`, regenerated `110-appendix-slim.tex`): new App. P.3 “Gate Exposure and Dispute-Level Resolution (Committed-Data Audit)” with the numbers above; new row in the Claim–Evidence–Verification Summary (re-derivable: yes); check-count wording updated (103/103 bare; 521 full = 506 + 15).
- **Code and tests**: `scripts/analyze_gate_exposure.py`, `data/gate_exposure_audit.json`, `tests/test_gate_exposure_audit.py` (7 tests), `gate_exposure_audit_checks()` in `reproduce_vigil.py` (8 checks, both modes).
- **Docs**: `README.md`, `experiments/SUPPLEMENTARY_README_EN.md`, `experiments/SUPPLEMENTARY_CONTENTS.md`, `experiments/plre_reexperiment/README.md`, `ARTIFACT_AVAILABILITY.md`, `docs/README.md` updated; this record added.

## Not changed / limits

- No prediction-dependent number, label, citation or annotation was edited; `--mode full` (521 checks) cannot run on this snapshot because the 231 `outputs/` files are not included (as disclosed in paper §4.3).
- `paper/appendix_moved/appendix_moved.pdf` is unchanged (36 pp., 401,610 B, SHA-256 `a3db798ed4036e5111d797f5bdbbd62075e1f1f94be2981c6fc58f8e923e092a`).
- `experiments/dist/supplementary_anonymous.zip` was rebuilt from this snapshot (no `outputs/`), with the `ANON_PATTERNS` scan clean; exact bytes and SHA-256 are in the commit message and the task report.

## Verification

- `python reproduce_vigil.py --mode bare`: **103/103 checks passed** (manifest committed rows, 8 new `gate_exposure_audit` checks, closure-reading and data/graph/unit checks).
- `python -m pytest -q tests`: **161 passed, 155 skipped, 0 failed** in the repository checkout; inside the extracted anonymous archive **160 passed, 156 skipped, 0 failed**.
- `paper/main.pdf` rebuilt with Tectonic 0.15.0 (`run.sh`, `SOURCE_DATE_EPOCH=1798588800`): 9 pp., 177,374 B, SHA-256 `e4421cdb…f560da` (double rebuild byte-identical); body + Limitations end p. 7, Ethical Statement p. 7, Use of AI p. 8, References pp. 8–9; 0 overfull, 0 `??`, 0 undefined; pdflatex cross-build (TinyTeX 1.40.29) 9 pp., same section pages, 0 overfull, 0 `??`.
- `paper/appendix_slim.pdf` rebuilt: 26 pp., 335,301 B, SHA-256 `38eb5ac6…7da8e1`, 0 `??`; `python3 paper/make_slim_appendix.py --check` PASS.
- `MANIFEST_SHA256.csv`: 536 rows = 296 committed (all verified) + 231 `outputs/` (reference only) + 9 absent.
- `--mode full`: not run (requires `outputs/`, absent). `python reproduce_vigil.py --mode full` exits 2 on this snapshot by design.
