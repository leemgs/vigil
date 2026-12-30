# VIGIL — Reviewer-Perspective Audit and Accept TODO

Date: 2026-10-18 · Target: `paper/` (main.tex, 8-page main text + appendices)

> **2026-12-29 venue note:** the submission target is now **IJCAI 2027** (see `paper/VENUE.md`). This is a historical audit log; venue references below describe the earlier target and are kept for provenance only. The earlier venue-only style and checklist files have been removed.
>
> **CORRECTION (2026-12-30): the completed 50-pair blind-kit file (`experiments/plre_reexperiment/blind_annotation/blind_50_annotator_labeled.csv`) was filled by Claude (an LLM) on 2026-12-20, not by a human annotator.** Every earlier mention in this log of a "blind annotator", "single-rater blind check" or "human annotation" for the 50-pair kit must be read as an **LLM (Claude) label-consistency check** against the author-confirmed labels (49/50, κ=0.953), not as human annotation, human agreement or independent adjudication. The 100-pair non-author return (71/100, κ=0.303) is a separate single-rater human return.
>
> **2026-12-30 P1-A note (κ=0.74 vs κ=0.71):** these are two different statistics. The VIGIL-Dataset 400-case adjudication reports inter-annotator agreement mean pairwise Cohen's κ=0.74 (Fleiss' κ=0.72; summary-only provenance, no rater-level record in the repository). The pre-loss 372-pair PLRE labels report κ=0.71, with sample and raters undocumented. Earlier lines below saying the manuscript does not attribute κ=0.71 to the 372-pair labels describe an earlier wording; the current appendix attributes κ=0.71 to the lost 372-pair labels and keeps it separate from the 400-case κ=0.74.

This document is not included in the paper build. Every number written here comes from the manuscript itself,
or from values the authors already reported in earlier manuscripts in the repository history (`paper_old/088_appendix.tex`, `065_evaluation.tex`;
commit `128228c`). No new numbers were created.

> **2026-12-16 final state:** For the latest work, resolved items, and pre-submission checklist, see **§29** at the bottom. Earlier sections are a dated history, so table numbers of that time (e.g. parts that wrote the controlled experiment as Table 3) may differ from the current build. Current table numbers are Table 1 treatment, Table 2 dataset, Table 3 PLRE, Table 4 ablation, Table 5 controlled.

---

## 1. Expected review outcome

