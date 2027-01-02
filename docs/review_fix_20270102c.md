# Review fix pass 2027-01-02 (h / R6): edge criticality, four-rung ladder, exposure-constrained F1 envelopes, committed statistics audit, claim-number audit

<!-- at-a-glance -->
> **What this page gives you:** the R6 pass after the R5 gate-exposure audit — three new committed-data scripts/JSONs (closure-graph edge criticality and F1 envelopes, committed statistical precision/multiplicity, claim-number audit), a new appendix subsection (App. P.4), the manifest-row preservation guard for `audit_artifact_availability.py`, and rebuilt `main.pdf`, `appendix_slim.pdf` and anonymous ZIP. No result number changed and no prediction or annotation was created.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Starting `origin/main` | `6322a8d` (R5 pass) | header |
| New R6 analysis 1 | closure-edge criticality + four-rung ladder + exposure-constrained F1 envelopes (`data/closure_edge_criticality.json`) | What changed |
| New R6 analysis 2 | interval families, cluster design effects (ICC 0.343/0.799), sign-flip resolution, Holm/BH multiplicity, label precision (`data/committed_statistics_audit.json`) | What changed |
| New R6 analysis 3 | claim-number audit: 59 checks tying paper/appendix/supplementary numbers to the committed JSONs and manifest (`data/claim_number_audit.json`) | What changed |
| Result numbers changed | ❌ none (prediction-dependent numbers untouched; envelope uses the reported seed-0 confusion as a labelled assumption) | header |
| `reproduce_vigil.py --mode bare` | ✅ **118/118** (88 + 30 committed-data checks) | Verification |
| Tests | ✅ **177 passed · 155 skipped · 0 failed** (repo) · 175 passed · 157 skipped in the extracted ZIP | Verification |
| `--mode full` | ⏸️ not run (needs the 231 `outputs/` files, absent) | Verification |
| `paper/main.pdf` | **9 pp.**, 177,380 B, SHA-256 `4bd3d269174dcc10be133a93e407751505e9be8cf6a08203878b3795daf75001` | Verification |
| `paper/appendix_slim.pdf` | **27 pp.**, 345,324 B, SHA-256 `9d9e7d8e51babb2c615df0d752bef8e696d0df0386564c5079c4dc6ed2e2efad` | Verification |
| `MANIFEST_SHA256.csv` | **547 rows** = 307 committed + 231 `outputs/` reference + 9 absent (non-repo rows byte-preserved) | Verification |

```mermaid
flowchart LR
    A["6322a8d R5 HEAD"] --> B["R6 committed-data scripts<br/>edge criticality · statistics · claim audit"]
    B --> C["Appendix P.4<br/>claim-map row · counts 118/536"]
    C --> D["slim appendix 27 pp.<br/>main 9 pp. (p.7 end)"]
    D --> E["manifest refresh with<br/>outputs/absent row guard"]
    E --> F["anonymous ZIP rebuilt<br/>scan clean"]
    F --> G["bare 118/118<br/>pytest 177 passed"]
```

> [!NOTE]
> The pass reads only committed files (100-pair file, 49-authority subgraph exports, returned non-author score JSON, paper/appendix and supplement docs, manifest); no model call, no new annotation, no stored prediction file, and no reported result number is changed.

---

## What changed

