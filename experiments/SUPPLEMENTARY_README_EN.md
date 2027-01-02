# PLRE gate evaluation harness (anonymous supplementary material)

> **Availability note (2027-01-02 snapshot).** This anonymous snapshot does **not**
> include the 231 stored per-run prediction and aggregate-summary files under
> `outputs/` (they came from a separate distributed execution environment and are
> not on the build host). Their SHA-256 hashes are preserved as 231
> external-verification rows in `MANIFEST_SHA256.csv`; no placeholder, empty or
> synthesized prediction file was created. `python reproduce_vigil.py --mode
> bare` verifies the committed files in this snapshot (143/143 checks pass, no
> model call); `--mode full` (561 checks: 506 output-backed + 55 committed-data)
> requires the 231 files to be restored under `outputs/` and cannot run here.
> See `SUPPLEMENTARY_CONTENTS.md` for the exact bundle inventory and
> `ARTIFACT_AVAILABILITY.md` for the availability audit. Paper §4.3 and Table 1
> caption state this snapshot.
>
> **Appendix PDFs in this archive.** `appendix_slim.pdf` (26 pp.) holds the
> appendices kept out of the moved set: registry audit (App. M), non-monotonic
> validity algebra and registry audit (App. N), reinstatement boundary and
> 32-scenario check (App. O), the independent human-evaluation protocol
> (App. S), the pre-registered prospective evaluation (App. X), its failure
> mechanism (App. Y) and the remaining kept appendices; every
> "supplementary appendix" reference in the 9-page paper points to a section
> in this PDF or in `appendix_moved/appendix_moved.pdf`. The second PDF
> (`appendix_moved/appendix_moved.pdf`, 36 pp.) holds App. E, L, Q, U, V, W
> and the unnumbered material moved from the 9-page main paper (including the
> full verification audit matrix).

These materials are the IJCAI 2027 submission package (9-page main paper
submitted separately, plus this anonymous supplementary archive; an
IJCAI-specific package prepared and validated on 2026-12-31). It contains the
code used to compare retrieval-time validity gating with ungated conditions on
PLRE pairs, the tests that check that code, the 100-pair replacement evaluation
set with its author-reviewed labels and review sheets, the offline analysis
scripts for the paper's controlled re-run (App. L; §5.2) for both decoding
seeds (0 and 1), the prompt-matched gate control (App. L.3), the cross-model
check on Gemini 3.5 Flash-Lite, GPT-OSS-20B/120B and Qwen 3.8-27B (App. L.4),
the five-seed open-weight Qwen2.5-7B-Instruct check (App. L.15), the error
anatomy (App. L.5), the paired inference and per-archetype error decomposition
(App. L.7), the generalization and sensitivity checks --
leave-one-archetype-out, dispute-blocked inference and the top-3 defendant
split (App. L.8) -- and the CourtListener audit of the 49-authority registry
with its primary-record check (App. M). The per-instance predictions and aggregate results themselves are stored under
`outputs/` and hashed in `MANIFEST_SHA256.csv`; the 231 files are not included
in this snapshot (see `SUPPLEMENTARY_CONTENTS.md`), so `python reproduce_vigil.py
--mode full` can re-derive every prediction-dependent number offline only after
they are restored, while re-running the harness on
`data/plre_test_100.confirmed.jsonl` requires API access.
`MANIFEST_SHA256.csv` (SHA-256 of every repository and output file, plus the
withheld/lost items with an empty checksum), `ARTIFACT_AVAILABILITY.md`
(the availability audit in prose), and `DATA_AND_GRAPH_CARD.md` (the anonymous
data and authority-graph card). The released 49-authority subgraph, validity
intervals, query-state rows at 26 query dates (1,274 = 49 authorities x 26), dispute clusters and archetype summary
are in `data/authority_graph_*.csv`, `data/authority_validity_intervals.csv`,
`data/authority_query_states.csv`, `data/dispute_clusters.csv` and
`data/archetype_summary.csv`. One command, `python reproduce_vigil.py --mode
bare`, verifies the committed manifest checksums and data/graph checks in this
snapshot (143/143); `--mode full` verifies every manifest checksum and recomputes
the headline numbers from the stored files once `outputs/` is restored. Four deterministic derived summaries
(`outputs/baselines_primary_summary.{csv,md}` and
`outputs/support_gate_sensitivity_summary.{csv,md}`) are generated, not stored
in git: if they are missing from `outputs/`, run the two offline generator
commands first (`python scripts/analyze_baselines_primary.py` and
`python scripts/analyze_support_gate_sensitivity.py`, or add `--generate-derived`).
The archive also contains the novelty-strengthening analysis scripts added after
the strict review (their summary files are stored under `outputs/`, not
included in this snapshot): external/standard baselines on the 100 pairs (App. V;
`outputs/external_baselines_summary.*`, with the zero-shot pretrained-NLI score
table committed at `data/external_baseline_nli_scores.csv`), the noisy-extraction
phase boundary and error-injected simulation (App. E;
`outputs/extraction_phase_summary.*`), the premature-closure sensitivity table
(App. P; `outputs/premature_sensitivity_summary.*`), the reinstatement-boundary
theorem and 32-scenario invariants (App. O;
`outputs/reinstatement_theory_summary.*`), and the prospective support-gate
failure mechanism (App. Y;
`outputs/prospective_mechanism_summary.*`). All five are deterministic offline
scripts (no model call); `reproduce_vigil.py --mode full` asserts their headline
numbers. The paper's primary result on the reproducible 100-pair benchmark is a negative
result for accuracy: VIGIL Full 0.806 vs. no gate 0.857; matched removal 0.853
vs. 0.857 (dispute p = 0.688); the gate-only gain (0.896) is prompt wording.
**Reproducibility boundary:** this snapshot verifies the 100-pair data, labels
and 49-authority subgraph checks (`--mode bare`) and commits the frozen
prospective 100-pair / 28-dispute / 30-authority set; the stored per-run
predictions under `outputs/` (231 files hashed in `MANIFEST_SHA256.csv`) are
not included in this snapshot, so the prediction-dependent primary benchmark
tables and the prospective single-look analysis (Appendix X) are re-derived by
`--mode full` only after those files are restored. It cannot reproduce
VIGIL-Dataset-level claims (1,247 dockets), the global 1,812-node graph, the
600 gold citation spans, or P2 citator-content agreement (withheld; see the
withheld boundary below).

## Integrity artifacts: `MANIFEST_SHA256.csv` and `ARTIFACT_AVAILABILITY.md`

