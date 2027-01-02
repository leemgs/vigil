<p align="center">
  <img src="assets/vigil-logo.png" alt="VIGIL logo" width="900">
</p>

# VIGIL

Code, data and paper sources for *Supersession Is Not a Date: An Oracle-Status
Audit of Validity-Interval Gating for Product–Litigation Risk
Entailment* (current submission target: **IJCAI 2027**; sources in [paper/](paper/)).

The target changed to IJCAI on 2026-12-29. See
[venue status](paper/VENUE.md) for the current preparation status. The IJCAI 2027
submission PDF is now built: `paper/main.pdf` is 9 pages (≤7 pages of body, then
Ethical Statement, Use of AI and 30 references on the remaining pages), US
Letter, two-column, anonymous, no broken references
(SHA-256 `4bd3d269174dcc10be133a93e407751505e9be8cf6a08203878b3795daf75001`);
the supplementary appendixes `paper/appendix_slim.pdf` (27 pp., the kept
appendices) and `paper/appendix_moved/appendix_moved.pdf` (36 pp., the moved
appendices) are rebuilt as well. This target change does not establish submission or withdrawal
on any conference portal.

VIGIL (Validity-Interval Gating in Litigation) implements **Product–Litigation
Risk Entailment (PLRE)**: whether a product's attributes entail a legal-risk
theory under the authority operative at a query date. In law a close precedent
may already be narrowed or overruled by a later opinion that need not resemble
it, so semantically close documents are not interchangeable evidence. VIGIL
extracts treatment edges from later opinions into relational validity intervals
`[s_v, e_v(t))` and gates retrieval at query time (Eq. 1). VIGIL is decision
support, not legal advice.

## What the paper shows

**R28 correction (offline).** Reference-relative dated closure error is 83/232 passages (FN 4/20; FP 79/212), or 62/154 distinct authority/date states (FN 2/13; FP 60/141). P2 relation/action proportions cannot identify these rates. The full candidate-cone bound checks 16,384 four-node DAG state comparisons; a two-node spurious-edge counterexample refutes the old true-edge-only proof. Re-run `python scripts/audit_closure_semantics.py` in the experiment directory. No human or model labels changed; the 2–3-expert blind primary/prospective adjudication remains pending.

- **Contribution: relational formalization, strict counterfactual audit, negative result.** The primary contribution is the relational, non-monotonic validity-interval formalization plus a strict counterfactual (prompt-matched) audit of removal versus prompt wording. On the reproducible 100-pair primary benchmark (30 positives, 27 dispute clusters, two GPT-4o seeds; author-confirmed labels 100/100, not independent adjudication; one single non-author return on the 100-pair packet — 71/100, κ 0.303, one rater, no IAA; the 50-pair kit was filled by Claude (an LLM) as a label-consistency check, not human annotation) the result is **null for F1**: VIGIL Full 0.806 is descriptively below no gate 0.857 (point estimate; pair p = 0.302, dispute sign-flip p = 0.375, D = 5); matched removal gives 0.853 vs. 0.857 (1 corrected, 1 broken; pooled over four replications 3 corrected vs. 6 broken; pair p = 0.51, dispute sign-flip p = 0.688), and the apparent gate-only gain (0.896) is prompt wording (prompt-only contrast: 1 fixed / 4 broken, p = 1.00). Dispute-level tests are non-significant (announced prompt p = 0.055, D = 8; GPT-4o label display p = 0.094, D = 7); 80% power requires 9–18 points at the dispute level (MDE). This is a controlled feasibility audit, not a population estimate or a performance claim. The pre-loss 372-pair figures (Table 4) are a non-evidence historical record only; the file and predictions were lost on a failed disk and no claim rests on them.
- **Supersession is not a date (Observation 1; Proposition 1).** An authority's
  interval ends at a later document that vacates, overrules or supersedes it, so
  the closing event is not a property of the authority; no document-local filter
  (date, recency, version) can implement it. All 21 closed passages pre-date
  their query, so a date filter removes none of them; binary closure error equals the prevalence-weighted sum of
  conditional state misses and false closures (Proposition 2).
- **Validity is non-monotonic (Observation 2; Proposition 3, Appendix M).**
  Grounded validity is defined by well-founded recursion over the dated
  treatment graph: a closing decision can itself be closed, so a precedent can
  be closed on one interval and operative again later. The interval gate is the
  exact depth-1 fragment; the reinstatement error is bounded by
  `min(1, Σ ε_e) over the full candidate dependency cone including absent edges`. Registry audit: 9 closing edges from 5 sources and 3
  weakening edges; 0 reinstatement chains at the 26 query dates; grounded =
  interval on all 243 passage instances; 1/21 closed instances is a premature
  closure; 11 post-query passages. Observation 2 is therefore analytic only
  (0 real chains; a 32-scenario simulation): the 21 closed instances
  partition by closer as Oracle 10, Andersen 4, Gonzalez 3, Fox News 2,
  Intercept 2 (sum 21), while the single-source simulation reinstates
  11/5/4/3/2 (Oracle/Andersen/Gonzalez/Fox/Intercept; each adds the one
  premature instance already open at the dated baseline, so the counts
  overlap and sum to 25).
- **Gate-only advantage does not survive the matched prompt (Observation 3; Corollary 1).** On the primary
  100-pair prompt-matched benchmark (author-reviewed, 30 YES / 70 NO, 20
  stale-authority distractors, five archetypes, seeds 0 and 1; hosted
  `gpt-4o-2024-08-06` snapshot), the apparent gate-only gain (0.902 vs. 0.851)
  is prompt wording: with the same no-gate prompt and the same passages
  dropped, F1 is 0.853 vs. 0.857 (1 corrected, 1 broken; pooled over four
  replications 3 vs. 6, pair p = 0.51, dispute sign-flip p = 0.688, against
  16 vs. 3 for the announced prompt, pair p = 0.004, dispute p = 0.055 — not
  significant at the dispute level). Gate conditions remove passages marked
  closed in the released 49-authority registry (an oracle validity interval;
  extraction error is separate, Table 1). Validity labels on identical passages
  act as an affirmation cue (GPT-4o 16 YES-shifts against 3, pair p = 0.004;
  cluster CI [−0.168, −0.054]; no consistent penalty on Gemini 3.5 Flash-Lite; at the dispute level, label display p = 0.094, not significant);
  at the oracle, removal and prompt framing are not separable on 100 pairs, so the gate is an oracle-status reference, not an F1 bound; a gate acts on the evidence set before scoring, a label describes it.
