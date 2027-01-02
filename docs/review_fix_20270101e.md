# VIGIL — 2027-01-01e pass (Round 4: committed-data diagnostics, closure-reading ladder table, clarity trims; IJCAI 9-page submission)

<!-- at-a-glance -->
> **What this page gives you:** the 2027-01-01e pass (Round 4) — committed-data diagnostics, the new closure-reading ladder (Table 2), a prediction-free literal bound, agreement diagnostics and power scaling, one factual fix, and why `--mode full` could not be re-run in this pass.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Base | Round 3 final `cd51660` (9 pp.) | header |
| `outputs/` on disk | ❌ not present → `--mode full` not re-run, ZIP not rebuilt | Constraint |
| Change areas | 9 | What changed |
| New checks | 7 (bare 88 → **95**) | What changed, Verification |
| Tests | ✅ 154 passed · 155 skipped (bare clone) | Verification |
| Literal-reading F1 bound | ≤ **0.909** (+0.052, below the 9–18-point MDE) | What changed |
| Factual fix | broad appellate reading: "8 edges" → **7** edges | What changed |
| `paper/main.pdf` / `appendix_slim.pdf` | 9 pp. / 26 pp. | Verification |

**Closure-reading ladder** (new Table 2; What changed):

| Reading | Closing edges | Closed instances (of 243) | Closed pairs (of 100) | Matched-gate F1 | Δ vs no gate |
|---|---:|---:|---:|---:|---:|
| literal Eq. (1) | 1 | 4 | 4 | 0.857 | 0.000 |
| broad appellate | 7 | 19 | 19 | 0.870 | +0.013 |
| CSL | 9 | 21 | 20 | 0.853 | −0.004 |

```mermaid
xychart-beta
    title "Closed passage instances by reading (of 243)"
    x-axis [ "literal", "broad appellate", "CSL" ]
    y-axis "Instances" 0 --> 25
    bar [4, 19, 21]
```

**Agreement of the single non-author return** (Limitations; App. S.1):

```mermaid
xychart-beta
    title "Prevalence-aware agreement"
    x-axis [ "PABAK all", "AC1 all", "PABAK High", "AC1 High", "PABAK Medium", "AC1 Medium" ]
    y-axis "Value" 0 --> 1
    bar [0.420, 0.503, 0.917, 0.920, 0.263, 0.398]
```

> [!WARNING]
> The 231 stored predictions live only in the pass-c archive and were not on disk; no prediction-dependent number was recomputed or changed here.

---

Source: Round 3 final `cd51660` (`paper/main.pdf` 9 pp., SHA-256 `99b3af9ec2d886855f08d160ffbd0a255ee5ea7ccb8578cec02749083b57da6f`),
rebuilt from `paper/run.sh` (Tectonic 0.15.0) at the start of this pass and reproduced byte-identically.
Ethics: no number, label, citation, prediction or expert judgement was invented or altered; no model call,
no new annotation. Every new number below is a deterministic function of committed files.

## Constraint of this pass (stated honestly)

The stored per-run predictions (`experiments/plre_reexperiment/outputs/`, 231 files) are **not tracked in git**;
they exist only inside the anonymous supplementary archive built in pass c (459-file ZIP). That tree was **not
present on disk** in the environment of this pass (repository checkout, every scratch clone, `downloads/` and the
mail attachments were checked; `experiments/dist/` holds only the older 226-file pass-b archive). Therefore:

- `reproduce_vigil.py --mode full` (506 checks) could **not** be re-executed in this pass, and the anonymous
  supplementary ZIP was **not rebuilt** (rebuilding without `outputs/` would silently drop the 231 released
  prediction files and regress pass c's reproducibility gain).
- No prediction-dependent number was recomputed or changed. The matched-prompt F1 values quoted in the new
  Table 2 (0.857 / 0.870 / 0.853) are the pass-c released-prediction values already reported in §4.3 and App. P.2.
- The seven new checks added to `reproduce_vigil.py` read committed files only and run in both modes; they were
  verified in `--mode bare` (95/95). With `outputs/` present the script's check list is 513 long (506 + 7).

## What changed

| Item | What changed |
|---|---|
| **New Table 2 — closure-reading ladder** (`050-experiments.tex`) | One scannable matrix for the three readings: closing edges 1 / 7 / 9; closed passage instances 4/243 / 19/243 / 21/243 with Wilson 95% CIs [0.6, 4.2] / [5.1, 11.9] / [5.7, 12.9]%; closed pairs 4 / 19 / 20 of 100; matched-prompt gate F1 0.857 [0.845, 0.857] / 0.870 [0.857, 0.870] / 0.853; Δ vs. no gate (0.857) 0.000 / +0.013 / −0.004; contested 5/21 = 23.8% [10.6, 45.1]%. Edge counts, closed-instance/pair counts, Wilson CIs, contested share: new committed-data computation (`scripts/analyze_closure_readings_audit.py` → `data/closure_readings_audit.json`). F1 column: released-prediction values already in §4.3 / App. P.2. |
| **Prediction-free literal bound** (§2) | Under the literal Eq. (1) reading only 4 of 100 pair inputs change at all (all gold-NO): even if a gate repaired all four false positives, the seed-0 no-gate F1 (0.857; TP 30, FP 10) rises to at most 0.909 (+0.052, below the 9–18-point MDE), and the released predictions show it repairs none. F1 is confined to [0.8108, 0.9091]. |
| **Abstract + Figure 1 notes** | Abstract adds the reclassification result (literal 4/21, broad 19/21; matched-prompt gate F1 0.857 / 0.870 vs. 0.857 without a gate). Figure 1 adds two note lines (reclassified closure, matched: 0.857 literal, 0.870 broad) so the first page carries all three readings. |
| **Agreement diagnostics** (Limitations; App. S.1) | Prevalence- and bias-aware agreement of the single non-author return: PABAK 0.420, Gwet's AC1 0.503, prevalence index 0.41, bias index 0.01, discordant cells 14 vs. 15 (exact McNemar p = 1.000); High PABAK 0.917 / AC1 0.920; Medium 0.263 / 0.398 (14 vs. 14, p = 1.000). The low κ is not a directional artefact (discordant cells 14 vs. 15, exact McNemar p = 1.000), and chance-corrected agreement stays at best moderate after prevalence adjustment (PABAK 0.42; Gwet AC1 0.50; Medium 0.263 / 0.398). |
| **Power scaling and "what would change the conclusion"** (Limitations) | Halving the MDE needs roughly 4× the disputes (≈108) and pairs (≈400); the conclusion changes only with new data: independent multi-expert labels, a larger benchmark, expert re-adjudication of the contested closures, or an extractor keeping false closures at or below 0.050 (where even the announced prompt crosses no gate). |
| **Positioning sentence** (§6) | "We are not aware of a prior audit of a query-date validity gate against a curated closure layer with a prompt-matched control and a pre-registered replication; it is negative, and its label bound is part of the result." |
| **Factual fix** | The appendix (App. P.2) and the docstring of `analyze_closure_reach_sensitivity.py` called the broad appellate reading "8 edges"; the committed edge table has **7** closing edges under that reading (1 Supersedes + 4 Reverses + 2 Vacates = 19 instances in 19 pairs). Fixed to 7 edges in `110-appendix.tex` (slim regenerated) and the script docstring. No number in any table changed. |
| **Density / clarity trims** (W6) | Table 1 caption shortened (the literal/broad text moved into Table 2); §4.2 label-flip sentence and §1 bullet 3 de-duplicated; §5.1/§5.2/§5.3/§6/§7/§8 and §4.1–§4.3 word-trims; no result number removed. |
| **Verification code** | New `scripts/analyze_closure_readings_audit.py` (offline, committed-data only), `data/closure_readings_audit.json`, `tests/test_closure_readings_audit.py` (4 tests), and `reproduce_vigil.py::closure_readings_audit_checks` (7 checks, both modes; bare 88 → 95). |

## What was NOT changed

- No prediction-dependent number, CI, p-value, label, citation or appended table number was changed.
  `paper/main.pdf` still has 9 pages; Table 1 = controlled benchmark, Table 2 = closure-reading ladder (new),
  Table 3 = closest systems.
- The 231 `outputs/` rows and 9 absent rows of `MANIFEST_SHA256.csv` are preserved byte-for-byte; only the
  committed-file rows were refreshed and the 4 new committed files were added (script, test, audit JSON, this doc).
- `paper/appendix_moved/appendix_moved.pdf` unchanged (36 pp., SHA-256 `fc1794272e1f1379a8122d279853d7738df3f826f25cb7e7cd56ecfcdb7b209f`).
- ChairingTool `#679` was not touched; no e-mail was sent.

## Verification record (2027-01-01, Tectonic 0.15.0, `SOURCE_DATE_EPOCH=1798588800`)

- `paper/main.pdf`: 9 pp., 176,689 bytes, SHA-256 `e339f18afd83413d6a0cc98fba01ad3523df5de675fd9b7df0d7c87b580a906b`;
  rebuild byte-identical; body + Limitations end p. 7 (line 663), Ethical Statement line 664 on p. 7 (continues
  p. 8 after Table 3), Use of AI p. 8 (line 704), References p. 8–9 (line 725 → 865); 0 overfull, 0 `??`,
  undefined references 0; `/TemplateVersion (IJCAI.2027.1)`; empty Title/Author; CreationDate `D:20261230000000-00'00'`.
- pdflatex cross-build (TinyTeX 1.40.29, `times`): 9 pp., Limitations/Ethics p. 7, Use of AI/References p. 8,
  0 overfull, 0 undefined.
- `paper/appendix_slim.pdf`: 26 pp., 329,149 bytes, SHA-256 `b9fdd8d7d3c23bdeee89565ac859b7ccd764ede5ecfb41aa944a152f302c61c2`
  (rebuild byte-identical; `python3 paper/make_slim_appendix.py --check` PASS; 0 `??`).
- `reproduce_vigil.py --mode bare`: 95/95 checks; `pytest -q tests`: 154 passed, 155 skipped (bare clone).
- Anonymity: PDF text scan 0 hits for identifying strings; ZIP not rebuilt (see above).