- **Closure-graph edge criticality and exposure-constrained F1 envelopes (R6 analysis 1).** `scripts/analyze_closure_edge_criticality.py` → `data/closure_edge_criticality.json` computes, from the committed 100-pair file and subgraph exports only:
  - the 9 closing edges target 9 distinct authorities, each with exactly one incoming closing edge (0 redundant closing support); all 5 closing source authorities are open at all 26 query dates (0 active reinstatement chains; grounded = interval on 1,274 rows);
  - per-edge closed instances 5/5/1/1/2/1/4/1/1 for E01–E09; single-edge removal reduces the 21 CSL-closed instances by the same counts; 19 of the 20 CSL-closed pairs have one closed passage, `plre_00020` alone has two (E07 rank-1 + E09 rank-3); removing E07 reopens 3 pairs, removing E09 reopens 0, removing E08 un-exposes `d_rawstory` (5→4 disputes); active query dates 26/26, 25/26, 15/26, 8/26;
  - a four-rung ladder adding the intermediate `supersedes + reverses` reading (5 edges, 16/243 instances, 16 pairs 2 YES/14 NO, 3 disputes) between literal (1 edge, 4/4/1) and broad appellate (7, 19/19/4), with CSL (9, 21/20/5); the contested `vacates` step adds 3 instances in 3 new gold-YES pairs and the `not followed` step adds 2 instances (1 new gold-YES pair `plre_00023`, 1 extra in the already-exposed `plre_00020`);
  - **exposure-constrained F1 envelope** conditional on the reported GPT-4o seed-0 no-gate confusion (TP 30, FP 10, FN 0): with y exposed gold-YES and n exposed gold-NO pairs, `F1_min = 2(30−y)/(70+n−y)` and `F1_max = 60/(60+max(0,10−n))`; literal [0.8108, 0.9091], supersedes+reverses [0.6829, 1.0000], broad [0.6329, 1.0000], CSL [0.6154, 1.0000]. Only the literal reading has a non-trivial upper cap; broad/CSL envelopes are vacuous without stored predictions;
  - temporal profile: released closed instances by query date sum to 21 over 11 of 26 dates (max 4 at 2024-09-01 and 2024-12-01), dated export 20 (3 at 2024-12-01, the premature `t_rawstory_2024b` instance); CSL exposure is gold-balanced (6/20 vs 24/80, difference 0.0, Fisher p = 1.00).
- **Committed statistical precision and multiplicity (R6 analysis 2).** `scripts/analyze_committed_statistics.py` → `data/committed_statistics_audit.json`:
  - Clopper-Pearson and Jeffreys intervals beside the reported Wilson intervals (e.g., 21/243: Wilson [5.7, 12.8]%, CP [5.4, 12.9]%, Jeffreys [5.6, 12.7]%; 20/100: [13.3, 28.9] vs [12.7, 29.2] vs [13.1, 28.6]%; 5/27: [8.2, 36.7] vs [6.3, 38.1] vs [7.4, 35.9]%; 5/21: [10.6, 45.1] vs [8.2, 47.2] vs [9.7, 44.6]%);
  - dispute-cluster design effects (27 clusters, sizes 1–11, mean 3.70, k0 = 3.63): binary ANOVA ICC 0.343 for gold-YES and 0.799 for CSL exposure; design effects 1.90 / 3.10; effective n 52.6 / 32.3 of 100 pairs;
  - exact sign-flip resolution table for D = 1..12 (floor 2^(1−D)); alpha = 0.05 needs D ≥ 6 (0.03125 at D=6), a Bonferroni 0.01 threshold over five tests needs D ≥ 8 (0.007812);
  - post hoc multiplicity sensitivity for the five cluster-level sign-flip p-values printed in §5.2 (0.055, 0.094, 0.277, 0.375, 0.688): null uncorrected; Holm adjusted p (0.275, 0.376, 0.831, 0.831, 0.831) and BH q (0.235, 0.235, 0.462, 0.469, 0.688) all ≥ 0.05; the pair-level McNemar p = 0.004 entries are descriptive and excluded from the confirmatory family;
  - label-agreement precision: accuracy 71/100 CP [0.6107, 0.7964], PABAK 0.420 exact [0.2214, 0.5928], High vs Medium accuracy 23/24 vs 48/76 (Fisher p = 0.0016).
