# Review fix pass 2027-01-02 (i / R7): closure-design space, fault tolerance, aggregation stress tests, decision-theoretic risk envelopes

<!-- at-a-glance -->
> **What this page gives you:** the R7 pass after the R6 committed-data audits — two new committed-data analyses (the full 512-subset closure design space with fault tolerance and aggregation stress tests; exact sign-flip power, adversarial label-flip envelopes and cost-asymmetric decision-risk envelopes), a new appendix subsection (App. P.5), a refreshed claim-number audit (87 checks), and rebuilt `main.pdf` (only the check count changed), `appendix_slim.pdf` and anonymous ZIP. No result number changed and no prediction or annotation was created.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Starting `origin/main` | `9e3688d` (R6 pass) | header |
| New R7 analysis 1 | full design space over all 512 closing-edge subsets, Pareto gold-safe set, min-cuts, minimal-redundancy augmentation, aggregation stress tests (`data/closure_design_space.json`) | What changed |
| New R7 analysis 2 | exact sign-flip critical counts and power, adversarial label-flip envelopes, cluster-correlated label error, decision-risk break-even ratio (`data/decision_risk_audit.json`) | What changed |
| Claim-number audit | 59 → **87 checks**, all passing (28 new R7 needles) | Verification |
| Result numbers changed | ❌ none (prediction-dependent numbers untouched; Table 1 confusions quoted as conditional anchors) | header |
| `reproduce_vigil.py --mode bare` | ✅ **134/134** (88 + 46 committed-data checks) | Verification |
| Tests | ✅ **191 passed · 155 skipped · 0 failed** (repo) · 189 passed · 157 skipped in the extracted ZIP | Verification |
| `--mode full` | ⏸️ not run (needs the 231 `outputs/` files, absent) | Verification |
| `paper/main.pdf` | **9 pp.**, 177,373 B, SHA-256 `f380be5cb6ce23ad6e9ab3110f00d4952a52f8f2d3633c923e53b059b14b1a96` | Verification |
| `paper/appendix_slim.pdf` | **29 pp.**, 361,320 B, SHA-256 `907aa6f27a6c7ac3ffc0475b0465197a6bc48c5e65fc461b90d02926d72004a1` | Verification |
| `MANIFEST_SHA256.csv` | **554 rows** = 314 committed + 231 `outputs/` reference + 9 absent (non-repo rows byte-preserved) | Verification |

```mermaid
flowchart LR
    A["9e3688d R6 HEAD"] --> B["R7 committed-data scripts<br/>design space · fault tolerance · decision risk"]
    B --> C["Appendix P.5<br/>claim-map row · counts 134/552"]
    C --> D["slim appendix 29 pp.<br/>main 9 pp. (p.7 end, only check count changed)"]
    D --> E["manifest refresh 554 = 314 + 231 + 9<br/>outputs/absent rows preserved"]
    E --> F["anonymous ZIP rebuilt<br/>scan clean"]
    F --> G["bare 134/134<br/>pytest 191 passed"]
```

> [!NOTE]
> The pass reads only committed files (100-pair file, 49-authority subgraph exports, single non-author return mapped by the deterministic blind kit, paper/appendix and supplement docs, manifest); no model call, no new annotation, no stored prediction file, and no reported result number is changed.

---

## What changed

