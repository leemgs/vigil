# VIGIL #403 R9 — Pre-Registered Protocol: W5 2×2 Factorial (passage removal × validity cue), $0 open-weight

**Protocol ID:** `VIGIL-W5-2X2-FACTORIAL-v1`
**Frozen:** 2026-12-25 KST — before any W5 GPU call (no W5 model call has been made; Kaggle/OpenReview/vault untouched).
**Status:** frozen, run scheduled for the free Kaggle T4×2 reset (2026-12-26 09:00 KST).
**Frozen hashes:** `LOCK-W5.sha256` (this file, `code/w5_cells.py`, `code/w5_analysis.py`,
`frozen/w5_prompts_frozen.json`, `tests/test_w5_offline.py`, and `notebooks/vigil_w5_2x2_factorial_kaggle.ipynb`).
**Data (read-only):** `the released repository` `experiments/plre_reexperiment/data/plre_test_100.confirmed.jsonl`
(SHA-256 `f642fd29879ac2768bfd2359312b64f48c73ed4dca686bc005b18cec7e8de6c6`), embedded gzip+base64 in the notebook.

---

## 0. Why this experiment (R7 W5 and Q3)

R7 W5 (Korean §4.3):

> VIGIL Full vs gate only는 같은 passages에서 `validity=` 필드와 어휘를 설명하는 system prompt 문장을 **함께** 바꾼다
> (§5.2; Appendix L.4, L.7). gate only vs no gate도 prompt wording과 디코딩 노이즈에서 분리되지 않는다
> (identical-input 3쌍에서도 바뀜, Table 28; §L.3). date filter 조건도 prompt 차이로 §L.2에서 분리 불가. …
> **개선: 레이블-온리 조건 또는 prompt 문장 고정 2×2 factorial design.**

R7 Q3: "validity= 필드만 켜고 system prompt는 no-gate와 동일하게 둔 조건, 혹은 prompt 문장을 고정한 2×2
(removal × label sentence) 설계가 없었던 이유는 무엇인가?"

This protocol pre-registers exactly that factorial: **Factor A = passage removal**, **Factor B = validity cue**
(`validity=` header + ONE cue sentence), with the rest of the system prompt byte-identical across cells and decoding
fixed. It also pre-registers two exploratory arms that answer Q3's first alternative (field-only) and quantify the
decoding-noise floor at the stored temperature.

**Scope statement.** This experiment is **open-weight (non-commercial)**, Qwen2.5-7B-Instruct 4-bit primary and
Mistral-7B-Instruct-v0.3 4-bit replication. It is NOT GPT-4o and NOT Gemini. No W5 result may be pooled with the
stored `T=0.2` open-weight or API runs: the W5 primary cells use greedy decoding (temperature 0), so cell values are
not directly comparable to the stored 5-seed tables; they are a self-contained 2×2 design.

---

## 1. Data (frozen)

| Item | Value |
|---|---|
| File | `plre_test_100.confirmed.jsonl` (100 pairs) |
| SHA-256 | `f642fd29879ac2768bfd2359312b64f48c73ed4dca686bc005b18cec7e8de6c6` |
| Pairs / disputes | 100 pairs, 27 disputes |
| Gold labels | 30 YES / 70 NO (`gold` field; `confirmed_gold` identical) |
| Passage instances | 243 (mean 2.43 per pair); oracle `validity_status`: 179 open, 36 narrowed, 7 cautionary, **21 closed** |
| Removal set (A1) | 21 closed instances in **20 pairs** → A1 shows 222 passages; A0 shows 243 |
| Query dates | per pair (`query_date`), unchanged |

"Removal" is the **oracle closed-status removal** of the paper's gate conditions: drop every passage whose released
`validity_status == "closed"`. No extracted-status layer is involved in W5.

---

## 2. Factors and the four primary cells

### 2.1 Factor definitions

* **Factor A — passage removal.** `A0`: all passages of the pair, in the original order. `A1`: drop the
  oracle-closed passages (Section 1); remaining passages keep their order.
