# PLRE re-experiment toolkit (VIGIL — IJCAI 2027 target)

> **Availability note (2027-01-02 snapshot).** `outputs/` is git-ignored and empty
> in this repository and is not included in the anonymous supplementary snapshot.
> The 231 stored per-run prediction and aggregate-summary files came from a
> separate distributed execution environment and are not on hand; their SHA-256
> hashes are preserved as 231 external-verification rows in `MANIFEST_SHA256.csv`
> (no placeholder or synthesized file exists). On this snapshot,
> `python reproduce_vigil.py --mode bare` verifies the committed manifest hashes
> and data/graph checks (143/143) and lists the output-backed tables; with the 231
> files restored under `outputs/`, `--mode full` re-derives every
> prediction-dependent number (561 checks = 506 output-backed + 55 committed-data).
> See `../SUPPLEMENTARY_CONTENTS.md` and `ARTIFACT_AVAILABILITY.md`.

The current venue target is IJCAI 2027 (see [venue status](../../paper/VENUE.md)).
These P0/P1 experiments were originally designed for the earlier draft;
that historical context and the frozen research artifacts are unchanged.

This toolkit is for running the P0 and P1 experiments needed for the review response on real data (`paper/REVIEW_TODO.md` §3, §11).
We restored `tool/plre_reexperiment.zip` in the repository (the old `backup/`, confirmed at commit `128228c`) and fixed the defects below.
**This repository contains no experiment results.** Results appear only by running with real data and an API key.

The original held-out 372 pairs were lost to a hard-disk failure, and per-pair predictions were not kept either.
So we created a new **100-pair small evaluation set** (`data/plre_test_100.jsonl`) for the controlled re-experiment.
On 2026-12-15 the author reviewed all 100 labels of this set and **confirmed** them (100/100, `label_status: "confirmed"`).
Because the person who assigned the labels is the author and not an independent annotator, results on this set must be reported as small, author-reviewed label results, not as gold-label results.
For details, see "The 100-pair small evaluation set" below and `data/README_DATA.md`.

## What is measured