The archive root carries integrity files, identical to the ones committed at
`experiments/plre_reexperiment/`:

- **`MANIFEST_SHA256.csv`** — the complete SHA-256 checksum list: 563 rows, of
  which 554 are hashed rows (323 committed in the git repository and 231
  stored under `outputs/`, kept as external-verification reference rows and not
  included in this snapshot) and 9 are withheld/lost items listed with an empty
  checksum and a reason (no checksum is invented for a missing file).
  Paths are relative to the repository root, so a submission file is
  `experiments/plre_reexperiment/scripts/...` in the manifest and `scripts/...`
  in this archive.
- **`ARTIFACT_AVAILABILITY.md`** — the same partition in prose: committed in the
  repository / released at publication /
  withheld for licensing / lost, plus the content audit of the data files, the
  withheld-artifact schema/counts/reproduction boundary and the measured test
  status (2027-01-02 R5 snapshot without `outputs/`): `pytest -q tests` 191 passed,
  155 skipped, 0 failed (189 passed, 157 skipped in the extracted archive) and
  `reproduce_vigil.py --mode bare` 143/143 checks (88 + 55 committed-data checks).
  With `outputs/` restored, `--mode full` lists 561 checks (506 + 55); the earlier
  pass-e run with `outputs/` recorded 303 passed (302 in the extracted archive)
  and 506/506 full checks.
- **`reproduce_vigil.py`** — the one-command reproduction entry point:
  `python reproduce_vigil.py --mode bare` (this snapshot, without `outputs/`) or
  `python reproduce_vigil.py --mode full` (after restoring the stored predictions
  under `outputs/`; `--generate-derived` runs the two derived-summary scripts
  first). In
  full mode it verifies every SHA-256 in the manifest, checks the committed
  graph exports and data card, recomputes directly from the stored
  predictions: seed
  0/1 P/R/F1 and false positives (VIGIL Full vs gate-only: 13 vs 7 at seed 0,
  15 vs 6 at seed 1; label-induced 7 of 13 and 9 of 15), the prompt-matched
  control, the support-gate mean ΔF1 (+0.0377), the `d_garcia_2025`
  reclassification (−0.004), break-even median 3 vs single-open exposure median
  18, LOAO/LODO ranges, the open-weight five-seed means vs seed 0, and the
  MDE/power summary, and asserts each against the value stated in the paper.
  Bare mode verifies the committed manifest rows and data/graph/unit checks and
  lists explicitly which output-backed tables need the stored predictions under
  `outputs/` (and that the lost 372-pair tables cannot be reproduced from any
  archive).

The paper reports the same partition in Appendix R (Table 72). To regenerate
both files with `outputs/` restored, run
`python experiments/plre_reexperiment/scripts/audit_artifact_availability.py`
from the repository root; the script hashes the working tree and makes no
network call.

## Data and authority-graph card + released 49-authority subgraph

`DATA_AND_GRAPH_CARD.md` is an anonymous, deterministic card computed from
`data/plre_test_100.confirmed.jsonl` and `data/authorities_2020_2025.csv` by
`scripts/export_authority_graph.py`. It reports: 100 pairs (30 YES / 70 NO),
5 archetypes x 20 pairs, 20 stale-authority distractors, 243 passage instances
(open 179 / narrowed 36 / closed 21 / cautionary 7), 27 dispute clusters,
26 query dates (2020-06-01 to 2025-09-01), and the released 49-authority
subgraph: 49 nodes, 9 closing edges from 5 sources and 3 weakening edges,
maximum closing depth 1, 0 reinstatement chains, grounded closure = interval
closure at all 26 query dates, 1/21 premature closure (`t_rawstory_2024b` in
`plre_00020`) and 11 post-query passages.

The committed exports it describes are:

| File | Rows | Content |
|---|---:|---|
| `data/authority_graph_nodes.csv` | 49 | authority nodes with decision date, status, interval end, closing source, degree, pair/passage/rank-1 counts |
| `data/authority_graph_edges.csv` | 12 | 9 closing + 3 weakening edges (source, target, relation, edge date, quote from the registry `treatment_note`; every quote is verified) |
| `data/authority_validity_intervals.csv` | 49 | `[s_v, e_v)` intervals, closing edge, query-date closure counts and premature-closure counts |
| `data/authority_query_states.csv` | 1,274 | 49 authorities x 26 query dates: decided / closed_at_tq / grounded_closed_at_tq and instance counts |
| `data/dispute_clusters.csv` | 27 | dispute groupings: defendant proxy, pairs, YES/NO, distractors, archetypes, authorities, query-date ranges |
| `data/archetype_summary.csv` | 5 | per-archetype pairs, labels, disputes, authorities, passages and status counts |

`outputs/authority_evidence_summary.csv` / `.md` annotate the 66 stored runs
with derived citation-level evidence (per-authority citations, runs citing,
stale citations, sole-open support of gold-YES YES answers); they are stored
under `outputs/` with the other summaries (not included in this snapshot). Nothing in these files is a new
annotation, a model judgement, or a reconstructed lost datum.

### What is withheld, and why (exact boundary)

- **Lost on a failed disk (not reconstructible):** the 372-pair held-out PLRE
  file (`data/plre_test.jsonl`; same schema as the template; 372 rows) and its
  per-instance predictions. No SHA-256 exists for a lost file; the 372 blank
  record shells in `tool/plre_test_shells_372.zip` have empty gold/attribute/
  text and are not data. Table 4 is a non-evidence pre-loss point estimate only.
- **Released at publication (not in this anonymous supplement):**
  VIGIL-Dataset (1,247 dockets, 8,934 documents, case-level annotations,
  splits, seeds; 400 human-reviewed + 847 pre-labels); the global treatment
  graph (1,812 nodes, 4,760 edges) and per-edge extraction records; the 600
  hand-labeled gold citation spans (treatment-edge reference; the retained
  record states annotation-team hand-labeling with disagreement adjudication,
  but no annotator count, guideline file or IAA statistic is recorded);
  annotation guidelines and defendant-frequency table; the P1 supersession
  testbed. These are not reconstructible from the 49-authority registry alone;
  only the primary-benchmark 49-authority subgraph (49 nodes, 12 edges) and
  the prospective 30-authority set are released, with no fabricated vertices or
  edges.
- **Withheld for licensing:** P2 citator cross-walk/seeds/raw agreement records
  and commercial citator content (product name omitted for licensing; aggregate
  statistics only in the paper); exact P2 reproduction needs an equivalent
  institutional subscription.