- **Claim-number audit (R6 analysis 3).** `scripts/audit_claim_numbers.py` → `data/claim_number_audit.json`: 59 checks whose needles are constructed from the committed audit JSONs and the manifest, then matched against the paper sections (`005-abstract` … `110-appendix`) and the supplementary docs; also checks manifest row counts quoted in `SUPPLEMENTARY_CONTENTS.md`, `SUPPLEMENTARY_README_EN.md` and `ARTIFACT_AVAILABILITY.md` (307 committed + 231 outputs + 9 absent = 547 rows). In the extracted archive (no paper `.tex`) the audit runs the supplementary-doc/manifest subset only. `reproduce_vigil.py` also has a final doc-count consistency check that all current bare/full check-count statements equal the actual script count (118/118; 536 = 506 + 30).
- **Paper main text and appendices.** `paper/110-appendix.tex`: new App. P.4 subsection “Closure-Graph Edge Criticality and Exposure-Constrained F1 Envelopes” (three paragraphs + cluster-design/multiplicity paragraph), new row in the Claim–Evidence–Verification Summary (re-derivable: yes), check counts updated (103→118 bare; 521→536 full = 506 + 30 committed; fifteen→thirty committed-data; refs to `app:criticality`); `paper/040-dataset.tex` bare count 103→118. No prediction-dependent number changed. `paper/110-appendix-slim.tex` regenerated; `paper/appendix_slim.pdf` 27 pp.
- **W7 manifest guard.** `scripts/audit_artifact_availability.py` now preserves existing non-repo rows of `MANIFEST_SHA256.csv` byte-for-byte when `outputs/` is absent (231 outputs rows + 9 absent rows), and gained `--csv-only` so the hand-maintained `ARTIFACT_AVAILABILITY.md` prose is not overwritten. New `tests/test_artifact_availability_guard.py` (2 tests) locks the 231 + 9 row preservation.
- **Code and tests.** New `scripts/analyze_closure_edge_criticality.py`, `scripts/analyze_committed_statistics.py`, `scripts/audit_claim_numbers.py`; new `data/closure_edge_criticality.json`, `data/committed_statistics_audit.json`, `data/claim_number_audit.json`; new tests `tests/test_closure_edge_criticality.py` (6), `tests/test_committed_statistics_audit.py` (6), `tests/test_claim_number_audit.py` (2), `tests/test_artifact_availability_guard.py` (2); `reproduce_vigil.py` gained `closure_edge_criticality_checks` (6), `committed_statistics_checks` (6), `claim_number_audit_checks` (2) and the final doc-count consistency check (1) = 15 new bare checks (103→118).
- **Docs**: `README.md`, `docs/README.md`, `experiments/SUPPLEMENTARY_CONTENTS.md`, `experiments/SUPPLEMENTARY_README_EN.md`, `experiments/plre_reexperiment/README.md`, `ARTIFACT_AVAILABILITY.md` updated; this record added.

## Not changed / limits

- No prediction-dependent number, label, citation or annotation was edited; `--mode full` (536 checks) cannot run on this snapshot because the 231 `outputs/` files are not included (as disclosed in paper §4.3).
- The exposure-constrained envelope is conditional on the reported seed-0 confusion (TP 30, FP 10, FN 0) and is a design statement, not an outcome; the broad/CSL envelopes are vacuous (F1_max = 1.0000) by design.
- The five §5.2 p-values in the multiplicity sensitivity are quoted from the paper as printed (they derive from the stored outputs); they are not re-derived here. No new annotation, expert judgement or model call was made.
- `paper/appendix_moved/appendix_moved.pdf` is unchanged (36 pp., 401,610 B, SHA-256 `a3db798ed4036e5111d797f5bdbbd62075e1f1f94be2981c6fc58f8e923e092a`).
- `experiments/dist/supplementary_anonymous.zip` was rebuilt from this snapshot (no `outputs/`), with the `ANON_PATTERNS` scan clean; exact bytes and SHA-256 are in the commit message and the task report.

## Verification

- `python reproduce_vigil.py --mode bare`: **118/118 checks passed** (manifest committed rows, new R6 checks, closure/gate-exposure audits, data/graph/unit checks, doc-count consistency).
- `python -m pytest -q tests`: **177 passed, 155 skipped, 0 failed** in the repository checkout; inside the extracted anonymous archive **175 passed, 157 skipped, 0 failed**.
- `paper/main.pdf` rebuilt with Tectonic 0.15.0 (double rebuild byte-identical): 9 pp., 177,380 B, SHA-256 `4bd3d269174dcc10be133a93e407751505e9be8cf6a08203878b3795daf75001`; body + Limitations end p. 7 (line 666), Ethical Statement p. 7, Use of AI p. 8, References pp. 8–9; 0 overfull, 0 `??`, 0 undefined; pdflatex cross-build (TinyTeX 1.40.29) 9 pp., same section pages, 0 overfull, 0 undefined.
- `paper/appendix_slim.pdf` rebuilt: 27 pp., 345,324 B, SHA-256 `9d9e7d8e51babb2c615df0d752bef8e696d0df0386564c5079c4dc6ed2e2efad`, 0 overfull, 0 `??`; `python3 paper/make_slim_appendix.py --check` PASS.
- `MANIFEST_SHA256.csv`: 547 rows = 307 committed (all verified) + 231 `outputs/` (reference only, byte-preserved) + 9 absent (byte-preserved).
- `--mode full`: not run (requires `outputs/`, absent). `python reproduce_vigil.py --mode full` exits 2 on this snapshot by design.