| Paper TODO | System / output |
|---|---|
| P0-1 confidence intervals with and without the gate | `vigil_full` vs `vigil_no_gate`: paired bootstrap 95% CI (F1, stale) |
| P0-2 exclude wrong-answer candidates subset | Every metric is also reported on the `is_stale_distractor == false` subset |
| P0-3 date-filter baseline and B5 | `date_filter`, `b5` (iteration-matched; token-matched via `PLRE_B5_MAX_TOKENS`) |
| P0-4 Table 4 decomposition (partial) | `gate_only` removes only closed precedents while hiding the remaining labels; corresponds to "− treatment weighting" |
| P1 post-hoc verification baseline | `posthoc_filter`: generate without a gate → if a closed precedent was cited, remove it and regenerate once |
| P1 error analysis (review W6) | `error_analysis.py`: extracts pairs where the gate changed the conclusion (`gate_fixed`/`gate_broke`) and gate errors (`gated_fp`/`gated_fn`) into CSV and Markdown. Legal error types are filled in by a person in the `manual_label` column |
| Label-display effect decomposition (App. K.1) | `analyze_label_effect.py`: `vigil_full` and `gate_only` see the same passages, so the only difference between them is the validity labels in the prompt. This script decomposes errors caused by that difference |
| Date-filter reach and input-match audit (App. K.2) | `analyze_mechanism.py`: computes, from prediction files alone, the relation between decision date and query_date (21/21 closed precedents pre-date the query), passages actually removed by the date filter and the resulting decision changes (0), the input-match/mismatch decomposition against every condition contrast, and decoding variance on repeated identical calls (1/100) |
| Prompt-matched gate control (App. K.3) | `gate_only_matched` condition: uses the **same system prompt** as `vigil_no_gate` while removing only closed passages. `analyze_matched_gate.py` computes paired changes, input-match decomposition, McNemar, and bootstrap CI for `gate_only_matched` vs `vigil_no_gate`, `gate_only` vs `vigil_no_gate`, and `gate_only_matched` vs `gate_only` |
| Multi-model cross-validation (App. K.4) | `run_crossmodel.py` + `analyze_crossmodel.py`: runs Gemini 3.5 Flash-Lite (2 seeds, 100 pairs, 4 conditions), GPT-OSS-20B (39 pairs), GPT-OSS-120B (64 pairs), and Qwen 3.8-27B (75 pairs) with the same prompts, and computes per-condition F1, contrasts, and cross-model agreement/κ |
| Five-seed open-weight check (App. K.14/K.15) | `run_openweight_eval.py` + `analyze_openweight_multiseed.py`: Qwen2.5-7B-Instruct on a Kaggle T4 (4-bit NF4), 4 conditions × 5 seeds (0–4) × 100 pairs = 2,000 calls; per-seed F1/P/R, stale rates, paired contrasts per seed and pooled (matched removal 11 fixed/10 broken, p=1.0; label display 0/37 YES-shifts toward NO, ΔF1 −0.069), non-distractor subset, and agreement with GPT-4o/Gemini |
| Precedent registry audit (App. I) | `audit_courtlistener.py`: cross-checks existence, decision date, court, and docket of 49 authorities against CourtListener REST API v4, and checks whether the citing graph of closed precedents contains a superseding decision (requires `COURTLISTENER_TOKEN`) |
| Error anatomy (App. K.5) | `analyze_error_anatomy.py`: computes, from prediction files alone, the distribution of the 21 closed passages (20 pairs, 9 doc_ids, 5 decisions, all pre-query, 20/21 rank 1), TP/FP/FN/TN and stale/unseen citations across 25 full runs, GPT-4o/Gemini label-display false-positive decomposition (weak-label layer and all-open layer), and the agreement on the 64 pairs common to 4 model families (50/50 unanimous correct) |
| Paired inference, effect sizes, archetype errors (App. K.7) | `analyze_inference.py`: computes, from prediction files alone, exact McNemar per condition contrast, Clopper–Pearson odds-ratio CI, paired bootstrap CI (ΔF1, Δaccuracy, ΔYES rate), stratified pooled tests combining model–seed replicates, the 25-full-run summary, and per-archetype error decomposition |
| Generalization and sensitivity (App. K.8) | `analyze_generalization.py`: computes, from prediction files alone, per-archetype P/R/F1 (all conditions and replicates) and macro-F1, leave-one-archetype-out (LOAO) contrast recomputation and condition-selection transfer, dispute-cluster bootstrap, dispute-level sign-flip, leave-one-dispute-out, dispute-balanced F1, and top-3 defendant exclusion/inclusion sensitivity (defendants derived from captions of registry focal cases) |
| Dispute-clustered inference, stale citations, and power (App. K.9) | `analyze_dispute_clustered.py`: dispute-cluster bootstrap and dispute-level sign-flip tests for the open-weight five-seed and API pooled contrasts and for stale citations, plus conditional McNemar power / MDE for 100 pairs / 30 positives / 27 disputes (`outputs/dispute_clustered_summary.{md,csv}`) |
| Weighting operator and stale-citation entry paths (App. K.10) | `analyze_weighting_paths.py`: applies Eq. (1) deterministically to the emitted retrieval scores and validity states to compute the reach of the indicator (removes 21 closed passages, 20 pairs) and of w(·) (top-1 changes in 14 pairs, order changes in 15 pairs, maximum weak precedent 0.716 < minimum open 0.790), decomposes the 8/2,597 stale citations across 25 full runs by condition, pair, rank (5 at rank 1, 3 at rank 3), and correctness, and isolates the label-display effect in the 14 w-sensitive pairs (GPT-4o 7/0, all breaking correct answers, p=0.016) |
| LOAO selection-instability decomposition (App. K.11) | `analyze_loao_instability.py`: computes selection margins (per pair) and transfer loss for every held-out archetype and replicate, the Gemini seed-1 per-archetype confusion matrix and pair-level flips (11 pairs: Full ahead 5, gate ahead 6), and the GPT-OSS-20B subset's selection transfer (0.810→0.771 comes from one pair of loss in each of 3 folds where the condition changed on a margin of 1 pair out of 80) |
| Top-3 defendants vs. complexity (App. K.12) | `analyze_defendant_complexity.py`: computes covariate balance between the top-3 defendant 44 pairs and the remaining 56 pairs (passage count, text length, weak labels, distractors, dispute size, CourtListener citation count, permutation p), per-defendant label effect (Google 12/1, Meta 2/0, Anthropic 0/2, others 11/8; pair-level Fisher p=0.146), gold×weak-label stratification and stratified permutation test (p=0.278), attribution by authority (narrowed Google Books 10 of 25 b citations), and a per-dispute decomposition of 27 disputes |
| Primary-source precedent check (App. L) | `verify_courtlistener_primary.py`: cross-checks and verifies `courtlistener_primary_verification.json` (reading records of CourtListener public opinion pages for 5 closed decisions) against the registry and API audit, and renders Markdown. Citation graph 1/5, primary text confirmed 4/5, remaining 1 is an opposite ruling from the same court |
| Non-monotonic validity algebra (App. M) | `analyze_validity_algebra.py`: transcribes the 9 closing edges (5 sources) and 3 weakening edges of the 49-authority registry from their treatment notes and evaluates the grounded (well-founded) validity recursion at the 26 query dates of the 100-pair set: grounded = interval (depth 1, 0 reinstatement chains), 1/21 premature closure (`t_rawstory_2024b` at `plre_00020`, closing edge 81 days after the query), 11 post-query passages in 11 pairs, ex-ante gate would exclude 32/243, and 65/66 stored runs answer NO on `plre_00020` |
| Exact channel decomposition (App. N) | `analyze_channel_decomposition.py`: the exact telescoping identity `Full - none = (matched - none) + (gate only - matched) + (Full - gate only)` (evidence, instruction, cue channels) with paired-bootstrap CIs, exact McNemar and b/c counts for every four-condition replication (GPT-4o s0, Gemini 3.5 FL s0–s1, Qwen2.5-7B s0–s4, 800 pair-replications; pooled removal ΔF1 −0.005 [−0.029,+0.018], announcement +0.027, label display −0.048) |
| Support gate (Eq. 5, App. N) | `analyze_support_gate.py`: validity-consistent abstention — a YES whose non-empty cited support contains no open authority is abstained to NO — evaluated post hoc on the 66 stored runs: 258 changes in 15 pairs, all gold-NO, 0 gold-YES; F1 rises wherever it fires (GPT-4o seed 0: Full 0.806→0.841, gate only 0.896→0.938, matched 0.853→0.879, no gate 0.857→0.882) |
| Frozen support-gate retrospective CV and gold-YES risk (App. N) | `analyze_support_gate_cv.py`: leave-one-archetype-out and leave-one-dispute-out folds of the frozen rule, corrected dispute-cluster bootstrap and 2-fold checks, and single-open-support exposure / counterfactual / break-even analysis (`outputs/support_gate_cv_summary.{md,csv}`) |
| External and standard baselines on the 100 pairs (App. U) | `analyze_external_baselines.py`: TF-IDF cosine, BM25, recency-decay λ sweep, citation-graph PageRank, rule-based stance, zero-shot pretrained NLI (MiniLM cross-encoder; scores committed in `data/external_baseline_nli_scores.csv`; regenerate with `compute_nli_baseline_scores.py` if the optional transformers/torch extra is installed), two oracle-validity hybrids and LODO ridge-logistic feature stacks, with dispute-cluster bootstrap F1 CI, Wilson accuracy CI and paired exact McNemar vs stored conditions (`outputs/external_baselines_summary.*`) |
| Noisy-extraction phase boundary and error-injected simulation (App. E) | `analyze_extraction_phase.py`: retrieval-stage Pareto thresholds (sensitivity*/false-closure-rate max) vs date/BM25/recency/citation-only/oracle, 10,000-draw error-injected Monte Carlo from hypothetical status parameters anchored to P2 action/edge ratios under a context-recovery model with a false-drop damage grid, prompt-announcement phase boundary α*(s) and the action-date error channel (`outputs/extraction_phase_summary.*`) |
| Premature ex-post closure: released vs dated sensitivity (App. W) | `analyze_premature_sensitivity.py`: all primary metrics, stale-citation counts and leave-one-pair-out under released (21 closed) and dated (20 closed) closure; the single changed instance `t_rawstory_2024b` in `plre_00020` (`outputs/premature_sensitivity_summary.*`) |
| Prospective support-gate failure mechanism (App. X) | `analyze_prospective_mechanism.py`: flip inventory (81 narrowed-only flips; 24 pairs; 4 narrowed authorities), gold-YES/gold-NO discrimination tests, and post hoc counterfactual predicates (frozen / open-or-narrowed / pair-level no-open guard) with dispute-cluster CI and sign-flip p; pre-registered verdict unchanged (`outputs/prospective_mechanism_summary.*`) |
| Reinstatement-boundary theorem and 32-scenario invariants (App. W) | `analyze_reinstatement_theory.py`: Theorem 1 (grounded differs from depth-1 interval closure iff a two-hop active closing chain exists), depth-1 invariant, additive exposure formula r(S)=r0+Σ|D(u)| and alternating-chain proposition, checked on all 26 query dates and 32 scenarios (`outputs/reinstatement_theory_summary.*`) |