The underlying docket text stays under CourtListener/RECAP terms; our passage
texts are short holding summaries written for this benchmark, not verbatim quotations; annotations
and metadata are released under CC-BY-4.0 (paper Ethical Considerations).

## What the harness does

For each PLRE pair (product attribute, legal-risk theory, query date,
retrieved passages with a validity status), one LLM call produces a YES/NO label
and the passages it relies on. Conditions differ only in which passages the
model is shown and whether it sees validity labels:

| System | Passages shown | Validity labels shown |
|---|---|---|
| `vigil_full` | closed passages removed | yes |
| `gate_only` | closed passages removed | no (gate-only prompt) |
| `gate_only_matched` | closed passages removed | no (exact no-gate prompt) |
| `vigil_no_gate` | all | no |
| `date_filter` | decision date <= query date | no |
| `posthoc_filter` | all; if the answer cites a closed passage, closed passages are removed and the answer regenerated once | no |
| `b5` | all (self-refinement, fixed number of iterations) | no |

Stale citations are measured, not self-reported: a citation is stale when the
cited `doc_id` has `validity_status == "closed"` in the input data.
`compute_metrics.py` reports precision/recall/F1, pair- and citation-level stale
rates, and paired bootstrap 95% confidence intervals of differences, on all
pairs and on the subset without stale-authority distractors.
`error_analysis.py` lists pairs where the gate changed the outcome and the gated
system's errors, with an empty column for manual error-type labels.
`analyze_label_effect.py` uses the same predictions to compare `vigil_full` with
`gate_only` pair by pair -- both show identical passages, so their difference is
the prompt-level label display alone -- and writes the decomposition of the
gated false positives reported in the paper's appendix.
`analyze_mechanism.py` uses the same predictions and pair file for the
input-matched mechanism audit: how many closed authorities pre-date the query
(and so cannot be reached by a document-date filter), what the date filter
removes and whether any decision changes on those pairs, and, for every
contrast, how many changed decisions fall on pairs whose shown passages are
identical.
`multi_seed_summary.py` reads the predictions of more than one seed and prints
precision, recall, F1 and stale rates per seed together with their mean and
standard deviation, which is how the across-seed spread of §5.4 is computed.
`run_crossmodel.py` runs four conditions on other providers (Gemini via the
Generative Language API, Groq for open-weights models) and `analyze_crossmodel.py`
reproduces the cross-model tables from the saved predictions.
`analyze_matched_gate.py` compares `gate_only_matched` with `vigil_no_gate` and
`gate_only` (prompt-matched removal contrast).
`analyze_openweight_multiseed.py` reproduces the five-seed open-weight tables
from the Qwen2.5-7B-Instruct predictions (`outputs/openweight/qwen2.5-7b-instruct/`):
per-seed and mean P/R/F1 and stale rates, the paired contrasts with exact
McNemar and pooled paired-bootstrap CIs, the 80-pair non-distractor subset, and
agreement with the published seed-0 runs.
`analyze_error_anatomy.py` reports the error anatomy of the same predictions:
the distribution of the 21 closed passages (pairs, archetypes, ranks, query
dates, gold labels), the confusion counts and stale/unseen citations per model
and condition, the label-display false-positive decomposition for GPT-4o and
Gemini (weak-label and open-only strata), and cross-family consensus on the 64
pairs shared by the four seed-0 `vigil_full` runs.
`audit_courtlistener.py` queries the CourtListener REST API v4 with
`COURTLISTENER_TOKEN` for the 49-authority registry and writes
`courtlistener_audit.{csv,md,json}`; it is the only script that needs network
access beyond the LLM calls, and its saved output is included here.
`verify_courtlistener_primary.py` validates the manual primary-record check of
the five closed decisions (`courtlistener_primary_verification.json`) against
the registry and the API audit and renders its markdown report; it needs no
network access.
`analyze_inference.py` recomputes the exact McNemar tests, Clopper-Pearson
odds-ratio CIs, stratified pooled tests and paired-bootstrap CIs of the
mechanism contrasts, the 25 full runs, and the per-archetype error
decomposition from the same predictions (`inference_summary.{md,csv}`).
`analyze_generalization.py` recomputes the per-archetype P/R/F1 of every
condition, the leave-one-archetype-out (LOAO) ranges of the pooled contrasts,
the LOAO transfer of the condition-selection decision, the dispute-level
checks (27 disputes: cluster bootstrap, sign-flip test, leave-one-dispute-out
range, dispute-balanced F1, dispute-blocked selection), and the top-3
defendant sensitivity (Google, Meta Platforms, Anthropic; 44 pairs attributed
from the focal case captions of the registry) -- `generalization_summary.{md,csv}`.
`analyze_weighting_paths.py` applies Eq. (1) deterministically to the released
retrieval scores and validity statuses (indicator vs. `w(.)` reach), locates
every stale citation of the 25 full runs (condition, pair, entry rank, outcome),
and measures the label-display proxy on the pairs where `w(.)` changes the
ranking -- `weighting_paths_summary.{md,csv}`.
`analyze_loao_instability.py` reports the selection margin and held-out loss of
every leave-one-archetype-out fold, the per-archetype confusion and the
pair-level flips of Gemini 3.5 Flash-Lite seed 1, and the fold summary of the
other replications -- `loao_instability_summary.{md,csv}`.
`analyze_defendant_complexity.py` compares the 44 top-3 defendant pairs with the
other 56 on the available complexity proxies, decomposes the label shift by
defendant group, gold label and weakened-label presence, runs a stratified
permutation test, and attributes the shift to the displayed narrowed labels --
`defendant_complexity_summary.{md,csv}`.
`analyze_validity_algebra.py` transcribes the closing/weakening edges of the
49-authority registry from its treatment notes and evaluates the grounded
(non-monotonic) validity recursion at the 26 query dates of the 100-pair set
(depth-1 fragment, 0 reinstatement chains, 1/21 premature closure, 11
post-query passages) -- `validity_algebra_summary.{md,csv}`.
`analyze_channel_decomposition.py` computes the exact telescoping identity
`Full - none = (matched - none) + (gate only - matched) + (Full - gate only)`
(evidence, instruction and cue channels) per four-condition replication with
paired-bootstrap CIs and exact McNemar tests --
`channel_decomposition_summary.{md,csv}`.
`analyze_support_gate.py` applies the exploratory post hoc safeguard (Eq. 5: a YES whose
non-empty cited support contains no open authority is abstained to NO)
retrospectively and in-sample on the 66 stored runs: 258 changes in 15 pairs, all on gold-NO
pairs, 0 gold-YES; F1 rises wherever it fires -- `support_gate_summary.{md,csv}`.
`analyze_prospective_gate.py` applies the frozen rule once to the pre-registered
single-look prospective run (`outputs/prospective/qwen2.5-7b-instruct-prospective/`,
new frozen 100-pair/28-dispute set `data/prospective/plre_prospective_candidates.jsonl`,
Qwen2.5-7B-Instruct 4-bit, seed 0): mean dF1 -0.0943 (dispute-cluster 95% CI of
mean dF1 [-0.2136, -0.0124], F1 recomputed per resample; descriptive mean
dAccuracy -0.0125, cluster 95% CI [-0.0750, +0.0463]; exact sign-flip p = 0.875,
D = 4), gold-YES false abstention
43/168 = 25.60%, calibration-split gold-YES flips 9, all four acceptance criteria
fail (`acceptance_met = false`, a failed replication) -- `prospective_gate_summary.{md,json}`.
`build_prospective_candidates.py`, `validate_prospective_candidates.py` and
`verify_prospective_courtlistener.py` build/validate the frozen prospective set and
re-verify its 30 authorities against the CourtListener API.
`run_extracted_status_stage_a_openweight.py`, `derive_extracted_status.py` and
`analyze_extracted_status_openweight.py` are the open-weight extracted-status
end-to-end run (Appendix L.17; $0 protocol `extracted_status_protocol_openweight.md`,
Qwen2.5-7B-Instruct 4-bit on free Kaggle T4 x2, no paid API): Stage A re-extracts
1,170 ordered authority pairs from four non-oracle registry fields (11 parse failures,
251 predicted negative edges, passage status accuracy 0.346 [0.289, 0.407]; degenerate
extraction, H3 < 0.50), derives `data/plre_test_100.extracted_status.jsonl`, and Stage B
predicts on that file (`outputs/extracted_status/openweight/`; Qwen gate_only_matched /
gate_only / vigil_full seeds 0-1; Mistral gate_only_matched / vigil_full seeds 0-1):
E1 matched gate vs no gate dF1 -0.0616 (dispute-cluster 95% CI [-0.1077, -0.0230],
TOST p = 0.192 at +/-0.08, negative effect), H2 passes (seed 0 -0.0702, upper 95%
-0.0192 <= 0), Mistral matched dF1 -0.0056 [-0.0515, +0.0373]
-- `outputs/extracted_status/openweight/extracted_status_summary.{md,csv,json}`.
Open-weight (non-commercial) results only; the initial registered GPT-4o/Gemini paid
path was not executed (provider authentication blocked, no spend; `DEVIATIONS.md`).
`analyze_dispute_clustered.py` computes dispute-clustered inference (pair
bootstrap vs. dispute-cluster bootstrap, dispute-level sign-flip tests, design
effects) for the open-weight five-seed contrasts and for stale citations, and a
conditional McNemar power / minimum detectable effect (MDE) analysis for the
100-pair / 30-positive / 27-dispute design -- `dispute_clustered_summary.{md,csv}`.
`analyze_support_gate_cv.py` re-evaluates the frozen support gate on held-out
folds of the stored runs (leave-one-archetype-out, leave-one-dispute-out,
corrected dispute-cluster bootstrap and 2-fold checks) and quantifies gold-YES
weakened-authority risk (single-open-support exposure, a counterfactual and the
break-even number of gold-YES losses) -- `support_gate_cv_summary.{md,csv}`.
`analyze_support_gate_sensitivity.py` runs a support-gate policy/threshold
sweep, the abstention-risk (calibration) curve by number of cited open
authorities, leave-one-dispute-out / leave-one-authority-out stability and a
single-authority weakening sweep (32 open authorities), and verifies the frozen
rule/protocol SHA-256 hashes and illustrative prospective-design power --
`support_gate_sensitivity_summary.{md,csv}`, `data/support_gate_frozen_rule.json`.
`analyze_baselines_primary.py` audits deterministic retrieval-stage comparators
on the 100-pair set (exact-date filter, BM25 top-k, recency-decay lambda and
threshold sweeps, citation-only via the public CourtListener citation graph,
oracle validity interval): stale-authority elimination, open-authority false
drops and LLM calls/pair, with the stored-prediction accuracy/cost table kept
separate (no accuracy claim for selectors not run through the harness) --
`baselines_primary_summary.{md,csv}`.
`audit_artifact_availability.py` writes `MANIFEST_SHA256.csv` and
`ARTIFACT_AVAILABILITY.md`, the checksum list and availability audit of every
repository and supplement artifact.
`export_label_review.py` (optional, needs `openpyxl`) rebuilds the review
workbook from the pair files.

