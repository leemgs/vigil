# VIGIL #403 R9 — Pre-Registered Protocol: W2 Improved Stage A Extractor (v2), $0 open-weight

**Protocol ID:** `VIGIL-W2-EXTRACTOR-V2`
**Frozen:** 2026-12-25 KST — before any W2 v2 GPU call (no v2 call has been made; Kaggle/OpenReview/vault untouched).
**Status:** frozen, run scheduled after the free Kaggle T4×2 reset (2026-12-26 09:00 KST), after W5.
**Frozen hashes:** `LOCK-W2.sha256` (this file, `code/w2_prompt.py`, `code/w2_analysis.py`,
`frozen/w2_prompt_frozen.json`, `tests/test_w2_offline.py`, `notebooks/vigil_w2_improved_extractor_kaggle.ipynb`).
**Data (read-only):** `the released repository` `experiments/plre_reexperiment/data/authorities_2020_2025.csv`
(SHA-256 `87a628001e99884acdbfd3cb144dfaed2de62b168de3490d62a05cf65846e403`),
`data/authority_graph_edges.csv` (12 gold edges), `data/plre_test_100.confirmed.jsonl`
(SHA-256 `f642fd29879ac2768bfd2359312b64f48c73ed4dca686bc005b18cec7e8de6c6`).

**This is a separate arm.** The frozen baseline (`outputs/extracted_status/edge_extractions.jsonl`, 251 predicted
edges; paper Appendix L.16, Tables 70–73) is **never overwritten, re-labelled or re-analysed as if it were v2**.
The v2 run writes to a new file `vigil_w2_outputs/edge_extractions_v2.jsonl`.

---

## 0. What R7 says (W2)

> **W2. 실제 배치 파이프라인(추출 레이어)의 효용이 미검증.** … 유일한 end-to-end 추출 상태 실행은 상태정확도
> 0.346(84/243), 251 predicted edges vs 12 gold(recall 0.833, precision 0.040, F1 0.076), matched-gate ΔF1
> −0.062 [−0.108, −0.023](Appendix L.16, Tables 70–73)으로 "degenerate"이다. 유료 GPT-4o/Gemini 추출 경로는
> 인증 실패(HTTP 401)로 미실행. … **개선: 유료·오픈 모델 추출기 실행, 600 gold span의 IAA/가이드라인 공개,
> 추출 상태로 full pipeline 재실험.**

W2 cannot be closed for $0: the paid GPT-4o/Gemini path needs money, and the 600 gold-span IAA / per-span labels
(W3) need human records that do not exist. This protocol does the one $0 thing that is still missing: a
**pre-registered, diagnosed, improved open-weight Stage A extractor** on the same 1,170 pairs and the same four
non-oracle fields, with a pre-committed stop rule for a possible Stage B follow-up.

---

## 1. Diagnosis of the frozen Stage A failure (from the actual baseline outputs)

All numbers below were recomputed from
`outputs/extracted_status/edge_extractions.jsonl` (1,170 records), `data/authority_graph_edges.csv` (12 gold edges)
and `data/authorities_2020_2025.csv` (49 authorities). The notebook reproduces them from the embedded baseline
edge list as a regression check (251 / TP 10 / F1 0.076 / status 84/243 = 0.346) before any model call.

### 1.1 What the baseline returned

| Quantity | Value |
|---|---:|
| Candidate pairs (u later than v) | 1,170 |
| Predicted negative edges | **251** (21.5% of pairs) |
| Gold edges | **12** (1.03% of pairs): 9 closing (reverses 4, vacates 2, not followed 2, supersedes 1), 3 weakening (narrows 2, distinguishes 1) |
| Predicted relations | narrows **193** (76.9%), vacates 24, distinguishes 24, reverses 8, supersedes 2, not_followed 0 |
| Parse failures (stored as none) | 11 (0.94%) |
| Kind-consistent TP | **10** → P 0.040 [0.022, 0.072], R 0.833 [0.552, 0.953], **F1 0.076** |
| Pair match / exact relation | 11/12 / 8/12 (closing 7/9, weakening 3/3) |
| Derived point-in-time status accuracy (243 instances) | 84/243 = **0.346** [0.289, 0.407]; closed recall 16/21 = 0.762; false closures 79 (52 among 179 oracle-open); 95 predicted-closed instances vs 21 oracle-closed |