## Defects fixed compared with the original (backup)

1. **"No gate" was actually a gate.** The original `vigil_no_gate` showed `validity=closed` for each passage and used a prompt saying "do not use closed as evidence". That would underestimate the gate-vs-no-gate difference.
   Now the ungated conditions (`vigil_no_gate`, `date_filter`, `posthoc_filter` first pass, `b5`) see neither validity labels nor any related instruction.
2. **Stale citation was the model's self-report.** The original used the model's returned `stale_cited` as is.
   Now every condition returns `supporting_doc_ids`, and `compute_metrics.py` checks them against `validity_status == "closed"` in the input data. There are two measures: pair-level `stale_pair` and citation-level `stale_cite`.
3. **B5 did not return cited documents.** So stale could not be measured; now it does.
4. **Widened CI coverage.** The original computed only the F1 difference. Now, for both F1 and stale differences, we compute CIs for all systems against the reference system, for all pairs and for the non-distractor subset each. It stops with an error if the two systems have different gold labels.
5. **Removed an unverified copy.** The original `plre_reexperiment_all_in_one.py` was an unverified copy duplicating the modules, so we did not restore it. We also dropped scikit-learn from the dependencies (F1 is computed directly).

## Interpretation caution: how to put results into the paper

- **This harness calls the LLM once per pair.** It is not the same system as "VIGIL Full" in Table 4 of the paper (pre-loss reference; agent loop, including precedent chaining).
  - Therefore, **do not change values in the existing tables** with numbers from here. Report it as a **separate controlled experiment** in which all conditions were re-run on the same harness (e.g. "single-call controlled re-run", one new table).
  - It is normal for numbers to differ from the existing tables.