This is a controlled single-call re-run. It is not the full multi-step system
described in the paper, and numbers produced here must not be compared with the
paper's main tables as if they came from the same system. The 100-pair set is a
separate replacement for the lost 372-pair held-out file, not a subset of it;
the labels are author-reviewed (single author), not independently annotated.
The two seeds vary decoding (temperature 0.2 with a seed argument and a
different exemplar order) only; their spread is not a confidence interval and
does not cover label, harness, or subset variation.

## Layout

```
MANIFEST_SHA256.csv       SHA-256 of every committed file and every outputs/ file,
                          plus the 9 withheld/lost items (empty checksum)
ARTIFACT_AVAILABILITY.md  availability audit in prose (same partition, withheld
                          schema/counts, test status, what is reproducible now)
DATA_AND_GRAPH_CARD.md    anonymous data and authority-graph card (all released
                          stats computed from the committed files)
reproduce_vigil.py        one-command reproduction: --mode full (with outputs/)
                          or --mode bare (bare clone, no outputs/)
scripts/   run_plre_infer.py  run_b5_plre.py  compute_metrics.py
           multi_seed_summary.py  error_analysis.py  analyze_label_effect.py
           analyze_mechanism.py  analyze_matched_gate.py  analyze_crossmodel.py
           analyze_openweight_multiseed.py  run_openweight_eval.py
           analyze_error_anatomy.py  analyze_inference.py  analyze_generalization.py
           analyze_weighting_paths.py  analyze_loao_instability.py
           analyze_defendant_complexity.py  analyze_validity_algebra.py
           analyze_channel_decomposition.py  analyze_support_gate.py
           analyze_dispute_clustered.py  analyze_support_gate_cv.py
           analyze_temporal_controls.py  audit_artifact_availability.py
           analyze_baselines_primary.py  analyze_support_gate_sensitivity.py
           analyze_equivalence_tost.py  analyze_gate_error_propagation.py
           analyze_primary_label_sensitivity.py
           analyze_prospective_label_sensitivity.py
           analyze_prospective_gate.py  build_prospective_candidates.py
           validate_prospective_candidates.py  verify_prospective_courtlistener.py
           export_authority_graph.py  run_crossmodel.py  audit_courtlistener.py
           verify_courtlistener_primary.py  regex_gate_passages.py
           run_all.sh  config.py  llm_client.py  prompts.py
tests/     offline tests with a mock LLM (no API calls)
data/      plre_test_100.confirmed.jsonl (the 100 pairs to run),
           plre_test_100.jsonl (pre-review proposals, kept for audit),
           label_review_sheet.{csv,xlsx,md}, label_review_meta.json,
           authorities_2020_2025.csv (the 49 cited authorities),
           authority_graph_nodes.csv, authority_graph_edges.csv,
           authority_validity_intervals.csv, authority_query_states.csv,
           dispute_clusters.csv, archetype_summary.csv,
           support_gate_frozen_rule.json (frozen Eq. 5 rule and prospective
           protocol with SHA-256 hashes), prospective/ (the frozen 100-pair
           prospective set, authority registry, dispute clusters, freeze
           manifest, CourtListener verification and PROSPECTIVE_PROTOCOL.md),
           SCHEMA.md, FIELD_DICTIONARY.csv,
           file templates, and a three-pair example with fictional case names
(absent from this snapshot: outputs/ — the stored run of §5.4; 231 files,
           SHA-256 in MANIFEST_SHA256.csv; see SUPPLEMENTARY_CONTENTS.md)
blind_annotation/  the 50-pair blind annotation kit: annotator CSV, Claude-completed
           annotation CSV (LLM label-consistency check, not human annotation),
           score JSON/Markdown, and instructions (private key excluded)
human_eval_packet_100/  the frozen 100-pair blind adjudication packet (blank
           cases CSV/XLSX, empty response template, guidelines; private key
           excluded; SHA-256 matches Table 102 of the paper) and returns/ (the
           single non-author returned sheet and its score report)
```