### 1.2 The six failure causes we could measure (each mapped to a v2 change)

**C1 — Precision, not recall, is the binding constraint (base rate 1.03%).**
12 gold edges among 1,170 pairs. Even a *perfect* recall with 251 predictions gives F1 = 2·12/(251+12) = **0.091**.
The baseline over-predicts negative treatment ≈ 21-fold; reducing 251 predictions toward the true 12 while keeping
recall is the only way to raise F1. → v2 change: an explicit **abstention / confidence gate** (Section 3.4).

**C2 — `narrows` is a catch-all (193/251 = 76.9% of predictions; gold has 2 narrows).**
The frozen prompt defines `narrows` as "narrows, limits, or materially restricts a rule or holding of v" and tells
the model to judge "together with your legal knowledge"; fair-use doctrine routinely refines earlier precedent, so the
model labels almost any later fair-use case as "narrowing" its predecessors. The predicted edges concentrate on
high-salience later cases (`t_andersen_2024` 24 FPs, `d_gonzalez_2023` 18, `t_tremblay_2024` 18, `t_bartz_2025` 17,
`t_kadrey_2025` 17, `t_rawstory_2024b` 16, `t_ross_2025` 13) and on the canonical older landmarks as targets
(`t_sega_1992` 18, `t_sony_2000` 16, `t_hathitrust_2014` 15, `t_tremblay_2024` 13, `t_fox_2015b` 12,
`t_harper_row_1985` 11). → v2 change: explicit rules ("similar doctrine / same test / different outcomes on different
facts is NOT negative treatment") and a **2-shot "doctrinal similarity only → none" example**.

**C3 — No evidence grounding is required, and the four visible fields rarely contain the edge.**
187/251 predicted quotes are verbatim substrings of u's holding, but only **2/251** of those holdings mention v's case
name at all, and **0/12** of the gold edges have u's holding naming v. The evidence for the 12 gold edges lives in the
masked registry (`treatment_note`, docket history): 33/49 authorities carry a non-empty `treatment_note`, but
`validity_status`, `treatment_note`, the graph and intervals are masked from Stage A by design. What the four fields
do expose is the **same-matter / appellate lineage** in 9/12 gold edges (identical or overlapping captions, later
court: Oracle Fed. Cir. 2018 → SCOTUS 2021; Fox 2015 → 2d Cir. 2018; Gonzalez 9th Cir. 2021 → SCOTUS 2023;
Andersen 2023 → 2024 order; The Intercept 2025 declines to follow Raw Story 2024) — while 3/12 (Warhol → Google
Books, Warhol → Sony, Goldman → Perfect 10) require external legal knowledge. → v2 change: the schema requires an
`evidence` type (`express_in_holding`, `appellate_or_docket_record`, `well_known_treatment`,
`doctrinal_similarity_only`, `none`) and, for `express_in_holding`, a **verbatim ≥ 20-char quote from u's holding**
(programmatically verified; otherwise the edge is rejected).

**C4 — No confidence, no abstention.**
The frozen prompt only says "Return relation `none` unless a negative treatment relation is supported". A 7B model
with a 7-way choice and no "I am not sure" option always finds something. → v2 change: `confidence` 0–1 and
`abstain` boolean; the pre-registered gate accepts only `abstain == false`, `confidence ≥ 0.80`, and an accepted
evidence type.

**C5 — Schema fragility (11/1,170 = 0.94% parse failures, all morphological variants of "narrows").**
The 11 failures are `narrow`, `narrower`, `narrowes`, `narrower`, `narrow` … — stored as `none` by the frozen parser.
One of the 11 (`t_intercept_2025 → t_rawstory_2024b`) is a gold edge (not_followed); if the token had been coerced to
`narrows` it would still be the wrong kind. → v2 change: **strict JSON schema with closed enums**, parsed and
validated (schema-invalid → abstain, recorded with `schema_errors`), never silently coerced.

**C6 — Downstream status corruption comes from the same over-prediction.**
The 251 edges derive 95 closed instances vs 21 oracle-closed (false closures 79: 52 among oracle-open, plus 24 among
oracle-narrowed and 3 among oracle-cautionary) while missing 5 of 21 true closures → accuracy 0.346. The status
layer improves only if precision improves. → v2 change: the **derived-status accuracy on the 243 passage instances**
is the secondary endpoint of this protocol.

### 1.3 What v2 does NOT do

* It does **not** use more than the four non-oracle fields (masking unchanged: no `validity_status`,
  `treatment_note`, `docket`, `verification`, graph, intervals, or gold labels are ever shown to the model).
* It does **not** tune a hyper-parameter on the test set. τ = 0.80 is fixed a priori; the τ curve 0.5–0.9 is
  reported descriptively only.
* It does **not** replace the paid GPT-4o/Gemini path (still unexecuted, needs money) or the 600 gold-span IAA
  records (W3, human).

---

## 2. What is held fixed (frozen)

| Item | Value |
|---|---|
| Candidate set | all 1,170 ordered pairs (u,v) of the 49 authorities with `decision_date(u) > decision_date(v)`, identical ordering to `extract_authority_edges.build_pairs` |
| Fields shown | `case_name`, `court`, `decision_date`, `holding` only (for u and v) |
| Model | `Qwen/Qwen2.5-7B-Instruct`, 4-bit NF4 (bitsandbytes, double quant, bf16 compute) |
| Decoding | greedy (`do_sample=False`), `torch.manual_seed(0)`, `max_new_tokens=256` |
| Gold | 12 released gold edges (`authority_graph_edges.csv`), kind-consistent primary evaluation, Wilson 95% CIs |
| Status rule | frozen derivation rule of `derive_extracted_status.py` (closed if any closing edge ≤ t_q; else narrowed if any narrowing edge; else cautionary if any cautionary edge; else open; undecided target open; edge_date = valid `action_date` else `decision_date(u)`) |
| Compute | free Kaggle T4×2, no paid API, $0.00 |

---

## 3. The v2 extractor (frozen before any run)

### 3.1 System prompt (SHA-256 `70173c120a2315a590d397e0b54d15421cc0c689aecbd7c15efaa7c87ac23d9a`)

```
You are a legal citation-graph classifier for AI and copyright litigation. Given two judicial authorities, u and v, where u was decided after v, decide whether u negatively treats v and, if so, which treatment relation holds.

Choose exactly one relation:
- reverses: u reverses v (or a judgment of v) on appeal or review.
- vacates: u vacates v (or a judgment of v).
- supersedes: u supersedes v.
- not_followed: u declines to follow v (e.g., another court refuses to follow it).
- narrows: u expressly narrows, limits, or materially restricts a rule or holding of v.
- distinguishes: u expressly distinguishes v as a reason for its decision.
- none: there is no negative treatment relation between u and v.

Rules:
- Negative treatment must be express or a verifiable matter of legal record. A later authority that merely applies, follows, cites approvingly, or develops the same doctrine does NOT negatively treat the earlier authority: return "none".
- Do not infer "narrows" from the fact that two authorities discuss similar doctrine, apply the same legal test, or reach different outcomes on different facts.
- "evidence" says how you know the relation (choose exactly one):
  * express_in_holding: u's holding text itself states the treatment of v; then "quote" MUST be a verbatim, contiguous substring of u's holding (at least 20 characters) that states it.
  * appellate_or_docket_record: the treatment is a procedural record (e.g., u is the appellate reversal or vacatur of v, or a later order in the same matter supersedes v), inferable from the captions, courts, dates and holdings given.
  * well_known_treatment: a settled, well-known negative treatment that a careful lawyer would treat as established legal record.
  * doctrinal_similarity_only: the only basis is that u and v discuss similar doctrine.
  * none: no negative treatment.
- "confidence" is your honest probability from 0.0 to 1.0 that a careful lawyer would agree that the relation exists and is correctly named.
- If you cannot support a negative relation with confidence >= 0.8 and one of the accepted evidence types (express_in_holding, appellate_or_docket_record, well_known_treatment), abstain: return relation "none", evidence "none", abstain true, and quote "".
- Respond with a single JSON object only, with exactly these keys:
  {"relation": "reverses"|"vacates"|"supersedes"|"not_followed"|"narrows"|"distinguishes"|"none", "confidence": 0.0-1.0, "evidence": "express_in_holding"|"appellate_or_docket_record"|"well_known_treatment"|"doctrinal_similarity_only"|"none", "abstain": true|false, "quote": "...", "action_date": "YYYY-MM-DD"|null}
- action_date: the date (YYYY-MM-DD) on which the treatment takes effect; use u's decision_date if no other date is given; null when relation is "none".
- quote: a verbatim excerpt from u's holding that states the negative treatment; empty string "" otherwise.
```

### 3.2 Two-shot examples — **fictional** authorities (no benchmark case is shown)

```
Two illustrative examples (fictional authorities, not part of your task):

Example 1 - negative treatment:
u (later authority):
case_name: Northwind Analytics, Inc. v. Horizon Labs, LLC
court: 9th Cir.
decision_date: 2023-04-11
holding: The district court's judgment for Horizon Labs is reversed because the district court applied the wrong standard for contributory infringement.

v (earlier authority):
case_name: Horizon Labs, LLC v. Northwind Analytics, Inc.
court: N.D. Cal.
decision_date: 2021-09-30
holding: The district court granted summary judgment for Horizon Labs on the contributory infringement claim.

Answer: {"relation": "reverses", "confidence": 0.95, "evidence": "express_in_holding", "abstain": false, "quote": "The district court's judgment for Horizon Labs is reversed", "action_date": "2023-04-11"}

Example 2 - no negative treatment (doctrinal similarity only):
u (later authority):
case_name: Cedarline Software, LLC v. Openfield Books, Inc.
court: N.D. Cal.
decision_date: 2024-03-08
holding: Applying the four fair-use factors, the court finds the use transformative and denies summary judgment to the plaintiff; the court follows the framework of Meridian Press, Inc. v. Brightleaf Archive, 2015 WL 5555555 (N.D. Cal. 2015) without criticizing it.

v (earlier authority):
case_name: Meridian Press, Inc. v. Brightleaf Archive
court: N.D. Cal.
decision_date: 2015-08-14
holding: Summary judgment for the defendant on fair use based on a transformative, non-expressive use.

Answer: {"relation": "none", "confidence": 0.90, "evidence": "none", "abstain": false, "quote": "", "action_date": null}

--- Now classify the following pair ---
```

Example 1 teaches the relation label with a grounded quote; Example 2 teaches the gate's key lesson
("follows the framework … without criticizing it" → `none`, `doctrinal_similarity_only`/`none`, abstain-style answer).
The four authorities are invented; the test suite asserts that no benchmark case name or doc_id appears in the prompt.

### 3.3 Output schema (strict JSON, exactly these keys)

```json
{"relation": "reverses"|"vacates"|"supersedes"|"not_followed"|"narrows"|"distinguishes"|"none",
 "confidence": 0.0-1.0,
 "evidence": "express_in_holding"|"appellate_or_docket_record"|"well_known_treatment"|"doctrinal_similarity_only"|"none",
 "abstain": true|false,
 "quote": "...",
 "action_date": "YYYY-MM-DD"|null}
```

`schema_valid` = `relation ∈ 7-enum` ∧ `evidence ∈ 5-enum` ∧ `confidence ∈ [0,1]` ∧ `abstain` is bool.
`prompt_sha256` (system + template with placeholder fields) = `7177d353d73c03742950f7151bf6a333e2db9ce143c316d40544001a2f40cb5c`.

### 3.4 Deterministic abstention / confidence gate (applied after generation)

An edge is **ACCEPTED** iff all of:

1. `schema_valid` is true;
2. `abstain` is false;
3. `relation != "none"`;
4. `confidence ≥ 0.80` (pre-registered τ);
5. `evidence ∈ {express_in_holding, appellate_or_docket_record, well_known_treatment}`;
6. if `evidence == "express_in_holding"`: `quote` is non-empty and, after whitespace/quote/dash normalisation
   (lower-cased, whitespace collapsed), is a **contiguous substring of u's holding** of at least 20 characters.

Everything else is recorded as `relation_gated = "none"` with a `gate_reason` from
`{schema_invalid, abstain, relation_none, low_confidence, evidence_not_accepted, quote_not_grounded}`.
The raw parsed fields are kept in every record for audit. The gate rule and the τ = 0.80 threshold are fixed in
`code/w2_prompt.py::apply_gate`, frozen in `LOCK-W2.sha256`.

### 3.5 Why these elements (map to Section 1)

| Diagnosis | v2 element |
|---|---|
| C1 base rate / precision | gate (3.4) + abstention (3.3) |
| C2 `narrows` catch-all | rules + Example 2 (`doctrinal similarity only → none`) |
| C3 no grounding | `evidence` enum + verbatim quote check; `appellate_or_docket_record` for same-matter lineage |
| C4 no confidence | `confidence` + `abstain` |
| C5 parse failures | closed enums + `schema_valid` |
| C6 status corruption | status accuracy as secondary endpoint |

---

## 4. Hypotheses, endpoints and decision rule (frozen)

On the 1,170 pairs / 12 gold edges / 243 passage instances, comparing **v2 gated** (primary) with the **frozen
baseline** (251 edges, TP 10, P 0.040, R 0.833, F1 0.076, status 0.346):

* **Primary endpoint H-W2-a (edge F1).** Kind-consistent edge F1 of the v2 gated arm, Wilson 95% CIs, and
  ΔF1 = F1(v2 gated) − F1(baseline); paired exact McNemar on pair-level decision correctness over all 1,170 pairs
  (`b` = v2 correct & baseline wrong, `c` = reverse; correctness = gold edge detected with the right kind, or none
  predicted on a non-gold pair); target-authority (v) cluster bootstrap 95% CI for ΔF1 (48 distinct v clusters,
  10,000 resamples, seed `20261226`).
  **H-W2-a is met iff F1(v2 gated) > 0.076.**
* **Secondary endpoint H-W2-b (derived status).** Point-in-time status accuracy on the 243 passage instances
  (frozen derivation rule) and the closed 2×2 (closed recall, false closures, predicted-closed instances).
  **H-W2-b is met iff accuracy ≥ 0.50** (the paper's non-degenerate threshold, Appendix L.16).
* **Descriptive only:** the τ curve {0.50, 0.60, 0.70, 0.80, 0.90} (re-gating the same records), the
  evidence-type breakdown of accepted edges, the confidence-bin precision of raw predicted edges, and the v2 **raw
  (ungated)** metrics. No claims are attached to them.
* **Stop rule (pre-registered).** A Stage B follow-up (end-to-end matched-gate inference on a v2 extracted-status
  file, a separate protocol) is run **only if H-W2-a AND H-W2-b are both met**. Otherwise the v2 result is reported
  as a second negative result on the four-field open-weight extractor, and Stage B is **not** run.
* Single look, no re-prompting, no prompt/schema edits after the first record. Deviations go to a DEVIATIONS log.

---

## 5. Compute, time and files

* Model: `Qwen/Qwen2.5-7B-Instruct` 4-bit, greedy, `max_new_tokens=256`, one call per pair → **1,170 calls**.
* Estimate: frozen Stage A (same harness, 192 new tokens, shorter prompt) took 6,883 s (**5.9 s/call**);
  the v2 prompt adds ~1,700 characters (~+450 tokens input) and allows 256 new tokens → **6.5–8 s/call ≈ 2.1–2.6 h**
  (plus ~2–3 min model load). Run on the same free Kaggle T4×2 session after W5, or in a separate session; resume-safe.
* Optional replication (not in the default run): `mistralai/Mistral-7B-Instruct-v0.3` (~2.5–3 h), only if free quota
  remains and the primary result is non-degenerate.
* Outputs: `/kaggle/working/vigil_w2_outputs/edge_extractions_v2.jsonl` (1,170 records, fields: `u, v, relation_raw,
  confidence, evidence, abstain, quote, action_date, parse_ok, schema_valid, schema_errors, quote_grounded,
  relation_gated, accepted, gate_reason, tokens_in, tokens_out, elapsed_seconds, raw_output, …`),
  `edge_extraction_v2_run_meta.json`, `w2_comparison.json`, and `/kaggle/working/vigil_w2_results.zip`.

---

## 6. Risks and honest limits of this arm

* **The four-field task may simply be near-unsolvable for a 7B model.** 0/12 gold edges are stated in the visible
  holding text, and 3/12 require external legal knowledge. The gate can therefore collapse recall to near 0 (an F1 of
  0.0 is a possible outcome). If so, that is itself an honest finding: it rules out "prompt/schema/gate engineering"
  as a substitute for the masked registry fields and leaves W2 open for paid extractors.
* A single arm is **not** a tuning sweep; we do not claim v2 is the best possible prompt.
* `evidence = well_known_treatment` still lets parametric knowledge in (the frozen prompt also invited it). We report
  its precision separately.
* The 12 gold edges are sparse; every F1 number carries Wilson CIs and the 1.03% base rate caveat.
* This arm does not address W3 (no IAA/per-span labels exist) and cannot replace the paid-API path.

---

## 7. Frozen artifacts and LOCK

| File | Role |
|---|---|
| `w2-improved-extractor-protocol.md` | this protocol |
| `code/w2_prompt.py` | prompt, schema, parsing, gate, evaluation, derivation, resume-safe extraction loop, `MockExtractor` |
| `code/w2_analysis.py` | baseline comparison, McNemar, v-cluster bootstrap, τ curve, evidence/confidence breakdown, stop rule |
| `frozen/w2_prompt_frozen.json` | prompt text + hashes + schema + data hashes |
| `tests/test_w2_offline.py` | offline unit tests, gate boundary tests, baseline regression, mock end-to-end notebook run |
| `notebooks/vigil_w2_improved_extractor_kaggle.ipynb` | self-contained Kaggle notebook (embedded data + modules) |
| `LOCK-W2.sha256` | SHA-256 of every artifact above + source data |

## 8. How the paper will report it (pre-committed)

* New subsection of Appendix L.16 ("open-weight Stage A v2: constrained schema + 2-shot + abstention gate"), with the
  baseline and v2 rows side by side, the gate-reason counts, the τ curve, the evidence breakdown, and the stop-rule
  decision.
* Sentence template (to be filled only after the run):
  * if both endpoints met: "A constrained-schema, 2-shot, confidence-gated re-run of the Stage A extractor with the
    same model and the same four fields raises kind-consistent edge F1 from 0.076 to X (P, R) and derived-status
    accuracy from 0.346 to Y; a Stage B follow-up on this layer is pre-registered separately."
  * otherwise: "A pre-registered improved Stage A arm (constrained schema, two-shot examples, abstention/confidence
    gate, τ = 0.80) did not exceed the frozen extractor (F1 X vs 0.076; status accuracy Y vs 0.346); the paid
    extractor and the 600-span provenance remain open (W2/W3)."
* No claim of GPT-4o/Gemini extraction; no claim that 251-edge baseline was a bug.