- **Exploratory post hoc support gate, and its pre-registered prospective test (failed replication) (Eq. 5, Appendices N, R, S).** A YES whose non-empty cited support
  contains no open authority is abstained to NO. Applied as an exploratory post hoc
  safeguard, retrospectively and in-sample to the 66 stored runs (Appendix S), it changes 258 answers, all on gold-NO
  pairs (0 gold-YES):
  GPT-4o seed 0 F1 rises from 0.806 to 0.841 (VIGIL Full), 0.896 to 0.938
  (gate only), 0.853 to 0.879 (matched) and 0.857 to 0.882 (no gate).
  Retrospective dispute-level checks: cluster-bootstrap mean ΔF1 +0.038
  [+0.001, +0.090]; dispute-blocked 2-fold held-out mean +0.040 (0 gold-YES
  flips, 200 splits); leave-one-dispute-out +0.015 to +0.042; leave-one-
  archetype-out +0.018 to +0.051; flip purity 258/258 (one-sided CP 95%
  lower 0.989). The gain is fragile to gold-YES losses (a median of 3 wrong
  gold-YES abstentions erases it; weakening the sole open authority of the
  three single-open gold-YES pairs gives mean ΔF1 −0.004). Its **pre-registered single-look
  open-weight test failed replication**: on a new frozen 100-pair, 28-dispute set
  (30 new authorities; 42 YES / 58 NO proposed labels; no closed stale distractor)
  with Qwen2.5-7B-Instruct (4-bit NF4, seed 0; 400 calls, 0 parse fallbacks), the
  frozen gate meets none of its four acceptance criteria — mean ΔF1 −0.0943
  (dispute-cluster bootstrap 95% CI of mean ΔF1 [−0.2136, −0.0124]; exact sign-flip p = 0.875,
  D = 4 informative disputes); gold-YES false abstention 43/168 = 25.60% (ceiling
  ≤2%; 9 calibration-split gold-YES flips, all in dp_perplexity_news where the
  model cited only the narrowed t_google_genai_2025); F1 falls in every system
  (vigil_full 0.7529→0.6486, gate_only 0.6923→0.6098, gate_only_matched and
  vigil_no_gate 0.6667→0.5714); all 81 flips are narrowed-only cited support.
  Single seed, one 7B 4-bit model, proposed labels: a negative prospective result
  (Table 82, Appendix S; `outputs/prospective/qwen2.5-7b-instruct-prospective/`).
  Label-uncertainty sensitivity (Appendix S, post hoc; no label confirmed): flipping any
  single proposed label recovers no criterion (mean ΔF1 range −0.1145 to −0.0737);
  helpful relabels of the 12 flipped gold-YES pairs need ≥5 / ≥11 / 3 pairs for
  ΔF1 > 0 / gold-YES FA ≤ 2% / zero calibration flips, and even the most favourable
  12-pair relabeling (ΔF1 +0.1511, FA 0/120) still fails the sign-flip criterion
  (p = 0.0625, D = 5); 10,000 random-noise draws at ε = 1/2/5% pass all necessary
  conditions 0.00000 of the time.
  Correction (2026-12-23): an earlier version of the analysis script reported the
  cluster-bootstrap CI of the mean per-pair change in correctness (Δaccuracy
  −0.0125, CI [−0.0750, +0.0463]) as the CI of mean ΔF1; the script now computes
  the pre-registered endpoint above (F1 recomputed in each dispute-cluster
  resample). Predictions and all other numbers are unchanged.
- **Dispute-clustered primary inference (Table 44 in Appendix K.9; §5.2).**
  Inference uses the 27 dispute clusters as the primary unit (cluster bootstrap
  95% CI, dispute sign-flip p, DEFF, top-3 defendant exclusion/inclusion);
  pair-level exact McNemar p is descriptive only. The announced prompt
  (cluster [+0.017, +0.093], sign-flip p = 0.055, D = 8, DEFF 0.99) and the
  GPT-4o label display (cluster [−0.168, −0.054], p = 0.094, D = 7, DEFF 1.15)
  are not significant at the dispute level; removal is balanced (cluster
  [−0.044, +0.009], p = 0.688; excluding the top-3 defendant pairs keeps every
  direction).
- **Post hoc equivalence (TOST) at declared margins (Appendix K.9, Table 47).**
  No margin was pre-registered (no confirmatory equivalence claim). On the same
  dispute-cluster bootstrap (10,000 resamples): matched removal is inside a
  ±5-point equivalence band (TOST p = 0.0086; smallest supported margin 3.8),
  the announced prompt only within ±10 (p = 0.0098; smallest 8.5), the GPT-4o
  label display needs ±16.1 and Full vs. no gate ±9.2; approximate TOST power
  at ±5/±10 is 0.97/1.00, 0.67/1.00, 0.001/0.90 and 0.62/1.00.
- **Label-flip sensitivity of the primary 100-pair results (Appendix L.10; §5.2).**
  Post hoc and offline; no label is changed, confirmed or invented. Flipping
  each of the 100 confirmed labels in turn leaves the matched-removal null
  intact in 99/100 cases (the single exception, the stale-distractor YES pair
  plre_00021, makes it significantly negative) and flipping all 29 noted pairs
  keeps it (+0.005 [−0.014, +0.026]). The three cluster-CI exclusions are
  conditional on the single-author label set: random single-label flips change the
  CI status in 6/100 (announced prompt), 0/100 (label display) and 5/100
  (Full vs. no gate) cases, 1–2 targeted pair flips remove each exclusion, and
  relabeling the 29 noted pairs removes all three; uniform label-noise breakpoints
  are 10% (announced prompt) and 20% (label display, Full vs. no gate).
- **Retrieval-stage comparator audit (Appendix Q; §5.2).** A deterministic,
  model-free audit on the 100-pair candidate passages: the oracle validity
  interval clears 21/21 closed instances with 0 open false drops; the
  exact-date filter clears 0/21 and drops 11 open post-query passages; BM25
  top-k clears 10/21 but drops 29 open passages; recency-decay (λ=1) clears
  17/21 but drops open authorities in 13 pairs; citation-only (public
  CourtListener citation graph, 1 of 5 closing decisions) clears 10/21 with no
  false drop. Accuracy is claimed only for stored conditions: gate only and B5
  tie at seed-0 F1 0.896, gate only at 1 vs. 3 calls/pair (1× vs. 3×) with
  0.0% vs. 1.4% stale citations. Extended comparators (BM25×recency hybrid at
  λ ∈ [0.25, 2]: at most 13/21 cleared and 23/179 open dropped; date-then-BM25:
  10/21 cleared and 38/179 dropped) do not close the gap either. Hypothetical status-error
  propagation to the 100-pair gate (20.4% missed, 4.5% false actions):
  expected 16.7/21 closed cleared and 8.0/179 open dropped, chance of reproducing
  the oracle decision 2.3×10⁻⁶ (closing-edge-clustered P(all cleared) 12.9%);
  the oracle is a validity reference, not an F1 bound or an achievable operating point.