## Running

```bash
pip install -r requirements.txt
python -m pytest -q tests            # offline checks, no API access needed
# derived summaries (deterministic, not in git): run these two first if absent from outputs/
python scripts/analyze_baselines_primary.py         # -> outputs/baselines_primary_summary.{md,csv}
python scripts/analyze_support_gate_sensitivity.py  # -> outputs/support_gate_sensitivity_summary.{md,csv}
python scripts/analyze_equivalence_tost.py           # -> outputs/equivalence_tost_summary.* (post hoc TOST)
python scripts/analyze_gate_error_propagation.py     # -> outputs/gate_error_propagation_summary.*
python scripts/analyze_prospective_label_sensitivity.py # -> outputs/prospective_label_sensitivity_summary.*
python scripts/analyze_primary_label_sensitivity.py     # -> outputs/primary_label_sensitivity_summary.*
python reproduce_vigil.py --mode full   # after restoring outputs/: verify manifest + all headline numbers (or --generate-derived)
python reproduce_vigil.py --mode bare   # bare clone: manifest committed rows + data checks

export OPENAI_API_KEY=...            # or the Azure variables read by scripts/llm_client.py
cd scripts
./run_all.sh ../data/plre_test_100.confirmed.jsonl   # the controlled re-run
```

The harness writes predictions to `outputs/` (absent in this snapshot). Running
it again overwrites any stored files there, so copy the directory first if you
want to keep them.
Exact versions used for the controlled re-run (Python 3.12.16 and the packages
in `requirements.txt` with their transitive dependencies) are pinned in
`requirements-lock.txt`.

Environment variables in `scripts/config.py` control the model name, the
temperatures, the seeds (`PLRE_SEEDS=0,1` for both), and the iteration or token
budget of `b5`.

## Published results

`outputs/` (not included in this snapshot; 231 files hashed in
`MANIFEST_SHA256.csv`) held the run reported in §5.2 and App. L, one file per
condition and seed, so the numbers can be checked without spending API budget.
The table lists the stored files:

| File | Content |
|---|---|
| `preds_{condition}_seed{0,1}.jsonl` | one row per pair: gold and predicted label, confidence, cited and shown document ids, token counts (B5 also keeps its per-iteration drafts) |
| `metrics_seed{0,1}.txt` | `compute_metrics.py` report at that seed: P/R/F1, stale rates, unknown citations, F1 over the seeds present, and paired bootstrap 95% intervals against `vigil_full` |
| `metrics_multiseed.txt` | `multi_seed_summary.py`: P/R/F1 and stale rates per seed, their mean and standard deviation, and the per-seed difference against `vigil_full` |
| `label_effect_seed{0,1}.md` / `.csv` | `analyze_label_effect.py`: the paired `vigil_full` vs `gate_only` confusion, the exact McNemar test, and the decomposition of the gated false positives |
| `mechanism_seed{0,1}.md`, `mechanism_summary.csv` | `analyze_mechanism.py`: validity status by decision date relative to the query date, what the date filter removes (and changes), the input-matched decomposition of every condition contrast, and the identical-call noise floor |
| `error_analysis_seed0.md` / `.csv` | `error_analysis.py`: pairs where the gate changed the decision, with an empty column for manual error-type labels |
| `matched_gate/gpt4o_matched_seed0_full.jsonl` | `gate_only_matched` (same no-gate prompt, closed passages dropped), seed 0, all 100 pairs |
| `matched_gate/gpt4o_matched_seed1_distractors20.jsonl` | `gate_only_matched`, seed 1, the 20 distractor pairs (partial rerun) |
| `matched_gate_summary.md` / `.csv` | `analyze_matched_gate.py`: prompt-matched removal contrast, identical-input split, McNemar, bootstrap CI |
| `crossmodel/preds_{model}_{condition}_seed{0,1}.jsonl` | `run_crossmodel.py`: Gemini 3.5 Flash-Lite (seeds 0,1, 100 pairs, four conditions), GPT-OSS-20B (39-pair subset), GPT-OSS-120B (64 pairs) and Qwen 3.8-27B (75 pairs), one condition each |
| `crossmodel/subset39.jsonl` | the 39-pair subset (20 distractor + 19 non-distractor) used for GPT-OSS-20B |
| `crossmodel_summary.md` / `.csv` | `analyze_crossmodel.py`: condition scores, paired contrasts and pairwise inter-model agreement |
| `openweight/qwen2.5-7b-instruct/preds_{condition}_seed{0..4}.jsonl` | `run_openweight_eval.py` on Kaggle GPU (Tesla T4, 4-bit NF4): Qwen2.5-7B-Instruct, four core conditions, seeds 0--4, 100 pairs each (2,000 calls) |
| `openweight/mistral-7b-instruct-v0.3/preds_{condition}_seed{0..4}.jsonl` | the same runner on a second family: Mistral-7B-Instruct-v0.3, four core conditions, seeds 0--4, 100 pairs each (2,000 calls) |
| `openweight/qwen2.5-7b-instruct/metrics_seed0.txt`, `metrics_multiseed.txt` | `compute_metrics.py` and `multi_seed_summary.py` reports of the open-weight run |
| `openweight/qwen2.5-7b-instruct/openweight_summary.md` / `.csv` | `analyze_openweight_multiseed.py`: per-seed scores, paired contrasts per seed and pooled over seeds, non-distractor subset, and agreement with GPT-4o / Gemini seed 0 |
| `openweight/mistral-7b-instruct-v0.3/openweight_summary.md` / `.csv` | the same for Mistral-7B-Instruct-v0.3 |
| `prospective/qwen2.5-7b-instruct-prospective/preds_{vigil_full,gate_only,gate_only_matched,vigil_no_gate}_seed0.jsonl` | pre-registered single-look prospective run (`run_openweight_eval.py`, Qwen2.5-7B-Instruct 4-bit NF4, seed 0) on the new frozen 100-pair set: four systems, 400 calls, 0 parse fallbacks |
| `prospective/qwen2.5-7b-instruct-prospective/prospective_gate_summary.md` / `.json` | `analyze_prospective_gate.py`: frozen support-gate single-look analysis (mean dF1, dispute-cluster CI, sign-flip p, gold-YES false abstention, per-system F1, the 81 flips, acceptance criteria) |
| `prospective/qwen2.5-7b-instruct-prospective/run_info.json`, `prospective_freeze_manifest.json` | run metadata (model, seed, 400 calls, 0 parse fallbacks) and the freeze manifest verified before scoring |
| `error_anatomy.md` / `.csv` | `analyze_error_anatomy.py`: closed-passage anatomy, per-run TP/FP/FN/TN and stale/unseen citations, label-display false-positive decomposition by stratum, and four-family consensus on the 64 shared pairs |
| `inference_summary.md` / `.csv` | `analyze_inference.py`: paired contrasts by model and seed, stratified pooled exact McNemar tests with odds-ratio CIs and paired-bootstrap CIs, per-archetype error decomposition, and the 25 full runs |
| `generalization_summary.md` / `.csv` | `analyze_generalization.py`: per-archetype P/R/F1 for all conditions, leave-one-archetype-out contrasts and condition-selection transfer, dispute composition, top-3 defendant exclusion/inclusion sensitivity, dispute-cluster bootstrap, dispute-level sign-flip p, leave-one-dispute-out ranges, dispute-balanced F1 and dispute-blocked selection |
| `weighting_paths_summary.md` / `.csv` | `analyze_weighting_paths.py`: Eq. (1) reach on the released candidate lists (indicator vs. `w(.)`), every stale citation of the 25 full runs with its entry rank and outcome, label display inside/outside the 14 `w`-sensitive pairs, and the candidate paths of the pre-loss weighting effect |
| `loao_instability_summary.md` / `.csv` | `analyze_loao_instability.py`: fold-level selection margins and held-out losses of every replication, and the per-archetype confusion and pair-level flips of Gemini 3.5 Flash-Lite seed 1 |
| `defendant_complexity_summary.md` / `.csv` | `analyze_defendant_complexity.py`: covariate balance (top-3 vs. other, permutation p), label shift by defendant group and by gold x weakened-label strata, stratified permutation test, authority-level attribution, and per-dispute counts |
| `validity_algebra_summary.md` / `.csv` | `analyze_validity_algebra.py`: the 9 closing and 3 weakening edges of the registry with their quotes, grounded vs. interval closure at the 26 query dates, reinstatement exposure (partition by closer: 10/4/3/2/2 = 21; single-source simulation: 11/5/4/3/2, overlapping by the one premature instance), and the point-in-time audit of the 243 passage instances (1/21 premature closure, 11 post-query passages, 65/66 NO on `plre_00020`) |
| `channel_decomposition_summary.md` / `.csv` | `analyze_channel_decomposition.py`: condition F1 and the exact three-channel terms per replication, pooled contrasts with bootstrap CIs and exact McNemar p, and unweighted family means |
| `support_gate_summary.md` / `.csv` | `analyze_support_gate.py`: the support gate (validity-consistent abstention) on the 66 stored runs: flips per pair (15 pairs, 258 changes, all gold-NO), F1 before/after by family and condition, the per-run table, and the dispute-level checks |
| `support_gate_cv_summary.md` / `.csv` | `analyze_support_gate_cv.py`: retrospective leave-one-archetype-out and leave-one-dispute-out cross-validation of the frozen support gate, the corrected dispute-cluster bootstrap and 2-fold checks, and the gold-YES weakened-authority risk (single-open-support exposure, counterfactual, break-even) |
| `dispute_clustered_summary.md` / `.csv` | `analyze_dispute_clustered.py`: dispute-clustered inference for the open-weight five-seed contrasts and stale citations, and the conditional McNemar power / MDE analysis for 100 pairs / 30 positives / 27 disputes |
| `temporal_controls_summary.md` / `.csv` | `analyze_temporal_controls.py`: the document-date filter and the recency-decay reranker audited on the released candidate passages |
| `baselines_primary_summary.md` / `.csv` | `analyze_baselines_primary.py`: retrieval-stage comparator audit on the 100-pair set (exact-date filter, BM25 top-k, recency-decay lambda/threshold sweeps, citation-only, oracle validity interval) with stale-elimination, open false-drop and calls/pair, plus the stored accuracy/cost table |
| `support_gate_sensitivity_summary.md` / `.csv` | `analyze_support_gate_sensitivity.py`: support-gate threshold sweep, abstention-risk calibration curve, LODO/LOAO stability, single-authority weakening sweep, frozen rule/protocol hashes and prospective-design power |
| `equivalence_tost_summary.md` / `.csv` / `.json` | `analyze_equivalence_tost.py`: post hoc TOST on the dispute-cluster bootstrap at declared margins (10,000 resamples, seed 20261224), 90%/95% intervals, smallest supported margin and normal-approximation power |
| `gate_error_propagation_summary.md` / `.csv` / `.json` | `analyze_gate_error_propagation.py`: hypothetical status-error propagation to the 100-pair gate removal decision (instance-independent and closing-edge-clustered; 10,000 draws) and two extended deterministic comparators (BM25×recency hybrid, date-then-BM25) |
| `prospective_label_sensitivity_summary.md` / `.csv` / `.json` | `analyze_prospective_label_sensitivity.py`: post hoc label-uncertainty sensitivity of the prospective test (no label confirmed): single-label flips, exhaustive 2^12 helpful-subset enumeration and tipping points, most favourable relabeling, random label noise |
| `primary_label_sensitivity_summary.md` / `.csv` / `.json` | `analyze_primary_label_sensitivity.py`: post hoc label-flip sensitivity of the primary 100-pair contrasts (no label changed): single-label flips, the 29 reviewer-note relabelings, uniform label noise and minimal targeted flips |
| `closure_reach_sensitivity_summary.md` / `.csv` / `.json` | `analyze_closure_reach_sensitivity.py`: reach-only matched-prompt gate F1 under the literal Eq. (1) and broad appellate closure readings, composed from the stored predictions (literal .8571, broad .8696, CSL .8529; `plre_00020` bounded) |
| `authority_evidence_summary.md` / `.csv` | `export_authority_graph.py`: per-authority derived citation evidence across the 66 stored runs (citations, runs citing, gold-YES citations, stale citations, sole-open support counts) |
| `courtlistener_audit.csv` / `.md` / `.json` | `audit_courtlistener.py`: per-authority CourtListener resolution, date/court/docket match, and the citing-graph check for the closed authorities |
| `courtlistener_primary_verification.json` / `.md` | `verify_courtlistener_primary.py`: manual reading of the CourtListener opinion pages for the five closed decisions (closing record, relationship, quoted primary text, why the citation graph misses the edge); 4 of 5 closing events confirmed, the fifth a same-district conflict |