- **Full closure-design space and fault tolerance (R7 analysis 1).** `scripts/analyze_closure_design_space.py` → `data/closure_design_space.json` (7 tests):
  - enumeration of all `2^9 = 512` subsets of the 9 closing edges: 63 distinct `(gold-YES exposed y, gold-NO exposed n)` cells; 16 subsets expose no gold-YES pair; 384 of 512 have a non-trivial F1 upper cap (`n < 10`); none of the four relation rungs is Pareto-optimal;
  - **Pareto gold-safe set** `{E01, E02, E07}`: 14 instances in 14 pairs (0 gold-YES, 14 gold-NO, 2 disputes `d_oracle`, `d_andersen`), envelope `[0.7143, 1.0000]`, headroom `+0.1429`; adding E09 gives 15 instances in the same 14 pairs; five edges expose gold-YES pairs (E03/E04/E05/E06/E08 → 1/1/2/1/1 pairs), four are gold-NO-only (E01/E02/E07/E09);
  - no relation-class-constant weight or threshold can express the Pareto set: it includes E01/E02 and excludes E03/E04 (same class Reverses), and the max-instance variant includes E09 and excludes E08 (same class Not followed);
  - closure min-cuts: 19 of 20 CSL-closed pairs min-cut 1, `plre_00020` min-cut 2 (E07+E09), 80 pairs never closed; dispute un-exposure min-cut 2 for d_oracle/d_fox/d_gonzalez/d_andersen and 1 for d_rawstory (reduce = 1 for all five);
  - minimal-redundancy augmentation (duplicate a target's closing support, cost 1): 9 additions make all 9 targets min-cut 2, 8 make all 20 CSL-closed pairs min-cut 2, **3** make the 14 Pareto pairs min-cut 2; exact optimum over all target subsets equals greedy at every budget `B = 0..9` (protected pairs 1, 6, 11, 14, 16, 17, 18, 19, 20, 20);
  - independent edge-failure curve at `p = 0.10`: expected exposed gold-NO pairs 12.69 for CSL and the Pareto set; expected exposed gold-YES 5.40 (CSL) vs 0 (Pareto); the 3 augmentation edges raise Pareto gold-NO to 13.86 with still 0 gold-YES;
  - reinstatement blast radius per closing source (10 / 2 / 3 / 4 / 2 pairs; 21 instances total); temporal margin: 20/21 positive (min 20 days, median 1,077, max 2,620; 1 ≤ 30 days, 5 ≤ 180 days) and the single −81-day premature closure (E09);
  - aggregation stress tests: statuses 179 open / 36 narrowed / 7 cautionary / 21 closed; 11 post-query passages in 11 pairs; rank-1 status 71/20/8/1; quorum `k = 1` closes 21 instances in 20 pairs and `k ≥ 2` closes 0 (all targets in-degree 1); relation-weight thresholds reproduce only the rungs; strict vs soft closure leave the top authority identical (19×1.0, 1×0.5) but the mean normalized passage weight falls 0.8313 → 0.5479 (gap 0.2833, denominator-only);
  - under the single non-author return the gold-safe frontier moves entirely: unique set `{E03, E04, E06, E09}` (4 pairs, 0 rater-YES; disjoint from the author Pareto set) and the CSL exposure split moves 6/14 → 7/13 rater-YES/NO.
- **Exact power, label-flip envelopes, decision risk (R7 analysis 2).** `scripts/analyze_decision_risk.py` → `data/decision_risk_audit.json` (7 tests):
  - reported Table 1 seed-0 confusions reconcile exactly with the printed F1 values (0.8571 / 0.8529 / 0.8955 / 0.8056 / 0.8696);
  - exact two-sided dispute-level sign-flip test: critical concordant count `K*(D) = 6, 8, 9, 12, 15, 20, 35, 65` at D = 6, 8, 10, 14, 20, 27, 54, 108 (D = 5 unreachable at α = .05); 80%-power D = 199/90/49/30/20/12 for δ = 0.2/0.3/0.4/0.5/0.6/0.8 (≈737/333/181/111/74/44 pairs); MDE δ = 0.575 at D = 27, 0.383 at 54, 0.273 at 108 (≈400 pairs);
  - exact adversarial label-flip F1 envelopes per reported confusion (no gate: 1 flip → [0.8406, 0.8732], 4 flips below 0.80, 7 below 0.75, 9 below 0.70; matched: 6 below 0.75; gate-only: 8; Full: 1);
  - joint matched-vs-no-gate ΔF1 bounds from the 5 aggregate cells (29/1/9/1/60): point −0.0042, 1 flip → [−0.0327, +0.0251], up to 30 flips → [−0.0952, +0.0256] (magnitude bounded, sign one-flip fragile); announced gate-only +0.0384 turns negative after 2 flips (−0.0193);
  - cluster-correlated label error: non-author agreement across 27 disputes has ICC 0.1529, design effect 1.40, effective n 71.3; 17/27 disputes have a disagreement, top 3 hold 34.5%; exposure agreement 13/20 = 65.0% vs 58/80 = 72.5% (Fisher p = 0.584); of 6 exposed gold-YES pairs only 3 are rater-confirmed YES (plre_00023/61/63) and 3 called NO (plre_00021/22/62); flipping 3 dispute clusters (d_fox, d_gonzalez, d_rawstory; 7 labels) moves CSL to 0/20 gold-YES/NO vs 6 single-label flips; one cluster flip (d_oracle or d_andersen) breaks the Pareto set's gold safety;
  - cost-asymmetric decision risk `τ = c_miss / c_alarm`: expected-cost break-even `τ* = n/(7y)` = 1.00 (supersedes+reverses), 0.40 (broad), 0.3333 (CSL), unbounded (∞) for y = 0 (literal, Pareto set, guaranteed non-harmful for all τ ≥ 0); reported matched gate realizes b/a = 1 (cost-improving only if τ < 1).
- **Paper appendices.** `paper/110-appendix.tex`: new App. P.5 subsection “Closure-Design Space, Fault Tolerance, and Decision-Theoretic Risk Envelopes (Committed-Data Audit)” (five paragraphs), new Claim–Evidence–Verification Summary row (re-derivable: yes), check counts updated (118→134 bare; 536→552 full = 506 + 46 committed-data; thirty→forty-six committed-data; refs to `app:decision_risk`); `paper/040-dataset.tex` bare count 118→134. No prediction-dependent number changed. `paper/appendix_moved/guide.tex` App. P description and stale 103/103 count fixed; `paper/110-appendix-slim.tex` regenerated; `paper/appendix_slim.pdf` 29 pp.
- **Claim-number audit.** `scripts/audit_claim_numbers.py` → `data/claim_number_audit.json`: 59 → **87 checks** (28 new R7 needles built from the two new JSONs); all pass.
- **Code and tests.** New `scripts/analyze_closure_design_space.py`, `scripts/analyze_decision_risk.py`; new `data/closure_design_space.json`, `data/decision_risk_audit.json`; new tests `tests/test_closure_design_space.py` (7), `tests/test_decision_risk.py` (7); `reproduce_vigil.py` gained `closure_design_space_checks` (8) and `decision_risk_checks` (8) = 16 new bare checks (118→134).
- **Docs**: `README.md`, `docs/README.md`, `experiments/SUPPLEMENTARY_CONTENTS.md`, `experiments/SUPPLEMENTARY_README_EN.md`, `experiments/plre_reexperiment/README.md`, `ARTIFACT_AVAILABILITY.md` updated; this record added.

## Not changed / limits

- No prediction-dependent number, label, citation or annotation was edited; `--mode full` (552 checks) cannot run on this snapshot because the 231 `outputs/` files are not included (as disclosed in paper §4.3).
- The design-space envelopes are conditional on the reported Table 1 seed-0 confusions (quoted as printed); the decision-risk break-even ratio uses an explicit exchangeability assumption (10 baseline false positives among 70 gold-NO pairs) and a removal-only gate model; the label-flip bounds are exact at the aggregate cell level given those confusions.
- `paper/appendix_moved/appendix_moved.pdf` is unchanged (36 pp., 401,610 B, SHA-256 `a3db798ed4036e5111d797f5bdbbd62075e1f1f94be2981c6fc58f8e923e092a`).
- `paper/main.pdf` changed only in the two occurrences of the bare check count (118/118 → 134/134); normalized text diff against R6 is exactly those two changes; page boundaries are unchanged.
- `experiments/dist/supplementary_anonymous.zip` was rebuilt from this snapshot (no `outputs/`), with the `ANON_PATTERNS` scan clean; exact bytes and SHA-256 are in the commit message and the task report.

## Verification

- `python reproduce_vigil.py --mode bare`: **134/134 checks passed** (manifest committed rows, R6/R7 committed-data checks, closure/gate-exposure audits, data/graph/unit checks, doc-count consistency).
- `python -m pytest -q tests`: **191 passed, 155 skipped, 0 failed** in the repository checkout; inside the extracted anonymous archive **189 passed, 157 skipped, 0 failed**.
- `paper/main.pdf` rebuilt with Tectonic 0.15.0 (double rebuild byte-identical): 9 pp., 177,373 B, SHA-256 `f380be5cb6ce23ad6e9ab3110f00d4952a52f8f2d3633c923e53b059b14b1a96`; body + Limitations end p. 7 (line 666), Ethical Statement p. 7, Use of AI p. 8, References pp. 8–9; 0 overfull, 0 `??`, 0 undefined; pdflatex cross-build (TinyTeX, `times`) 9 pp., same section pages, 0 overfull, 0 undefined, 0 LaTeX Warning.
- `paper/appendix_slim.pdf` rebuilt: 29 pp., 361,320 B, SHA-256 `907aa6f27a6c7ac3ffc0475b0465197a6bc48c5e65fc461b90d02926d72004a1`, 0 overfull, 0 `??`; `python3 paper/make_slim_appendix.py --check` PASS.
- `MANIFEST_SHA256.csv`: 554 rows = 314 committed (all verified) + 231 `outputs/` (reference only, byte-preserved) + 9 absent (byte-preserved).
- `--mode full`: not run (requires `outputs/`, absent). `python reproduce_vigil.py --mode full` exits 2 on this snapshot by design.