- **Support-gate sensitivity and calibration (Appendix R).** A policy/threshold
  sweep over the 66 stored runs: the +0.038 gain lives entirely on zero-open
  cited support; requiring two or more open cited authorities gives mean ΔF1
  −0.293 (61/61 runs negative), and abstention precision falls from 1.000 at
  o=0 to 0.385 at o=1 (the single-open risk zone). Leave-one-dispute-out +0.015
  to +0.042; leave-one-authority-out (pair exclusion) +0.014 to +0.044; single
  authority weakening of t_bartz_2025 alone turns mean ΔF1 negative (−0.005).
  The frozen rule (VIGIL-SUPPORT-GATE-v1, canonical JSON SHA-256
  `4953d2040070d7776dd4a1d0a4796ae16e2c83317f6397dadde10dfe35efe582`) and a
  pre-registered prospective protocol (`d19641de…578e4130`) are frozen in
  `data/support_gate_frozen_rule.json`; the single pre-registered look
  (Qwen2.5-7B-Instruct 4-bit, seed 0) was executed on the new frozen 100-pair set
  and failed all four acceptance criteria (Appendix S; `data/prospective/`,
  `outputs/prospective/qwen2.5-7b-instruct-prospective/`).
- **Exact three-channel decomposition (Appendix N).** `Full − none = (matched −
  none) + (gate only − matched) + (Full − gate only)` separates the removal,
  announcement and label-display channels. Pooled over 13 full four-condition
  replications (1,300 pair-replications): removal ΔF1 +0.006 [−0.008, +0.020] (p = 0.50),
  announcement −0.021 [−0.038, −0.003], label display +0.001 [−0.019, +0.020];
  the four-family equal-weight mean is removal −0.002, announcement +0.014,
  label display −0.023, total −0.010; both channels reverse sign by family
  (announcement positive on GPT-4o/Gemini, negative on Qwen/Mistral; label
  display toward YES on GPT-4o, null on Gemini, toward NO on Qwen/Mistral).
- **Model families and open-weight replication (Appendices K.4, K.14).** GPT-4o,
  Gemini 3.5 Flash-Lite, GPT-OSS-20B/120B and Qwen 3.8-27B agree on 81–94% of
  decisions. A five-seed Qwen2.5-7B-Instruct run (4-bit NF4 on a Tesla T4, four
  conditions × seeds 0–4 × 100 pairs = 2,000 calls) gives F1 0.797 ± 0.021
  (VIGIL Full), 0.866 ± 0.007 (gate only), 0.871 ± 0.012 (matched) and
  0.868 ± 0.018 (no gate); 45 of 773 ungated citations are stale vs. 0 gated;
  matched removal corrects 11 and breaks 10 (p = 1.00; 0 of 400 identical-input
  pair-seed observations change); label display shifts 37 decisions toward NO
  (ΔF1 −0.069), opposite to GPT-4o. A second open-weight family,
  Mistral-7B-Instruct-v0.3 (5 seeds, 2,000 calls), gives F1 0.596 (Full),
  0.552 (gate only), 0.616 (matched) and 0.597 (no gate); 55 of 583 ungated
  citations are stale vs. 0 gated; matched removal +0.018, announced prompt
  −0.045, label display +0.043 (3 toward YES vs. 58 toward NO).
- **Registry time consistency and temporal controls (Appendices M, N).**
  49-authority registry: 9 closing edges/5 sources, 0 actual reinstatement
  chains (depth 1); a 2^5 subset simulation reinstates 2–21 of 21 instances in
  every non-empty scenario and 21/21 with all five sources closed. Dated
  closure leaves 20/21 closed instances and lowers stored stale citations from
  108 to 95 of 7,739 (16 to 15 runs). Stored date filter F1 0.870; a
  recency-decay reranker (λ=1) clears 16/20 closed passages, drops an open
  authority in 13/100 pairs and matches the gate in 87/100 pairs.
- **Treatment extraction (Appendix B).** The temporal precedent graph has 1,812
  nodes and 4,760 edges; negative-treatment micro-F1 is 0.80 on 600 gold spans
  and 0.81 against a citator (400 edges); errors are asymmetric (missed negative
  actions 20.4% vs. action-changing false actions 4.5%; material Narrows is
  weakest, F1 0.75).
- **LLM label-consistency check and CourtListener audit (Appendices K.13, L).**
  The committed 50-pair blind-kit file was filled by Claude (an LLM) on
  2026-12-20 from the blinded CSV alone, at accuracy 0.980 (49/50; 95% CI
  0.940–1.000) and Cohen's κ 0.953 against the author-confirmed labels; this
  is a model label-consistency check, not human annotation and not independent
  adjudication. CourtListener resolves 39/49 authorities;
  its citation graph holds 1 of 5 closing edges while the primary opinions
  confirm 4 of 5.
- **Frozen independent 100-pair human-adjudication protocol (Appendix P).** A
  full 100-pair, two-to-three-annotator blind packet (`VGL-001`–`VGL-100`;
  30 YES / 70 NO, 20 per archetype, 27 disputes, 20 stale distractors; seed
  20261222, empty response columns, SHA-256 checksums in Table 75) is prepared,
  frozen and released as the four blank blind files under
  `experiments/plre_reexperiment/human_eval_packet_100/` (bundled in the anonymous
  supplement; private key excluded). One non-author human response has been
  returned for the 100-pair packet (received 2026-12-28; raw sheet, score report
  and README committed under `experiments/plre_reexperiment/human_eval_packet_100/returns/`;
  scored as received by `scripts/score_human_100.py`): accuracy 0.710 (71/100;
  TP 15, FP 14, FN 15, TN 56), Cohen's κ 0.3029 (pair bootstrap 95% CI
  [0.099, 0.497]; dispute-cluster bootstrap [0.097, 0.495]), High 23/24
  (95.8%) vs. Medium 48/76 (63.2%; 28 of 29 errors are Medium, 1 High-confidence), per-archetype
  accuracy 0.650–0.800, stale-distractor pairs 13/20 vs. non-distractor 58/80,
  `annotator_notes` empty on all 100 rows, 57/76 Medium rationales a short
  rule-of-thumb phrase. One rater only: no multi-annotator IAA; the return
  arrived ~26 min after the kit was sent and the annotator's legal expertise is
  unverified. A post hoc audit of its 29 disagreement rows
  (`human_eval_packet_100/returns/human_100_disagreement_audit_29.csv`) finds
  29/29 rationales describe an off-item fact pattern (1/29 names its own
  authority, 32/71 agreeing rows; 26/29 rule-of-thumb phrasing, 32/71), but the disagreement-selected audit cannot identify label correctness,
  item difficulty or causal engagement; the 50-pair and 100-pair returns agree on 38/50 shared items
  (κ 0.449; 11 of 12 disagreements are 100-pair off-item rows). A v2 structured
  rubric and QA auto-flag gate (`human_eval_packet_v2/`,
  `scripts/score_human_100_v2.py`) are added for the pending collection.
  A 60-pair public OSV/GitHub Advisory mini-benchmark (author labels; security
  domain, `data/osv_mini_benchmark/`, Appendix R.2) reproduces the interval
  criterion: the date filter clears 0/20 withdrawn records and the interval
  gate 20/20. On the same 100 pairs the stored GPT-4o conditions score 0.84–0.94
  vs. gold (κ 0.664–0.865) and agree with this annotator on only 57–65 pairs
  (κ 0.094–0.236; exact McNemar p ≤ 0.066). The author-confirmed labels and
  the 50-pair LLM (Claude) label-consistency check (not human annotation) are
  not counted as independent multi-annotator adjudication; the 2–3-annotator
  adjudication remains pending. The
  deterministic export check, leak-free schema/return validators and the
  analytical precision/power numbers quoted in Appendix P (Table 74) are in
  `scripts/human_eval_protocol.py`, with tests in
  `tests/test_human_eval_protocol.py`.