Regenerating them needs API access and the same model snapshot; the row order
of the prediction files follows the pair file.

## Data

`data/plre_test_100.confirmed.jsonl` is the 100-pair set with the author's
confirmed labels (`label_status: "confirmed"` on all 100 rows; 30 YES / 70 NO,
20 stale-authority distractors, five archetypes of 20 pairs each).
`data/plre_test_100.jsonl` preserves the pre-review proposed labels for audit.
`data/label_review_sheet.csv` records the review verdict and the author annotation notes.
The passage texts are short holding summaries written for this benchmark; case
names, courts, dockets, and decision dates are those of the real public
authorities listed in `data/authorities_2020_2025.csv`.
The released authority-graph exports (`data/authority_graph_nodes.csv`,
`authority_graph_edges.csv`, `authority_validity_intervals.csv`,
`authority_query_states.csv`, `dispute_clusters.csv`, `archetype_summary.csv`)
and `DATA_AND_GRAPH_CARD.md` are deterministic exports of these two files;
regenerate and verify them with `python scripts/export_authority_graph.py` /
`--check`. The full dataset, splits, seeds and the global 1,812-node graph are
released at publication, not in this archive; see the withheld boundary above.

`data/plre_test.example.jsonl` shows the format with three fictional pairs. It
is not evaluation data. The original 372-pair held-out set is not part of this
archive.

`data/closure_readings_audit.json` (committed; no `outputs/` needed) holds the
closure-reading ladder over the nine closing edges (edges 1/7/9, closed
instances 4/19/21 of 243 with Wilson 95% CIs, pairs 4/19/20, contested
5/21 = 23.8%) and the agreement diagnostics of the returned single non-author
annotation (PABAK 0.42, Gwet AC1 0.50, exact McNemar p = 1.00), recomputed by
`scripts/analyze_closure_readings_audit.py` and checked by `reproduce_vigil.py`
in both modes.

`data/gate_exposure_audit.json` (committed; no `outputs/` needed) quantifies how
much of the 100-pair benchmark a closing-edge gate can touch: exposed pairs by
reading (4 / 19 / 20 of 100; gold split 4-0 / 14-5 / 14-6), exposed dispute
clusters (1 / 4 / 5 of 27), identity of the 20 CSL-closed pairs with the 20
flagged stale-distractor pairs, closed-instance rank profile (20 of 21 rank-1),
Wilson and dispute-cluster bootstrap 95% intervals, and the exact two-sided
dispute-level sign-flip resolution floor 2^(1-D) (1.0 / 0.125 / 0.0625 at
D = 1 / 4 / 5). It is recomputed from the committed files by
`scripts/analyze_gate_exposure.py` and checked by `reproduce_vigil.py` in both
modes; no stored prediction is read.

`data/closure_edge_criticality.json` (committed; R6, no `outputs/` needed) adds
the closure-graph edge criticality and exposure-constrained F1 envelopes: all
9 closing edges target 9 distinct authorities with no redundant closing support
(5 closing sources, 0 active reinstatement chains); single-edge removal reduces
21 CSL-closed instances by 5/5/1/1/2/1/4/1/1; the four-rung ladder (literal,
supersedes+reverses, broad, CSL) closes 4/16/19/21 instances in 4/16/19/20
pairs; the conditional seed-0 F1 envelope is [0.8108, 0.9091] literal,
[0.6829, 1.0000] supersedes+reverses, [0.6329, 1.0000] broad, [0.6154, 1.0000]
CSL; released closed instances by query date sum to 21 over 11 of 26 dates
(dated 20), and CSL exposure is gold-balanced (6/20 vs 24/80, Fisher p=1.00).
`data/committed_statistics_audit.json` (committed; R6) adds Clopper-Pearson /
Jeffreys / Wilson intervals, dispute-cluster design effects (ICC 0.343 gold /
0.799 exposure; deff 1.90 / 3.10; effective n 52.6 / 32.3), the sign-flip
resolution table (alpha=0.05 needs D>=6), and a post hoc Holm/BH multiplicity
sensitivity for the five reported cluster-level sign-flip p-values (none
significant before or after correction). `data/claim_number_audit.json`
(committed; R6) records the 59 claim-number checks that compare the needles
built from these JSONs against the paper/appendix and supplementary docs;
`scripts/audit_claim_numbers.py`, `scripts/analyze_closure_edge_criticality.py`
and `scripts/analyze_committed_statistics.py` regenerate all three JSONs and
are checked by `reproduce_vigil.py` in both modes.

## Blind annotation kit, 5-seed and open-weight readiness