- In this harness, `vigil_full` does not show closed precedents at all. So a stale citation arises only when the model invents a doc_id that was not shown. This case is counted separately as `unknown_cited`.
  - Therefore the paper's residual stale 4.1% (entering context via precedent chaining) cannot be reproduced with this harness.
- **A path-wise decomposition of P0-4 (Table 4 outlier) is impossible with this toolkit alone.** Real VIGIL pipeline logs need the following for each stale citation.
  - How the document entered the context: gate-passing retrieval / precedent chaining / other
  - Whether the extractor missed that closure
  - Rank change before and after `w(·)` removal on the same pair
- `seed` changes only decoding (temperature 0.2) and example order. mean ± std over several seeds is not a confidence interval. CIs are computed by pair-level bootstrap within one seed.

## Correspondence with the paper's metric

The paper's **stale-citation rate** is *per citation* (the fraction of all citations that point to a precedent no longer in force) (author confirmation, 2026-12-14).
`stale_cite` in `compute_metrics.py` corresponds to this; compare that value with the paper. `stale_pair` (the fraction of decisions containing at least one stale citation) is a secondary metric and differs from the paper's definition.

## Data

- `data/plre_test_100.jsonl` — the 100-pair small evaluation set for the controlled re-experiment (pre-review state). 5 archetypes × 20 pairs, labels 30 YES / 70 NO, 20 stale distractors. Every row has `suggested_gold` (proposal), `label_status: "proposed"`, and `proposal_rationale`.
- `data/plre_test_100.confirmed.jsonl` — the author-review version. `label_status: "confirmed"`, `gold` = confirmed label, and `suggested_gold` is kept for audit tracing. **The harness runs on this file.**
- `data/authorities_2020_2025.csv` — registry of the 49 precedents and orders cited by the 100 pairs (court, docket, decision date, validity status, basis for being reversed, verification source).
- `data/label_review_sheet.{xlsx,csv,md}` — the confirmation sheet filled in by the author (final version). It contains 100 `confirmed_gold` entries and 29 `reviewer_notes`.
- `data/label_review_meta.json` — review provenance (review date, returned workbook filename, counts of confirmed/changed/notes).
- `data/plre_test.jsonl` — (absent) the original 372-pair slot. If recovered, put it here. The format follows `data/SCHEMA.md` and `data/README_DATA.md`. `validity_status` is the value from the treatment graph.
- `data/plre_test.example.jsonl` is 3 example pairs showing the format, with fictitious case names and contents.
- Do **never use `plre_test_synthetic` (fabricated synthetic data) from the repository history in paper results.**

## The 100-pair small evaluation set

- **Why 100 pairs:** Because the 372 pairs were lost, we rebuilt the set at a size that can be created, reviewed, and run within one review cycle. The numbers in the paper's tables do not come from this set, and results on this set must not overwrite the existing tables.
- **Composition:** `plre_00001`–`plre_00100`, 20 pairs per archetype, proposed labels 30 YES / 70 NO, 20 pairs with `is_stale_distractor: true` (20%).
- **Label status:** author review complete. All 100 labels were checked and 100/100 confirmed; 0 rows changed from the proposal to a different label, and 29 rows have review notes. The confirmed values are in `data/plre_test_100.confirmed.jsonl` (`label_status: "confirmed"`), and `data/plre_test_100.jsonl` is kept in the pre-review proposal state.
- **Review procedure (reproduction):** after the author fills `confirmed_gold` and `reviewer_notes` in `label_review_sheet.xlsx` and returns it, `python scripts/export_label_review.py --xlsx <returned file> --reviewed-on YYYY-MM-DD` rewrites the sheets (`.csv`/`.xlsx`/`.md`) as the confirmed version, and `python scripts/apply_label_review.py --review data/label_review_sheet.csv` creates `plre_test_100.confirmed.jsonl`.
- **Stale distractors:** designed so that a closed precedent is placed at rank 1, and an ungated system that follows that citation gets a wrong answer. `closed` means reversed, vacated, superseded by a follow-up order in the same case, or no longer cited on the issue, with the basis recorded in `treatment_note` of `authorities_2020_2025.csv`.
- **Precedents after the query date:** because the corpus is fixed and the query dates are in the past, decisions after the query date may be mixed into the retrieval results. Such passages are marked in `treatment_note` and are not placed at rank 1. The date-filter baseline needs these documents to be meaningful.
- **privacy / publicity has no distractors.** We could not include any reversal/vacatur case with a confirmed date in this area, so there are 0 pairs. Please note this in the per-archetype non-distractor analysis.
- **Validation:** `python scripts/validate_plre_100.py` checks row count, archetype count, label distribution, dates, rank·score monotonicity, and distractor rules. For the confirmed version, `python scripts/validate_plre_100.py --data data/plre_test_100.confirmed.jsonl` runs the same checks plus label-confirmation status. It also runs under `pytest`.

## Running