- **External baselines, noisy-extraction phase boundary, and prospective failure mechanism (Appendices E, U, W, X).** On the reproducible 100-pair set no training-free external baseline exceeds F1 0.533 (date-window BM25 3y/5y; TF-IDF cosine 0.333; BM25 0.500; recency decay 0.233; citation PageRank 0.400; rule stance 0.429; zero-shot pretrained NLI 0.400; BM25×oracle interval 0.500); a leave-one-dispute-out ridge stack reaches 0.529 without and 0.657 with oracle-validity features (paired exact McNemar vs VIGIL Full p = 0.16; not a claim against prior methods). An error-injected scenario using P2 relation/action ratios as hypothetical parameters (20.4% missed, 4.5% false; date error median 18 days; not an extracted-status LLM run) gives expected F1 0.854 at zero false-drop damage and 0.830 at the date filter's upper-bound damage δ = 0.238; the simulated matched removal gate does not overtake the date filter in the tested grid (max 0.857 < 0.870), crossing needs prompt-announcement strength α = 0.29–0.39 (stored α = 1). At the retrieval stage the illustrative point (sensitivity 0.796, false-closure rate 0.045) dominates date/BM25/hybrids, sits 1.4 sensitivity points below the recency-decay threshold (0.810), and date error adds only 0.23 of 21 instances. The reinstatement-boundary theorem (grounded differs from interval closure iff a two-hop active closing chain exists) is proved and verified on all 26 query dates and all 32 scenarios (0 counterexamples); the additive exposure formula r(S)=r0+Σ|D(u)| matches 32/32. The failed prospective support-gate test is traced to a status-semantics mismatch: all 81 flips cite only narrowed-but-supportive authorities (43 gold-YES / 38 gold-NO; purity 0.469 vs 1.000 in sample), relaxing to open-or-narrowed gives 0 flips (ΔF1 0), and a post hoc pair-level no-open guard gives +0.0169 with 0 gold-YES abstentions (D = 2); the pre-registered verdict is unchanged.
- **Extracted-status end-to-end run (open-weight, $0; Appendix L.16).** Pre-registered open-weight protocol (`extracted_status_protocol_openweight.md`; the initial registered paid GPT-4o/Gemini path was not executed after an OpenRouter management-key 401, zero spend) re-extracts treatment edges for all 1,170 ordered authority pairs from four non-oracle registry fields with Qwen2.5-7B-Instruct 4-bit (greedy), derives statuses by the frozen rule (`data/plre_test_100.extracted_status.jsonl`), and runs the classifier systems on that extracted-status file (Qwen gate_only_matched/gate_only/vigil_full seeds 0–1, 600 calls; Mistral-7B-Instruct-v0.3 gate_only_matched/vigil_full seeds 0–1, 400 calls). Stage A is a degenerate extraction (243-instance status accuracy 0.346 [0.289,0.407]; 251 predicted negative edges against 12 released gold edges; kind-consistent F1 0.076; closed recall 0.762 with 79 false closures), so Stage B is one observed failure operating point: E1 extracted gate_only_matched vs no gate (Qwen, seeds 0–1 pooled) ΔF1 = −0.0616, dispute-cluster 95% CI [−0.1077,−0.0230], TOST p = 0.192 at ±0.08 (negative effect; smallest supported margin 0.100); H2 passes (extracted − oracle matched, seed 0: −0.0702, one-sided 95% upper bound −0.0192 ≤ 0); Mistral replication matched ΔF1 = −0.0056 [−0.0515,+0.0373] (TOST p = 0.0017, equivalent within ±0.08). Spend $0.00 (920,271 input / 110,930 output tokens; 15,533 s on free Kaggle T4×2); open-weight (non-commercial) only, not GPT-4o and not Gemini.
- **Non-evidence: pre-loss historical reference (excluded from primary claims).** The
  pre-loss 372-pair run (F1 0.72 → 0.78; stale citations 12.7% → 4.1%) and
  predictions were lost to a disk failure and cannot be re-derived; Table 4
  reports the point estimates only as a non-evidence historical record and
  no claim rests on them. The reproducible 100-pair prompt-matched set is the primary benchmark.
- **Frozen blind kit (released, key excluded).** The 100-pair blind adjudication
  packet (4 files: `vigil_100_blind_cases.csv`, `vigil_100_blind_cases.xlsx`,
  `vigil_100_response_template.csv`, `annotator_GUIDELINES.md`) is committed
  under `experiments/plre_reexperiment/human_eval_packet_100/` and bundled in
  the anonymous supplement; the private key and the `SHA256SUMS.txt` manifest
  stay with the authors. The digests are listed in Appendix P (Table 75) and
  are re-hashed by `reproduce_vigil.py` and
  `tests/test_human_eval_protocol.py`. The deterministic export is checked by
  `human_eval_protocol.py --verify-export`.

## Repository layout

```
vigil/
├── paper/                          IJCAI 2027 target metadata; R28 manuscript sources (ijcai_main.tex / ijcai27.sty, main.tex) and pre-IJCA PDFs
├── experiments/
│   ├── SUPPLEMENTARY_README_EN.md  anonymous supplementary README (scripts, results, data)
│   ├── make_supplementary.sh       builds and scans the anonymous supplementary zip
│   └── plre_reexperiment/          harness: scripts/, tests/, data/, blind_annotation/, human_eval_packet_100/, notebooks/
└── tool/                           archived source zips of the re-experiment harness
```