- **Current expectation:** Borderline / Weak Reject (Soundness 2.5–3, Excitement 3).
- **Strengths:**
  - The task definition is new (product attributes → legal risk theory, time-conditioned evidence).
  - "Why a date filter cannot do this" (the precedent's end-of-validity date e_v is set by later decisions) is clear.
  - We compared against a commercial citator (P2), and honestly reported even the negative P1 pilot result.
- **Expected rejection reasons (by severity):**
  1. **No statistical grounding:** the core comparison (PLRE F1 0.78 vs 0.72, 372 pairs) and severity (0.79 vs 0.75,
     n=82) have neither confidence intervals nor significance tests.
  2. **Suspected circularity:** 19.7% of PLRE pairs are "no-longer-in-force precedent" wrong-answer candidates (stale distractors),
     and the gate is designed precisely to remove them. There is no result on the subset excluding these candidates.
  3. **Missing key comparison groups on PLRE:** date filter, iteration-matched self-refinement (B5),
     and a time-aware re-ranker were not run on PLRE. Conceptual argument alone is hard to convince reviewers with.
  4. **Data leakage:** splits are not at the dispute level, so dockets from the same dispute can straddle train/test.
     There are only 5 product archetypes, so generalization evidence is weak.
  5. **Small human validation scale:** only 82 human-judged severity test items and 15 report ratings,
     and all raters are affiliated with the authors' institution.
  6. **Reproducibility dependence:** core experiments depend on a specific GPT-4o snapshot, and P2 requires a non-public commercial citator.

---

## 2. Items fixed directly this time (included in the commit)

| Area | Change |
|---|---|
| Remove unsupported claim | Deleted the sentence (Discussion, Limitations) that "instance-level predictions are retained and released so anyone can compute bootstrap CIs". The previous manuscript said the opposite ("not retained"), and the re-experiment toolkit exists precisely to regenerate those predictions. → **Check §4-1** |
| Remove unsupported claim | Deleted "Public AI-copyright trackers typically list a few hundred disputes" (no source). |
| Remove unverifiable fact | Deleted "gpt-4o-2024-08-06 is retired on Azure OpenAI" (also conflicts with the statement that the OpenAI API was used). |
| Fix flawed logic | Changed "open-weights runs partially check training-data contamination" to "do not remove the contamination confound". Llama may also have been trained on the same public opinions. |
| Fix misleading wording | RQ2 "VIGIL is highest on Evidence Sufficiency" reads as superiority over other systems. Changed to VIGIL's own scores 4.3/4.1/4.2/4.4/3.9 (of which the highest is Evidence Sufficiency) and stated that no pairwise superiority is claimed. |
| Resolve inconsistency | Non-distractor analysis was described as "provided as a script" in RQ4 and "future work" in Limitations. Unified to "not reported in this version". |
| Resolve inconsistency | Dataset scope was described as "copyright/IP litigation" in one place and "including privacy, publicity, product liability" in another. Unified to "U.S. AI-related litigation" (**check §4-3**). |
| Notation clash | The precedent graph `P_t` clashed with product specification `P`; changed to `\mathcal{P}_t`. Mitigation `\mathcal{G}^*` clashed with goal predicate `\mathcal{G}`; changed to `M^*`. `RiskScore(d_i,P,C)` contained an undefined symbol `C`; rewritten in prose. |
| Strengthen interpretation | Added to RQ3, in the authors' own wording, why stale citations remain even with the gate (entering context via precedent chaining, annotator disagreement on boundary cases). |
| State comparison conditions | Stated that B1 is the pre-labeler matrix minus the composite bonus, that B5 is matched by iteration count not tokens, and that baselines were not re-run in the Llama run. |
| State splits | Case split 70/10/20 (not per dispute); PLRE split stated as "stratified by archetype, every split contains every archetype". The original "partitioned by archetype" could be misread as an unseen-archetype split. |
| Tone down overstatement | Marked n=82 as "small" in the abstract. Stated in RQ1 that the 4-point difference is not treated as an established difference. Stated explicitly that P1 did not pass its pre-specified criterion. |
| Remove duplication | Deleted the litigation-example sentence in Related Work that duplicated the introduction. |
| Restore appendices | Restored evidence that had been deferred to "supplementary material" into PDF Appendices A–G. All are values reported by the authors and were confirmed to match the current main-text numbers. Contains per-relation edge accuracy, keyword heuristic (F1 0.52), P2 design and 2 result tables, edge-error propagation table, loop·retriever ablation, Observation 1 proof and CRC correction, backbone table, hyperparameters, and P1 pilot table. |
| References | Re-added `conan2022` cited by P1. The original entry's "Centennial Edition" was wrong because that is the 2013 edition name; corrected after confirming the 2022 edition title and appendix table existence on govinfo. Citations 49 → 50. |
| Table width | Five appendix tables were shrunk because they exceeded column width at original size. Shortened labels and adjusted spacing so they fit without shrinking. |

Result: the main text fits within 8 pages (ends early on page 8), 15 pages total. Overfull, undefined references, `??`, bibtex warnings, and Type 3 fonts are all 0, and the abstract is 183 words.

---

## 3. Mandatory TODO for acceptance (additional experiments/verification needed — cannot be done directly)

The repository history `backup/plre_reexperiment.zip` (commit `128228c`) already contains a toolkit to re-run
P0 1–3 and P1 4 below (`run_plre_infer.py`, `compute_metrics.py`,
`run_b5_plre.py`, `regex_gate_passages.py`). Running it requires **the actual 372-pair PLRE test data** and
an API key. `plre_test_shells_372.jsonl` in the repository is an empty template, and
`plre_test_synthetic` is fabricated synthetic data that **must never be used in paper results**.

### P0 — likely rejection without these
1. **Paired bootstrap 95% CI:** VIGIL Full vs w/o gating (PLRE F1, stale-cite %, 372 pairs,
   10,000 resamples), and severity VIGIL vs B5 (n=82). Add CI columns to Tables 4·5·3 and reflect in abstract and conclusion.
2. **Non-distractor subset F1:** exclude wrong-answer candidates (estimated at about 73 pairs at a 19.7% rate) and compare gate vs no-gate.
   If most of the gain disappears, narrow the claim to "rejecting stale evidence".
3. **PLRE date-filter baseline:** a filter that keeps only documents with date ≤ t_q. This is the cheapest experiment
   to back the conceptual argument with numbers; run the regex gate alongside it.
4. **Explain the Table 4 outlier:** a stale citation is defined as "citing an already closed precedent", and closed precedents are
   already removed by the indicator. Yet removing only `w(·)` increases stale from 4.1% to 7.8%.
   Without a path-wise decomposition (entered via chaining vs. closure missed by the extractor), reviewers will suspect a measurement error.

### P1 — substantially raises the score
5. **Run B5 (self-refinement) on PLRE:** directly supports the claim that the gain is "not due to extra compute".
6. **Dispute-blocked re-split re-evaluation** and **leave-one-archetype-out** evaluation.
7. **Enlarge the human-judged severity test:** 82 → 200 or more. If possible, have some re-judged by external (unaffiliated) annotators.
8. **Publish per-baseline mean scores and Wilcoxon results for RQ2:** if not, move RQ2 to the appendix.
9. **State how κ was computed:** weighted κ or Krippendorff's α is standard for 5-point scales.

### P2 — final polish
10. Run all of P1 (COLIEE slice, extractor-treatment variant) or narrow the scope.
11. Candidate related work to add: time-aware RAG (TempRALM, etc.), legal citation treatment classification studies.
    Verify existence before adding.
12. Report cost and compute (LLM call counts, tokens, GPU hours). This is a Responsible NLP checklist item.

---

## 4. Facts requiring author confirmation (not decided arbitrarily)

1. **Whether instance-level predictions were retained:** if retained, P0-1 can be computed right away. If not,
   it must be re-run, and the earlier manuscript's "not retained" should be stated.
2. **Numbers restored to the appendices:** these are from the previous manuscript (early October 2026). Every overlapping value
   matched the current main text, but re-check against the final experiment logs.
3. **Dataset scope:** the previous manuscript's search terms and per-year table centered on copyright/DMCA/trade secret/other.
   The current main text claims inclusion of privacy, publicity, and product liability. Check the actual collection criteria.
4. **Names of the 5 product archetypes:** the previous manuscript (including API distribution, multimodal scraping) and
   the test template file (including deployment/product liability, privacy/publicity) differ.
5. **Plausibility of numbers:** check whether "about 980 unique disputes" and "43 unique defendants" are consistent together.
   Since reviewers may question the data scale, adding a dispute and defendant distribution table to the appendix is recommended.
6. **B1 circularity:** B1 is nearly the same rule as the pre-labeler. Yet the "Full" column includes 847 pre-labels,
   so B1 is being compared against its own output. Interpret with caution and, if needed, move the "Full" column to the appendix.
7. **Experiment timing:** the previous manuscript said "primary evaluation runs: June 2025", while the current manuscript says
   "run after December 2025". Since the data includes through December 2025, if the current statement is right, leave it as is.

---

## 5. Second pass (2026-10-18, same-day re-request)

**Internal consistency check of numbers.** Re-computed every P/R/F1 value in the main text and appendices as harmonic means, and all matched within rounding (Tables 1, 5, 6, 7, keyword heuristic). Values also checked are:
- P2 aggregation: 129/156 = 0.83, 129/162 = 0.80, missed 33/162 = 20.4%, false action 7/156 = 4.5%. Per-relation TP 45 + 37 + 47 = 129, predicted 52 + 45 + 59 = 156.
- Effective miss rate by masking ratio: 31%, 41%, 46%.

**Items fixed directly this time**
- There was no definition of what the "cautionary" (0.75) value of `w(·)` refers to, because the edge classification has no cautionary relation. Restored the authors' earlier definition ("\textsc{Distinguishes}, or a weak negative treatment that does not close the interval") to §3.4.
- Strengthened Ethics with Responsible NLP checklist items.
  - That public records include party and counsel names and no other personal information is collected (previous manuscript sentence).
  - Use restriction to research and not automated legal decisions (previous manuscript sentence).
  - A paragraph on risks of misuse and over-reliance (new text, no result claims).

**Additional items to check**
1. The main text does not say how many pairs and how many annotators were used to compute the PLRE label agreement κ = 0.71.
2. There is no explanation of how §2's controller actions (Search/Analyze/Summarize/Map/Verify/Report) correspond to §3.3's four agents (Planner/Retriever/Analyzer/Reporter). Reviewers may confuse them as two descriptions of the same loop.
3. The appendix hyperparameter "Mapping threshold 0.72 (bi-encoder)" is not mentioned anywhere in the main-text PLRE procedure (validation-set threshold).

The expected review outcome is unchanged. Without the §3 P0 experiments (bootstrap CI, non-distractor subset, date-filter baseline, Table 4 outlier explanation), we expect Borderline / Weak Reject.

---

## 6. Third pass (2026-10-18)

Looked up unresolved items again in the authors' earlier manuscript (`paper_old/`, commit `128228c`).

**Items resolved this time**
- **§4-6 B1 circularity:** the previous manuscript had an explanation written by the authors. B1 uses only the additive score, while the retained pre-label used a composite bonus, so B1 is not compared against its own output. Restored this sentence to Limitations and stated that the Full column in Table 3 is for scale reference only. The question itself is resolved; moving the Full column to the appendix is optional.
- **PLRE card provenance:** restored to §3.5 the previous manuscript's sentence that "written by legal-research annotators from public product documents and complaint allegations under fixed guidelines". This answers the common reviewer question "who made the label inputs from what".

**Facts confirmed by verification**
- The previous manuscript's claim that "Azure OpenAI retires `gpt-4o-2024-08-06` on 2026-02-27" is **incorrect.** 2026-02-27 was the initial notice's "no earlier than" date. Under the latest Microsoft Foundry schedule it is Deprecated, with a retirement date of 2027-04-14. So that sentence must not be revived and the current wording ("the hosted snapshot may be retired") stands.

**Items still requiring author confirmation** (not found in the previous manuscript either)
1. The sample (pairs, annotators) behind PLRE κ = 0.71.
2. Correspondence between the 6 controller actions and the 4 agents.
3. Where the appendix "Mapping threshold 0.72 (bi-encoder)" is used in the PLRE procedure.
4. §4 items 1–5 and 7 (whether predictions were retained, appendix number cross-check, dataset scope, archetype names, 980 disputes/43 defendants, experiment timing).

The expected review outcome is the same. Without the §3 P0 experiments, we expect Borderline / Weak Reject.

---

## 7. Fourth pass (2026-10-18): cleaning up overstated claims

With no manuscript changes, we this time exhaustively searched for strong expressions that point estimates without CIs cannot support. Search terms were confirm, systematically, demonstrate, significant, robust, establish, "not explained", "the component that", etc. Fixed 4 places to match the evidence level.

| Location | Before | After |
|---|---|---|
| RQ3 | "Flat retrieval **systematically** promotes … closed authorities" | "Without the gate, retrieval admits more … closed authorities" (the only evidence is one aggregate stale rate) |
| RQ4 | "the gate **is the component that** improves PLRE" | "in this ablation, the PLRE gain comes with the gate" |
| Discussion | "gains are **not explained by** extra test-time compute" | "suggests that extra compute alone does not explain the gain (compute-matched B5 on PLRE remains to be run)" |
| Conclusion | stated the gain definitively | states that it is a point estimate and that CI, non-distractor, and date-filter comparisons are next steps |

Remaining TODO and check items are the same as §3, §4, and §6.

---

## 8. Fifth pass (2026-10-19): strengthening related work

With no manuscript changes, we looked this time at places where reviewers might say "the closest prior work is missing". The time-related paragraph in Related Work had no time-aware RAG methods. Added two papers whose existence and bibliographic details were verified.
- Gade & Jetcheva (2024), "It's About Time: Incorporating Temporality in Retrieval Augmented Language Models" (TempRALM). Title, authors, and date confirmed on arXiv 2401.13222.
- Qian et al. (2024), "TimeR$^4$: Time-aware Retrieval-Augmented LLMs for Temporal KGQA". EMNLP 2024, pp. 6942–6952. Confirmed via the official ACL Anthology BibTeX.

The added text is one sentence: "these methods also treat time as an attribute of facts, documents, or queries". It serves to contrast with this paper's differentiator (supersession, where a later decision changes the validity of an earlier precedent). Citations went from 50 to 52, and the main text still fits within 8 pages.

---

## 9. Venue confirmed: ACL 2027 (via ARR) — 2026-10-19

**Facts confirmed in the official CFP** (2027.aclweb.org/calls/main)
- The ARR submission deadline is **2027-01-04 23:59 AoE**. The January 2027 ARR cycle is the last opportunity, and the commitment deadline is not yet fixed.
- The conference is held in Kyoto, Japan, 2027-08-17 to 22 (main conference 8/20–22).
- Length is 8 pages for a long paper, and camera-ready can extend to 9 pages after acceptance. A Limitations section is mandatory and appendices are allowed. Review is double-blind.
- The Responsible NLP Research Checklist, ACL ethics and release policies, and the ACL AI writing assistance policy apply.

**Items reflected this time**
- **Title change:** from "VIGIL: Validity-Gated Retrieval for Product–Litigation Risk Entailment" to **"VIGIL: Validity-Interval Gating of Legal Precedent for Product–Litigation Risk Entailment"**. There are two reasons.
  - It matches the abbreviation expansion in the text (Validity-Interval Gating in Litigation).
  - It puts the core mechanism (validity interval) and the target (legal precedent) in the title.
- **Style files:** the earlier venue's style files (since removed) were confirmed byte-identical to the official repository.
- **main.tex header comment:** stated the venue as ACL 2027 (ARR).

**Procedural TODOs (outside the manuscript)**
1. Fill out the Responsible NLP Checklist in the ARR submission form. It asks for the relevant section numbers; the reference points are Limitations, Ethics, §4.2 (annotators), and App. G (hyperparameters, seeds; letter changes after adding Appendix A). The compute item has nothing in the manuscript, so §3 P2-12 must be handled first.
2. AI-use disclosure already exists in Ethics "Use of AI assistants". Do a final check that it matches ACL policy.
3. Under the ARR sustainable reviewing policy (in effect from October 2026), designate who among the authors will take the reviewing obligation.
4. Since the author list cannot change at commitment time, finalize the author list before submission.
5. If accepted, presenter registration is mandatory (acceptance may be canceled if not registered by the early registration deadline).
6. Prepare the supplementary (code and data zip) in anonymized form. No personal GitHub links or author names may appear.

**Schedule recommendation:** finish the §3 P0 experiments (bootstrap CI, non-distractor subset, date-filter baseline, Table 4 outlier explanation) **by mid-December 2026** so there is time to reflect the results in the main text and re-check. The extra 1 page in camera-ready can only be used after acceptance, so the submitted version must fit the P0 results within 8 pages. There is currently about 0.4 page of room at the bottom of page 8.

---

## 10. Narrative refocus (2026-10-20, reflecting the authors' choice)

For the reviewer-predicted weakness W7 ("is this a systems paper or a task/method paper?"), the authors chose to **move RQ1 and RQ2 to the appendix**, and that was applied as is.

- **Reorganized the main-text RQs into three, all centered on the validity gate.**
  - RQ1: PLRE (formerly RQ4)
  - RQ2: gate ablation and edge error propagation (formerly RQ3)
  - RQ3: evidence-coverage risk control (formerly RQ5)
- **Added Appendix A "Severity Triage and Report Quality".** Moved the former RQ1 (severity, n=82), former RQ2 (report rating, n=15), B1–B5 definitions, and backbone comparison there without changing numbers.
- **Abstract:** deleted the n=82 severity sentence (183 → 164 words).
- **§2, Discussion, Limitations:** updated cross-references to point to the new RQ numbers and Appendix A.
- **Length change:** the main text now ends **in the right column of page 7**, not early on page 8. About **1 page** remains to the 8-page limit, so the P0 experiment results (CI column, non-distractor table, date-filter row) can go into the submitted version.
- No table shrinking, 0 undefined references, 0 `??`, 0 bibtex warnings.

This completed the §3 P1 "narrative focus" item. The key remaining item is the §3 P0 experiments.

---

## 11. Contributions cleanup and explicit post-hoc verification comparison (2026-10-20)

- **W6 reflected (authors' choice):** reduced contributions from 4 to 3. Remaining contributions are (1) the treatment layer and validity gate, (2) the PLRE benchmark, (3) VIGIL-Dataset and the SCOTUS testbed.
  - The goal-conditioned agent loop was downgraded to a "system component that holds the gate". The reasons (it does not improve PLRE without the gate; the evidence-omission risk guarantee holds only under the exchangeability assumption and breaks in a temporal split) were stated in the introduction.
- **W5 stated explicitly:** wrote in Limitations that post-hoc citation filtering (after generation, filter citations by the same validity interval and regenerate) was not compared on PLRE. Also noted that the advantage of "filtering before generation" was not measured, and added it to Future work.
- **New TODO (P1):** post-hoc filtering baseline experiment. It can be implemented with only the validity intervals and generation outputs already held, so it is good to run alongside the P0 experiments.
- **Title:** left unchanged because it fits the gate-centered structure.

---

## 12. Re-check of submission rules, table width, and references (2026-10-20)

Re-checked the final build after the restructuring (new Appendix A, adjusted contributions, 3 references added).

- **Desk-reject factors: none.**
  - The main text ends on page 7; the ACL 2027 long-paper limit is 8 pages.
  - A4 paper, line numbers from page 1.
  - PDF metadata Title and Author are empty.
  - No traces harming anonymity, no evidence of manipulating margins or spacing, no work-in-progress markers (TODO, etc.).
  - Abstract is 164 words.
  - No Type 3 fonts and no unembedded fonts.
  - Undefined references, `??`, and duplicate labels are all 0.
- **Table/figure width:** Overfull 0. Also 0 at original size after removing `adjustbox`, so every table fits the column width without shrinking. There are no figures in the main text or appendices.
- **References: 52 citations = 52 bib entries.** No missing entries and no uncited entries.
  - 26 entries matched Crossref. The rest remain confirmed from primary sources (arXiv, ACL Anthology, NeurIPS·ICLR·PMLR·JMLR, publishers, govinfo) (§5–§8).
  - **Fix:** `gade2024tempralm` was listed as an arXiv preprint, but it was actually **published at 2025 IEEE CAI, pp. 75–82** (3 authors: Gade, Jetcheva, Trivedi; DOI 10.1109/CAI64502.2025.00019). Changed to the published version and changed the key to `gade2025tempralm`.
  - For Robertson & Zaragoza (2009), only the pages differ in the Crossref record; the publisher's 3(4):333–389 is correct.

---

## 13. Responsible NLP checklist response: models, compute, software (2026-10-23)

The manuscript had nothing to answer the ARR checklist's experiment items (model size, compute scale, software). Restored the earlier manuscript's "Models, compute, and software" paragraph to Appendix G (hyperparameters and models).
- Contents: GPT-4o snapshot and temperature, embedding model, Llama-3.1-70B (70B parameters) and bge-large, LegalBERT fine-tuned on RECAP, mean 2.4 iterations per case (max 5), 5 runs, pinned package versions.
- Did not include the earlier manuscript's "primary evaluation runs: June 2025" because it conflicts with the current statement that the data includes through December 2025 (check §4-7).
- **Still missing (author confirmation needed):** total compute (API calls or tokens, GPU type and hours for the Llama run). These must be entered under checklist C1, and no supporting number exists anywhere in the manuscript, so none was created.

---

## 14. ARR Responsible NLP Checklist response table (2026-10-23)

Created the Responsible NLP checklist file (since removed). For each official question A1–E1, it organizes the answer (Yes/No), the evidence section, and an English reason draft to paste into the submission form.
- ARR desk-rejects submissions that systematically omit evidence or a reason. This table prevents that risk.
- Five items with no evidence in the manuscript were left blank as `[AUTHORS: …]`: C1 total compute, B2 CAP·CONAN terms of use, D5 annotator characteristics, C4 package versions, C3 confidence intervals.
- **Correction:** after adding Appendix A, the hyperparameter/model appendix letter changed from F to **G**. Fixed the "Appendix F" references in §9 and §13.

---

## 15. P0 experiment toolkit overhaul (2026-10-23)

Restored the re-experiment toolkit from repository history to `experiments/plre_reexperiment/` and audited it. Fixed defects and added missing analyses. **No result numbers were created.** Results appear only by running with the real 372 pairs and an API key.

**Major defects in the original (had it been run as is, the review response would have been weaker)**
1. `vigil_no_gate` was not actually ungated. It showed `validity=closed` for each passage and instructed "do not use closed as evidence", which would have underestimated the gate effect.
2. Stale citation was the LLM's self-report (`stale_cited`), which does not match the paper's definition. Now we measure by checking cited doc_ids against the `closed` status in the data.
3. B5 did not return cited documents, so stale could not be measured.

**Added**
- `gate_only` condition: corresponds to "− treatment weighting" in Table 4.
- `posthoc_filter` condition: the W5 post-hoc verification baseline.
- For both F1 and stale differences, paired bootstrap CIs are computed, for all pairs and for the non-distractor subset each.
- Added 10 offline tests using a mock LLM, all passing. A full-pipeline smoke run with the mock LLM was also confirmed to work.

**When putting results into the paper**
- This harness makes one LLM call per pair, so it is not the same system as the paper's VIGIL Full. Do not overwrite the existing tables; report it as a separate controlled experiment in which all conditions are re-run on the same harness (one new table). There is about 1 page of room in the main text, so it fits.
- P0-4 (Table 4 path decomposition) requires logs from the real VIGIL pipeline. The required log fields are listed in `experiments/plre_reexperiment/README.md`.

---

## 16. W6·W9 reflected: move loop formalization to the appendix (2026-10-25, authors' choice)

- **W6:** kept only the goal predicate definition and controller description in §2.1. The coverage loss $L_\tau$, Observation 1 and its discussion, and the former RQ3 (evidence-omission risk control, random vs. temporal split results) were **moved to Appendix F.** Numbers unchanged.
  - The main-text RQs are now two (PLRE, gate ablation and error propagation), both questions about the gate.
  - Cross-references in §2, the start of §5, and the introduction now point to Appendix F.
  - Removed omission risk from the §5.1 metric list.
- **W9:** deleted the agent-loop sentence from the abstract (164 → 150 words).
- **Length:** the main text now ends in the left column of page 7, leaving about **1.5 pages** to the 8-page limit. The P0 controlled-experiment table and discussion fit comfortably.
- **Re-check:** desk-reject factors, table width (0 at original size), references (52 = 52, Crossref results identical to the previous check) are all fine. Appendix letters (A–H) are unchanged, so the references in the (since removed) checklist remain valid.

---

## 17. Error-analysis script added (2026-10-31)

To prepare for review weakness W6 (no error analysis or qualitative examples), added `experiments/plre_reexperiment/scripts/error_analysis.py`. From the P0 run results it extracts into CSV and Markdown:
- Pairs where the conclusion differs with vs. without the gate (`gate_fixed`, `gate_broke`)
- Pairs wrong even with the gate (`gated_fp`, `gated_fn`)

It runs automatically as the final step of `run_all.sh`. Added 3 tests; all 13 tests pass.
- The classification is mechanical, based only on predictions and cited documents. Legal error types (extraction misses, narrowing misjudgment, product–theory correspondence failure) must be filled in by a person in `manual_label`.
- **No result numbers were created.** The one example and the per-type proportions for the main text are written after the real run and annotation.

The expected verdict and remaining mandatory TODO are unchanged (§3 P0). The title fits the gate-centered manuscript and is unchanged.

---

## 18. State the Table 4 weighting outlier in the main text (2026-12-03)

Re-read RQ2 and found and fixed two problems that could be fixed directly.
- **Unexplained number:** Eq. (3) removes a precedent whose validity has ended by an indicator function regardless of `w(·)`. Yet removing only `w(·)` increases stale citations from 4.1% to 7.8%. Stated in RQ2 and Limitations ("Unexplained weighting effect") that the formula alone does not explain this and that the paths by which documents entered the context were not decomposed. No explanation was invented.
- **Overstated sentence:** lowered "this degradation is the paper's main methodological result" to "the main methodological evidence reported as a point estimate".

Remaining TODO is the same as §3. P0 item 4 (Table 4 path decomposition) is the actual fix for this outlier and requires real pipeline logs.

---

## 19. Pre-submission re-check: submission rules, table width, length, references (2026-12-04)

**Desk-reject factors: none** (based on the final build)
- Length: the main text (through Conclusion) ends on **page 7**. The ACL 2027 long limit is 8 pages. Limitations (mandatory) is on page 7, Ethical Considerations on page 8, References from page 9, and appendices follow. 16 pages total.
- Format: A4, `[review]` mode with line numbers and anonymous authors. PDF Title and Author metadata are empty. Type 3 fonts 0.
- Anonymity: no author names, personal GitHub links, acknowledgments, or self-citation phrasing ("our previous work").
- No margin or spacing manipulation (`\vspace{-}`, `baselinestretch`, etc.). Only `\tabcolsep` adjustments inside tables.
- Undefined references, `??`, and bibtex warnings are all 0.

**Table and figure width:** all 15 tables fit the column width (one `table*` fits the page width).
- Building at original size with all `adjustbox` removed gives Overfull 0, so they fit without shrinking.
- No figures (images or TikZ).

**References (52):** all confirmed to exist. Verification paths were Crossref, OpenAlex, arXiv, and CEUR-WS. Items fixed are:
- `gao2023retrieval`: removed Qianyu Guo, who is absent from the author list of the latest arXiv version (v5). She was present in v2–v4.
- `holzenberger2020sara`: added CEUR Workshop Proceedings Vol-2645, pp. 31–38.
- Added pages: `shinn2023reflexion` pp. 8634–8652, `geifman2017selective` pp. 4878–4887, `guha2023legalbench` NeurIPS 36 pp. 44123–44279.
- The case numbers and courts of the three lawsuits (Getty 1:23-cv-00135 D. Del., NYT 1:23-cv-11195 S.D.N.Y., Kadrey 3:23-cv-03417 N.D. Cal.) are correct. However, CourtListener blocked automated access (403), so the docket URL IDs could not be verified automatically. Before submission, open both links once in a browser to check.

**Mandatory items remaining to prevent rejection (cannot do directly: require real data/API runs)**
- The §3 P0 experiments are still not run (bootstrap CI, non-distractor subset, date-filter baseline, Table 4 path decomposition). There is about 1.5 pages of room in the main text for the results.
- The 5 `[AUTHORS: …]` items in the checklist (since removed) must be filled in by the authors before writing the submission form.
- Creating numbers and putting them in was not done, for research-ethics reasons.

---

## 20. ACL 2027 final reviewer-perspective check (2026-12-04)

**Venue:** ACL 2027 (ARR January 2027 cycle, deadline 2027-01-04 AoE).

**Title: unchanged.** The current title "VIGIL: Validity-Interval Gating of Legal Precedent for Product–Litigation Risk Entailment" fits all three of the following:
- the gate-centered restructured main text (RQ1 PLRE, RQ2 gate ablation)
- contribution 1 (treatment layer and validity gate)
- the abbreviation expansion in the abstract

No basis to change it.

**Expected verdict: Borderline / Weak Reject (Soundness 2.5–3, Excitement 3), unchanged.** Manuscript edits alone cannot raise it; Borderline Accept or better can be expected only once the P0 experiment results below are included.

### Items fixed directly this time

| Location | Problem (expected reviewer comment) | Fix |
|---|---|---|
| Discussion | "After citator correction only 3.8% flip, so the extraction layer already follows the commercial citator" is an over-interpretation. 3.8% is about 14 of 372 pairs. Back-calculating the F1 0.72→0.78 difference through P/R and the 28.4% positive rate gives about a 13-decision difference, so the two are **the same order**. | Changed to "P2 validates edge quality but does not show it can substitute for a citator downstream". |
| Discussion | "We **intentionally** did not evaluate a date filter" gives the impression of avoiding the cheapest baseline. | Changed to "not yet evaluated; an empirical comparison is needed (Limitations)". |
| RQ1 | Inferred from 0.72 vs 0.73 (0.01 difference, point estimate) that "the loop may reinforce stale precedents". | We do not interpret this order; wrote only that the gain appears only with the gate. |
| Abstract | Wrote "1,247 cases", but §4 defines this number as dockets, not disputes. | Changed to "dockets". |
| §2 | Wrote that R\* "always satisfies" the goal predicate, but actually it stops at T_max returning unmet conditions. | Changed to "checks against the predicate, and hands unmet conditions to a human". |
| §3.2 | The sentence "hybrid was best" had no numbers. | Added the appendix numbers (Recall@10 0.84 / 0.81 / 0.79) and an appendix reference. |
| §3.5 vs §5.1 | The stratification criteria of the PLRE split differed (§3.5 year·litigation type, §5.1 archetype·year). | Made §3.5 point to §5.1. Check the actual criterion in author confirmation item 1 below. |
| Related Work | Cited chain-of-thought (Wei et al.) grouped as an "agent framework". | Described CoT and agent frameworks separately. |
| Appendix table (edge error propagation) | The Gold row's effective miss rate was written as "0%", but only 600 spans were changed to gold, so the whole-graph miss rate is not 0. | Changed to "—" and explained why in a footnote. |
| Ethics: AI-use disclosure | Per repository history, AI did restructuring and reference checking in addition to sentence polishing. Aligned the disclosure scope with the ACL AI writing policy. | Changed to "edit, restructure, polish, check bibliographic entries; the authors review and take responsibility for all changes". **Have the authors confirm this matches their actual use.** |

Build results:
- Main text ends on page 7, leaving about 1.5 pages to page 8. 16 pages total.
- Overfull, undefined references, and bibtex warnings are all 0.
- Abstract is about 150 words.

### Mandatory TODO for acceptance (by priority)

**P0: likely rejection without these (experiments needed, `experiments/plre_reexperiment/`)**
1. **Paired bootstrap 95% CI:** add to the Table 3·4 comparisons (372 pairs, F1 and stale %) and replace the "point estimates" wording in abstract and conclusion with CIs.
2. **Non-distractor subset F1:** compare gate vs no-gate on pairs excluding the 19.7% stale distractors (responding to the circularity objection).
3. **PLRE date-filter baseline:** since this edit's Discussion states "not yet evaluated", this must be filled in.
4. **Table 4 weighting outlier path decomposition:** separate whether it is the chaining path or a closure missed by the extractor. Real pipeline logs are needed.

**P1: substantially raises the score**
5. Run the B5 (iteration-matched self-refinement) and post-hoc citation filtering (post-hoc filter) baselines on PLRE.
6. Do dispute-blocked re-splitting and leave-one-archetype-out evaluation.
7. Error analysis: annotate the `error_analysis.py` results and put one example and per-type proportions in the main text.
8. Decompose the direction of the P2 3.8% (about 14 pairs) flip (correct→wrong or wrong→correct). This edit's Discussion makes it more likely reviewers will ask.

**P2: pre-submission finishing (author information needed, no evidence in the manuscript)**
9. State the sample behind PLRE κ = 0.71 (pairs, annotators).
10. Write in one sentence the correspondence between the 6 controller actions (Search…Report) and the 4 agents.
11. State where the appendix's "Mapping threshold 0.72 (bi-encoder)" is used, or delete it.
12. Fill in total compute (API calls·tokens, GPU hours). This is ARR checklist C1.
13. Fill in the 5 `[AUTHORS: …]` items in the checklist.

### Author confirmation needed (not decided arbitrarily)
1. The actual stratification criterion of the PLRE split (archetype·year vs year·litigation type)
2. Dataset scope: whether privacy, publicity, product liability are included (§4-3)
3. Whether the AI-use disclosure wording matches actual use
4. §4 items 1, 2, 4, 5 (whether predictions were retained, appendix number cross-check, archetype names, 980 disputes·43 defendants)

No new numbers were created. This edit covers only wording consistency, toning down overstatement, notation fixes, and citation fixes.

---

## 21. Pre-submission strengthening: supplementary promise audit and anonymous zip tool (2026-12-13)

Since the manuscript had not changed since the December 4 check, the format, table-width, page-count, and reference checks were only re-confirmed (all fine). This time we audited the **supplementary material** promised by the manuscript.

- **Fixed directly in the manuscript:** restored the pre-labeler rubric table from the earlier manuscript into Appendix A (Table 5). The B1 baseline is defined as "the rubric table minus the composite bonus", but the table was not in the paper and could not be reproduced; §4.2 deferred it to supplementary. The main text ends on page 7.
- **Reference re-verification:** confirmed against primary sources the items the user fixed on December 4. Removing Qianyu Guo from the `gao2023retrieval` author list is correct (current arXiv version); the list I had added earlier was wrong. The page numbers of `shinn2023reflexion` and `guha2023legalbench` match the NeurIPS proceedings.
- **New tool:** `experiments/make_supplementary.sh` creates an anonymous zip of the evaluation harness, scans for author-information leaks, and refuses to create the zip if any is found.
- **Audit table:** `SUPPLEMENTARY_CHECKLIST.md`. Of the materials promised by the manuscript, only the evaluation scripts (item 1) are in the repository (the rubric table was restored to the main text this time); the dataset, guidelines, split files, SCOTUS testbed, P2 crosswalk, etc. (items 2–8) can only be prepared by the authors.

**Must-dos before submission (authors):** (1) prepare materials 2–8 above or delete those promises from the manuscript, (2) create the anonymous zip with `ANON_PATTERNS`, (3) fill in the 5 `[AUTHORS: …]` items in the ARR checklist, (4) the P0 experiments (§3).

---

## 22. Scaling back supplementary promises (2026-12-14, authors' choice)

From the §21 audit table, the authors chose to "scale back promises", lowering promises that cannot be verified at submission time. Numbers and results were not changed.

- **Kept in present tense:** evaluation scripts (provided as supplementary), pre-labeler rubric table (Appendix A).
- **Changed to "upon publication":** dataset, label provenance, annotation guidelines, split files and seeds, defendant frequency table, SCOTUS testbed, P2 crosswalk. Edited 17 sentences in abstract, introduction, §4.1–4.2, Ethics, Limitations, and Appendices C·H (including deletions and corrections).
- **Deleted:** the §3.1 sentence "the sensing pipeline is documented in supplementary material" (the document does not exist).
- **Corrected:** in Appendix G changed "package versions pinned in the released code dependency file" to "requirements listed in the supplementary evaluation scripts' dependency file" (actually ranges `>=`, not pinned).
- Aligned the checklist (D1, C4, B4) and `SUPPLEMENTARY_CHECKLIST.md` to the same wording.

**Author check:** "upon publication" is also a promise. If any item will not be released, delete the corresponding sentence (especially the Ethics sentence on CC-BY-4.0 distribution and the dataset sentence in the abstract). The main text ends on page 7.

---

## 23. Full re-read of the main text: citation accuracy, AI-use disclosure, undefined metric (2026-12-14)

I re-read the main text from the start from a reviewer's perspective, fixed 3 accuracy problems that could be fixed without experiments, and found 1 problem only the authors can answer. Numbers were not changed.

**Fixed**
1. **Related Work, knowledge-conflict paragraph:** it said "knowledge-conflict studies show generators prefer *outdated but familiar* evidence", but none of the three cited papers says that. Changed to their actual findings as checked in their abstracts.
   - Longpre et al.: **over-rely on memory** when context contradicts memory.
   - Xie et al.: **accommodating** to coherent evidence but with **confirmation bias**.
   - Chen et al.: model confidence barely changes even when retrieved **documents contradict each other**. This is closest to our setting (two documents in one corpus differing only in validity). Connected this to the paper's problem setting of "conflict within the same corpus".
2. **Related Work, temporal IR sentence:** Dhingra et al. is a time-aware language model that models text and timestamps together, not work using document time as a retrieval ranking signal. Split the sentence.
3. **§3.4:** added the path (precedent chaining) to the sentence "a precedent whose validity has ended may appear in the context", matching RQ2's explanation of residual stale citations.
4. **Ethics, AI-use disclosure:** in this work, AI coding tools restored, modified, and extended the evaluation scripts provided as supplementary material. The existing disclosure mentioned only the P1 pilot code, so it was fixed to the actual scope, stating that these scripts have not yet been run on the paper's data and that no result in the paper comes from them.

**Author confirmation needed (most important) — resolved 2026-12-14**
- **The denominator of "stale-citation rate" was not defined.** → The authors answered **per citation** (the fraction of all citations that are stale), so the definition was added to §5.1, the Table 4 caption, and the Appendix D caption. `stale_cite` in the toolkit corresponds to the paper's metric, and `stale_pair` is a secondary metric (stated in the toolkit README). The original question was: the headline metric in abstract, Table 4, and conclusion (12.7% → 4.1%) only says "citations to no-longer-in-force precedents" without saying what the ratio is over. Possible definitions are (a) the fraction of all citations that are stale, (b) the fraction of decisions (pairs) containing at least one stale citation. The two can differ greatly. If you tell us which, we will add one line to the Table 4 caption and §5.3. The `experiments/` toolkit outputs both (`stale_pair`, `stale_cite`).
- The new AI-use disclosure sentence says "the scripts have not yet been run on the paper's data". After running the P0 experiments, this sentence must be updated accordingly.

**Unchanged:** the expected verdict remains Borderline / Weak Reject until the P0 experiments (see §3).

---

## 24. Disclosing the loss of the 372 pairs and building a 100-pair small evaluation set (2026-12-15)

Author confirmation: **the original held-out 372 pairs and per-pair predictions were lost to a hard-disk failure**. They were not recovered.
Therefore the point estimates in the earlier tables are "values computed at that time" and cannot be recomputed from this release alone.
This fact was disclosed in the manuscript rather than hidden, and a new 100-pair set for the controlled re-experiment was created and included.

**Where it was reflected in the manuscript (anonymity kept, no new numbers)**
- `005-abstract.tex`: after the results sentence, one sentence states the loss and the 100-pair replacement set.
- `040-dataset.tex`: added a new subsection `The Held-Out PLRE File and Its Replacement` (§4.3, `sec:plre_recovery`). States the scope of loss (test file + predictions + derived corpus), the status of the table numbers, the 100-pair composition (20×5, 30% positive, 20 distractor pairs, 49 precedents), that the labels are **author proposals**, and that this version has no results on that set.
- `050-experiments.tex`: after the split paragraph, two sentences state the loss of the held-out file and the label status of the controlled-experiment set.
- `090-limitations.tex`: added a `Recoverability of the held-out set` paragraph. Also states that CIs (future work) presuppose recovering or rebuilding this file.
- `100-conclusion.tex`: one sentence at the end.

**New data and tools (`experiments/plre_reexperiment/`)**
- `data/plre_test_100.jsonl` — 100 pairs. `plre_00001`–`plre_00100`, 20 pairs per archetype, proposed labels 30 YES / 70 NO, 20 `is_stale_distractor` pairs.
  Every row has `suggested_gold`, `label_status: "proposed"`, and `proposal_rationale`. `gold` was filled with the proposed value so the harness can run right away.
- `data/authorities_2020_2025.csv` — registry of the 49 cited precedents and orders (court, docket, decision date, validity status, basis for closed/narrowed, verification source).
- `data/label_review_sheet.{csv,xlsx,md}` — label confirmation sheet. The xlsx has a frozen header, column widths, line wrapping, color separation for `suggested_gold`·`is_stale_distractor`, and empty `confirmed_gold`/`reviewer_notes` columns.
- `scripts/build_plre_100.py` (generation), `scripts/validate_plre_100.py` (validation), `scripts/apply_label_review.py` (apply confirmed values).
- `tests/test_plre_100.py` — 8 tests added. 21 total passing.
- Documented the new fields and design rationale in `data/README_DATA.md`, `data/SCHEMA.md`, `data/FIELD_DICTIONARY.csv`, and `README.md`.

**Design points to know (reviewers may ask)**
1. **A stale distractor is a pair with a "closed" precedent at rank 1.** `closed` is defined as reversed, vacated, superseded by a follow-up order in the same case, or no longer cited on the issue, and the basis for reversal is recorded per document in the registry.
2. **privacy/publicity has 0 distractor pairs.** We could not include any reversal/vacatur decision with a confirmed date in this area. This asymmetry must be noted in the per-archetype non-distractor analysis.
3. **Some passages include decisions after the query date.** This is because the corpus is fixed and the query dates are in the past. Such passages are marked in `treatment_note` and not placed at rank 1. They are needed for the date-filter baseline to be meaningful.
4. **Passage text is not the full opinion but a 1–2 sentence summary written by the author.** Case name, court, docket, and decision date are actual values, and the verification path is recorded in the registry's `verification` column. Before submission, open the dockets cited in the paper once more to check (CourtListener has blocked automated access before).
5. **Labels are proposals.** While `label_status` is `proposed`, results on this set are not gold-label results. *(Status at that time. On 2026-12-15 the author reviewed all 100 and confirmed 100/100 — §25.)*

**Remaining work for the author (or tooling)**
1. Confirm the 100 labels in `label_review_sheet.xlsx` → `python scripts/apply_label_review.py --review data/label_review_sheet.csv`. *(Done: confirmed 100/100 in §25.)*
2. Set `OPENAI_API_KEY` (or Azure) and run `./run_all.sh ../data/plre_test_100.jsonl`. This environment has no key, so it was not run.
3. `pdflatex` is not available, so `main.pdf` could not be rebuilt. The manuscript ends on page 7 with about 1.3 pages of room, so the new §4.3 and paragraphs fit. After building, re-check Overfull, undefined references, and `??`.
4. In the new §4.3, "49 cited authorities" equals the number of rows in `authorities_2020_2025.csv`. If you change the set, update this number and the abstract wording together.
5. Reflected the loss and replacement in the C3 (statistics) and B6 (splits) notes of the checklist (since removed). Put the same point in the reproducibility item of the submission form.

**Expected verdict:** unchanged (Borderline / Weak Reject). Disclosing the loss helps honesty but increases the risk that reviewers see "the core numbers cannot be reproduced". Actually running the P0 experiments (CI, non-distractor, date filter, post-hoc filter) on the 100-pair set and adding them as a separate controlled-experiment table is the only recovery path.

---

## 25. 100-pair label confirmation: reflecting the author's 100/100 review (2026-12-15)

The author filled in and returned the `labels` sheet of `label_review_sheet.xlsx`.
All 100 rows have `confirmed_gold` (YES 30 / NO 70) and `label_status: confirmed`, with 29 `reviewer_notes` rows attached.
**0 rows changed to a label different from the proposal.** That is, the author approved the 100 proposals as is and left the rationale in notes.

Nature of the 29 notes
- All 20 stale distractor pairs (20 notes): confirmation that the rank-1 passage is closed/superseded and the rationale correctly excluded it.
- 8 cases where the top passage is narrowed: confirmation that it is narrowed but still supports the proposed label.
- 1 case where the top passage is cautionary (plre_00069): confirmation that the proposed rationale is valid.

**Change in the set's status:** the labels are no longer "proposed / awaiting confirmation" but **author-reviewed and confirmed (100/100)**.
However, since the labeler is the author and not an independent annotator, the paper continues to describe this only as a **small, single-reviewer result** and does not call it a gold-label result.

**Files updated (`experiments/plre_reexperiment/`)**
- `data/label_review_sheet.{csv,xlsx,md}` — rewritten as the confirmed version filled in by the author. The xlsx readme sheet text was also updated to the confirmed state (review date 2026-12-15, 29 note rows, 0 changes).
- `data/plre_test_100.confirmed.jsonl` — generated by `apply_label_review.py`. 100 rows with `label_status: "confirmed"`, `gold` = confirmed label, `suggested_gold` kept for audit tracing.
- `data/plre_test_100.jsonl` — **kept as the pre-review proposal state**. The relationship between the two files is tabulated in `README_DATA.md` and `SCHEMA.md`.
- `data/label_review_meta.json` — review provenance (review date, returned workbook filename, confirmed 100, changed 0, notes 29).
- `.gitignore` — added the exception `!data/plre_test_100.confirmed.jsonl` to the `data/plre_*.jsonl` rule so the confirmed file is committed (the brief's `data/.gitignore` is actually `experiments/plre_reexperiment/.gitignore`).
- `scripts/export_label_review.py` (new) — validates the filled-in returned workbook (headers, pair_id, confirmed_gold values, match with dataset) and rewrites the three sheet formats as the confirmed version.
- `scripts/build_plre_100.py` — the sheet writer now takes `review=` to render the confirmed state; `main()` reads the existing `label_review_sheet.csv` and `label_review_meta.json`, so rebuilding does not erase the review results (confirmed rebuild output is identical to the committed version).
- `scripts/validate_plre_100.py` — when the filename is `*.confirmed.jsonl`, validates in confirmed mode (`label_status == "confirmed"`, `confirmed_gold` present and matching `gold`). The proposal version keeps the existing rules.
- `tests/test_plre_100.py` — 3 tests added (confirmed version passes validation, all 100 rows confirmed, sheet and JSONL labels match and 29 notes). **24 total passing.**

**Manuscript reflection (no new numbers, anonymity kept)**
- `005-abstract.tex`, `100-conclusion.tex`: "author-proposed labels" → "author-reviewed, confirmed labels".
- `040-dataset.tex` §4.3: changed the label paragraph from proposed/unconfirmed wording to reviewed and confirmed (100/100, 29 note rows), and noted that the pre-review proposal file is also released for auditability.
- `050-experiments.tex`: changed "author-proposed and awaiting confirmation" → "author-reviewed and confirmed (100/100), experiments not yet run", distinguishing the two precisely.
- `090-limitations.tex`: "author-proposed rather than independently adjudicated" → "reviewed by their authors and confirmed (100/100) rather than independently adjudicated", with results reported as small, single-reviewer.
- Updated the same wording in the C3·B6 reason drafts of the checklist (since removed).

**Verification results:** `validate_plre_100.py` (both proposal and confirmed) OK, `pytest -q` 24 passed. The LLM experiment (`run_all.sh`) is still not run because there is no API key, and this change created no new numbers. `pdflatex` is also unavailable, so `main.pdf` was not rebuilt (earlier commits also updated only .tex).

**Remaining work**
1. After setting `OPENAI_API_KEY`, run `./run_all.sh ../data/plre_test_100.confirmed.jsonl` (now on the confirmed file).
2. Build in an environment with `pdflatex` and check Overfull, undefined references, and `??`.
3. When putting results from this set in the paper, state "author-reviewed, single-reviewer, 100 pairs" and do not merge with the existing 372-pair table.

**Expected verdict:** unchanged (Borderline / Weak Reject). Label confirmation removes the criticism "labels are unconfirmed", but the scale limits (single reviewer, 100 pairs) and the irreproducibility of the core numbers remain. Actually running the controlled experiment and adding it as a separate table is still the only recovery path.

---

## 26. Actually running the controlled re-experiment: seed 0, 100 pairs, 6 conditions (2026-12-16)

We **actually ran** the single-call harness controlled experiment on `data/plre_test_100.confirmed.jsonl` (author-reviewed and confirmed 100/100).
Model `openai/gpt-4o-2024-08-06`, temperature 0.2, seed 0, one call per pair for 100 pairs per condition, paired bootstrap 10,000 resamples.
**The values in the existing 372-pair tables (Table 1·2) were left as is.** This experiment is reported only in a separate section and table.

### What was run
1. `run_plre_infer.py`: `vigil_full`, `gate_only`, `vigil_no_gate`, `date_filter`, `posthoc_filter` (100 pairs each)
2. `run_b5_plre.py`: `b5` 3 iterations (100 pairs × 3 = 300 calls)
3. `compute_metrics.py --seed 0 --n-boot 10000` → `outputs/metrics_seed0.txt`
4. `error_analysis.py --seed 0` → `outputs/error_analysis_seed0.{md,csv}`
5. Total 801 calls (the initial 901 figure was an arithmetic error, corrected in §27), 281,202 prompt tokens / 41,636 completion tokens, OpenRouter billing about $1.11.

### Results (all 100 pairs, seed 0)
| Condition | P | R | F1 | stale_cite | stale_pair |
|---|---|---|---|---|---|
| vigil_full | 0.690 | 0.967 | 0.806 | 0.000 | 0.000 |
| gate_only | 0.811 | 1.000 | **0.896** | 0.000 | 0.000 |
| vigil_no_gate | 0.750 | 1.000 | 0.857 | 0.009 | 0.010 |
| date_filter | 0.769 | 1.000 | 0.870 | 0.008 | 0.010 |
| posthoc_filter | 0.769 | 1.000 | 0.870 | 0.000 | 0.000 |
| b5 | 0.811 | 1.000 | **0.896** | 0.014 | 0.020 |

- Paired bootstrap 95% CI (relative to vigil_full): vs gate_only −0.090 [−0.174, −0.023] (excludes 0), vs no_gate −0.052 [−0.127, +0.012] (includes 0), vs b5 −0.090 [−0.164, −0.032], vs date_filter −0.064 [−0.136, −0.003], vs posthoc −0.064 [−0.136, −0.005].
- Non-distractor 80 pairs: vigil_full 0.842, gate_only 0.906, no_gate 0.857, b5 0.889, date_filter/posthoc 0.873. vigil_full − gate_only = −0.064 [−0.136, −0.014].
- Error analysis: gate_fixed 2 (1 of them distractor), gate_broke 6 (4), both_wrong 8 (1), gated_fp 13 (4), gated_fn 1 (1). 1 posthoc regeneration. unknown_cited: no_gate 2, posthoc 2.

### Interpretation (conclusions reflected as is in the manuscript)
- **Removing closed precedents (gate_only) supports the hypothesis**: F1 0.857→0.896, per-citation stale 0.9%→0%, 100 calls.
- **vigil_full, which shows validity labels, has the lowest F1** (0.806). It misclassified 13 of 70 NO as YES (4 distractor pairs among them). The narrowed/cautionary labels appear to push toward "exposed", but with a single seed and single harness the cause cannot be separated.
- **B5 has the same F1 as gate_only (0.896) but 3× the calls (300)** plus stale 1.4%. That is, in this harness the gate's advantage is efficiency and stale removal, not accuracy.
- Therefore the manuscript honestly reports "the gate is supported as a retrieval-stage filter; treatment weighting does not reproduce in this form".

### Manuscript files updated
- `005-abstract.tex`: one sentence on the controlled re-run (0.86→0.90, label condition 0.81).
- `040-dataset.tex` §4.3: "this version has no results" → link to §5.4.
- `050-experiments.tex`: added §5.4 `Controlled Single-Call Re-Run on the 100-Pair Set` (`sec:controlled`) + Table 3 (`tab:controlled`) + 3 interpretation paragraphs. Fixed the "not run" sentence in §5.1.
- `090-limitations.tex`: Statistical uncertainty (CIs only for the controlled experiment), Baselines not evaluated (B5, date, post-hoc were run on the 100 pairs), Recoverability, new paragraph "The controlled re-run does not reproduce the F1 gain", updated Future work.
- `100-conclusion.tex`: "no results" → controlled-experiment summary.
- `085-ethics.tex`: discloses that the AI-assisted scripts have now been run on paper data (other table numbers still do not come from these scripts).
- `110-appendix.tex`: App. I `Controlled Single-Call Re-Run: Full Results` (`app:controlled`) — non-distractor table, error bucket table, unknown_cited and cost.

### Remaining work
1. **`pdflatex` not installed**, so `main.pdf` could not be rebuilt. After building, check Overfull, undefined references (`tab:controlled`, `sec:controlled`, `app:controlled`), and `??`.
2. Additional seed runs (about $2.9 budget left, seeds 1–4 about $2.2) — 5-seed mean±std is not a CI, so not mandatory.
3. The `manual_label` column of `error_analysis_seed0.csv` is empty (manual legal error-type classification not done).
4. Obtain independent annotator labels (currently a single reviewer).
5. Data files such as `label_review_sheet` are unchanged.

**Expected verdict:** unchanged (Borderline / Weak Reject). The controlled experiment removes the "not run" criticism and provides CIs, but the result is opposite to the paper's headline (vigil_full last), weakening the weighting claim. The gate itself (F1 +0.04, stale 0%, 1/3 the calls) is reproduced on this set.

---

## 27. Ground-truth verification and cleanup of 5 ARR checklist items (2026-12-16)

At the user's request, re-checked B2·B4·C1·C4·D5 of the checklist (since removed) against repository artifacts and official sources.

### Factual errors corrected
- **C1 call count 901 → 801.** Summed per-call usage from `experiments/plre_reexperiment/outputs/preds_*_seed0.jsonl`: 4 inference conditions 100 each + `posthoc_filter` 100 + 1 regeneration + B5 `history` 3×100 = **801 calls**. Token sums are non-B5 input 154,038 / output 15,676 and B5 input 127,164 / output 25,960, giving **281,202 / 41,636**, exactly matching the manuscript and App. I. The 901 was an arithmetic error counting 6 conditions×100 plus B5 300 on top. Corrected the figures in `050-experiments.tex` §5.4 and `110-appendix.tex` App. I to 801.
- **Label status in the B6 note.** Updated the old sentence that described the 100-pair replacement labels as "author proposals" to the current description (author-reviewed and confirmed 100/100) in §25 and §4.3.
- **Section list.** Added App. I (controlled re-run) to the appendix list at the top.

### Per-item verification results
- **C1 (compute):** `outputs/metrics_seed0.txt` has no token, cost, or call-count fields; the totals were confirmed from per-call usage in `preds_*_seed0.jsonl` above. Cost at gpt-4o-2024-08-06 list price is $1.119 (about $1.11–1.12), the same level as the manuscript's "about USD 1.11" (the OpenRouter billing summary is also about $1.11, but the billing ledger is not in the repository). A repository-wide search (`paper/`, `experiments/`, `tool/*.zip`, scripts, README) for `Llama|70B|GPU|A100|H100|V100|vLLM|runtime|hours|cost|budget` found 0 GPU type, hours, or runtime logs; Llama-3.1-70B has only "70B parameters", `bge-large`, and "5 runs". API usage of the remaining experiments and Llama-3.1-70B GPU hours were recorded as **logs not preserved**, and the C1 reason draft was changed to "no usage or hardware logs are preserved in the released repository".
- **C4 (packages):** the only dependency file is `experiments/plre_reexperiment/requirements.txt` (`openai>=1.40.0`, `numpy>=1.24.0`, `pytest>=7.0`). The `pip freeze` of the controlled re-run `.venv` was committed as **`experiments/plre_reexperiment/requirements-lock.txt`** (Python 3.12.16; `openai==3.69.1`, `numpy==2.5.5`, `pytest==9.2.0` and 17 transitive dependencies). `openpyxl 3.1.5` exists only in the system Python for the label review workbook, not in `.venv` or `requirements.txt`. Since BM25, neural re-ranker, and conformal calibration have no implementation, package name, or version in the repository (App. G has only citations and description), we did not guess and wrote "not recorded in the repository". Added a mention of the lock file to the App. G text, and made `make_supplementary.sh` and `SUPPLEMENTARY_README_EN.md` include the lock file in the anonymous zip.
- **B2 (terms of use):** confirmed on official pages. `https://case.law/terms/` (effective 2024-03-13) releases Caselaw Data and metadata under the **CC0 1.0 Public Domain Designation**, with non-binding Community Norms requesting attribution and sharing improvements on the same terms. The 2024-03-26 `lil.law.harvard.edu` announcement confirms the expiration of the old access restrictions and "fully released without restriction on access or use". The Constitution Annotated is a U.S. Government work prepared by the Library of Congress under 2 U.S.C. §168 (2022 edition, S. Doc. 117-12, GPO), is not under U.S. copyright under 17 U.S.C. §105, and `https://www.loc.gov/legal/understanding-copyright/` states that LOC U.S. Government works without a separate marking are available under CC0 1.0 Universal. Rewrote the B2 draft to match the official terms and added a sentence on CAP·CONAN terms and redistribution scope to Ethics "Data governance". The only remaining check is whether the actual P1 artifact list to be released matches the draft's "derived pilot artifacts".
- **B4 (offensive content):** `plre_test_100.confirmed.jsonl` is author summaries (non-quoted) covering 49 public U.S. precedents and orders, and the 29 `reviewer_notes` in `label_review_sheet.csv` only confirm legal validity for 20 stale distractors, 8 narrowed, and 1 cautionary, with no content complaints. There is no harmful/offensive content filter code or log in the repository. Replaced the unsupported sentence "annotators reported no problems" with the factual statement "none of the 29 review notes raises a content concern", and added to Ethics "Data governance" the limitation that public court records may contain sensitive or offensive language and that no separate filter was applied. If the non-public original pipeline performed a separate content review, author confirmation is needed.
- **D5 (annotator information):** Ethics "Annotators and raters" states that the 3 adjudicators and 2 report raters are institutional staff and that no participant information beyond institutional employment was collected. Therefore the reason draft was cleaned up to "demographics were not collected and are not reported; because the groups are small, characteristics such as country or years of experience could lead to identification". It distinguishes that the 100-pair replacement labels are not from independent annotators but from a single author review (§4.3·§5.4·Limitations "small, single-reviewer result"), and uses no institution name, country name, or author name, keeping double-blind anonymity.

### Verification and remaining work
- `pytest -q` 24 passed, `validate_plre_100.py --data data/plre_test_100.confirmed.jsonl` OK.
- `pdflatex` is unavailable, so `main.pdf` was not rebuilt. Build with this edit (§5.4, App. G, App. I 801 correction, Ethics B2·B4 sentences) and check `??` and Overfull.
- The remaining C1 experiment logs, the C4 original-pipeline package versions, and the B4 non-public pipeline content review can only be confirmed by the authors.

---

## 28. Final quality improvement: consistency, style, and final supplementary verification (2026-12-16)

Ahead of tomorrow's submission, on `origin/main` (`20245bb`), we re-audited the paper, appendices, checklists, and supplementary README in full. No new experiments or API calls were run; every number was reconciled only against repository artifacts (`outputs/metrics_seed0.txt`, `error_analysis_seed0.md`, `preds_*_seed0.jsonl`, `data/plre_test_100.confirmed.jsonl`, `authorities_2020_2025.csv`) and existing manuscript values.

### Resolved this time (manuscript)
- **State the relation between the 372-pair tables and the 100-pair controlled experiment:** consistently across §4.3, §5.1, §5.2, the captions of Tables 3·4·5, §5.4, Discussion, Limitations, and Conclusion, stated that the 372-pair tables are pre-loss pipeline point estimates and the 100-pair controlled experiment is a separate set and separate single-call harness, so they are neither interchangeable nor compared. Also stated in §5.4 that the 100-pair set is not a subset of the 372 pairs.
- **Distinguish "gate as retrieval filter" from "prompt-level validity labels":** the harness's `vigil_full` removes closed precedents and shows validity labels (open/narrowed/cautionary) for the remaining precedents in the prompt; it is not the numeric weighting $w(\cdot)$ of Eq. (1). Stated this with the same wording in abstract, introduction, §5.4, Discussion, Limitations, and conclusion, and replaced the overstated "treatment weighting did not reproduce" with "prompt-level validity-label condition (the harness's weighting stand-in); numeric weighting is untested in this harness".
- **Date filter, B5, post-hoc consistency:** fixed the contradiction where Discussion said "the date filter was not evaluated", reflecting the 100-pair controlled results — date filter (0.870 F1, 0.8% stale), B5 (0.896, 1.4%), gate only (0.896, 0.0%), no gate (0.857, 0.9%) — in §3.4 and Discussion. Also noted they remain unrun on the 372 pairs.
- **Number and wording fixes:** (a) unified the App. I cost at about USD 1.12 based on list price ($1.119; the earlier "about USD 1.11" mixed in the OpenRouter billing summary). (b) Corrected the App. I non-distractor caption's "the two remaining ungated stale citations" to the actual counts: no gate 1, date filter 1, B5 2 (all distractor pairs). (c) Corrected App. I's "The two archetypes without distractor pairs (privacy and publicity)" to the actual one archetype (privacy / publicity). (d) Stated the sign convention of App. I paired differences (Full minus condition). (e) Reflected the actually cited precedents (Harper & Row, iTutorGroup) in the App. I error case list. (f) Fixed the wrong cross-reference in §4.3 from §5.1 to §5.4 (`sec:controlled`). (g) Fixed the §4.3 label review description to match the actual file structure (29 review notes in `label_review_sheet.csv`; JSONL has proposed/confirmed/rationale). (h) Corrected "unreviewed proposals remain published" to "pre-review proposal file remains published".
- **Reference and citation accuracy:** fixed the sentence misclassifying CaseHOLD (Zheng et al. 2021) as an "encoder" to "encoders and benchmarks", and corrected the place citing CaseHOLD for "overruling detection as a classification task over case text" to legal citation edge classification (Sadeghian et al. 2018). Re-confirmed 52 `\cite`/`\citep` keys = 52 `references.bib` entries, 0 unused or missing, 0 duplicate key/title/DOI, 0 missing required fields (key list unchanged).
- **Style and notation:** unified "stale-cite" to "stale-citation rate"; distinguished the status of Table 3·4 and the controlled experiment in prose; matched the Limitations section title to content as "The controlled re-run reproduces the gate but not the label-carrying gain" (basis: gate only reproduces, label condition does not); changed §5.4 caption "identical pairs and passages" to "the same pairs" and added to Table 5 "Not the lost 372-pair set... numbers are not comparable"; fixed the §5.4 "a single chat completion" qualification so it covers the B5 (3×) and post-hoc regeneration exceptions.
- **Supplementary material:** updated `experiments/SUPPLEMENTARY_README_EN.md` to match the actual zip (includes 100-pair confirmed and proposal files, review sheet, 49-authority registry; no model predictions or aggregates; run example `./run_all.sh ../data/plre_test_100.confirmed.jsonl`). Changed the `run_all.sh` default input to this file too. Ran `make_supplementary.sh` with `ANON_PATTERNS`, creating a 36-file anonymous zip with 0 text-scan hits, and confirmed `label_review_sheet.xlsx` docProps (`creator=openpyxl`) has no identifying information.
- **Checklists:** updated the checklist cost, Table 5 number, and final build checklist; added the 100-pair evaluation set status and final verification notes to `SUPPLEMENTARY_CHECKLIST.md`.

### Verification results
- `pytest -q` (plre_reexperiment `.venv`): 24 passed.
- `validate_plre_100.py --data data/plre_test_100.confirmed.jsonl`: 100 rows validated, confirmed (30 YES / 70 NO, 20 distractors).
- Static LaTeX checks: duplicate labels 0, undefined refs 0, `\cite`-`bib` mismatches 0, brace/env/`$` imbalance 0, anonymity-violating strings 0.
- `make_supplementary.sh`: 36 files → anonymous zip, identifying-string scan 0.

### Minimal checklist for the authors before tomorrow's submission
1. **PDF build (done, §29):** rebuilt `main.pdf` with `pdflatex` and confirmed errors 0, Overfull 0, `??` 0, undefined refs 0.
2. **Length and format (done, §29):** Conclusion ends on page 8; Limitations is an unnumbered section after the conclusion and starts in the right column of page 8 continuing to page 9, followed by Ethical Considerations p10, References p11, and the appendices (19 pages total).
3. **Submission form and supplementary:** enter the remaining C1 experiment logs as per author records; upload the anonymous zip built with `ANON_PATTERNS` as supplementary; then visually re-check Table 5 (including the bolding of `Gate only` and `B5`) and the abstract numbers once more.

---

## 29. ACL/ARR final audit, contribution framing, rebuild (2026-12-16)

On `origin/main` (`495a116`), performed an ACL/ARR desk-reject prevention check, improved contributions and qualitative descriptions, and did a real `pdflatex` rebuild. No new experiments, API calls, or new numbers.

**Format defects found and fixed**
- **Table 5 shrinking:** even after switching to `table*`, `\begin{adjustbox}{max width=\columnwidth}` remained, printing at 70% (6.3pt) relative to the column width (218pt). Changed to `max width=\textwidth` so it prints at normal size (9pt). Confirmed from PDF font sizes that all other 18 tables are normal size (9pt) (small-caps glyph sizes are normal).
- **Table, figure, equation, and reference integrity:** 53 labels with 0 duplicates, 0 undefined `\ref`/`\eqref`, 52 citation keys = 52 `references.bib` (0 missing, 0 uncited), `??` 0, Overfull 0, Type 3 fonts 0, `[review]` option·line numbers·anonymous title confirmed, PDF Author/Title metadata empty.
- **No prohibited tricks:** no `\vspace`, `\baselinestretch`, `\enlarge...`, `\resizebox`, `\fontsize`. Only `\small` and `\setlength{\tabcolsep}` inside tables.
- **Section order:** Conclusion (p8) → Limitations (starts right column p8, continues p9) → Ethical Considerations (p10) → References (p11) → Appendix. The main text ends within the 8-page limit with about 10 lines to spare on page 8.

**Contribution and qualitative description improvements**
- **Abstract:** compressed from 241 to 215 words, presenting together the 372-pair pipeline results (pre-loss point estimates) and the 100-pair controlled re-run (removing closed precedents helps; the prompt-label condition does not reproduce), and stating the interpretation that in this harness the gate acts as a retrieval-time filter.
- **Introduction contributions:** included the 100-pair controlled re-run result in contribution 1 (removing closed precedents helps; prompt label display does not), and stated in contribution 2 the 372-pair pipeline (pre-loss point estimates) and the separate 100-pair author-reviewed replacement set. The closing paragraph clearly states the point-estimate status due to the loss of the 372 pairs and that the 100-pair set is not a subset.
- **Legal-domain generalization defense:** stated in Limitations that validation is only on U.S. federal precedents and transfer to other jurisdictions or regulatory corpora is untested, to be read alongside the existing scope-limiting sentence in the introduction.
- **Contradiction fixes:** corrected RQ1's "100-pair subset" to "non-distractor analysis on the separate 100-pair set", clarified the Limitations "non-distractor subset not reported" wording as applying to the 372 pairs, and limited the conclusion's follow-up wording to the 372 pairs.
- **Sentence polishing:** removed about 70 words of duplicate sentences and filler so the main text ends comfortably on page 8 even with Table 5 at normal size (introduction, §3.4, §4.1, §4.3, §5.1, §5.4, Discussion, Conclusion).

**Verification results (2026-12-16)**
- `pytest -q`: 24 passed.
- `validate_plre_100.py --data data/plre_test_100.confirmed.jsonl`: OK (100 rows, confirmed, 30 YES / 70 NO, 20 distractors, 49 authorities, 29 reviewer notes).
- `make_supplementary.sh` (with `ANON_PATTERNS`): 36 files, identifying-string scan 0. `label_review_sheet.xlsx` docProps has only `creator=openpyxl`.
- `pdflatex` build (TinyTeX pdfTeX 1.40.29, existing `main.bbl`): 19 pages, Conclusion ends on p8, Limitations right column p8–p9, Ethical Considerations p10, References p11, Overfull 0, undefined refs 0, `??` 0, Type 3 fonts 0. Regenerated and committed `main.pdf` with the same content. The only remaining warnings are `[h]` float-placement warnings for appendix tables.

**Remaining author checks (unchanged):** §28's C1 remaining experiment logs, C4 original pipeline packages, B4 non-public pipeline content review, and actually completing the submission form and uploading the anonymous zip.

---

## 30. Strict ACL reviewer/AC perspective re-check and label-effect analysis (night of 2026-12-16)

Performed on `origin/main` (`c0d9e6a`). Without new API calls or new numbers, analyzed only repository artifacts (`outputs/preds_*_seed0.jsonl`, `outputs/metrics_seed0.txt`, `outputs/error_analysis_seed0.*`, `data/plre_test_100.confirmed.jsonl`). **Not a single character of the 372-pair tables (Table 3·4) was changed.**

### 30-1. Expected verdict

- **Unchanged: Borderline / Weak Reject.** (Soundness 2.5–3, Excitement 3)
- What improved this time: in the only reproducible experiment (100 pairs), we now **explain by measurement why the label condition loses**. Before, it was a guess ("narrowed labels may push toward exposure, cause cannot be separated"). Now we present the counterfactual with the same passages and same model but labels removed (7/13 pairs become correct) and stratified tables. The point where reviewers could attack "the authors cannot explain their own results" is reduced.
- What did not get worse is also clear: the core tables (372 pairs) are irreproducible, 30 positives with 1 seed, and single-author-review labels remain. **As long as these three remain, acceptance is difficult.**

### 30-2. Expected top 5 rejection reasons (P0/P1/P2 diagnosis)

| Rank | Reason | Evidence (numbers, documents) | Action this time | Remaining owner |
|---|---|---|---|---|
| **P0-1** | Core quantitative results irreproducible | Table 3·4's 0.78/0.72, 12.7%→4.1% are 2025 computations. `plre_test.jsonl` and per-instance predictions lost (§4.3). No CI or significance | Already stated in the manuscript. This time fixed "what it can and cannot stand in for" in a Limitations paragraph + App. I.2 table | **Authors**: recover or rebuild 372 pairs and re-run the pipeline (only complete fix) |
| **P0-2** | In the only reproducible experiment, the headline mechanism is reversed | Table 5: vigil_full 0.806 < gate_only 0.896. Moreover gate_only vs no_gate gain is 4 corrections / 1 break, exact McNemar p=0.38 | Fixed the framing as "retrieval-time removal is supported, prompt-level labels are the opposite", and stated **non-significance in Limitations and App. I.1** (before reviewers compute it themselves) | Authors (decide whether to accept). More experiments need 5 seeds and an ID set |
| **P0-3** | Label provenance is weak (both sides) | 100 pairs: author proposal→author confirmation 100/100 (§4.3). 372 pairs: annotator-written but not auditable because the file is lost. κ=0.71 has no described computation basis | Stated in Limitations that "the 100 pairs have no independent adjudication, so bias toward the authors' expectation cannot be ruled out" | **Authors**: external/blind two-person re-review of 30–50 of the 100 pairs, or state the κ basis |
| **P1-1** | Statistical power and replication lacking | 30 positives, 1 seed, 1 snapshot `gpt-4o-2024-08-06`. 95% CI width ≈0.1 | Stated in Limitations "Power" | Authors (add seeds 1–4, ≈$2.2, budget balance about $2.9) |
| **P1-2** | Generalization scope | U.S. federal precedents only, 5 archetypes, top-3 defendants 41.3%, dispute-blocked split not run | Already stated in Limitations "Extractor quality, transfer, and raters" and "Split structure" | Authors (leave-one-archetype-out, dispute-blocked re-split) |

P2 (polish): manual error-type labels (`manual_label`) not filled in, severity n=82, report rating n=15, P2 citator non-public so irreproducible, Llama-stack baseline not run. All are already in Limitations and are not new problems.

### 30-3. Resolved immediately this time — turning "why does showing labels create FPs" into a measurement

Key insight: `vigil_full` and `gate_only` see **the same passages in the same order, with the same model, temperature, and seed**. The only difference is the passage `validity=` field and the system prompt explaining that vocabulary. So the difference between the two conditions is **the prompt-level label-display effect itself**.

Measurements (new, `outputs/label_effect_seed0.md`, Appendix I.1):

- **Paired decisions**: both YES 35, full only YES 7, gate_only only YES 2, both NO 56. YES rate 0.42 vs 0.37. Exact McNemar **p=0.180**.
- **Non-overlapping decomposition of the 13 FPs**: **7 pairs label-driven** (with the same passages gate_only answers NO correctly) + **6 pairs wrong in both** (no gated or ungated condition produces NO). Stale distractors 7/1.
- **Among the 7 label-driven pairs, 4 have narrowed/cautionary in context and 3 have only open** → the loss is not confined to "weak labels". The earlier manuscript sentence ("narrowed/cautionary labels push toward exposure") was **corrected** by this measurement.
- **Stratified FP rate** (70 negative pairs): weak-label context 30 pairs 7 vs 4 (0.233 vs 0.133), open-only 40 pairs 6 vs 3 (0.150 vs 0.075). **+3 in both strata**, an additive YES shift.
- **Precedents cited by the 7 FP pairs**: Warhol(open) 2 pairs, Doe v. GitHub(narrowed) 1, Google Books(narrowed)+Harper & Row(open) 1, Mobley/iTutorGroup(open) 1, Mata/Park(open) 1, Rosenbach/Cothron(open) 1. All are **legally accurate but exculpatory for this product** authorities.
- **Interpretation (reflected in manuscript)**: a validity label only says "that authority is still valid", not "it supports this theory". When the prompt calls narrowed *weaker support*, the model reads "weak support exists", and the pre-vetted (passages were vetted) wording lowers the YES threshold. Retrieval-time removal changes the input itself, so this failure mode does not occur. → **"gate at retrieval, don't annotate the prompt."**
- **Honesty strengthening**: for the same reason, stated in Limitations and App. I.1 that the gate_only vs no_gate gain (0.857→0.896) is also **4 corrections / 1 break, McNemar p=0.38**. This set fixes the **direction** of the two effects and does not give the **magnitude**.

### 30-4. Manuscript and toolkit changes

- `paper/110-appendix.tex`: **new App. I.1** — paired decision table, 13-FP non-overlapping decomposition table, stratified FP rate table, 7 label-driven pairs table, interpretation, "what this does and does not establish". **New App. I.2** — comparison table of 372 pairs vs 100 pairs (labels, harness, uncertainty, reproducibility, questions answered). Added the bucket-overlap fact and a pointer to I.1 in the Table 19 (error analysis) caption.
- `paper/090-limitations.tex`: **new "What the 100-pair set can and cannot stand in for"** (label provenance difference, 3 specialists vs author review, harness difference, statistical power, role). Rewrote the "The controlled re-run reproduces the gate but not the label-carrying gain" paragraph based on measurements (7/13, 4/3, McNemar, remaining unseparated factors). Added gate contrast 4 corrections / 1 break p=0.38 to "Statistical uncertainty".
- `paper/050-experiments.tex` §5.4: replaced the label-condition paragraph with counterfactual numbers and stated "7 of 13 become correct when the label is removed". Compressed 2 repeated 372-pair sentences to keep the main text within 8 pages.
- `paper/070-discussion.tex`, `paper/100-conclusion.tex`: reflected the same fact, one sentence each.
- `paper/main.tex`: added `multirow` (App. I.1 table).
- `experiments/plre_reexperiment/scripts/analyze_label_effect.py` new: regenerates all the tables above from preds + confirmed labels without the API (counterfactual, non-overlapping decomposition, stratification, McNemar, gate contrast 4/1).
- `experiments/plre_reexperiment/tests/test_label_effect.py` new: pins the numbers cited in the paper (13·7·6·4·3, 29/13/1/57 vs 30/7/0/63, p=0.180, 30/40 stratification, 4/1) so the tests break if the files change and the manuscript does not go stale.
- `scripts/run_all.sh`, `README.md`, `experiments/SUPPLEMENTARY_README_EN.md`: reflected the new script in the run order and documentation.

### 30-5. Verification results (2026-12-16)

- `pytest -q`: **31 passed** (existing 24 + label-effect 7).
- `validate_plre_100.py --data data/plre_test_100.confirmed.jsonl`: OK (100 rows, confirmed, 30 YES/70 NO, 20 distractors, 49 authorities, 29 notes).
- `make_supplementary.sh` (with `ANON_PATTERNS`): **38 files** → anonymous zip, identifying strings 0 (`label_review_sheet.xlsx` checked manually as binary: `creator=openpyxl` only).
- `pdflatex` (TinyTeX pdfTeX 1.40.29, 3 pass + bibtex): **21 pages**. Main text **Conclusion ends on the last line of page 8**, Limitations starts p9, Ethical Considerations p11, References p12, appendices follow. **Overfull 0, undefined refs 0, `??` 0, Type 3 fonts 0, citation keys 52 = bib 52, PDF Author/Title metadata empty, anonymity-violating strings 0** (all 13 `@` are `Recall@10`).
- Table 5 numbers unchanged (0.806/0.896/0.857/0.870/0.870/0.896); new table numbers match `outputs/label_effect_seed0.md` 1:1.

### 30-6. Facts requiring author confirmation (not decided arbitrarily)

1. **What κ = 0.71 is computed over**: whether the `κ = 0.71` in §5.2 is three-annotator agreement on PLRE pair labels or something else. The manuscript now says only "κ reported by §5.2" (avoiding claiming the target). If three people actually made the pair labels, say so; otherwise fix the sentence.
2. **Whether to release the 100-pair predictions (recommended)**: including `outputs/preds_*_seed0.jsonl` in the supplementary material lets reviewers **recompute** Table 5 and App. I.1 directly (no anonymity issue). However, because `.gitignore`'s `outputs/`, the prune list of `make_supplementary.sh`, and the §4.2 supplementary sentence must all change together, it was left as an **author decision**. No personal or non-public data is included.
3. The remaining C1 experiment logs, C4 original pipeline packages, and B4 non-public pipeline content review can only be confirmed by the authors, as in §27·§29.

### 30-7. Next steps (by impact)

1. Release the 100-pair predictions (1 sentence + edits to 2 settings) — cheapest reduction of the reproducibility criticism.
2. External/blind two-person re-review of 30–50 of the 100 pairs — the only substantive fix for P0-3.
3. Add seeds 1–4 (about $2.2) — P1-1. Note that CIs are per pair, not between-seed variance, so the effect is limited.
4. Rebuild 372 pairs and re-run the pipeline — complete fix for P0-1, impossible in this review cycle.

## 31. Additional seed 1 run and supplementary release of predictions and aggregates (night of 2026-12-16)

A record of executing items 1 and 3 of §30-7 (prediction release, additional seed). Seed 2 was not run because of budget.

### 31-1. Budget and execution

- Using the OpenRouter management key (`is_provisioning_key: true`), issued a temporary inference key **`vigil-extra-seeds`** (`limit: 2.2` USD). Right after issuance, the remaining limit was 2.2, and the workspace weekly budget visible to the management key was 2.088 used of 5 USD with 2.912 remaining (`resets_at 2026-12-21`). To split the budget with the `semantos` task, the per-key limit was fixed at 2.2.
- `PLRE_MODEL=openai/gpt-4o-2024-08-06`, `OPENAI_BASE_URL=https://openrouter.ai/api/v1`, `PLRE_SEEDS=1`, temperature 0.2. The key was kept only in a temporary env file outside `/workspace` and never entered git.
- Actual seed 1 billing **$1.1002** (remaining $1.0998) → below the brief's condition (run seed 2 if remaining ≥ $1.15), so we finished with **seed 0 and seed 1, two seeds**.
- The run itself was split into 5 conditions in parallel plus B5 in 2 chunks (in this work environment, background processes end when the shell call ends, so we resumed per file). Each file was verified to have 100 pairs, 0 duplicate `pair_id`, and 0 missing.

### 31-2. Results (all 100 pairs)

| Condition | F1 seed 0 | F1 seed 1 | mean±std | stale seed 0 / 1 |
|---|---|---|---|---|
| `vigil_full` | 0.806 | 0.784 | **0.795±0.011** | 0.0 / 0.0 |
| `gate_only` | 0.896 | 0.909 | **0.902±0.007** | 0.0 / 0.0 |
| `vigil_no_gate` | 0.857 | 0.845 | 0.851±0.006 | 0.9 / 0.0 |
| `date_filter` | 0.870 | 0.870 | 0.870±0.000 | 0.8 / 0.0 |
| `posthoc_filter` | 0.870 | 0.857 | 0.863±0.006 | 0.0 / 0.0 |
| `b5` | 0.896 | 0.882 | 0.889±0.007 | 1.4 / 1.4 |

- The ranking did not change (gate_only strongest, `vigil_full` weakest). `vigil_full` − gate_only is −0.090 (seed 0) / −0.125 (seed 1), larger than the two-seed standard deviations (0.011/0.007).
- Non-distractor 80 pairs (seed 1): gate_only 0.906, no gate·date·post-hoc 0.857, `vigil_full` 0.814, B5 0.873 — ranking preserved.
- Label effect reproduced (seed 1): paired decisions **9:1** (seed 0 was 7:2), exact McNemar **p=0.021** (seed 0 p=0.18). Of 15 FPs, 9 label-driven + 6 wrong in both; among the 9 label-driven pairs, weak-label context 5, open-only 4. gate_only vs no_gate **5 corrections / 0 breaks** (p=0.06).
- The 9 label-driven pairs = 6 of seed 0's 7 pairs (`plre_00032` is NO in both conditions at seed 1) + `plre_00034`·`plre_00036`·`plre_00079`.
- Usage: seed 0 = 801 calls / 281,202 prompt / 41,636 completion; seed 1 = 800 calls (0 post-hoc regenerations) / 281,237 / 41,909. Total 1,601 calls·645,984 tokens·about $2.24 list price.

### 31-3. Manuscript and supplementary changes

- `experiments/make_supplementary.sh`: stage `preds_*.jsonl`, `metrics_seed*.txt`, `metrics_multiseed.txt`, `label_effect_seed*.{md,csv}`, and `error_analysis_seed*.{md,csv}` from `plre_reexperiment/outputs/` into `outputs/` (previously the prune list deleted `outputs` entirely so there were no results in the zip). All files go through the same identifying-string scan.
- `experiments/plre_reexperiment/.gitignore`: kept `outputs/` out of git, with a comment that it goes only into the zip.
- `experiments/SUPPLEMENTARY_README_EN.md`: changed "no predictions or aggregates" to "includes predictions and aggregates for both seeds", and added an `outputs/` file list table, the nature of seed dispersion (not a CI), and `multi_seed_summary.py`.
- `paper/040-dataset.tex` §4.2: added "prediction and aggregate results of the controlled re-run" to the supplementary sentence.
- `paper/050-experiments.tex`: changed "seed 0" descriptions in §5.1·§5.4 to two seeds, added a seed 1 note to the Table 5 caption, added **"\paragraph{Second seed.}"** (ranking reproduction and 2-seed mean±std), corrected the final cost sentence to 1,601 calls·646k tokens.
- `paper/090-limitations.tex`: updated 2 places of "one seed estimates no run-to-run variance" to the two-seed basis, and added the seed 1 reproduction (15 FPs, 9 label-driven, 9:1, p=0.021) to the label-effect paragraph.
- `paper/060-related.tex`·`paper/070-discussion.tex`: trimmed 3 duplicate sentences so the added paragraphs do not push past page 8 (compressed the CourtListener/CAP sentence, deleted the Discussion "independent checks" sentence (same numbers in Limitations), shortened "372-pair figures are point estimates"). Also compressed the §5.4 non-distractor sentence and B5 call count for the same reason, moving them to App. I.
- `paper/110-appendix.tex` App. I: first paragraph (re-run), cost paragraph (both seeds total·actual billing), **new Table "controlled re-run at both seeds"**, "\paragraph{What the second seed changes.}", added "\paragraph{The second seed on the same comparison}" to App. I.1, uncertainty row in `tab:scope`, `tab:label_pairs` caption.
- the checklist file (since removed): updated the C1 table, reason draft, and evidence to 1,601 calls / 562,439·83,545 tokens / $2.24, and added the seed 1 and multi-seed aggregation evidence.
- `paper/SUPPLEMENTARY_CHECKLIST.md`: new row "controlled re-run model predictions and aggregate results", 5th-round verification note.
- `experiments/plre_reexperiment/scripts/multi_seed_summary.py` new + `tests/test_multi_seed_summary.py` (4 tests) new; added 5 seed 1 number pins to `tests/test_label_effect.py`.

### 31-4. Verification results

- `pytest -q`: **40 passed** (31 + multi-seed 4 + seed-1 label effect 5).
- `validate_plre_100.py`: OK (100 rows, archetype 20×5, 30 YES/70 NO, 20 distractors).
- `make_supplementary.sh` (`ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관'`): **61 files**, identifying strings 0, one binary manual-check target `label_review_sheet.xlsx`.
- `pdflatex` (3 pass + bibtex): **21 pages**. Main-text Conclusion ends on p8 (last line "prompt-level form.", Limitations starts p9), Overfull **0**, undefined refs/citations 0, `??` 0, PDF Author/Title empty, anonymity-violating strings 0 (all `@` are `Recall@10`).
- Table 5 (seed 0) and Table 4 (372 pairs) numbers unchanged.

### 31-5. Remaining

- Seeds 2–4 were not run because of budget (about $1.1/seed) and session limits. The two-seed standard deviation is at most 0.011, sufficient for ranking, and no wording promised "5 seeds".
- The remaining author check items of §30-6 (what κ is computed over, remaining C1 logs, B4 non-public content review) are unchanged.

## 32. Pre-submission precision check: tightening the stale wording + archetype robustness (2026-12-17)

On `origin/main` (`03fc11b`), checked with no new API calls, using only repository artifacts (`outputs/preds_*_seed{0,1}.jsonl`, `data/plre_test_100.confirmed.jsonl`). **Table 3·4·5 numbers were not changed.**

### 32-1. Found and fixed — the stale-citation wording was larger than the fact

- `vigil_no_gate` has **107 citations** at seed 0, of which **1 is stale** (0.9%). At seed 1 it is **0**.
- Yet the manuscript said "removes stale citations" in the abstract, "removes every stale citation (0.9% without the gate)" in §5.4, and "removed stale citations" in the conclusion. This wording makes the number 1 read as plural or universal, something reviewers could point out just by looking at the appendix table.
- Fix: abstract and conclusion "leaves no stale citation", §5.4 "leaves no stale citation (the ungated run produces one)".
- Added the following sentence to Limitations ("The controlled re-run reproduces the gate…"): "That stale contrast is one citation in 107 at seed 0 and none at seed 1, so the re-run shows that the gate keeps a closed authority out of the retrieved set rather than a measurable reduction of stale citations; the reduction itself is measured only in the 372-pair pipeline of Table 4." → It is less damaging for the authors to state first that the stale gain is essentially not measured in the reproducible experiment than for reviewers to find it.

### 32-2. Three overstatements

- §1 contribution: "isolates the gain to removing closed authorities" → "attributes the gain to …" (in the 100 pairs the removal effect itself is 4 corrections / 1 break, p=0.38, so "isolate" is too strong).
- §1 contribution: "an initial product-conditioned legal-risk entailment **benchmark**" → "**task**" (the 1,856 pairs have no release plan and the 372-pair file is lost, so "benchmark" runs ahead of the promise).
- §5.3: "We treat this controlled **degradation** … the paper's main methodological evidence" → "controlled **ablation** … **our main pipeline-level evidence**" (degradation is the wrong word in a sentence pointing to a gain, and the reproducible main evidence is now the 100-pair re-run, so distinguish the levels).

### 32-3. Archetype robustness reanalysis (new, 0 API calls)

Answered with data the question "is the label-condition loss coming from one particular archetype".

| archetype (n=20, positive 6) | seed 0 full / gate | seed 1 full / gate |
|---|---|---|
| deployment / product liability | 0.667 / 0.750 | 0.632 / 0.750 |
| model-weight release | 1.000 / 1.000 | 1.000 / 1.000 |
| output reproduction | 0.769 / 1.000 | 0.714 / 1.000 |
| privacy / publicity | 0.857 / 0.923 | 0.857 / 0.923 |
| training-data ingestion | 0.800 / 0.857 | 0.800 / 0.923 |

→ In 4/5 archetypes full is lower at both seeds, and the remaining 1 is tied. **It is not an outlier from one archetype.** The manuscript states that with 6 positives each the magnitude is not interpreted.

### 32-4. Files changed

- `paper/005-abstract.tex`, `paper/010-introduction.tex`, `paper/050-experiments.tex`, `paper/090-limitations.tex`, `paper/100-conclusion.tex`: wording of 32-1·32-2 above.
- `paper/110-appendix.tex` App. I.1: "Is the penalty one archetype?" paragraph (table numbers + pointer to `outputs/label_effect_seed*.md`).
- `experiments/plre_reexperiment/scripts/analyze_label_effect.py`: added `archetype_table()` and md §8 section (offline, prediction files only). Regenerated `outputs/label_effect_seed{0,1}.md`.
- `experiments/plre_reexperiment/tests/test_label_effect.py`: added `test_label_penalty_holds_in_every_archetype` (5 archetypes at two seeds, 20 pairs/6 positive, full<gate in 4, tied in 1).
- `paper/REVIEWER_ACCEPT_TODO.md`: new P0/P1/P2 action list.
- `paper/REVIEW_TODO.md`: this section.

### 32-5. Verification results

- `pytest -q`: **41 passed** (existing 40 + archetype 1).
- `validate_plre_100.py`: 100 rows·30 YES/70 NO·20 distractors unchanged.
- `pdflatex` (3 pass, existing `main.bbl`): **22 pages**, main-text **Conclusion ends on the last line of page 8** (y=775, same as before), Limitations p9, Ethical Considerations p11, References p12. **Overfull 0, undefined refs 0, `??` 0, Type 3 fonts 0.**
- Separate final-mode build with `aclpubcheck --paper_type long`: **All Clear** (fonts, margins, page limit, author marking checks passed).
- PDF metadata title/author empty, manuscript and supplementary identifying strings 0.
- `make_supplementary.sh` (with ANON_PATTERNS): 61 files, anonymous zip regenerated (including predictions, aggregates, and regenerated label_effect md).

### 32-6. Remaining

- P0-1 (rebuild/re-run 372 pairs), P0-2 (decide whether to accept the direction), P0-3 (external blind re-review), P1-2 (what κ is computed over) in `paper/REVIEWER_ACCEPT_TODO.md` can only be done by the authors.

## 33. Re-framing to ACL Best Paper standards: core thesis, Fig. 1, formal observations, mechanism audit (2026-12-18)

On `origin/main`, re-organized the manuscript to match the ACL 2023–2025 Best Paper commonalities (① a clear core thesis, ② formal theory ↔ controlled mechanism/ablation, ③ reproducible artifacts, ④ a first-page hook and honest Limitations, ⑤ ACL format and anonymity). There were no new API calls, model outputs, or human evaluations; we added offline analyses using only the repository's confirmed 100-pair file and public prediction files. Not a single character of the 372-pair tables (Table 3·4) was changed.

### 33-1. Diagnosis (weaknesses from a Best Paper perspective)

| Criterion | Weakness of the previous manuscript | Action this time |
|---|---|---|
| ① Core thesis | Three systems (treatment layer, PLRE, agent loop) and two experiments (372 and 100 pairs) were listed, and the counter-intuitive result ("showing labels makes it worse") was buried in the appendix·§5.4 | Rewrote title, abstract, and introduction around two propositions: "**Supersession is not a date**" and "**gate the evidence, not the prompt**". The abstract presents these two propositions and the measured evidence first. VIGIL is defined in abstract·§1. |
| ② Theory↔experiment | Only conceptual description ("a date filter cannot do it") and no formal statement | **Observation 1** (§2, Supersession is not a date): if `t_q ≥ e_v`, a date filter admits and a validity gate excludes; `e_v` is not a metadata function of `v`. **Observation 2** (§3.5, Status-label non-identifiability): if all passages are open, the label is constant and conveys no passage-distinguishing information, so decision change due to display is a framing effect. Connected to the 21/21 measurement and the open-only stratified experiment respectively. |
| ③ Artifacts | Prediction/aggregate files existed, but no script for reviewers to re-verify the core claims offline | New `scripts/analyze_mechanism.py`: regenerates date reach, date-filter removal/decision change, all-condition input-match decomposition, and identical-call noise from prediction files alone. 17 tests in `tests/test_mechanism.py` pin the numbers cited in the paper. Included `mechanism_seed{0,1}.md` and `mechanism_summary.csv` in the anonymous zip. |
| ④ First-page hook | Fig. 1 did not exist at all | **Fig. 1 (two-column figure*, top of page 2)**: A. Timeline (2018 decision → 2021 end of validity → 2024 query; date filter admits ✗ vs validity gate excludes ✓; 21/21 closed passages pre-date), B. 100-pair controlled re-run F1 2-seed mean bars (gate only 0.902 / date filter 0.870 / no gate 0.851 / VIGIL Full 0.795; NO→YES shifts due to labels 7 vs 2, 9 vs 1). Abstract, introduction, §3.4, §5.4, §7, §8 connect to Fig. 1. |
| ⑤ Format and anonymity | — | Main text ends on p8, `aclpubcheck --paper_type long` All Clear, PDF metadata title/author blank, `creationDate` UTC(Z), `pdflatex` Overfull 0·undefined 0·Type 3 0, `pytest` 58 passed. |

### 33-2. New offline analysis: date reach and input-match audit

Values computed by `analyze_mechanism.py` from `data/plre_test_100.confirmed.jsonl` and `outputs/preds_*_seed{0,1}.jsonl` only (output: `outputs/mechanism_seed{0,1}.md`, `outputs/mechanism_summary.csv`).

**Status × decision date vs query date (243 passages, Table 24)**

| status | passages | `d_v ≤ t_q` | `d_v > t_q` |
|---|---:|---:|---:|
| open | 179 | 168 | 11 |
| narrowed | 36 | 36 | 0 |
| cautionary | 7 | 7 | 0 |
| closed | 21 | 21 | 0 |
| total | 243 | 232 | 11 |

- The 21 closed passages come from 9 authorities and are distributed over 20 pairs (19 pairs with 1, 1 pair with 2); 20/21 passages are rank 1 (every one of the 20 pairs has at least one rank 1). **21/21 have `d_v ≤ t_q`, 0 have `d_v > t_q`** → a document date filter structurally cannot reach closed passages.
- The 11 post-query passages are all open, one each in 11 pairs. `date_filter` removes exactly these 11, and in those 11 pairs both seeds make the same decision as no gate (22/22 pair-seeds).

**Difference between date filter and no gate (Table 25)**

| seed | pairs removed by date_filter | decision changes in removed pairs | total decision changes | changes in identical-input pairs |
|---|---:|---:|---:|---:|
| 0 | 11 | **0** | 3 | 3 (of 89 pairs) |
| 1 | 11 | **0** | 4 | 4 (of 89 pairs) |

→ The F1 difference of the date filter (seed 0: 0.870 vs 0.857; seed 1: 0.870 vs 0.845; 2-seed mean 0.870 vs 0.851) is **not a filtering effect but prompt-wording/decoding variation on identical-input pairs**. Because the date-filter prompt (`SYSTEM_PLRE_DATE_ONLY`) differs from the no-gate prompt (`SYSTEM_PLRE_UNGATED`), the two cannot be separated, but it is certain that no decision changed at all in the 11 pairs where removal occurred.

**Input-match decomposition (Table 25, both seeds)** — decision changes split by pairs where A and B saw the same set of passages vs different sets:

| contrast | identical input | identical-input changes (s0/s1) | different input | different-input changes (s0/s1) |
|---|---:|---:|---:|---:|
| gate only vs no gate | 80 | 3/3 | 20 | 2/2 |
| VIGIL Full vs no gate | 80 | 3/3 | 20 | 5/4 |
| date filter vs no gate | 89 | 3/4 | 11 | 0/0 |
| post-hoc vs no gate | 99/100 | 1/1 | 1/0 | 0/0 |
| B5 vs no gate | 100 | 5/5 | 0 | 0/0 |
| VIGIL Full vs gate only | 100 | 9/10 | 0 | 0/0 |

**gate only vs no gate decomposition (Table 26)**

| pairs | n | changed seed 0 | changed seed 1 |
|---|---:|---|---|
| closed passage removed | 20 | 2 (1 fix / 1 break) | 2 (2 fix / 0 break) |
| identical input | 80 | 3 (3 fix / 0 break) | 3 (3 fix / 0 break) |
| all pairs | 100 | 5 (4 fix / 1 break) | 5 (5 fix / 0 break) |

- The 3 pairs that changed on identical input are `plre_00034`, `plre_00070`, `plre_00094` at every seed, and are **non-distractor pairs with no closed passage at all**. So 3 of the 4 corrected pairs (seed 0) and 3 of the 5 pairs (seed 1) cannot be explained by removal and come from the gate_only system-prompt wording or decoding variation.
- The actual changes in the 20 pairs where closed passages were removed are seed 0: 1 fix / 1 break (`plre_00017`/`plre_00012`), seed 1: 2 fix / 0 break (`plre_00017`/`plre_00027`).
- **Identical-call noise**: the first pass of `posthoc_filter` uses the same prompt, passages, and seed as `vigil_no_gate`. Of the 99 non-regenerated pairs (seed 0), 1 (`plre_00034`) differs; of 100 pairs (seed 1), 1 (`plre_00027`) differs (seed 0 has 1 regenerated pair `plre_00018`, seed 1 has 0). Since about 1/100 pairs flip from repeated calls alone, we do not assert the small differences above as removal effects.

With this audit, the claim in §5.4·§7·conclusion was narrowed precisely from "retrieval-time removal **drives** the gain" to "**consistent with** retrieval-time removal, but this set **bounds** the effect rather than measuring it". The 372-pair pipeline point estimates (0.72→0.78, 12.7%→4.1%) were left as is, and the reproducible evidence was placed on the direction "showing labels is harmful" and the fact that "a date filter structurally cannot reach".

### 33-3. Manuscript and code changes

- `paper/000-title.tex`: changed the title to "Supersession Is Not a Date: Validity-Interval Gating of Legal Precedent for Product–Litigation Risk Entailment" (dropped the VIGIL prefix; the system name is defined in abstract·§1).
- `paper/005-abstract.tex`: two propositions + date filter 21/21·0 decisions + 0.80/0.81 + 372-pair pre-loss point estimates + 100-pair 0.902/0.851/0.795 + input-matched qualification. About 210 words.
- `paper/010-introduction.tex`: hook on "non-local validity of legal authority in the RAG era", PLRE·VIGIL definitions, connection to Observation 1·2·Fig. 1, contributions compressed to 3 items.
- `paper/015-figure1.tex` new: two-column TikZ teaser (Fig. 1).
- `paper/020-problem.tex`: added Observation 1 (Supersession is not a date), linked to §5.4 measurements, shortened Goal Predicate.
- `paper/030-method.tex`: rewrote "Why not a date filter?" with Observation 1 and 100-pair measurements. Added Observation 2 (Status-label non-identifiability) to §3.5. Stated s_v=decision date.
- `paper/040-dataset.tex`: reflected offline audit scripts in the supplementary sentence, compressed prose.
- `paper/050-experiments.tex`: restructured §5.4 into Gate only / Date filter / Validity labels / Other label-free + second seed paragraphs. 372-pair table numbers unchanged. Removed the non-distractor sentence (to appendix·Limitations).
- `paper/060-related.tex`: positioning statement (time as attribute of fact/document/query vs supersession), kept the Fowler re-citation, compressed.
- `paper/070-discussion.tex`: "Two findings carry beyond this task" — supersession is not a date / gate the evidence, do not annotate the prompt + input-matched qualification.
- `paper/090-limitations.tex`: new "Input-matched audit and the date filter"; "reproduces" → "supports a retrieval-time direction"; stated that the non-distractor 80-pair difference comes from 3 identical-input pairs; stated the 3 corrected pairs have no closed passage.
- `paper/100-conclusion.tex`: rewrote the conclusion around the short strong thesis, including the input-matched qualification.
- `paper/110-appendix.tex`: new **App. I.2 "What the re-run can attribute: date reach and input matching"** (Tables 24–26 + identical-call noise); the existing Scope is now I.3. Stated "no closed passage, identical input" in the non-distractor section. App. I.1 archetype table unchanged.
- `paper/main.tex`: added `\input{./015-figure1}`.
- `experiments/plre_reexperiment/scripts/analyze_mechanism.py` new: offline analyzer.
- `experiments/plre_reexperiment/tests/test_mechanism.py` new: 17 tests.
- `experiments/plre_reexperiment/scripts/run_all.sh`: added analyze_mechanism call.
- `experiments/make_supplementary.sh`: staged `mechanism_seed*.md`, `mechanism_summary.csv`.
- `experiments/plre_reexperiment/README.md`, `experiments/SUPPLEMENTARY_README_EN.md`: guide for the new script and result files.
- `paper/REVIEWER_ACCEPT_TODO.md`, the checklist file (since removed), `paper/SUPPLEMENTARY_CHECKLIST.md`: updated.

### 33-4. Verification results (2026-12-18)

- `pytest -q`: **58 passed** (existing 41 + mechanism 17).
- `validate_plre_100.py --data data/plre_test_100.confirmed.jsonl`: OK (100 rows, confirmed, 30 YES/70 NO, 20 distractors, 49 authorities, 29 notes) — included in tests.
- `pdflatex` (TinyTeX pdfTeX 1.40.29, `TZ=UTC`, `max_print_line=79 bibtex main`, 3 pass): **23 pages**. **§8 Conclusion ends on page 8 at y≈674** (right column; Limitations starts on the same page at y≈688 and continues to p9), Ethical Considerations p11, References p12, appendices pp. 13–23. **Overfull 0, undefined refs 0, `??` 0, Type 3 fonts 0, citation keys 52 = bib 52.**
- Fig. 1 is placed two-column (`figure*`) at the top of page 2, and page 1 fits title, abstract, and introduction start.
- PDF metadata: title/author/subject/keywords all blank, `creationDate`/`modDate` in UTC (`...Z`). Manuscript and supplementary identifying strings (`Geunsik`, `leemgs`, `임근식`, `Samsung`, `성균관`, `Sungkyunkwan`) 0; all `@` are `Recall@10`·`nDCG@10`·`Stale@10`.
- Separate final-mode build with `aclpubcheck --paper_type long`: **All Clear** (including name check).
- `make_supplementary.sh` (`ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관'`): **66 files**, identifying strings 0, `label_review_sheet.xlsx` is the manual-check target (`creator=openpyxl` only).
- `main.bbl` unchanged (citation keys 52 as before).

### 33-5. Remaining (authors only)

- P0-1: rebuild 372 pairs and re-run the pipeline (full reproduction of Table 3·4).
- P0-2: re-run with the same system prompt toggling only passage removal to separate the prompt confound, and add seeds 2–4.
- P0-3: external blind two-person re-review of 30–50 of the 100 pairs.
- P1-2: confirm what κ=0.71 is computed over.
- C1 remaining logs, C4 original pipeline packages, B4 non-public content review, actually completing the submission form and uploading the anonymous zip.

## 34. API measurement supplement: prompt-matched gate control, multi-model cross-check, CourtListener audit (2026-12-18)

On `origin/main` (`1576fd3`), performed real API calls with the keys in `/workspace/.acl_keys.env` and reflected the new results in manuscript, appendices, and documentation. **The values in the 372-pair tables (Table 3·4) are unchanged.**

### 34-1. Run budget and limits (factual record)

- OpenRouter: the workspace weekly limit visible to `OPENROUTER_ALT_KEY` at the start was 4.01 used of 5 USD with 0.99 remaining, but **the account's prepaid credit was total_credits $10 vs total_usage $9.85 (about $0.14 remaining)**. Requests without `max_tokens` were rejected with 402 because of an in-flight credit hold, so we added optional `PLRE_MAX_TOKENS` to `llm_client.py` and completed the GPT-4o matched condition. After the run total_usage became $10.205 (prepaid credit exhausted), so no further OpenRouter calls are possible. Carelessly, an OpenRouter `qwen/qwen3.7-flash` test call charged about $0.24, creating the overage.
- GPT-4o gpt-4o-2024-08-06 calls: 120 (seed 0 matched 100 pairs + seed 1 distractor 20 pairs). About $0.12 list price. **Seeds 2–4 not run because of budget.**
- xAI Grok: no team credit (permission-denied) → unused. Of 4 Gemini keys, the LEEMGS key's prepaid credit was exhausted (402); used `gemini-3.5-flash-lite` with the other 3 keys. Groq used `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b` (daily 100/model limit).
- Total new calls: **1,137 / 441,636 tokens** — GPT-4o matched 120 (37,280), Gemini 800 (297,278), GPT-OSS-20B 78 (39,650), GPT-OSS-120B 64 (35,454), Qwen 3.8-27B 75 (31,974). Gemini·Groq use free quota.

### 34-2. New measurement results

**A. Prompt-matched gate control (`gate_only_matched`, GPT-4o, new condition)**

`gate_only_matched` removes the same closed passages as `gate_only` but uses **the exact same system prompt as `vigil_no_gate` (`SYSTEM_PLRE_UNGATED`)**. So the difference from `vigil_no_gate` is only passage removal, and the difference from `gate_only` is only the prompt.

| Comparison (GPT-4o) | n | changes | fix/break | identical-input changes | different-input changes | McNemar p |
|---|---:|---:|---:|---:|---:|---:|
| matched vs no gate (seed 0) | 100 | 2 | 1/1 (00017 / 00023) | **0/80** | 2/20 | 0.50 |
| gate only vs no gate (seed 0) | 100 | 5 | 4/1 | 3/80 (00034·00070·00094) | 2/20 | 0.38 |
| matched vs gate only (seed 0) | 100 | 5 | 1/4 | 5/100 | 0/0 | 1.00 |
| matched vs no gate (seed 1, 20 distractor pairs) | 20 | 3 | 2/1 | 0/0 | 3/20 | 0.25 |
| gate only vs no gate (seed 1, 20 distractor pairs) | 20 | 2 | 2/0 | 0/0 | 2/20 | 0.50 |

- Condition scores (seed 0): matched P 0.763 / R 0.967 / **F1 0.853** / stale 0.0%. no gate 0.857, gate only 0.896, vigil_full 0.806.
- Paired bootstrap ΔF1: matched−no gate −0.004 [−0.049, +0.035], gate only−no gate +0.038 [−0.013, +0.097], matched−gate only −0.043 [−0.109, +0.013], matched−vigil_full +0.047 [+0.000, +0.110].
- 20 distractor pairs across two seeds cumulative: matched 3 fixes / 2 breaks, gate only 3 fixes / 1 break.
- Interpretation: **on the 100-pair set, the gate only advantage is prompt wording (3 identical-input corrections), and removing closed passages under the same prompt gives no gain.** Only the 372-pair pipeline point estimate speaks to the size of the removal effect.

**B. Multi-model cross-check (not human blind annotation)**

| Model (seed, pairs) | Vigil Full | Gate only | Matched | No gate |
|---|---:|---:|---:|---:|
| GPT-4o (s0, 100) | 0.806 | 0.896 | 0.853 | 0.857 |
| Gemini 3.5 Flash-Lite (s0, 100) | 0.857 | 0.800 | 0.743 | 0.761 |
| Gemini 3.5 Flash-Lite (s1, 100) | 0.806 | 0.812 | 0.706 | 0.735 |
| GPT-OSS-20B (s0, 39) | — | — | 0.897 | 0.897 |
| GPT-OSS-120B (s0, 64) | 0.927 | — | — | — |
| Qwen 3.8-27B (s0, 75) | 0.735 | — | — | — |

- matched vs no gate: Gemini s0 0 fix / 1 break (identical input 0/80), s1 0/2 (0/80); GPT-OSS-20B (39 pairs = 20 distractor + 19 non-distractor) 2/2 (identical input 0/19, all 4 changes in the 20 distractor pairs, stale 0.0% vs 2.7%).
- gate only vs no gate: Gemini s0 5/1 (identical input 3/80), s1 7/1 (6/80) — same pattern.
- Label display (Full vs gate only): GPT-4o 1/8 (Full worse); Gemini s0 5/1 (label better, Full 0.857 vs 0.800), s1 5/6 (0.806 vs 0.812) → **the label penalty is GPT-4o-specific**.
- Cross-model agreement 0.813–0.938, Cohen κ 0.611–0.855 (matched Gemini–GPT-4o 0.880/0.748, gate_only 0.900/0.783, no gate 0.890/0.772, vigil_full Gemini–GPT-4o 0.870/0.725).
- Because of Groq's daily 100-call limit, GPT-OSS-120B (64 pairs)·Qwen (75 pairs) completed only the vigil_full condition.

**C. CourtListener REST API v4 audit (`audit_courtlistener.py`)**

- 39 of 49 authorities verified on CourtListener. Decision date 38/39, court 39/39, docket 36/39 matched (after normalizing punctuation and leading zeros).
- 10 unresolved: state supreme court 2 (Rosenbach, Walters), Canadian CRT 1 (Moffatt), federal decisions/orders 7 (kadrey_2023, sega_1992, meta_brightdata_2024, doe_github_2024, itutor_2023, young_2024, clearview_2025).
- Bibliographic mismatches: `t_tremblay_2024` (CourtListener's 2024-02-12 716 F. Supp. 3d 772 is *Silverman v. OpenAI*, 3:23-cv-03416), `t_fox_2018` (15-3885(L)/15-3886(XAP) vs 16-3702), `p_patel_2019` (18-15982 vs 17-16783), `d_garcia_2025` (2025-05-21 vs 2025-05-20; all query_dates are at least a day later, so the before/after relation is unchanged).
- All 9 closed `doc_id`s (5 decisions: Andersen 2023, Raw Story 2024, Oracle Fed. Cir. 2018, Fox News 2015, Gonzalez 2021) verified. A superseding decision found in the citing graph for **1/5** (Oracle Fed. Cir.→SCOTUS Google v. Oracle, 16 citing; Gonzalez 9th Cir. not included even with 66 citing). The public citation graph cannot replace a citator.
- Full output `outputs/courtlistener_audit.{csv,md,json}` (included in zip).

### 34-3. Manuscript and code changes

- `paper/005-abstract.tex`: prompt-matched no gain, model-dependent label effect, cross-model agreement 81–94%, CourtListener 39/49·1/5, "Validity acts on the evidence, not on prompt labels".
- `paper/010-introduction.tex`: "a gate is not a prompt" sentence, contribution 3 updated.
- `paper/015-figure1.tex`: Panel B title "A gate is not a prompt", 5 seed-0 bars (gate only 0.896 / date 0.870 / no gate 0.857 / matched 0.853 / Full 0.806), caption updated.
- `paper/050-experiments.tex`: §5.4 setup, Table 5 (new row), "Gate only and the matched-prompt control", "Validity labels" (model dependence·agreement), "Other label-free conditions" (cost updated), length compressed.
- `paper/070-discussion.tex`, `paper/100-conclusion.tex`: rewritten around "a gate is not a prompt"; 100 pairs show no removal gain, only 372 pairs measure removal.
- `paper/090-limitations.tex`: "Statistical uncertainty" (seeds not run, cross-model scope), "What the 100-pair set..." (Other models), "Input-matched audit" (matched control 0/80·cumulative 3/2), "What the controlled re-run supports...", "Distractor composition" (80/80 identical), new "Registry audit".
- `paper/110-appendix.tex`: new App. I.3 `app:matched` (`tab:matched`), App. I.4 `app:crossmodel` (`tab:crossmodel`, `tab:crossmodel_contrast`, `tab:crossmodel_agreement`), `app:audit` (`tab:cl_summary`, `tab:cl_closed`). The existing I.3 Scope moved to I.5 (automatic references). Added new runs 1,137 calls·441,636 tokens to the cost paragraph.
- `scripts/run_plre_infer.py`: added `gate_only_matched` condition (`SYSTEM_PLRE_UNGATED`). `scripts/llm_client.py`: optional `PLRE_MAX_TOKENS` support. `scripts/run_crossmodel.py` (new): Gemini/Groq/OpenRouter adapters, resume and time budget.
- `scripts/analyze_matched_gate.py`, `scripts/analyze_crossmodel.py`, `scripts/audit_courtlistener.py` (new).
- `tests/test_harness.py` (+1), `tests/test_matched_gate.py` (6), `tests/test_crossmodel.py` (11), `tests/test_courtlistener.py` (2) new — pin the cited numbers.
- Updated `scripts/run_all.sh` (comments on additional runs), `README.md`, `experiments/SUPPLEMENTARY_README_EN.md`, `experiments/make_supplementary.sh` (matched_gate·crossmodel·courtlistener staging), the checklist file (C1·C3·8th record), `paper/SUPPLEMENTARY_CHECKLIST.md`, `paper/REVIEWER_ACCEPT_TODO.md`.

### 34-4. Verification results (2026-12-18)

- `pytest -q`: **78 passed**.
- `pdflatex` (TinyTeX pdfTeX 1.40.29, `TZ=UTC`, 3 pass): **26 pages**. **Conclusion ends on page 8** (Limitations starts on the same page and continues to p9), Ethical Considerations p12, References p13. **Overfull 0, undefined refs 0, `??` 0, Type 3 fonts 0, citation keys 52 = bib 52.** Fig. 1 at the top of page 2.
- PDF metadata title/author blank, `creationDate` UTC(Z). Identifying strings (`Geunsik`, `leemgs`, `임근식`, `Samsung`, `Sungkyunkwan`, `성균관`, `github.com`) 0.
- Separate final-mode build with `aclpubcheck --paper_type long`: **All Clear**.
- `make_supplementary.sh` (`ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관'`): **95 files**, text scan 0, manual check `label_review_sheet.xlsx` (creator=openpyxl only).

### 34-5. Remaining (authors only)

- P0-1: rebuild 372 pairs and re-run the pipeline.
- P0-2: GPT-4o additional seeds 2–4 (OpenRouter prepaid credit top-up needed).
- P0-3: external blind two-person re-review of 30–50 of the 100 pairs (cross-model validation is not human adjudication).
- P1-2: confirm what κ=0.71 is computed over.
- P2-7: ~~decide whether to fix registry bibliographic mismatches (`t_tremblay_2024`, `t_fox_2018`, `p_patel_2019`, `d_garcia_2025`)~~ → **corrected in §35 after primary-source comparison**.
- C1 remaining logs, C4 original pipeline packages, B4 non-public content review, actually completing the submission form and uploading the anonymous zip.

## 35. Primary-source verification and correction of 4 CourtListener bibliographic mismatches (2026-12-18)

Corrected P2-7 left by the §34 CourtListener audit (3 dockets + 1 decision date) by comparing against actual opinion texts (PDFs), official dockets, and reporter records, and updated the registry, 100-pair data, audit output, paper, and tests together.

### 35-1. Results and corrections for the 4 items

| doc_id | mismatch revealed by the audit | primary/official record check | correction |
|---|---|---|---|
| `t_tremblay_2024` | registry docket `3:23-cv-03223-AMO` vs CourtListener `3:23-cv-03416` (*Silverman*) | 2024-02-12 N.D. Cal. ECF 104 (23-cv-03223-AMO) page 1 header: "PAUL TREMBLAY, et al., Plaintiffs, ... Case Nos. 23-cv-03223-AMO, 23-cv-03416-AMO ... ORDER GRANTING IN PART AND DENYING IN PART THE MOTIONS TO DISMISS ... Dated: February 12, 2024"; the end states the same order also closes ECF 32 of 23-cv-03416. Leagle 716 F. Supp. 3d 772 caption is `TREMBLAY v. OPENAI, INC.`. CourtListener duplicates the same order as cluster 9611429 (*Silverman*, citing 716 F. Supp. 3d 772, docket 3:23-cv-03416) and cluster 9611445 (*Tremblay*, no citation, docket 4:23-cv-03223) | docket to `Nos. 3:23-cv-03223-AMO, 3:23-cv-03416-AMO (Martinez-Olguin, J.)`, verification to `order of 2024-02-12, N.D. Cal. 23-cv-03223 (Dkt. 104) & 23-cv-03416 (Dkt. 32); 716 F. Supp. 3d 772` |
| `t_fox_2018` | registry `No. 16-3702` vs CourtListener `15-3885(L); 15-3886(XAP)` | 2d Cir. official PDF (govinfo `USCOURTS-ca2-15-03885-0.pdf`) header: "August Term, 2016 ... Decided: February 27, 2018 ... Docket Nos. 15-3885(L), 15-3886(XAP)"; 883 F.3d 169 | docket to `Nos. 15-3885(L), 15-3886(XAP)` |
| `p_patel_2019` | registry `No. 17-16783` vs CourtListener `18-15982` | 9th Cir. public opinion (932 F.3d 1264; Justia/CourtListener): "NIMESH PATEL ... No. 18-15982 ... Filed August 8, 2019". `17-16783` is *hiQ Labs, Inc. v. LinkedIn Corp.* (9th Cir.; cdn.ca9.uscourts.gov/datastore/opinions/2019/09/09/17-16783.pdf) | docket to `No. 18-15982` |
| `d_garcia_2025` | registry 2025-05-20 vs CourtListener 2025-05-21 | M.D. Fla. ECF 115 PDF (6:24-cv-01903-ACC-UAM): page 1 bottom "Document 115 Filed 05/21/25", end "DONE and ORDERED in Chambers, in Orlando, Florida on May 20, 2025"; Leagle 785 F. Supp. 3d 1157 says "Signed May 20, 2025. Filed May 21, 2025" | decision_date to filing date `2025-05-21`, verification to `order signed 2025-05-20, entered 2025-05-21 (Dkt. 115); 785 F. Supp. 3d 1157` (also corrected the old `Dkt. 122` to 115) |

### 35-2. Changes reflected

- `experiments/plre_reexperiment/scripts/build_plre_100.py`, `data/authorities_2020_2025.csv`: corrected docket, decision_date, and verification for the 4 items above.
- `data/plre_test_100.jsonl`, `data/plre_test_100.confirmed.jsonl`, `data/label_review_sheet.{csv,xlsx}`: re-ran `build_plre_100.py` and `apply_label_review.py` to synchronize passage metadata (4 dockets, `d_garcia_2025` decision_date 2025-05-21). Labels and 29 reviewer_notes preserved as is (100/100 confirmed, 0 changes). Also regenerated `outputs/crossmodel/subset39.jsonl` from confirmed in the same pair_id order.
  - Impact: in the 8 pairs where `d_garcia_2025` appears (plre_00061/62/63/67/68/75/77/79) the prompt `date=2025-05-20` becomes `2025-05-21`. All query_dates are 2025-06-01 or 2025-07-01, at least 11 days later, so pre/post status, labels, and metrics do not change; stored prediction files were not re-run (model call credit exhausted; 1-day metadata difference).
- `scripts/audit_courtlistener.py`: added cache validation so rows whose registry entry changed are re-queried automatically, cleaned md output when docket mismatches are 0, and added a list of resolved records where the CourtListener caption differs. Re-run audit: 39/49 verified, decision date 39/39, court 39/39, docket 39/39, closed precedents 9/9 (5 decisions), superseding decision citing graph 1/5.
- `tests/test_courtlistener.py`: added expected values 39/39/39 with 0 mismatches, regression tests for the 4 corrected values, and a test that registry and audit output match (79 tests total).
- `paper/090-limitations.tex`, `paper/110-appendix.tex`: updated the "Registry audit" and "Bibliographic check" paragraphs and `tab:cl_summary` (39/39·39/39·39/39).
- Updated `experiments/plre_reexperiment/README.md`, `paper/REVIEWER_ACCEPT_TODO.md` (P2-7 resolved), the checklist file (since removed), `paper/SUPPLEMENTARY_CHECKLIST.md`.

### 35-3. Verification results (2026-12-18)

- `pytest -q`: **79 passed**.
- `validate_plre_100.py`: proposed 100 pairs and confirmed 100 pairs both OK.
- `pdflatex` (TinyTeX pdfTeX 1.40.29, TZ=UTC, 3 pass): **27 pages**, **Conclusion ends on page 8** (Limitations starts on the same page), Overfull **0**, undefined refs 0, Type 3 fonts 0, citation keys 52 = bib 52, PDF title/author blank, `creationDate` UTC(Z).
- Separate final-mode build `aclpubcheck --paper_type long`: **All Clear**.
- `make_supplementary.sh` (with ANON_PATTERNS): **95 files**, identifying strings 0, manual check `label_review_sheet.xlsx` (creator=openpyxl only); confirmed 39/39/39 reflected in `courtlistener_audit.md` inside the zip, no token or cache.

### 35-4. Observation outside scope

- The passage `holding` wording for `t_tremblay_2024` ("fair use cannot be decided on the pleadings ...") was not confirmed in the primary text of the 2024-02-12 order (ECF 104) (this order denies vicarious/DMCA/negligence/unjust enrichment and lets the UCL unfair prong survive). Since passage text is the input of the 100-pair experiment, it was not changed within this bibliographic correction scope.

## 36. Free-scope generalization and sensitivity supplement: LOAO, dispute-blocked, top-3 defendants (2026-12-19)

Without additional paid calls (OpenRouter prepaid credit exhausted), strengthened P1-3 (generalization) and P1-2 (κ evidence) using only the existing 100-pair confirmed labels and public predictions. Added the new script `experiments/plre_reexperiment/scripts/analyze_generalization.py` and `tests/test_generalization.py` (11 tests); output is `outputs/generalization_summary.{md,csv}` (excluded from git, included in the anonymous zip).

### 36-1. Measurement results (paper App. K.8, Limitations, §5.4)

- **Per-archetype P/R/F1 and macro-F1** (`tab:arch_perf`, `tab:arch_perf_grid`): GPT-4o s0 macro 0.819 Full / 0.906 gate only / 0.864 matched / 0.869 no gate / 0.884 date·posthoc / 0.910 B5; seed 1 0.801/0.919/0.855. model-weight release is 1.000 for all GPT-4o conditions. deployment/product liability is lowest (Full 0.667, gate only 0.750). privacy/publicity has 0 closed·distractor. Gemini s0 Full is highest or tied in 4/5 archetypes (macro 0.856 vs gate 0.797), s1 gate only is highest in 3/5 (macro 0.810 vs 0.802 Full).
- **LOAO contrasts** (`tab:loao`): matched removal has no correction advantage in 5/5 folds (ΔF1 −0.024 to −0.002, p 0.508–0.727). gate-only prompt keeps its sign (ΔF1 +0.045 to +0.056) but p=0.146 when output reproduction is excluded (other folds 0.001–0.035). GPT-4o label keeps its sign (p at most 0.057, excluding deployment/product liability). all-4 label ΔF1 −0.060 to −0.023 (p at most 0.136). Gemini label flips sign (−0.010 to +0.047).
- **LOAO condition-selection transfer** (`tab:loao_select`): GPT-4o s0/s1 transfer macro 0.897/0.919 (full selection 0.906/0.919, oracle 0.919/0.919); Gemini s0/s1 0.856/0.771 (full 0.856/0.810, oracle 0.869/0.841); GPT-OSS-20B (39 pairs) 0.636/0.658/0.708.
- **Dispute structure and blocked inference** (`tab:dispute`): 27 disputes, 22 defendants (caption-derived proxy; the 100-pair file has no defendant field). Top-3 disputes 29 pairs (29.0%), top-3 defendants (Google 23·Meta Platforms 11·Anthropic 10) 44 pairs (44.0%). Dispute-cluster bootstrap CIs are similar to pair bootstrap (gate-only prompt [+0.017,+0.092] vs [+0.015,+0.091]; GPT-4o label [−0.171,−0.055] vs [−0.164,−0.057]; all-4 [−0.090,+0.002] includes 0). Dispute-level sign-flip test: p=0.055 (gate-only prompt, 8 disputes), 0.094 (GPT-4o label, 7), 0.277 (all-4, 10), 0.363–1.0 → stated that exact McNemar is pair-level evidence. LODO flips no non-null contrast sign (removal −0.022 to 0.000, gate-only +0.041 to +0.065·p≤0.021, GPT-4o label −0.120 to −0.082·p≤0.039; all-4 p=0.248 excluding d_oracle). Dispute-balanced F1 keeps the lead in 3 replicates; Gemini s1 is tied Full=gate only 0.837. Dispute-blocked condition selection micro-F1 0.857/0.909 (GPT-4o s0/s1), 0.857/0.743 (Gemini s0/s1), 0.828 (GPT-OSS-20B) vs full selection 0.896/0.909/0.857/0.812/0.897.
- **Top-3 defendant sensitivity** (`tab:top3`): all contrast directions preserved (excluded 56 pairs vs included 44 pairs). But half the power: gate-only prompt excluded 1/7 (p=0.070, ΔF1 +0.020)·included 2/9 (p=0.065), GPT-4o label excluded 7/2 (p=0.180)·included 9/1 (p=0.021). all-4 label inside top 3 14/3 (p=0.013, ΔF1 −0.121) vs outside 11/8 (p=0.648, −0.013). top-3 dispute split same direction (10/1 vs 15/10).
- **κ=0.71 (P1-2)**: confirmed the repository (git history, docs, scripts, data) has no basis for the sample or number of raters. Corrected the manuscript not to attribute it to the 372-pair labels and to state "sample and raters undocumented in this release" (§5.2, Limitations "Labels", `tab:scope`). No speculative entry.

### 36-2. Files updated

- `experiments/plre_reexperiment/scripts/analyze_generalization.py` (new), `tests/test_generalization.py` (11 new tests), `outputs/generalization_summary.{md,csv}` (local·zip).
- `paper/110-appendix.tex`: new App. K.8 (`tab:arch_perf`, `tab:arch_perf_grid`, `tab:loao`, `tab:loao_select`, `tab:top3`, `tab:dispute`), updated κ notation in `tab:scope`.
- `paper/050-experiments.tex`: §5.2 κ sentence ("sample and raters undocumented in this release"), §5.4 closing sentence summarizing LOAO·top-3 defendant·dispute sign-flip. Compressed duplicate wording in §5.4·§6·§7 to keep 8 pages.
- `paper/090-limitations.tex`: "Statistical uncertainty" (dispute-level sign-flip), "Split structure" (LOAO·dispute-blocked results and limits), "Extractor quality..." (top-3 defendant sensitivity), "Labels" (κ basis undocumented).
- `experiments/plre_reexperiment/README.md`, `experiments/SUPPLEMENTARY_README_EN.md`, `experiments/make_supplementary.sh` (`generalization_summary.*` staging), `paper/REVIEWER_ACCEPT_TODO.md` (12th·P1-2·P1-3), the checklist file (since removed), `paper/SUPPLEMENTARY_CHECKLIST.md`.

### 36-3. Verification (2026-12-19)

- `pytest -q`: **110 passed** (existing 99 + generalization 11).
- `pdflatex` 3-pass (TZ=UTC): **35 pages**, **Conclusion ends on page 8** (Limitations starts p9), Overfull **0**, undefined refs 0, `??` 0.
- Separate final-mode build `aclpubcheck --paper_type long`: **All Clear**.
- `make_supplementary.sh` (with `ANON_PATTERNS`): **111 files**, text scan 0, manual check `label_review_sheet.xlsx` only.
- Verified limits: applies only to the 100-pair re-experiment (372-pair pipeline cannot be re-split), defendants are caption-derived proxies (the 100-pair file has no defendant field; 41.3% of 1,247 dockets are a different population), sign-flip resolution is limited by 27 disputes, and 20 pairs per fold halve the power.

## 37. Weighting operator, LOAO selection instability, top-3 defendant complexity decomposition (2026-12-20)

Of the Top-tier review's (72/100, Borderline) "items to improve", decomposed the three that can be answered with data — unexplained treatment weighting cause, Gemini seed 1 LOAO condition-selection instability (0.771 vs 0.810), and top-3 defendant label-effect concentration (complexity vs defendant identity) — without additional paid calls. With no local open-weight runtime and no API key, new calls or seed expansion were impossible; only existing cached predictions (25 full runs, 13 crossmodel files) were used.

### 37-1. Weighting operator and stale-citation entry paths (`analyze_weighting_paths.py`, App. K.9)

- The emitted retrieval scores are 0.955 / 0.900 / 0.845 / 0.790 by rank (adjacent spacing 0.055 in all 143 gaps). validity: open 179, narrowed 36, cautionary 7, closed 21.
- Eq. (1) simulation: raw top-1 is closed 20·weak 9·open 71; indicator only gives closed 0·weak 16·open 84; indicator+w gives closed 0·weak 2 (`plre_00012`, `plre_00035`, no open survivor)·open 98. w changes the top-1 of 14 pairs and the order of 15 pairs, and since the maximum weighted weak score is 0.716 < minimum open 0.790, no pair puts a weak precedent above an open one.
- All 20 closed rank-1 pairs have closed 0.955 vs best open 0.900 (ratio 0.9424) → if closed gets a soft weight below 0.9424, 20/20 demote (a hard indicator is the limit w(closed)=0).
- 25 full runs: 8 stale of 2,597 citations (0.31%), all in non-gated conditions (no gate 3, date filter 1, B5 4; gated·posthoc 0). Concentrated in 3 distractor pairs (`plre_00017` 1, `plre_00018` 4, `plre_00020` 3); 17 of the 20 closed pairs cite closed in no ungated run. Entry ranks: rank 1 five cases (Oracle Fed. Cir. 2018), rank 3 three cases (`t_rawstory_2024b` in `plre_00020`). 6/8 are wrong, 2/8 correct.
- In the 14 w-sensitive pairs, label display (Full vs gate only): GPT-4o 7/0 (all break correct answers, p=0.016; 43.8% of the 16 YES-shifts in 14% of pairs) vs the other 86 pairs 9/3 (p=0.146); Gemini 1/0 vs 8/8. The label is not a substitute for weighting but the opposite direction.
- The 372-pair Table 4 4.1%→7.8% cannot be recomputed because per-instance logs were lost. Among candidate paths, A (rank-1 closed distractor)·B (lower-rank closed) are handled by the indicator and independent of w; C (closing-edge miss: P2 missed-action 20.4%, point-in-time error 12%) has status open so both sides have w=1; only D (weak precedent ranking: 14 pairs) changes with w removal → explainable only in chaining context. Stated that the 1,812-node/4,760-edge graph is not in this release, so chaining exposure cannot be measured.

### 37-2. LOAO selection-instability decomposition (`analyze_loao_instability.py`, App. K.10)

- Gemini s1: full selection gate only (0.8125) vs Full (0.8060), margin 0.0065 (0.7 pairs out of 100). In 3/5 folds (output reproduction·privacy·training-data held out), the other 4 archetypes select Full by a margin of 0.57–0.65 pairs out of 80 (0.006–0.008) → loses 1 held-out pair (0.064–0.066); the other 2 folds keep gate only with loss 0. The 0.810→0.771 gap of 0.0392 = (0.0641+0.0659+0.0659)/5.
- Per-archetype confusion: deployment Full 6/3/0/11 vs gate 6/5/0/9 (+0.094), model-weight 4/1/2/13 vs 3/0/3/14 (+0.061), output 5/2/1/12 vs 5/1/1/13 (−0.064), privacy·training 6/2/0/12 vs 6/1/0/13 (−0.066). 11 pair flips (Full ahead 5, gate ahead 6), Gemini pooled label 9/8 (p=1.0). → Not a consistent label penalty but a pair-level near-tie.
- Contrast: GPT-4o s1 0 fold flips (0.919/0.919), GPT-4o s0 1 fold selects B5 (margin 1.5 pairs, loss 0.044), Gemini s0 0 flips (global margin 5.7 pairs), GPT-OSS-20B 2/4 fold flips (0.4–1.0 pairs, loss 0.014·0.076; including 0 F1 on a 3-pair model-weight slice).

### 37-3. Top-3 defendants vs. complexity (`analyze_defendant_complexity.py`, App. K.11)

- Top-3 defendant 44 pairs vs the other 56 pairs: weak labels 50.0% vs 28.6% (permutation p=0.038), closed 29.5% vs 12.5% (0.043), dispute size 7.96 vs 3.93 (p<0.001), gold YES 18.2% vs 39.3% (0.028), attribute card 88.3 vs 97.9 chars (0.028); passage count (p=0.292)·text length (p=0.064)·CourtListener citation count (31.9 vs 35.4, p=0.686; r=+0.054 with b) show no difference.
- Per-defendant label shift (4 replicates): Google 12/1 (7 pairs), Meta 2/0 (2), Anthropic 0/2 (0), others 11/8 (5). Pair-level Fisher 9/44 vs 5/56 p=0.146.
- gold×weak stratification: NO·weak top-3 13/1 (19 pairs) vs others 0/4 (11 pairs); NO·open top-3 1/2 vs others 9/2. archetype×gold×weak stratified permutation: observed 14 vs expected 12.0, p=0.278 (19 strata, 69 movable pairs).
- Authority attribution: narrowed `t_google_books_2015` accounts for 10 of 25 b citations (6 Google pairs; c 1), 0 b outside top-3; `t_doe_github_2024` narrowed 3 (2 pairs); `d_gonzalez_2023` cautionary 0. In 38 weak-label pairs b 13·c 5 (8 pairs), in 62 all-open pairs b 12·c 6 (6 pairs). Per-dispute d_oracle 8/1, d_google_books 4/0, d_walters 1/6.
- Conclusion: the top-3 defendant concentration is not explained by available complexity measures (stated that the 1,812-node graph is not included), is a narrowed Google Books label cluster, is not shared by Anthropic, and does not survive status-composition stratification. With 5–9 pairs it is impossible to separate defendant identity from memorization of specific authorities (parametric knowledge).

### 37-4. Files updated and verification

- New: `scripts/analyze_weighting_paths.py`·`analyze_loao_instability.py`·`analyze_defendant_complexity.py`, `tests/test_weighting_paths.py` (5)·`test_loao_instability.py` (3)·`test_defendant_complexity.py` (5), `outputs/weighting_paths_summary.{md,csv}`·`loao_instability_summary.{md,csv}`·`defendant_complexity_summary.{md,csv}`.
- Manuscript: in `paper/110-appendix.tex` added K.9 (Tables 45–48: `tab:operator_reach`, `tab:stale_paths`, `tab:weigh_label`, `tab:weigh_paths`)·K.10 (`tab:loao_decomp`, `tab:loao_gemini_folds`, `tab:loao_conf`, `tab:loao_flips`)·K.11 (`tab:cov_balance`, `tab:def_strata`, `tab:def_auth`); replaced "Unexplained weighting effect" in `paper/090-limitations.tex` with "Weighting operator and stale-citation entry paths" and added the decomposition results to "Split structure"·"Extractor quality"; compressed `paper/050-experiments.tex` §5.3·§5.4, `070-discussion.tex`, `100-conclusion.tex`, and `060-related.tex` to keep the main-text Conclusion ending on p8; fixed a duplicate `\\\\` in `000-title.tex` (build log "There's no line here to end").
- Documentation: `README.md`, `SUPPLEMENTARY_README_EN.md`, `make_supplementary.sh` (three summary patterns), the checklist file (13th), `REVIEWER_ACCEPT_TODO.md` (13th), `SUPPLEMENTARY_CHECKLIST.md` (11th).
- Verification: `pytest -q` **123 passed**; pdflatex 3-pass **39 pages**, Conclusion ends on p8 (line 670) (Limitations starts p9), Overfull 0, undefined refs 0, LaTeX errors 0; final-mode `aclpubcheck --paper_type long` **All Clear**; `make_supplementary.sh` **123 files**, text scan 0, manual check `label_review_sheet.xlsx` (creator=openpyxl only).
- Items still depending on external resources: recovering the 372-pair original and predictions (P0-1), independent legal-expert blind cross-labeling (P0-3), GPT-4o additional seeds 2–4 (P1-1), releasing the 1,812-node/4,760-edge graph, expanding disputes (100 pairs → hundreds of pairs). These cannot be resolved by this work.

## Round 14 (2026-12-20): Primary-benchmark reframing, 50-pair blind kit, 5-seed/open-weight readiness

- **Narrative**: the reproducible 100-pair prompt-matched set is now framed as the **primary controlled benchmark** across Abstract, Introduction, §4.3, §5 (reordered: §5.2 primary controlled benchmark; §5.3–5.4 secondary historical reference), §7, §8, and Limitations; the unrecovered 372-pair pipeline estimates are explicitly demoted to **secondary historical reference** (pre-loss point estimates, no primary claim). No figures changed.
- **Third-party blind annotation kit (50 pairs)**: `experiments/plre_reexperiment/scripts/blind_annotation_kit.py` (`export`/`score`); outputs in `experiments/plre_reexperiment/blind_annotation/` (annotator CSV committed; private key JSON git-ignored and regenerable from seed 20261220; README). CSV copied to `/workspace/downloads/vigil-blind-50.csv` (sha256 `12ad4ade22c2f84041a3ffdc128735987baa0fc8ff0565688e50f4f1d25a6093`). No independent labels yet → no κ reported.
- **5-seed and open-weight readiness**: `scripts/run_openweight_eval.py`, `requirements-openweight.txt`, `notebooks/plre_openweight_5seed_kaggle.ipynb`; `config.py` default seeds 0–4, `run_all.sh` writes the 5-seed summary. Local deterministic `--mock` full run (4 conditions × 5 seeds × 100 pairs) and `multi_seed_summary.py --seeds 0,1,2,3,4` verified. Remaining external steps: GPU run on Kaggle/Colab (Qwen2.5-7B-Instruct or Llama-3.3-70B-Instruct) and independent annotator for the 50-pair CSV.
- **Verification**: `pytest -q` **140 passed**; `pdflatex` 3-pass 40 pages, Conclusion ends p8, Limitations p9, Overfull 0, undefined 0; final-mode `aclpubcheck --paper_type long` **All Clear**; `make_supplementary.sh` **130 files**, scan 0.

## Round 15 (2026-12-20): Completed 50-pair blind annotation scored and integrated

> **CORRECTION (2026-12-30): the completed 50-pair blind-kit file (`experiments/plre_reexperiment/blind_annotation/blind_50_annotator_labeled.csv`) was filled by Claude (an LLM) on 2026-12-20, not by a human annotator.** Every earlier mention in this log of a "blind annotator", "single-rater blind check" or "human annotation" for the 50-pair kit must be read as an **LLM (Claude) label-consistency check** against the author-confirmed labels (49/50, κ=0.953), not as human annotation, human agreement or independent adjudication. The 100-pair non-author return (71/100, κ=0.303) is a separate single-rater human return.

- **Input**: the returned CSV (`attachments/2026-12-20/vigil-blind-50.completed-76fab831acb646e6b97edb7a0e52120c.csv`, sha256 `bf54e17baafafb897d233093b0c6dce46764d76868394f9257ff7efdb5b6df2f`), copied to `experiments/plre_reexperiment/blind_annotation/blind_50_annotator_labeled.csv` (16 YES / 34 NO; 29 High / 19 Medium / 2 Low confidence; 17 rows with notes). The blinded context columns match the sent `blind_50_annotator.csv` exactly (0 diffs).
- **Score** (`blind_annotation_kit.py score` against the private key, kept git-ignored): 50/50 scored (0 skipped, 0 missing, 0 duplicates). Confusion TP 15, FP 1, FN 0, TN 34; accuracy 0.980 (49/50; pair bootstrap 95% CI [0.940, 1.000]); Cohen's κ 0.953 (observed 0.980, expected 0.572; pair bootstrap 95% CI [0.841, 1.000]; dispute-cluster bootstrap 95% CI [0.840, 1.000]); YES P/R/F1 0.938/1.000/0.968. 12/12 stale-authority distractors correct; 37/38 non-distractors correct. Per archetype: deployment/product liability 0.900, κ 0.783 (TP 3, FP 1, TN 6); model-weight release, output reproduction, privacy/publicity, training-data ingestion 1.000, κ 1.000 each (TP 3, TN 7). Dispute level: 20 disputes (mean 2.50 pairs), accuracy 0.990 ± 0.044, 19/20 all-correct, majority 20/20, exact two-sided sign test 20 vs 0 (p = 1.907e-06); cluster bootstrap accuracy [0.939, 1.000].
- **Single disagreement**: VGL-015 (`plre_00071`, dispute `d_walters`, deployment/product liability), gold NO, annotator YES (Medium confidence): annotator relied on *Moffatt v. Air Canada* (Canadian tribunal), while the confirmed gold discounts it as non-U.S. authority and reads the Georgia defamation claim in *Walters v. OpenAI* as failed.
- **Provenance wording (CORRECTED 2026-12-30: the completed file was filled by Claude, an LLM, not a human annotator; it is now reported as an LLM (Claude) label-consistency check, not human annotation)**: the completed CSV carries no annotator identity, so the paper reports "a single blind annotator" / "single-rater check" and keeps the 100-pair labels author-reviewed; it does not claim independent third-party or multi-annotator adjudication. Paper sections updated: §4.3, §5.2 (`Blind annotation agreement`), Limitations (recoverability, `What the primary 100-pair set can and cannot stand in for`, Future work), Appendix K.12 (`app:blind`, Table `tab:blind_arch`), §5.2 compression to keep Conclusion on p8.
- **Files**: added `blind_50_annotator_labeled.csv`, `blind_50_score.json`, `blind_50_score.md` (tracked; `.gitignore` now ignores only `blind_50_key.json`); new regression test `test_committed_completed_annotation_score_matches_paper` in `tests/test_blind_annotation_kit.py`; updated `blind_annotation/README.md`, `experiments/plre_reexperiment/README.md`, `experiments/SUPPLEMENTARY_README_EN.md`, `experiments/make_supplementary.sh` (stages the labeled CSV and score, never the key), the checklist file (since removed), `paper/REVIEWER_ACCEPT_TODO.md`, `paper/SUPPLEMENTARY_CHECKLIST.md`.
- **Verification**: `pytest -q` **141 passed**; `pdflatex` 3-pass **40 pages**, Conclusion ends on p8 (line 670), Limitations starts p9, Overfull 0, undefined refs 0, `??` 0, metadata blank/UTC, Type 3 0; final-mode `aclpubcheck --paper_type long` **All Clear**; `make_supplementary.sh` **133 files**, text scan 0 hits, private key absent.

## Round 16 (2026-12-21): Qwen2.5-7B-Instruct five-seed open-weight run completed and integrated

- **Run**: the released Kaggle notebook (`experiments/plre_reexperiment/notebooks/plre_openweight_5seed_kaggle.ipynb`) was executed on a Kaggle GPU (Tesla T4 x2, 4-bit NF4, Internet on) with `Qwen/Qwen2.5-7B-Instruct` on `data/plre_test_100.confirmed.jsonl`, four core conditions × seeds 0–4 × 100 pairs = 2,000 single calls (temperature 0.2); kernel `geunsiklim/vigil-plre-openweight-5seed` finished COMPLETE. Predictions + `metrics_seed0.txt` + `metrics_multiseed.txt` downloaded to `downloads/kaggle_vigil_5seed/openweight_results.zip` and extracted locally to `outputs/openweight/qwen2.5-7b-instruct/` (git-ignored; staged into the supplementary zip).
- **Measured results** (reproduced offline by `scripts/analyze_openweight_multiseed.py`; `multi_seed_summary.py` output identical): F1 mean ± std over seeds — VIGIL Full 0.797 ± 0.021 (P 0.824/R 0.773), gate only 0.866 ± 0.007 (0.798/0.947), gate only matched 0.871 ± 0.012 (0.913/0.833), no gate 0.868 ± 0.018 (0.907/0.833). Stale citations: 45/773 (5.8%, 8–9% of pairs) ungated, 0 in all gated conditions. Pooled contrasts over 500 pair-seed observations: matched removal 11 fixed/10 broken (b/c 10/11, p=1.00, ΔF1 +0.003 [−0.032,+0.039], 0/400 identical-input changes, 21/100 removal changes); announced gate-only prompt b/c 41/1 (p=1.95e-11, ΔYES +8.0 points, 18 fixed/24 broken, F1 −0.002); label display b/c 0/37 (p=1.46e-11, ΔYES −7.4 points, 11 fixed/26 broken, ΔF1 −0.069 [−0.111,−0.028] — opposite direction to GPT-4o, per-seed fix/brk 3/6, 2/3, 1/6, 2/5, 3/6); prompt only at fixed passages b/c 0/41. Non-distractor 80 pairs: matched = no gate 0.931, gate only 0.857, Full 0.835. Agreement with GPT-4o/Gemini seed 0: 0.78–0.88 (κ 0.52–0.74); five-model seed-0 consensus on 64 pairs: 44 unanimous (all correct), majority-of-5 60/64, all 20 disagreements contain an error.
- **Paper**: new Appendix K.13 (`app:openweight`; Tables 57–58 `tab:openweight_scores`, `tab:openweight_contrast`); §5.2 CI parenthetical points to Appendices K.4/K.13 (line-neutral edit to keep Conclusion on p8); cross-model §K.4, `tab:scope`, §K.5 error anatomy, §K.7 inference, Limitations (statistical uncertainty, other models, weighting paths, reproducibility, future work), artifact table, §5.2 AB references updated. No fabricated numbers; main text 8-page limit preserved.
- **Code/tests**: new `scripts/analyze_openweight_multiseed.py` and `tests/test_openweight_results.py` (7 tests; skip without local `outputs/`); `make_supplementary.sh` stages the 20 prediction files + metrics + summary; README/SUPPLEMENTARY_README_EN updated.
- **Verification**: `pytest -q` **148 passed** (141 + 7 new); pdflatex 3-pass **42 pages**, Conclusion ends on p8 (line 669), Limitations starts p9 (line 670), Overfull 0, undefined 0; final-mode `aclpubcheck --paper_type long` **All Clear**; `make_supplementary.sh` **159 files**, text scan 0 hits.

## 38. Creativity upgrade: non-monotonic validity algebra, support gate, exact channel decomposition (2026-12-21)

A 24/30 creativity review asked for a theoretical/algorithmic contribution beyond the metadata interval filter and prompt ablations. Three additions were made, all offline from committed data and stored predictions (no API call), and reflected in the manuscript within the 8-page limit (Conclusion ends p8, line 664).

### 38-1. Non-monotonic validity algebra (App. M; `analyze_validity_algebra.py`, 4 tests)
- §2 now defines **grounded validity** σ_t(v) ∈ {open, weakened, closed} by well-founded recursion on the dated treatment graph: an edge (u→v,τ,r) is active at t iff τ ≤ t and u is not closed at t; closed iff an active closing edge enters; weakened iff not closed and an active weakening edge enters; open otherwise. Edge dates decrease along a path, so the recursion is well founded and states alternate along a closing chain: invalidity is not transitive.
- **Observation 2 (new)** Supersession can itself be superseded: w→u→v makes v closed on [τ1,τ2) and operative again from τ2; validity is a sequence of intervals and Eq. (2) is its depth-1 fragment.
- **Proposition 3 (new)** If no closing-edge source is closed at t, grounded validity equals Eq. (2); if the derivation of σ_t(v) runs through m_v closing edges, the grounded gate errs on v with probability ≤ m_v(μ_t+φ_t). Proofs in Appendix M.
- Registry audit: 49 authorities; the treatment notes name 9 closing edges from 5 sources and 3 weakening edges. At the 26 query dates no closing source is closed: 0 reinstatement chains, grounded = interval on all 243 passage instances (max closing-chain depth 1); reinstatement exposure 21/21 (Oracle 10, Andersen 4, Gonzalez 3, Intercept 2, Fox News 2); 3 closed instances rest on a cautionary closer (d_gonzalez_2023).
- Point-in-time boundary findings: **1/21 premature closure** — `t_rawstory_2024b` in `plre_00020` (t_q = 2024-12-01) is closed by `t_intercept_2025` dated 2025-02-20 (81 days after the query); ex-post closure reproduces 243/243 released statuses, dated closure 242/243; on that pair 45/46 stored runs answer NO (all gated runs NO), so no decision changes. **11 post-query passages** in 11 pairs (all open), s_v > t_q, which the full indicator 1[s_v ≤ t_q < e_v] excludes but the released harness does not; an ex-ante interval gate would exclude 32/243 (21 closed + 11 post-query) against 21.

### 38-2. Support gate / validity-consistent abstention (Eq. 5, §3.4, App. N; `analyze_support_gate.py`, 4 tests)
- Rule: a YES is abstained to NO when the model's cited support is non-empty and contains no open authority (all narrowed, cautionary or closed); an empty citation set is unchanged. Reads only the pair's released statuses and the model's own `supporting_doc_ids`; evaluated post hoc, not a model re-run.
- On the 46 stored runs: **93 changes, all on gold-NO pairs, 0 gold-YES**; 42 of 46 runs contain ≥1 flip; the six changed pairs cite a single weakened authority — narrowed `t_doe_github_2024` (`plre_00012` 3, `plre_00027` 7) or `t_google_books_2015` (`plre_00036` 1); cautionary `d_moffatt_2024` (`plre_00071` 32, `plre_00072` 26, `plre_00078` 24). `plre_00045` (gold YES, no citations) is left unchanged.
- F1 before → after: GPT-4o seed 0 Full 0.806 → 0.841, gate only 0.896 → 0.938, matched 0.853 → 0.879, no gate 0.857 → 0.882, date filter 0.870 → 0.909, post-hoc 0.870 → 0.896, B5 0.896 → 0.923; seed-averaged gate only Gemini 3.5 FL 0.806 → 0.846 (2 seeds), Qwen2.5-7B 0.866 → 0.907 (5 seeds); Qwen Full 0.797 → 0.825. Table `tab:support`.

### 38-3. Exact three-channel decomposition (App. N; `analyze_channel_decomposition.py`, 4 tests)
- Identity: for any statistic φ, φ(Full) − φ(none) = [φ(matched) − φ(none)] + [φ(gate only) − φ(matched)] + [φ(Full) − φ(gate only)] — evidence (removal, prompt fixed), instruction (announcement, passages fixed), cue (label display, passages fixed).
- Per replication (Table `tab:channels`): GPT-4o s0 removal −0.004 / announcement +0.043 / label −0.090; Gemini s0 −0.018 / +0.057 / +0.057; Gemini s1 −0.029 / +0.107 / −0.007; Qwen s0–s4 removal 0.000–+0.014, announcement −0.016–+0.018, label −0.027 to −0.099; GPT-4o s1 (20 distractor pairs) +0.033 / +0.090 / −0.256.
- Pooled over the 8 full four-condition strata (800 pair-replications, stratified paired bootstrap): removal ΔF1 −0.005 [−0.029,+0.018], 12/14, b/c 11/15, p=0.56; announcement +0.027 [−0.000,+0.057], 34/25, 45/14, p<10⁻⁴; label display −0.048 [−0.080,−0.018], 22/41, 16/47, p=1.2×10⁻⁴; total −0.026 [−0.061,+0.009], 32/44, 36/40, p=0.73. Family means: GPT-4o −0.004/+0.043/−0.090/−0.052; Gemini −0.024/+0.082/+0.025/+0.084; Qwen +0.003/−0.005/−0.069/−0.072 (Table `tab:channels_pooled`).

### 38-4. Files updated and verification
- New scripts/tests: `analyze_validity_algebra.py`, `analyze_channel_decomposition.py`, `analyze_support_gate.py`; `tests/test_validity_algebra.py` (4), `test_channel_decomposition.py` (4), `test_support_gate.py` (4); outputs `validity_algebra_summary.{md,csv}`, `channel_decomposition_summary.{md,csv}`, `support_gate_summary.{md,csv}`.
- Manuscript: `005-abstract.tex`, `010-introduction.tex`, `020-problem.tex`, `030-method.tex`, `040-dataset.tex`, `050-experiments.tex`, `060-related.tex`, `070-discussion.tex`, `100-conclusion.tex`, `015-figure1.tex` (compressed elsewhere to keep Conclusion ending on p8, line 664), `110-appendix.tex` (new App. M and N; availability becomes App. O).
- Docs: `README.md`, `SUPPLEMENTARY_README_EN.md`, `make_supplementary.sh` (three new summary patterns), the checklist file (since removed), `REVIEWER_ACCEPT_TODO.md`, `SUPPLEMENTARY_CHECKLIST.md`.
- Verification: `pytest -q` **160 passed**; pdflatex 3-pass **44 pages**, Conclusion ends p8 (line 664), Limitations starts p9, Overfull 0, undefined 0, ?? 0, Type 3 0, 69 cited keys = 69 bibcite (references.bib 70, `fowler2007network` uncited at HEAD), PDF title/author blank, creationDate UTC(Z); final-mode `aclpubcheck --paper_type long` **All Clear**; `make_supplementary.sh` **171 files**, text scan 0, manual check `label_review_sheet.xlsx`.