```bash
cd experiments/plre_reexperiment
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q tests          # offline validation (mock LLM, no API calls)
python scripts/validate_plre_100.py  # check the 100-pair evaluation set (pre-review proposal)
python scripts/validate_plre_100.py --data data/plre_test_100.confirmed.jsonl  # check the confirmed set

export OPENAI_API_KEY=...          # or AZURE_OPENAI_API_KEY + AZURE_OPENAI_ENDPOINT (+ AZURE_OPENAI_DEPLOYMENT)
export PLRE_MODEL=gpt-4o-2024-08-06
cd scripts
python run_plre_infer.py --input ../data/plre_test_100.confirmed.jsonl --systems vigil_full,vigil_no_gate --limit 2   # smoke test
./run_all.sh ../data/plre_test_100.confirmed.jsonl   # full: 6 conditions × 5 seeds, then metrics
```

Results are saved under `outputs/` and are not committed to git (`.gitignore`). The summary is `outputs/metrics_seed0.txt`, error-analysis material is `outputs/error_analysis_seed0.{csv,md}`, and the label-effect decomposition is `outputs/label_effect_seed0.{csv,md}` (`python scripts/analyze_label_effect.py`; its output is the table in App. K.1 of the paper). The date-filter reach and input-match audit is `outputs/mechanism_seed{0,1}.md` and `outputs/mechanism_summary.csv` (`python scripts/analyze_mechanism.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --seeds 0,1`; its output is App. K.2). Error anatomy is produced by `python scripts/analyze_error_anatomy.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel` and saved to `outputs/error_anatomy.{md,csv}` (App. K.5). Paired inference is produced by `python scripts/analyze_inference.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel` and saved to `outputs/inference_summary.{md,csv}` (App. K.7). Generalization and sensitivity are produced by `python scripts/analyze_generalization.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel` and saved to `outputs/generalization_summary.{md,csv}` (App. K.8). The weighting operator and stale entry paths are produced by `python scripts/analyze_weighting_paths.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel` and saved to `outputs/weighting_paths_summary.{md,csv}` (App. K.9). The LOAO selection-instability decomposition is produced by `python scripts/analyze_loao_instability.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel` and saved to `outputs/loao_instability_summary.{md,csv}` (App. K.10). Top-3 defendants vs. complexity is produced by `python scripts/analyze_defendant_complexity.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --cross-dir ../outputs/crossmodel --audit ../outputs/courtlistener_audit.json` and saved to `outputs/defendant_complexity_summary.{md,csv}` (App. K.11). Primary-source precedent verification is verified and rendered by `python scripts/verify_courtlistener_primary.py` (`outputs/courtlistener_primary_verification.{json,md}`, App. L). The non-monotonic validity algebra and registry audit are produced by `python scripts/analyze_validity_algebra.py --data ../data/plre_test_100.confirmed.jsonl --registry ../data/authorities_2020_2025.csv --preds-dir ../outputs` and saved to `outputs/validity_algebra_summary.{md,csv}` (App. M). The exact channel decomposition is produced by `python scripts/analyze_channel_decomposition.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs` and saved to `outputs/channel_decomposition_summary.{md,csv}` (App. N). The support gate is produced by `python scripts/analyze_support_gate.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs` and saved to `outputs/support_gate_summary.{md,csv}` (Eq. 5, App. N). The dispute-clustered analysis and power/MDE grid are produced by `python scripts/analyze_dispute_clustered.py` (run from `experiments/plre_reexperiment`) and saved to `outputs/dispute_clustered_summary.{md,csv}` (App. K.9). The retrospective support-gate cross-validation and gold-YES sensitivity are produced by `python scripts/analyze_support_gate_cv.py` and saved to `outputs/support_gate_cv_summary.{md,csv}` (App. N). `python scripts/audit_artifact_availability.py` writes `MANIFEST_SHA256.csv` and `ARTIFACT_AVAILABILITY.md`.

**Additional experiments (2026-12-18, App. K.3–K.4, precedent audit).**
- Prompt-matched gate control: run with `PLRE_SEEDS=0 PLRE_OUT_DIR=../outputs/matched_gate python run_plre_infer.py --input ../data/plre_test_100.confirmed.jsonl --systems gate_only_matched`. The shared files are `outputs/matched_gate/gpt4o_matched_seed0_full.jsonl` (100 pairs) and `gpt4o_matched_seed1_distractors20.jsonl` (seed 1, partial re-run of the 20 distractor pairs). Summary: `analyze_matched_gate.py` → `outputs/matched_gate_summary.{md,csv}`.
- Multi-model cross-validation: `python scripts/run_crossmodel.py --provider gemini --model gemini-3.5-flash-lite --model-slug gemini-3.5-flash-lite --seeds 0,1` (4 conditions × 100 pairs × 2 seeds), `--provider groq --model openai/gpt-oss-20b` (39 pairs, `outputs/crossmodel/subset39.jsonl`), `--provider groq --model openai/gpt-oss-120b --systems vigil_full` (64 pairs), `--provider groq --model qwen/qwen3.8-27b --systems vigil_full` (75 pairs). Predictions are in `outputs/crossmodel/`, summary via `analyze_crossmodel.py` → `outputs/crossmodel_summary.{md,csv}`. Groq models are partial runs stopped by the daily 100-request limit.
- CourtListener audit: `COURTLISTENER_TOKEN=... python scripts/audit_courtlistener.py --registry data/authorities_2020_2025.csv --out-dir outputs` → `outputs/courtlistener_audit.{csv,md,json}`. 39 of 49 verified, decision date 39 matched, court 39 matched, docket 39 matched (after primary-source corrections), closed precedents 9/9 (5 decisions) verified, and a superseding decision present in the citing graph for 1/5. The four bibliographic mismatches revealed by the initial audit were verified against primary texts and official records and corrected: t_tremblay_2024 is a joint order for 23-cv-03223-AMO (Dkt. 104) and 23-cv-03416-AMO (Dkt. 32) (716 F. Supp. 3d 772, duplicate CourtListener clusters 9611429/9611445), t_fox_2018 is Docket Nos. 15-3885(L)/15-3886(XAP), p_patel_2019 is No. 18-15982, and d_garcia_2025 is 2025-05-21 (signed 2025-05-20, entered as Dkt. 115).