| Path | Contents |
|---|---|
| [paper/](paper/) | `main.tex`, `ijcai_main.tex`, `ijcai27.sty` / `named.bst` (IJCAI 2027 template) and section files, `references.bib`, `main.pdf`, `run.sh`; `VENUE.md` records the current IJCAI target; `REVIEWER_ACCEPT_TODO.md`, `REVIEW_TODO.md` and `SUPPLEMENTARY_CHECKLIST.md` retain the earlier review/verification history |
| [experiments/plre_reexperiment/scripts/](experiments/plre_reexperiment/scripts/) | Inference harness, offline analysis scripts (`analyze_*.py`), CourtListener audit and blinding kit |
| [experiments/plre_reexperiment/tests/](experiments/plre_reexperiment/tests/) | Offline tests (mock LLM; no API calls) |
| [experiments/plre_reexperiment/data/](experiments/plre_reexperiment/data/) | `plre_test_100.confirmed.jsonl` (100 confirmed pairs), pre-review proposals, 49-authority registry, label review sheets, schema and examples |
| [experiments/plre_reexperiment/blind_annotation/](experiments/plre_reexperiment/blind_annotation/) | 50-pair blind annotation kit: annotator CSV, Claude-completed labeled CSV (LLM label-consistency check, not human annotation), score JSON/Markdown and instructions (private key excluded) |
| [experiments/plre_reexperiment/human_eval_packet_100/](experiments/plre_reexperiment/human_eval_packet_100/) | Frozen 100-pair blind adjudication packet: blank cases CSV/XLSX, empty response template and guidelines, plus `returns/` with the single non-author returned sheet, its score report and the 29-row disagreement audit (private key excluded) |
| [experiments/plre_reexperiment/human_eval_packet_v2/](experiments/plre_reexperiment/human_eval_packet_v2/) | v2 structured response kit: `annotator_GUIDELINES_v2.md` (4-step procedure, structured columns, calibration examples, independence pledge, QA auto-flag gate), blank `vigil_100_response_template_v2.csv` and invitation text |
| [experiments/plre_reexperiment/data/osv_mini_benchmark/](experiments/plre_reexperiment/data/osv_mini_benchmark/) | 60-pair public reproducibility mini-benchmark from OSV/GitHub Advisory records (CC BY 4.0; author labels; snapshot SHA-256, license notice and criterion summary) |
| [experiments/plre_reexperiment/notebooks/](experiments/plre_reexperiment/notebooks/) | Kaggle notebooks for the five-seed Qwen2.5-7B-Instruct and Mistral-7B-Instruct-v0.3 runs, and for the pre-registered prospective single-look test (`vigil_prospective_openweight_kaggle.ipynb`) |
| [experiments/SUPPLEMENTARY_README_EN.md](experiments/SUPPLEMENTARY_README_EN.md) | Detailed description of every script, the published result files and the data |
| [experiments/plre_reexperiment/ARTIFACT_AVAILABILITY.md](experiments/plre_reexperiment/ARTIFACT_AVAILABILITY.md) · `MANIFEST_SHA256.csv` | Availability audit and SHA-256 checksums of every repository and `outputs/` file (withheld/lost items listed with an empty checksum) |
| [experiments/make_supplementary.sh](experiments/make_supplementary.sh) | Stages scripts, tests, data, labels, the two appendix PDFs (`appendix_slim.pdf`, `appendix_moved/appendix_moved.pdf`), and `SUPPLEMENTARY_CONTENTS.md` (plus the stored per-run predictions from `outputs/` only if present; absent in this snapshot), scans staged text files for identifying strings, and writes `experiments/dist/supplementary_anonymous.zip` |
| [tool/](tool/) | Archived zips of the re-experiment harness and pair templates |

Per-run model predictions and aggregate outputs are written to
`experiments/plre_reexperiment/outputs/`, which is git-ignored in this
repository and empty in this snapshot. The 231 stored files (9.5 MB at pass c)
are not included in the anonymous supplementary snapshot built by
`make_supplementary.sh` (`experiments/dist/supplementary_anonymous.zip`); their
SHA-256 hashes are kept as 231 external-verification reference rows in
`MANIFEST_SHA256.csv`. The ZIP contains scripts, tests, data, labels, the two
appendix PDFs (`appendix_slim.pdf` and `appendix_moved/appendix_moved.pdf`), the
manifest and `SUPPLEMENTARY_CONTENTS.md`. On this snapshot
`python reproduce_vigil.py --mode bare` verifies the committed files (118/118);
`--mode full` re-derives the prediction-dependent numbers only after the 231
files are restored under `outputs/` (paper §4.3, Table 1 caption).

## Running the tests and analyses

```bash
cd experiments/plre_reexperiment
pip install -r requirements.txt
python -m pytest -q tests          # 177 passed, 155 skipped on this snapshot without outputs/ (2027-01-02 R6); with the stored predictions restored: 303 passed, 2 skipped
python scripts/validate_plre_100.py --data data/plre_test_100.confirmed.jsonl
```

The offline analyses use the stored predictions under `outputs/` (not
included in this snapshot; git-ignored in the repository) together with the
committed confirmed pairs (no API key, no network);
`python reproduce_vigil.py --mode bare` verifies the committed data/graph
checks that need no predictions:

```bash
python scripts/analyze_validity_algebra.py      # Appendix M: non-monotonic validity algebra
python scripts/human_eval_protocol.py           # Appendix P: frozen human protocol design/precision (analytical, no observations)
python scripts/analyze_support_gate.py          # Appendix N: support gate (Eq. 5)
python scripts/analyze_support_gate_cv.py       # Appendix N: retrospective CV of the frozen support gate and gold-YES risk
python scripts/analyze_support_gate_sensitivity.py # Appendix R/S: threshold sweep, calibration curve, stability, frozen rule hash, prospective power
python scripts/analyze_prospective_gate.py --data data/prospective/plre_prospective_candidates.jsonl --preds-dir outputs/prospective/qwen2.5-7b-instruct-prospective --seeds 0   # Appendix S: pre-registered single-look test (failed replication)
python scripts/analyze_baselines_primary.py     # Appendix Q: retrieval-stage comparator audit (BM25, date, recency, citation-only, oracle)
python scripts/analyze_dispute_clustered.py     # Appendix K.9: dispute-clustered inference and MDE/power
python scripts/analyze_equivalence_tost.py      # Appendix K.9: post hoc TOST at declared margins (Table 47)
python scripts/analyze_gate_error_propagation.py # Appendices D/Q: P2 error propagation + hybrid comparators
python scripts/analyze_prospective_label_sensitivity.py # Appendix S: prospective label-uncertainty sensitivity
python scripts/analyze_primary_label_sensitivity.py   # Appendix L.10: primary 100-pair label-flip sensitivity
python scripts/analyze_external_baselines.py    # Appendix U: external/standard baselines on the 100 pairs
python scripts/analyze_extraction_phase.py      # Appendix E: noisy-extraction phase boundary (error-injected simulation)
python scripts/analyze_premature_sensitivity.py # Appendix W: released-vs-dated premature-closure sensitivity
python scripts/analyze_prospective_mechanism.py # Appendix X: prospective support-gate failure mechanism
python scripts/analyze_reinstatement_theory.py  # Appendix W: reinstatement-boundary theorem and 32-scenario invariants
python scripts/audit_artifact_availability.py   # MANIFEST_SHA256.csv and ARTIFACT_AVAILABILITY.md
# Synthetic offline malformed-input regression for release-package audit:
python -m unittest discover -s tests -p test_release_summary_invalid.py
python scripts/analyze_channel_decomposition.py # Appendix N: exact three-channel identity
python scripts/analyze_openweight_multiseed.py  # Appendix K.14/K.15: Qwen2.5-7B-Instruct and Mistral-7B-Instruct-v0.3, 5 seeds
python scripts/analyze_temporal_controls.py    # Appendix N: date filter vs. recency-decay reranker
python scripts/analyze_generalization.py        # Appendix K.8: LOAO, disputes, top-3 defendants
python scripts/analyze_matched_gate.py --data data/plre_test_100.confirmed.jsonl      # Appendix K.3: prompt-matched gate control
python scripts/analyze_inference.py             # Appendix K.7: paired inference and error decomposition
python scripts/analyze_error_anatomy.py --data data/plre_test_100.confirmed.jsonl   # Appendix K.5: error anatomy
python scripts/audit_courtlistener.py           # Appendix L: CourtListener audit (saved output committed; rerun needs COURTLISTENER_TOKEN)
python scripts/verify_courtlistener_primary.py  # Appendix L: primary-record check (offline)
```