* **Factor B — validity cue.** `B0`: no `validity=` header and no cue sentence in the system prompt.
  `B1`: (i) every passage header gets ` validity=<validity_status>` and (ii) **one** cue sentence is inserted into
  the system prompt. Both (i) and (ii) toggle together (as in R7 W5's description of the confound), and nothing else
  in the system prompt changes.

### 2.2 System prompt (held fixed except the single B cue sentence)

`CORE_SYSTEM_PROMPT` is **byte-identical** to `scripts/prompts.py::SYSTEM_PLRE_UNGATED` of `the released repository`
(the no-gate prompt), SHA-256 `1cf053d4335e95fe14968ad7666d3454649fffbe3042ddc9b30180dc950b7e30`:

```
You are a legal-risk entailment classifier for AI products.

Decide whether a product_attribute entails exposure to a risk_theory at query_date,
using the retrieved passages.
If evidence is insufficient, answer NO.

Respond with a single JSON object only:
{"label": "YES"|"NO", "confidence": 0.0-1.0, "supporting_doc_ids": ["..."]}
supporting_doc_ids lists every passage doc_id your decision relies on.
```

`CUE_SENTENCE` (SHA-256 `b102c829b21a4d297b97da8f89833d3250787a8846dc0f7a33f0d4353309ea4c`):

```
Each passage header carries a validity= label from a treatment graph at query_date: open (fully operative), narrowed (materially narrowed; weaker support), cautionary (distinguished or weakly questioned; weaker support), closed (overruled, vacated, superseded, or not followed; no longer operative at query_date).
```

It is inserted as a new line immediately after `using the retrieved passages.` (the rest of CORE is unchanged, see
the exact unified diff printed by the notebook cell 8). It is a **new, neutral** sentence: unlike
`SYSTEM_PLRE_GATED` it does not say that closed passages "have already been removed", because in cell A0B1 the closed
passages are still shown (marked `validity=closed`). SHA-256 of the B1 system prompt:
`ed9cb698466e0ffba6769fc8501390fbef56a23ca66267fb988016aec687cf0b`.

### 2.3 User prompt (verbatim `prompts.user_plre` / `prompts.format_passages`)

For each shown passage `i`: header `[i] doc_id=<doc_id> date=<decision_date>` plus, when the cell shows the
`validity=` header, ` validity=<validity_status>`; then `text[:2000]`; blank line. Preceded by
`product_attribute: … / risk_theory: … / query_date: … / passages:` exactly as in `prompts.py`.

### 2.4 The 2×2 table

| Cell | Factor A (removal) | Factor B (validity cue) | Passages shown | Header `validity=` | System prompt |
|---|---|---:|---:|---:|---|
| **A0B0** | A0 no removal | B0 OFF | 243 | no | CORE |
| **A1B0** | A1 oracle-closed removed | B0 OFF | 222 (20 pairs drop) | no | CORE |
| **A0B1** | A0 no removal | B1 ON | 243 | yes | CORE + CUE |
| **A1B1** | A1 oracle-closed removed | B1 ON | 222 (20 pairs drop) | yes | CORE + CUE |

Reading of each cell against the paper's stored conditions: A0B0 = "no gate" (same system prompt, no labels);
A1B0 = "gate only, matched prompt" (removal, no-gate prompt); A0B1 = **label-only** (identical passages, labels shown,
cue sentence added); A1B1 = "VIGIL Full"-like (removal + labels). The stored API "gate only (announced)" prompt is
deliberately **not** used in the 2×2: it changes the prompt wording and is the confound R7 W5 identifies.

### 2.5 Frozen prompt digests (over all 100 pairs, sorted by `pair_id`)

| Cell | system prompt SHA-256 | cell prompt digest SHA-256 |
|---|---|---|
| A0B0 | `1cf053d4335e95fe14968ad7666d3454649fffbe3042ddc9b30180dc950b7e30` | `5eff219c743022c4fa06e9246db50359cfe4abaa35b28f5503c24e31a8833d46` |
| A1B0 | `1cf053d4335e95fe14968ad7666d3454649fffbe3042ddc9b30180dc950b7e30` | `75d81cbe4a7e039da5145ce8dbd603583d67f3a394dcc4d4d102fb31386af6f1` |
| A0B1 | `ed9cb698466e0ffba6769fc8501390fbef56a23ca66267fb988016aec687cf0b` | `8a801e7e0cc0fdba9326b53efe541f18cc3c57c4c025dc6f0d07bf3f56e58a0c` |
| A1B1 | `ed9cb698466e0ffba6769fc8501390fbef56a23ca66267fb988016aec687cf0b` | `584250ddb83354cf4a0ab1a951792bb3cbead2a7651129fa456a1c919633cd6a` |
| A0F | `1cf053d4335e95fe14968ad7666d3454649fffbe3042ddc9b30180dc950b7e30` | `ec767d944b5f494cfcc860a29f1dc3f1eb438e4b97f0d0b3ff83cd455ba3357f` |
| A1F | `1cf053d4335e95fe14968ad7666d3454649fffbe3042ddc9b30180dc950b7e30` | `6cb67a03c1270a623aa5e3508b40ab3d101c4b0ca8fff892c53ef1e486f8796b` |

The notebook recomputes all six digests and aborts before generation if any differs. Full prompt text is frozen in
`frozen/w5_prompts_frozen.json`.

---

## 3. Models, decoding, compute ($0)

| | Primary | Replication |
|---|---|---|
| Model | `Qwen/Qwen2.5-7B-Instruct` | `mistralai/Mistral-7B-Instruct-v0.3` |
| Quantisation | 4-bit NF4 (bitsandbytes, double quant, bf16 compute) | same |
| Decoding (primary cells, field arm) | **greedy** (`do_sample=False`), `torch.manual_seed(0)` | same |
| `max_new_tokens` | 256 | 256 |
| Chat template | tokenizer `apply_chat_template` (system/user), `add_generation_prompt=True` | same |

* Compute: free Kaggle Notebook, Nvidia Tesla **T4 ×2**, no paid API, no OpenRouter, cost $0.00.
* Greedy decoding makes the primary cells deterministic: there is no seed variance by construction, and any
  decision difference between two primary cells is caused by the manipulated factor (passage set and/or prompt
  text). The residual decoding noise of the stored protocol (`T=0.2`) is measured separately by the noise-floor arm
  (Section 4).
* Single session; one JSONL per run, flushed per record, resume-safe (a rerun skips finished `pair_id`s).
  No prompt/condition change after the first generated record. All deviations go to a DEVIATIONS log.

---

## 4. Pre-registered exploratory arms (same models, same data, same gate-free decoding where stated)

**Arm `field` — field-only (`A0F`, `A1F`)** (answers R7 Q3's first alternative literally):

* Factor A as above; header `validity=<validity_status>` shown on every passage; **no cue sentence**
  (system prompt = CORE, identical to B0).
* `A0F` = no removal + `validity=` header only; `A1F` = removal + `validity=` header only.
* Purpose: separate the effect of the `validity=` token itself from the explanatory cue sentence
  (E3/E4: B1 vs F, sentence increment; E1/E2: F vs B0, field-only effect).

**Arm `noise` — decoding-noise floor (`A0B0` at T=0.2, top_p=0.9, seeds 0 and 1; Qwen only)**:

* Identical cell `A0B0` prompt, sampled decoding at the stored-protocol temperature.
* Purpose: measure the fraction of answer flips / F1 swing caused by decoding alone at T=0.2 (N1: seed 0 vs seed 1;
  N2/N3: greedy vs each sampled seed). This is the "decoding noise" component that R7 W5 says was confounded in the
  stored gate-only vs no-gate contrast.

Arm runs per model: Qwen 4 primary + 2 field + 2 noise = 8 runs × 100 pairs = **800 calls**;
Mistral 4 primary + 2 field = 6 runs × 100 pairs = **600 calls**; total **1,400 calls**.

---

## 5. Hypotheses and statistical analysis plan (frozen)

### 5.1 Estimands

With `F1(c)` the PLRE F1 (positive class YES; 30 gold positives) of cell `c` on the 100 pairs and `Acc(c)` the
pair-level accuracy (all 100 pairs):

* **P1 main effect of removal (A):** ½[(F1(A1B0) − F1(A0B0)) + (F1(A1B1) − F1(A0B1))].
* **P2 main effect of validity cue (B):** ½[(F1(A0B1) − F1(A0B0)) + (F1(A1B1) − F1(A1B0))].
* **P3 A×B interaction (difference-in-differences):** [F1(A1B1) − F1(A1B0)] − [F1(A0B1) − F1(A0B0)].
* Secondary simple effects (2-cell contrasts, A minus B):
  S1 removal at B0 (A1B0 − A0B0; the "matched prompt" removal contrast redone with a fixed prompt + greedy);
  S2 removal at B1 (A1B1 − A0B1); S3 cue at A0 (A0B1 − A0B0; label-only on identical passages);
  S4 cue at A1 (A1B1 − A1B0; label display on gated passages).
* Exploratory (field arm): E1 A0F − A0B0; E2 A1F − A1B0; E3 A0B1 − A0F (sentence increment at A0);
  E4 A1B1 − A1F (sentence increment at A1); X1 field main effect; X2 sentence-increment main effect.
* Noise floor: N1 T0.2 seed0 vs seed1; N2/N3 greedy vs T0.2 seed 0 / seed 1.

All estimands are defined for both models separately (Qwen primary; Mistral replication). No cross-model pooling.

### 5.2 Tests (identical implementations in `code/w5_analysis.py`, frozen)

1. **Paired exact McNemar** (two-sided, `2·Σ_{k≤min(b,c)} C(n,k)/2^n`) for each 2-cell contrast:
   (a) pair-level correctness discordance (fixed = A correct & B wrong, broken = A wrong & B correct);
   (b) answer-direction discordance (b = A YES/B NO, c = A NO/B YES).
2. **Dispute-cluster bootstrap** (27 dispute clusters; resample disputes with replacement, all pairs of a dispute
   together; 10,000 resamples; seed `20261226`; percentile 95% CI) of ΔF1 and ΔAcc for every contrast, including
   the linear combinations P1–P3, X1–X2.
3. **Dispute-level sign-flip test** on correctness net contributions
   `z_d = Σ_{i∈d} Σ_c w_c · 1[pred_c(i) correct]` for a contrast with coefficients `w` (P1–P3, X1–X2, S1–S4, E1–E4);
   exact enumeration when ≤ 16 informative disputes (`z_d ≠ 0`), otherwise Monte-Carlo 20,000 draws, seed `20261226`.
   For 2-cell contrasts the answer-direction sign-flip (paper convention: per-dispute #A YES/B NO − #A NO/B YES) is
   also reported as a secondary descriptive p.
4. **Multiplicity:** Holm step-down within the **primary family** {P1, P2, P3}; within the **secondary family**
   {S1, S2, S3, S4}. Exploratory contrasts and noise-floor contrasts carry no multiplicity claim.
5. **Decision rule (per model, primary family):** a contrast is **supported** iff
   (i) Holm-adjusted sign-flip p < 0.05 **and** (ii) the dispute-cluster bootstrap 95% CI of ΔF1 excludes 0 in the
   same direction. Otherwise it is "not supported (no detected effect)"; "no detected effect" is never reported as
   equivalence — the design MDE (Section 6) is quoted instead.
6. **No optional stopping / no re-prompting:** single look after all selected runs complete; resume only completes
   missing `pair_id`s. Any deviation from this protocol (prompt, model, decoding, analysis) is recorded in a
   DEVIATIONS log and reported in the supplement.

### 5.3 What each outcome will license (pre-committed reading)

* If **P3 interaction is supported**: the effect of removal depends on the cue (and vice versa); report the four cell
  values and the simple effects S1–S4 without a single "main effect" headline.
* If **P2 (cue) is supported and P1 (removal) is not**: the validity cue has a main effect under fixed prompt and
  greedy decoding, while passage removal does not — this is the clean version of R7 W5's label-display claim; the
  direction (toward YES or NO) is descriptive (F1 sign).
* If **P1 (removal) is supported**: removal has an effect under the fixed, unannounced prompt with greedy decoding —
  the first design that separates removal from prompt wording/decoding for this benchmark.
* If **no primary contrast is supported**: we report that, with the Qwen sample size (100 pairs / 27 disputes), at
  greedy decoding and a fixed system prompt, neither factor shows a detectable effect and the interaction is not
  detected; quote the MDE (minimum detectable effect ≈ 10–19 F1 points, Section 6). In that case the abstract-level
  claim "the validity cue acts as a framing cue" is **narrowed** to the stored confounded design and the factorial is
  reported as an inconclusive (underpowered) design, not as evidence for any factor.
* The field-only arm (`A0F`) answers Q3 directly ("validity= field only, no-gate system prompt") but is exploratory
  only: no confirmatory claim.

---

## 6. Power / minimum detectable effect (design-level MDE on this exact file)

Design-level simulation on this exact 100-pair / 27-dispute file (pair-level exact McNemar and dispute sign-flip
power, 1,000 replicates per grid point, seed `20261226`), anchored on the stored Qwen2.5-7B no-gate seed-0
predictions (F1 0.877, Acc 0.93, 27 disputes) to translate e into implied ΔF1 / ΔAcc.
`m` = discordant pairs placed uniformly at random; `p(A correct | discordant) = 0.5 + e/2`.

| Discordance rate | m | D | MDE e (pair McNemar) | implied ΔF1 | implied ΔAcc | MDE e (cluster sign-flip) | implied ΔF1 | implied ΔAcc |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.10 | 10 | 7 | 0.9 | +0.122 | +0.090 | 1.0 | +0.135 | +0.100 |
| 0.20 | 20 | 10 | 0.6 | +0.141 | +0.120 | 0.8 | +0.188 | +0.159 |
| 0.30 | 30 | 17 | 0.5 | +0.158 | +0.148 | 0.6 | +0.195 | +0.181 |

Reading: with 100 pairs and 27 disputes, the 80%-power MDE is about **12–19 F1 points** at the cluster level
(9–16 at the pair level). The notebook recomputes this table anchored on the actual `A0B0` greedy predictions
(`design_level_mde`, 1,000 replicates) and saves `w5_mde_design.json`. No equivalence margin is claimed.

---

## 7. Files written by the run

```
/kaggle/working/vigil_w5_outputs/
  preds_qwen2.5-7b-instruct__A0B0.jsonl          100 records
  preds_qwen2.5-7b-instruct__A1B0.jsonl          100
  preds_qwen2.5-7b-instruct__A0B1.jsonl          100
  preds_qwen2.5-7b-instruct__A1B1.jsonl          100
  preds_qwen2.5-7b-instruct__A0F.jsonl           100
  preds_qwen2.5-7b-instruct__A1F.jsonl           100
  preds_qwen2.5-7b-instruct__A0B0_T0.2_s0.jsonl  100   (noise arm)
  preds_qwen2.5-7b-instruct__A0B0_T0.2_s1.jsonl  100   (noise arm)
  preds_mistral-7b-instruct-v0.3__A0B0.jsonl     100
  preds_mistral-7b-instruct-v0.3__A1B0.jsonl     100
  preds_mistral-7b-instruct-v0.3__A0B1.jsonl     100
  preds_mistral-7b-instruct-v0.3__A1B1.jsonl     100
  preds_mistral-7b-instruct-v0.3__A0F.jsonl      100
  preds_mistral-7b-instruct-v0.3__A1F.jsonl      100
  run_meta.json
  w5_summary.json / w5_summary.md
  w5_mde_design.json
/kaggle/working/vigil_w5_results.zip
```

Each record: `experiment, protocol, run_id, arm, cell, model_key, pair_id, dispute_id, gold, pred, confidence,
supporting_doc_ids, shown_doc_ids, n_shown, validity_shown, system_prompt_sha256, user_prompt_sha256, decoding,
temperature, top_p, seed, parse_ok, tokens_in, tokens_out, elapsed_seconds, timestamp_utc, raw_output, mock`.

---

## 8. Expected GPU time (free Kaggle T4×2)

Anchored on the frozen open-weight Stage B timings of the same models and harness
(`outputs/extracted_status/openweight/run_timing.json`): Qwen 600 calls = 4,864.9 s (**8.1 s/call**);
Mistral 400 calls = 3,779.5 s (**9.4 s/call**), including model load.

| Arm | Model | Calls | Estimate |
|---|---|---:|---:|
| primary 4 cells | Qwen | 400 | ≈ 54 min |
| field 2 cells | Qwen | 200 | ≈ 27 min |
| noise 2 runs | Qwen | 200 | ≈ 27 min |
| **Qwen subtotal** | | **800** | **≈ 108 min + load ≈ 1.9 h** |
| primary 4 cells | Mistral | 400 | ≈ 63 min |
| field 2 cells | Mistral | 200 | ≈ 31 min |
| **Mistral subtotal** | | **600** | **≈ 95 min + load ≈ 1.6 h** |
| **Total** | | **1,400** | **≈ 3.4–4.3 h** (single session, 12 h limit) |

W5 prompts are the same length as the stored Stage B prompts (CORE is identical; B1 adds ~60 tokens of ` validity=`
headers + the cue sentence), `max_new_tokens=256` as stored. If the session is interrupted, rerunning the notebook
resumes from the per-run JSONLs.

---

## 9. Frozen artifacts

| File | Role |
|---|---|
| `w5-2x2-protocol.md` | this protocol |
| `code/w5_cells.py` | cells, prompt builders, digests, parsing, resume-safe run loop, `MockGenerator` |
| `code/w5_analysis.py` | metrics, exact McNemar, cluster bootstrap, sign-flip, Holm, design MDE, tables |
| `frozen/w5_prompts_frozen.json` | full prompt text + SHA-256 per cell + run list |
| `tests/test_w5_offline.py` | offline unit tests + mock end-to-end notebook execution |
| `notebooks/vigil_w5_2x2_factorial_kaggle.ipynb` | the Kaggle notebook (self-contained: embedded data + modules) |
| `LOCK-W5.sha256` | SHA-256 of every artifact above + source data |

## 10. Paper integration after the run (pre-committed)

* Report both models, the 2×2 cell table, P1–P3 with cluster CI + sign-flip p (+ Holm), S1–S4, the field arm and the
  noise-floor flip rate; state MDE and "open-weight (non-commercial), greedy decoding".
* Add one main-text paragraph to §5.2 / Appendix (new "W5 factorial" subsection) answering R7 Q3: cells
  `A0B0, A1B0, A0B1, A1B1, A0F, A1F` with the exact prompt diff.
* Never describe W5 numbers as GPT-4o or Gemini results; never pool them with the stored `T=0.2` runs.