The controlled re-experiment was run **twice, seed 0 and seed 1** (100 pairs, 2026-12-16). Per-seed summaries are `outputs/metrics_seed{0,1}.txt`, and the side-by-side two-seed aggregate is produced by `python scripts/multi_seed_summary.py --data ../data/plre_test_100.confirmed.jsonl --preds-dir ../outputs --seeds 0,1 --out ../outputs/metrics_multiseed.txt` (`outputs/metrics_multiseed.txt`); the standard deviation reflects decoding variance only and is not a confidence interval. Prediction and aggregate files are **not** included in the anonymous supplementary zip: `outputs/` is git-ignored and empty in this repository, and the archive ships data, labels, scripts, the two appendix PDFs (`appendix_slim.pdf`, `appendix_moved/appendix_moved.pdf`) and the manifest only (paper §4.3).
The `pip freeze` result of the `.venv` used for the controlled re-experiment (seed 0, 100 pairs, 2026-12-16) is pinned in `requirements-lock.txt` (Python 3.12.16, `openai==3.69.1`, `numpy==2.5.5`, `pytest==9.2.0`, and transitive dependencies). Only the optional label-review workbook (`export_label_review.py`) uses `openpyxl`, and that package is not installed in the controlled re-experiment environment.
The error-analysis buckets (`gate_fixed`, etc.) are a mechanical split based only on predictions and cited documents. To report "error-type proportions" in the paper, a person must fill in `manual_label`.

## Cost sense

5 conditions × 5 seeds × 100 pairs is about 2,500 calls. On top of that come `posthoc_filter` regenerations and B5 (as many as iterations).
Since CIs are computed within a single seed, if the budget is tight, running with `PLRE_SEEDS=0` first is enough for P0 decisions.

## Third-party blind annotation kit (50 pairs)

`scripts/blind_annotation_kit.py` builds a reproducible 50-pair stratified blind
annotation kit from `data/plre_test_100.confirmed.jsonl`, for independent
third-party labeling of the author-reviewed gold labels. The committed
completed file in this repository was filled by Claude (an LLM), not by a
human annotator; see "LLM label-consistency check" below.

- `export` writes `blind_annotation/blind_50_annotator.csv` (the only file sent
  to the annotator: blinded IDs `VGL-001`–`VGL-050`, query date, product
  attribute, risk theory, candidate precedents as `[P1]…` with shuffled order,
  the validity question, and empty `annotator_label` / `annotator_confidence` /
  `annotator_rationale` / `annotator_notes` columns; no gold label, author
  rationale, validity status, treatment note, archetype, dispute id, pair id,
  rank/score, or model prediction) and `blind_annotation/blind_50_key.json`
  (private mapping to `pair_id`, `dispute_id`, `product_archetype`, `gold`,
  `is_stale_distractor`, with hashes). The key is git-ignored and regenerates
  deterministically with the recorded seed (default `20261220`).
- `score` reads the filled CSV and the key and reports Cohen's κ (pair
  bootstrap and dispute-cluster bootstrap 95% CIs), accuracy, confusion matrix,
  YES-class P/R/F1, per-archetype agreement, and dispute-level statistics
  (disputes with all pairs correct, majority-label agreement, exact dispute-level
  sign test).

Stratification: 10 pairs per archetype (3 YES / 7 NO in each archetype, matching
the 6/14 ratio of the full set), proportional across stale-distractor status.
The committed completed file was filled by Claude (an LLM) on 2026-12-20 from
the blinded CSV alone, as a model label-consistency check (not human
annotation). The score outputs are committed in `blind_annotation/` (`blind_50_annotator_labeled.csv`,
`blind_50_score.json`, `blind_50_score.md`): accuracy 0.980 (49/50; pair
bootstrap 95% CI [0.940, 1.000]), Cohen's κ 0.953 (pair bootstrap [0.841,
1.000]; dispute-cluster bootstrap [0.840, 1.000]), YES P/R/F1
0.938/1.000/0.968 (TP 15, FP 1, FN 0, TN 34), per-archetype κ 1.000 in four
archetypes and 0.783 (0.900 accuracy) in deployment/product liability, 19/20
disputes all-correct, majority agreement 20/20, dispute-level sign test
$p=1.907\times10^{-6}$. The file was filled by an LLM, so this is an LLM
label-consistency check on 50 of the 100 pairs, not human annotation and not
independent multi-annotator adjudication.