**Two-command prerequisite for `reproduce_vigil.py --mode full`.** Four of the
aggregate summaries are deterministic derived outputs (not in git). If
`outputs/` was restored without them, generate them first; the script then
verifies every manifest SHA-256 and the headline numbers (with the stored
predictions restored under `outputs/`, not included in this snapshot):

```bash
python scripts/analyze_baselines_primary.py         # -> outputs/baselines_primary_summary.{md,csv}
python scripts/analyze_support_gate_sensitivity.py  # -> outputs/support_gate_sensitivity_summary.{md,csv}
python reproduce_vigil.py --mode full               # uses the stored predictions in outputs/ once restored
# `--generate-derived` runs the two scripts above first; `--mode bare` is the no-predictions check (see experiments/plre_reexperiment/ARTIFACT_AVAILABILITY.md)
```

Re-running the controlled harness needs API access and the same model snapshot;
see `experiments/SUPPLEMENTARY_README_EN.md` for the command and the
`scripts/run_all.sh` entry point. `scripts/run_openweight_eval.py --mock` is an
offline plumbing check only (its records are marked `"mock": true`).

## Building the paper and anonymity checks

```bash
cd paper
./run.sh                  # builds ijcai_main.tex -> main.pdf (pdflatex+bibtex if installed, else tectonic)
bash build_appendix_slim.sh   # builds 110-appendix-slim.tex -> appendix_slim.pdf (staged into the anonymous ZIP)
```

`main.pdf` is the IJCAI 2027 submission build from `ijcai_main.tex` (9 pages:
≤7 pages body, then Ethical Statement, Use of AI and References). `main.tex` is
the full companion build (body + slim appendix) and is not the submission PDF;
`appendix_slim.pdf` is the standalone slim appendix (kept appendices only:
registry audit, human-evaluation protocol, 32-scenario check, prospective
evaluation) that is shipped inside the anonymous supplementary archive, next to
`appendix_moved/appendix_moved.pdf` (the moved appendices E, L, Q, U, V, W and
the material trimmed from the 9-page main paper).
`ijcai27.sty` and `named.bst` are byte-identical to the official IJCAI-27
author kit (`FormattingGuidelines-IJCAI-27.zip`). The sources are anonymous
(`Anonymous IJCAI submission`); the PDF Info dict has empty Title/Author, the
required `/TemplateVersion (IJCAI.2027.1)`, and a UTC-fixed creation date
(`D:20261230000000-00'00'`, `SOURCE_DATE_EPOCH=1798588800`, no local timezone
offset). In this Linux workspace the build ran with tectonic 0.15.0 (XeTeX),
which uses the metric-compatible Liberation Serif Times clone through
`fontspec`; with pdfLaTeX the same sources use `\usepackage{times}`. Earlier
`aclpubcheck` checks document the pre-IJCAI draft only; they do not validate
IJCAI formatting. The anonymous supplementary research archive is built and scanned by:

```bash
cd experiments && ANON_PATTERNS='leemgs|geunsik|hyeonjun|samsung|skku|sungkyunkwan|임근식|임현준|gmail\.com|AUTHOR TO FILL|blind annotator|/workspace/' bash make_supplementary.sh -o dist/supplementary_anonymous.zip
# expected: OK: 232 files -> experiments/dist/supplementary_anonymous.zip
```

The script exits non-zero if any staged text file contains an e-mail address,
a GitHub/GitLab user URL, an ORCID iD, an absolute home path, a
`Signed-off-by` line, or any pattern supplied in `ANON_PATTERNS`.

**IJCAI 2027 submission build (2027-01-01, `c88f4cc` repair pass; supersedes the loop iteration-1 build):** `paper/main.pdf` 9 pages
(SHA-256 `de2eb8a4c3543d9669aaee4bc9a2debc550ee2edbf1e7a241423e9cd19cdd4e4`, Tectonic 0.15.0, 176,249 bytes):
§8 Conclusion and Limitations end on p. 7 (Limitations last line 670),
Ethical Statement (line 671) starts on p. 7 and continues on p. 8, Use of AI p. 8 (line 712), References
(heading line 733, 43 entries) end on p. 9 (line 873); Table 2 is a full-width float at the top of p. 8; US Letter, two-column, line-numbered as in the official kit,
`Anonymous IJCAI submission`, 0 `??`, 0 overfull boxes, 0
`[AUTHOR TO FILL]` placeholders; pdflatex cross-build (`times`, TinyTeX 1.40.29) gives 9 pp. with Limitations ending p. 7 (line 663), 0 overfull, 0 undefined; `python3 paper/make_slim_appendix.py --check`
PASS; `paper/appendix_moved/appendix_moved.pdf` rebuilt (36 pp., SHA-256
`61451a6e559e334e7354d5259ac4c2fba67285d2ca01ee526374d43f987000b8`, Material Moved tables 118–123);
`paper/appendix_slim.pdf` built (25 pp., SHA-256
`d75c660759772110d36f7c4cd6c72112d63cf4df9d61faf1300aa885ba7d7f29`). The anonymous
supplementary ZIP was rebuilt (226 files, 0 scan hits; exact byte size and SHA-256
recorded in the commit message and the task report). Details: `docs/review_fix_2027-01-01b.md`.

**Latest verification (2027-01-02 R8 pass; external CourtListener U.S. Supreme Court citation-graph validation on 45,952 cases / 309,710 citation edges and 72 mined overruling edges; no result number changed).** `reproduce_vigil.py --mode bare` 143/143 (9 new checks: `external_citation_graph`), `pytest` 192 passed, 155 skipped, 0 failed; `paper/main.pdf` 9 pp. (only the two bare-check-count occurrences changed vs R7; pdflatex cross-build 9 pp., 0 overfull, 0 undefined); `paper/appendix_slim.pdf` with the new App. P.6; `MANIFEST_SHA256.csv` refreshed (563 rows = 323 committed + 231 outputs + 9 absent; outputs/absent rows byte-preserved); claim-number audit 104/104; new committed data `data/external_scotus_*` and `data/external_citation_graph_audit.json`; `experiments/dist/supplementary_anonymous.zip` rebuilt (exact bytes and SHA-256 in the commit message and task report). Details: `docs/review_fix_20270102e.md`.