- `blind_annotation/blind_50_annotator.csv` is a 50-pair stratified blind
  annotation sample (10 pairs per archetype; 15 YES / 35 NO; 12 stale-authority
  distractors; 20 disputes) with blinded IDs `VGL-001`–`VGL-050`. It carries
  only the query date, product attribute, risk theory, candidate precedents
  (shuffled, relabelled `[P1]…`), and the validity question; it contains no gold
  label, author rationale, validity status, treatment note, archetype, dispute
  id, pair id, rank/score, or model prediction. The private key mapping is not
  in this zip; `scripts/blind_annotation_kit.py export` regenerates it
  deterministically from `data/plre_test_100.confirmed.jsonl` (seed 20261220),
  and `scripts/blind_annotation_kit.py score` computes Cohen's kappa (pair and
  dispute-cluster bootstrap CIs), per-archetype agreement, and dispute-level
  statistics from a filled CSV.
- `blind_annotation/blind_50_annotator_labeled.csv` is the completed file: it was
  filled by Claude (an LLM) on 2026-12-20 from the blinded CSV alone (16 YES /
  34 NO; 29 High / 19 Medium / 2 Low confidence) and is a model
  label-consistency check against the author-confirmed labels, not human
  annotation and not human inter-annotator agreement. `blind_50_score.json` and
  `blind_50_score.md` are its score against the private key: accuracy 0.980
  (49/50; pair bootstrap 95% CI [0.940, 1.000]), Cohen's kappa 0.953 (pair
  bootstrap 95% CI [0.841, 1.000]; dispute-cluster bootstrap [0.840, 1.000]),
  confusion TP 15, FP 1, FN 0, TN 34, YES P/R/F1 0.938/1.000/0.968,
  per-archetype kappa 1.000 in four archetypes and 0.783 (0.900 accuracy) in
  deployment/product liability, 19/20 disputes all-correct, majority agreement
  20/20, exact two-sided dispute-level sign test p = 1.907e-06. The file was
  filled by an LLM, so this is a model label-consistency check on 50 of the 100
  pairs, not human annotation and not independent multi-annotator adjudication.
- `human_eval_packet_100/` is the frozen 100-pair blind adjudication packet
  (`VGL-001`–`VGL-100`; blank cases CSV/XLSX, empty response template,
  guidelines; seed 20261222). It contains no gold labels and no key; the
  SHA-256 digests of the four files match Table 102 of the paper and are checked
  by `reproduce_vigil.py` and `tests/test_human_eval_protocol.py`. One non-author
  response was returned on 2026-12-28 and is committed as received under
  `human_eval_packet_100/returns/` (`human_100_annotator_responses.csv`,
  `human_100_score.json`/`.md`, `human_100_summary.csv`, `README.md`) with the
  score report in `outputs/human_100_score.{json,md}` and
  `outputs/human_100_summary.csv`; `scripts/score_human_100.py` scores it against
  the key regenerated deterministically from the committed confirmed file:
  accuracy 0.710 (71/100; TP 15, FP 14, FN 15, TN 56), Cohen's κ 0.3029 (pair
  bootstrap 95% CI [0.099, 0.497]), High 23/24 vs. Medium 48/76, notes empty
  on all 100 rows. This is one rater (no multi-annotator IAA); the
  pre-registered multi-annotator adjudication is still pending and no second
  response is invented. The same script compares the stored GPT-4o conditions
  on the same 100 pairs (accuracy vs. gold 0.84–0.94; agreement with the
  annotator 57–65/100). `human_eval_packet_100/returns/
  human_100_disagreement_audit_29.csv` is the post hoc audit of the 29
  disagreement rows: 29/29 rationales describe an off-item fact pattern, 1/29
  names an authority from its own row, 26/29 use rule-of-thumb phrasing; the
  50-pair and 100-pair returns agree on 38/50 shared items (κ = 0.449).
- `human_eval_packet_v2/` is the v2 structured response kit for the pending
  multi-annotator collection (`annotator_GUIDELINES_v2.md`: four-step
  procedure, structured columns, calibration examples, independence pledge,
  published QA auto-flag gate; `vigil_100_response_template_v2.csv`: blank
  template for the same 100 blind cases; `annotator_invitation_v2.md`).
  `scripts/score_human_100_v2.py` performs the QA flags and scoring.
- `data/osv_mini_benchmark/` is the 60-pair public reproducibility
  mini-benchmark from OSV/GitHub Advisory records (CC BY 4.0; author labels;
  security domain; snapshot SHA-256, license notice and criterion summary).
  `scripts/build_osv_mini_benchmark.py` and
  `scripts/evaluate_osv_mini_benchmark.py` rebuild and evaluate it offline.
- `scripts/run_openweight_eval.py` + `requirements-openweight.txt` run the same
  single-call harness with a local open-weight model (default
  `Qwen/Qwen2.5-7B-Instruct`; `meta-llama/Llama-3.3-70B-Instruct` with
  `--load-in-4bit` on a 40 GB GPU) on five seeds (`--seeds 0,1,2,3,4`) in the
  same prediction schema, so `multi_seed_summary.py` and `compute_metrics.py`
  read the files unchanged. `config.py` defaults `PLRE_SEEDS` to `0,1,2,3,4`,
  and `run_all.sh` writes the across-seed summary for those seeds. The published
  GPT-4o results cover seeds 0 and 1; GPT-4o seeds 2–4 were not executed. The
  open-weight Qwen2.5-7B-Instruct run was executed on a Kaggle GPU (Tesla T4,
  4-bit NF4) for seeds 0–4 and all four core conditions (2,000 calls; App. L.15,
  `outputs/openweight/qwen2.5-7b-instruct/`): F1 0.797 ± 0.021 (VIGIL Full),
  0.866 ± 0.007 (gate only), 0.871 ± 0.012 (matched), 0.868 ± 0.018 (no gate);
  matched removal fixes 11 and breaks 10 (pooled McNemar p = 1.0, 0 of 400
  identical-input pair-seed observations change) and removes all stale citations
  (45 of 773 ungated); label display shifts the model toward NO (0 against 37,
  ΔF1 −0.069). `notebooks/plre_openweight_5seed_kaggle.ipynb` is the notebook
  used for the run.
  `scripts/run_openweight_eval.py --mock` is an offline plumbing check only (its
  records are marked `"mock": true` and are never paper results).

### R28 correction
Run the offline `scripts/audit_closure_semantics.py` to derive the date-eligible reference-relative passage and unique authority/date closure-error tables and check all 16,384 four-node candidate-DAG comparisons. P2 reported relation/action ratios are not state FNR/FPR; all injections using those ratios are hypothetical. The historic prediction files and report hashes remain as originally stored. The full expert adjudication of primary and prospective sets remains pending.