## Single non-author annotation of the 100-pair packet

`human_eval_packet_100/returns/` holds the one non-author response returned for
the frozen 100-pair blind packet (received 2026-12-28; raw sheet byte-identical,
SHA-256 `9e42c9eff309a1f186170a3213d75d8a51291137ac5f2bc4c2cbc401d69fb926`) and
its score report (`human_100_score.json`, `human_100_score.md`,
`human_100_summary.csv`). `scripts/score_human_100.py` scores it against the key
regenerated deterministically from `data/plre_test_100.confirmed.jsonl`
(`blind_annotation_kit.build_kit`, n_pairs=100, seed=20261222) and compares the
stored GPT-4o conditions on the same 100 pairs:

- accuracy 0.710 (71/100; TP 15, FP 14, FN 15, TN 56; Wilson 95% CI
  [0.615, 0.790]), Cohen's κ 0.3029 (pair bootstrap 95% CI [0.099, 0.497]);
- High confidence 23/24 (0.958, κ 0.913) vs. Medium 48/76 (0.632, κ 0.050);
  28 of 29 errors are Medium (1 High-confidence); no Low rows;
- per-archetype accuracy 0.650–0.800; stale-authority distractors 13/20
  (κ 0.205) vs. non-distractors 58/80 (κ 0.329);
- `annotator_notes` empty on all 100 rows; 57/76 Medium rationales use a
  short rule-of-thumb phrase ("tends YES" / "typically NO");
- GPT-4o conditions on the same 100 pairs: accuracy vs. gold 0.840–0.940,
  agreement with the annotator 57–65/100 (κ 0.094–0.236), exact McNemar
  $p \le 0.066$.

One rater only: this is not multi-annotator adjudication and gives no IAA; the
returned sheet was scored as received (no answer edited, imputed or dropped).

```bash
python scripts/score_human_100.py \
  --annotations human_eval_packet_100/returns/human_100_annotator_responses.csv \
  --out-json outputs/human_100_score.json \
  --out-csv outputs/human_100_summary.csv \
  --out-md outputs/human_100_score.md --check
```

```bash
python scripts/blind_annotation_kit.py export \
  --input data/plre_test_100.confirmed.jsonl \
  --out-dir blind_annotation --seed 20261220
python scripts/blind_annotation_kit.py score \
  --annotations blind_annotation/blind_50_annotator_labeled.csv \
  --key blind_annotation/blind_50_key.json \
  --out-json blind_annotation/blind_50_score.json \
  --out-md blind_annotation/blind_50_score.md
```

### Post hoc disagreement audit (29 rows) and cross-rater check

`human_eval_packet_100/returns/human_100_disagreement_audit_29.csv` audits the 29
disagreement rows of the returned 100-pair sheet: 29/29 annotator rationales
describe an off-item fact pattern (15 another risk theory/archetype, 14 another
fact pattern in the same broad area), 1/29 names an authority from its own row
(vs. 32/71 agreeing rows), 26/29 use rule-of-thumb phrasing (vs. 32/71), 2/29
include a post-query-dated passage (vs. 9/71) and 7/29 are stale-distractor
rows (vs. 13/71); 28/29 are Medium-confidence. The disagreement-selected audit cannot identify correctness, rater engagement or item difficulty.
Cross-check (exploratory, post hoc): the 50-pair kit's 50 items are an
exact subset of the 100-pair items; on them the 50-pair LLM (Claude) check
scores 49/50 and the 100-pair human rater 39/50; the two agree on 38/50 (76%,
κ = 0.449; High 12/13, Medium 26/37) and 11 of the 12 disagreements are
100-pair off-item rows (the 50-pair file was filled by an LLM, not a human annotator).

### v2 structured response kit (`human_eval_packet_v2/`)

`annotator_GUIDELINES_v2.md` adds a forced four-step procedure, structured
response columns (`operative_precedents`, `discounted_precedents` with reason
codes, `decisive_fact`, `annotator_label`, `annotator_confidence`,
`annotator_rationale` ≥ 120 chars citing `[Pn]`, `annotator_notes`,
`time_spent_min`, `ai_assistance_declared`), calibration examples and an
independence pledge; `vigil_100_response_template_v2.csv` is the blank template
for the same frozen 100 blind cases; `annotator_invitation_v2.md` is the
invitation text. `scripts/score_human_100_v2.py` is the QA auto-flag gate
(short rationale, no `[Pn]` citation, rule-of-thumb phrasing without a case,
Low without notes, missing time, undeclared AI, invalid reason codes) and
reports participation metrics plus accuracy/κ against the author-confirmed
gold; a return with >10% flagged rows, median rationale <120 chars, or median
time <1 min/item is logged but not admitted as evidence. Tests:
`tests/test_human_eval_v2.py`.

### OSV/GitHub Advisory public reproducibility mini-benchmark (author labels)