**Latest verification (2027-01-02 R7 pass; full 512-subset closure design space and Pareto gold-safe set, min-cuts and minimal-redundancy augmentation, aggregation stress tests, exact sign-flip power, label-flip and decision-risk envelopes; no result number changed).** `reproduce_vigil.py --mode bare` 134/134 (16 new checks: `closure_design_space`, `decision_risk`), `pytest` 191 passed, 155 skipped, 0 failed; `paper/main.pdf` 9 pp., 177,373 bytes, SHA-256 `f380be5cb6ce23ad6e9ab3110f00d4952a52f8f2d3633c923e53b059b14b1a96` (Tectonic 0.15.0, reproducible rebuild; only the two bare-check-count occurrences changed vs R6; pdflatex cross-build 9 pp., 0 overfull, 0 undefined): body+Limitations end p. 7, Ethical Statement p. 7, Use of AI p. 8, References pp. 8–9; `paper/appendix_slim.pdf` 29 pp., 361,320 bytes, SHA-256 `907aa6f27a6c7ac3ffc0475b0465197a6bc48c5e65fc461b90d02926d72004a1` (new App. P.5); `MANIFEST_SHA256.csv` refreshed (554 rows = 314 committed + 231 outputs + 9 absent; outputs/absent rows byte-preserved); claim-number audit 87/87; `experiments/dist/supplementary_anonymous.zip` rebuilt (exact bytes and SHA-256 in the commit message and task report). Details: `docs/review_fix_20270102d.md`.

**Latest verification (2027-01-02 R6 pass; closure-graph edge criticality, four-rung ladder, exposure-constrained F1 envelopes, committed statistics/multiplicity audit, claim-number audit, W7 manifest guard; no result number changed).** `reproduce_vigil.py --mode bare` 118/118 (15 new checks: `closure_edge_criticality`, `committed_statistics`, `claim_number_audit`, doc-count consistency), `pytest` 177 passed, 155 skipped, 0 failed; `paper/main.pdf` 9 pp., 177,380 bytes, SHA-256 `4bd3d269174dcc10be133a93e407751505e9be8cf6a08203878b3795daf75001` (Tectonic 0.15.0, reproducible rebuild; pdflatex cross-build 9 pp., 0 overfull, 0 undefined): body+Limitations end p. 7, Ethical Statement p. 7, Use of AI p. 8, References pp. 8–9; `paper/appendix_slim.pdf` 27 pp., 345,324 bytes, SHA-256 `9d9e7d8e51babb2c615df0d752bef8e696d0df0386564c5079c4dc6ed2e2efad` (new App. P.4); `MANIFEST_SHA256.csv` refreshed (547 rows = 307 committed + 231 outputs + 9 absent; outputs/absent rows byte-preserved); `experiments/dist/supplementary_anonymous.zip` rebuilt (exact bytes and SHA-256 in the commit message and task report). Details: `docs/review_fix_20270102c.md`.

**Latest verification (2027-01-02 R5 pass; committed-data gate-exposure audit + manifest refresh + rebuilt ZIP; no result number changed).** `reproduce_vigil.py --mode bare` 103/103 (8 new committed-data checks, `gate_exposure_audit`), `pytest` 161 passed, 155 skipped, 0 failed; `paper/main.pdf` 9 pp. (body+Limitations end p. 7, Ethical Statement p. 7, Use of AI p. 8, References pp. 8–9), Tectonic 0.15.0 reproducible rebuild; `paper/appendix_slim.pdf` 26 pp. with the new App. P.3 gate-exposure subsection; `experiments/dist/supplementary_anonymous.zip` rebuilt; `MANIFEST_SHA256.csv` refreshed (docs at-a-glance hashes + `docs/README.md` + new audit files). Details: `docs/review_fix_20270102b.md`.

**Latest verification (2027-01-02 reference audit; full live reference verification + claim-to-reference alignment; no result number changed).** All 73 `.bib` entries re-verified live (45 DOIs: 43 Crossref HTTP 200 + 2 arXiv DOIs via the arXiv API; 9 arXiv IDs; 23 ACL Anthology `.bib` records; 2 PMLR pages; 56 URLs, of which 5 publisher bot-blocked 403s resolved through doi.org targets/alternate sources; 3 CourtListener dockets and the registry case records named in the paper), 0 retractions, `.bib` metadata unchanged; 3 claim–reference wording fixes in `paper/060-related.tex` (Dahl et al. study public LLMs, not RAG tools; Xie et al. alone cited for memory over-reliance under knowledge conflicts, Lewis et al. remains cited in §1; HoH is a benchmark, hence "scores against timestamps or evaluates outdated evidence"). `paper/main.pdf` rebuilt (Tectonic 0.15.0, reproducible; pdflatex cross-build 9 pp., 0 overfull): 9 pp., 176,859 bytes, SHA-256 `1f8966418e20d373c13038de94f56fdf1e0b85655d4713e52591fc4c678c8a6e`, 30 references; `MANIFEST_SHA256.csv` rows for `paper/060-related.tex`, `paper/main.pdf`, `README.md` updated and `docs/reference_audit_2027-01-02.md` added; `reproduce_vigil.py --mode bare` 95/95; `pytest` 154 passed, 155 skipped, 0 failed; `reproduce_vigil.py --mode full` exits 2 because `outputs/` is absent from this snapshot (not runnable, as disclosed in §4.3). Details: `docs/reference_audit_2027-01-02.md`.

**Latest verification (2027-01-02 snapshot, honest-supplementary-availability pass; no result number changed).** `paper/main.pdf` 9 pp., 176,997 bytes, SHA-256 `74b4bd8726173f3c2f293059e788124008cc299f340882b2286f082a19fe0aa1` (Tectonic 0.15.0, reproducible rebuild; pdflatex cross-build 9 pp., 0 overfull, 0 undefined): body+Limitations end p. 7 (Ethical Statement starts p. 7), Use of AI p. 8, References pp. 8–9; 0 overfull, 0 `??`, empty Title/Author, `/TemplateVersion (IJCAI.2027.1)`; `paper/appendix_slim.pdf` 26 pp., 331,439 bytes, SHA-256 `22c6b095443d87d9058ebcbd5c9733f1f4a48a1ec650fe9104287db751c13cf6`; `paper/appendix_moved/appendix_moved.pdf` 36 pp., 401,610 bytes, SHA-256 `a3db798ed4036e5111d797f5bdbbd62075e1f1f94be2981c6fc58f8e923e092a`; `python3 paper/make_slim_appendix.py --check` PASS. The paper, both appendices and the READMEs now state that the 231 stored per-run prediction/summary files under `outputs/` are not included in this snapshot (their SHA-256 are kept as 231 external-verification rows in `MANIFEST_SHA256.csv`; no placeholder file exists). `reproduce_vigil.py --mode bare` 95/95; `pytest` 154 passed, 155 skipped, 0 failed; `--mode full` was not run because `outputs/` is absent. `experiments/dist/supplementary_anonymous.zip` rebuilt without `outputs/` (232 files, 0 scan hits; exact bytes and SHA-256 in the commit message and task report). Details: `docs/review_fix_20270102.md`.

**Latest verification (2027-01-01e, IJCAI 9-page submission; Round 4 committed-data diagnostics + closure-reading ladder table + clarity trims; no prediction-dependent number changed).** `paper/main.pdf` 9 pp., 176,689 bytes, SHA-256 `e339f18afd83413d6a0cc98fba01ad3523df5de675fd9b7df0d7c87b580a906b` (Tectonic 0.15.0, reproducible rebuild): body+Limitations end p. 7 (Limitations last line 663, Ethical Statement line 664 on p. 7), Use of AI p. 8 (line 704), References p. 8–9 (heading line 725, last line 865); 0 overfull, 0 `??`, `/TemplateVersion (IJCAI.2027.1)`; pdflatex cross-build 9 pp. with the same page boundaries; new Table 2 (closure-reading ladder: edges 1/7/9, closed instances 4/19/21 of 243 with Wilson 95% CIs, pairs 4/19/20, matched-gate F1 0.857/0.870/0.853, contested 5/21 = 23.8%), prediction-free literal bound in §2 (≤ 0.909, +0.052), Abstract/Figure 1 reclassification notes, agreement diagnostics (PABAK 0.42, Gwet AC1 0.50, exact McNemar p = 1.00) and power scaling in Limitations, §6 positioning sentence, “8 edges” → 7 edges fix in App. P.2/script docstring; `paper/appendix_slim.pdf` rebuilt 26 pp., SHA-256 `b9fdd8d7d3c23bdeee89565ac859b7ccd764ede5ecfb41aa944a152f302c61c2`; `reproduce_vigil.py --mode bare` 95/95 (7 new committed-data checks), `pytest` 154 passed, 155 skipped on a clone without `outputs/`. **Not done in this pass (outputs/ was not on disk): `--mode full` was not re-run and the anonymous ZIP was not rebuilt** (the 231 released prediction files live only in the pass-c 459-file archive; see `docs/review_fix_20270101e.md`). Details: `docs/review_fix_20270101e.md`.

**Latest verification (2027-01-01d, IJCAI 9-page submission; Round 3 readability + Phase-1 narrative pass, text only, no number changed).** `paper/main.pdf` 9 pp., 176,322 bytes, SHA-256 `99b3af9ec2d886855f08d160ffbd0a255ee5ea7ccb8578cec02749083b57da6f` (Tectonic 0.15.0, reproducible rebuild): body+Limitations end p. 7 (Limitations last line 675, Ethical Statement line 676 on p. 7), Use of AI p. 8 (line 716), References p. 8–9 (heading line 737, last line 877); 0 overfull, 0 `??`, `/TemplateVersion (IJCAI.2027.1)`; pdflatex cross-build 9 pp. with the same page boundaries; Figure 1 retitled/re-labelled (announced vs. matched prompt), §2 split into three run-in paragraphs (validity reference and three closure readings / units and the historical gate / oracle status vs. deployment), §4.2–§4.3 split, decision-flip diagnostic added (matched gate flips 0 literal / 1 broad / 2 CSL of 100 decisions). Appendix PDFs unchanged; `MANIFEST_SHA256.csv` regenerated; anonymous ZIP rebuilt (same file count, 0 scan hits); `reproduce_vigil.py --mode full` 506/506. Details: `docs/review_fix_2027-01-01d.md`.

**Latest verification (2027-01-01c, IJCAI 9-page submission; released per-run predictions + reach-only closure recomputation).** `paper/main.pdf` 9 pp. (body+Limitations end p. 7, Ethical Statement p. 7–8, Use of AI p. 8, References p. 8–9), 0 overfull, 0 `??`; `paper/appendix_slim.pdf` 26 pp. and `paper/appendix_moved/appendix_moved.pdf` 36 pp. rebuilt with `make_slim_appendix.py --check` PASS; anonymous ZIP rebuilt with the 228 released `outputs/` files (0 scan hits); `pytest -q tests` 303 passed, 2 skipped with `outputs/` (302 passed, 3 skipped in the extracted archive without `notebooks/`), 150 passed, 155 skipped without; `reproduce_vigil.py --mode full` 506/506 (with `outputs/`, also in the extracted ZIP), `--mode bare` 88/88 (without). Details: `docs/review_fix_2027-01-01c.md`.

**Latest verification (2027-01-01, IJCAI 9-page submission):** `pytest -q tests` 149 passed, 154 skipped
in the git working tree (`notebooks/` present; 148 passed, 155 skipped in the extracted archive) with `outputs/` empty; `reproduce_vigil.py --mode bare` 88/88 in both;
Tectonic build 9 pages, body+Limitations end p. 7, 0 overfull, 0 undefined; `python3 paper/make_slim_appendix.py --check` PASS;
`make_supplementary.sh` anonymous supplement rebuilt (226 files, 0 scan hits).
Earlier (2026-12-24, pre-IJCAI draft): 67 pages, `aclpubcheck -p long` All Clear.

## Data notes

- `data/plre_test_100.confirmed.jsonl` is the author-reviewed 100-pair set
  (30 YES / 70 NO, 20 stale-authority distractors, five archetypes of 20 pairs);
  `data/plre_test_100.jsonl` keeps the pre-review proposals for audit.
- `data/prospective/` is the frozen prospective set for the pre-registered single-look test of the
  support gate (Appendix S): `plre_prospective_candidates.jsonl` (100 new pairs / 28 new dispute
  clusters / 30 new CourtListener-verified authorities; 42 YES / 58 NO *proposed* labels; no
  closed stale-distractor pair; 20-pair calibration split), `prospective_authorities_registry.csv`,
  `prospective_dispute_clusters.csv`, `prospective_freeze_manifest.json` (SHA-256 hashes;
  unchanged from freeze), `prospective_courtlistener_verification.json` and
  `PROSPECTIVE_PROTOCOL.md` (protocol + outcome of the single look). The primary
  `plre_test_100.confirmed.jsonl` and `support_gate_frozen_rule.json` were not modified.
- Labels are author-reviewed, not independently adjudicated; the 50-pair
  blind-kit file was filled by Claude (an LLM) as a model label-consistency
  check (not human annotation), and one single non-author return scored the
  100-pair packet (71/100, κ 0.303; one rater, no IAA). Passage texts are
  short summaries written for this benchmark; case names, courts, dockets and
  dates are those of the real public authorities in
  `data/authorities_2020_2025.csv`.
- VIGIL-Dataset (1,247 dockets, 8,934 documents, 2020–2025), the annotation
  guidelines, splits and seeds are described in the paper and released at
  publication. The original 372-pair held-out set is not part of this
  repository. The 600 hand-labeled gold citation spans (treatment-edge
  reference, Table 7) are not in this repository or the supplement either; the
  retained record states annotation-team hand-labeling (relation type and
  polarity) with disagreement adjudication, and no annotator count, guideline
  file or IAA statistic is recorded (released with the dataset at publication).
  **Reproducibility boundary:** the released 100-pair set, labels and
  49-authority subgraph support the data/graph checks (`reproduce_vigil.py
  --mode bare`, 143/143); the prediction-dependent benchmark tables and the
  prospective single-look analysis are re-derived offline from the stored
  per-run predictions under `outputs/` (not included in this snapshot;
  `reproduce_vigil.py --mode full` runs once the 231 files are restored),
  together with the committed prospective 100-pair / 28-dispute / 30-authority
  set; the release does not reproduce VIGIL-Dataset-level
  claims, the global 1,812-node/4,760-edge graph, the 600 gold spans, or P2
  citator-content agreement (dataset, global graph and spans withheld until
  publication; commercial citator content and product name withheld for
  licensing).