`data/osv_mini_benchmark/` holds 60 pairs (20 operative YES, 20 withdrawn NO,
10 post-query NO, 10 fixed-version NO; PyPI 47, RubyGems 7, NuGet 6) built from
the GitHub Advisory Database (CC BY 4.0) as republished by OSV.dev, with the
snapshot SHA-256, retrieval time, license notice and per-pair provenance. It is
reproducibility reinforcement only: author labels (the same interval rule as
Eq. 3 applied deterministically), security domain, not an independent human
evaluation. `scripts/evaluate_osv_mini_benchmark.py` shows a date filter clears
0/20 withdrawn rows (accuracy 0.667 with the affected-version check), the
interval gate 20/20 (0.833 without the version check), and the full criterion
reproduces the labels exactly by construction. Rebuild/verify:
`scripts/build_osv_mini_benchmark.py`; tests: `tests/test_osv_mini_benchmark.py`.

## 5-seed and open-weight evaluation

- **Executed (Qwen2.5-7B-Instruct, 5 seeds):** the released Kaggle notebook
  `notebooks/plre_openweight_5seed_kaggle.ipynb` was run on a Kaggle GPU
  (Tesla T4, 4-bit NF4, Internet on) with `Qwen/Qwen2.5-7B-Instruct`, seeds
  `0,1,2,3,4`, the four core conditions and the confirmed 100-pair file
  (2,000 single calls, temperature 0.2). Results (predictions were stored in
  `outputs/openweight/qwen2.5-7b-instruct/`, git-ignored like the other outputs;
  not included in this snapshot, SHA-256 in `MANIFEST_SHA256.csv`):
  - F1 mean ± std over seeds: `vigil_full` 0.797 ± 0.021, `gate_only`
    0.866 ± 0.007, `gate_only_matched` 0.871 ± 0.012, `vigil_no_gate`
    0.868 ± 0.018 (per seed: Full 0.786/0.839/0.780/0.793/0.786; gate only
    0.862/0.866/0.879/0.862/0.862; matched 0.877/0.847/0.877/0.877/0.877;
    no gate 0.877/0.833/0.877/0.877/0.877).
  - Matched removal vs no gate: 0 of 400 identical-input pair-seed
    observations change; pool over seeds 11 fixed / 10 broken, b/c 10/11,
    exact McNemar p = 1.0 (ΔF1 +0.003 [−0.032, +0.039]) and stale citations
    fall from 45/773 (5.8%; 8–9% of pairs) to zero.
  - Gate-only prompt vs no gate: b/c 41/1 (p = 1.95e-11; ΔYES +8.0 points),
    18 fixed / 24 broken, F1 −0.002 — an announced-prompt YES shift that
    does not help this model.
  - Label display (Full vs gate only, same passages): b/c 0/37 (p = 1.46e-11),
    11 fixed / 26 broken, ΔF1 −0.069 [−0.111, −0.028]; unlike GPT-4o (toward
    YES), the labels shift Qwen2.5-7B toward NO.
  - Non-distractor 80 pairs (mean): matched and no gate 0.931, gate only
    0.857, Full 0.835; agreement with GPT-4o/Gemini seed 0 is 0.78–0.88
    (κ 0.52–0.74).
  Reproduce offline with `python scripts/analyze_openweight_multiseed.py`
  (regression tests: `tests/test_openweight_results.py`, skipped when
  `outputs/` is absent).
- **5 seeds (GPT-4o):** `config.py` defaults `PLRE_SEEDS` to `0,1,2,3,4`;
  `run_all.sh` writes the across-seed summary for all five seeds
  (`outputs/metrics_multiseed.txt`). The published GPT-4o controlled re-run was
  executed for seeds 0 and 1 only (API budget); seeds 2–4 were not run.
- **Local open-weight runner:** `scripts/run_openweight_eval.py` runs the same
  `run_plre_infer.run_one` harness with a local HuggingFace causal LM (default
  `Qwen/Qwen2.5-7B-Instruct`, also `meta-llama/Llama-3.3-70B-Instruct` on a
  40 GB GPU with `--load-in-4bit`), defaulting to seeds `0,1,2,3,4` and the four
  core conditions. It writes the same `preds_{system}_seed{seed}.jsonl` record
  schema under `outputs/openweight/<model-slug>/`, so `multi_seed_summary.py`
  and `compute_metrics.py` read them unchanged. Install GPU deps with
  `pip install -r requirements-openweight.txt`.
- **Notebook:** `notebooks/plre_openweight_5seed_kaggle.ipynb` is a ready-to-run
  Kaggle/Colab notebook (GPU T4/L4; clones the repo, installs deps, runs 5 seeds,
  verifies 100/100 rows per file, runs `multi_seed_summary.py` and
  `compute_metrics.py`, zips the outputs).
- **Local deterministic check (no GPU/API):** `python scripts/run_openweight_eval.py --mock
  --seeds 0,1,2,3,4 --out-dir /tmp/openweight_mock` writes 4 conditions × 5 seeds
  × 100 pairs in the harness schema; `--mock` records are marked `"mock": true`
  and are plumbing tests only, never results. Unit tests:
  `tests/test_openweight_multiseed.py`.
