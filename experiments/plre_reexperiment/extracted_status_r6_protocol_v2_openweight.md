# VIGIL R6 Pre-Registered Protocol v2 — Open-Weight Extracted-Status End-to-End Test ($0)

**ID:** `VIGIL-EXTRACTED-STATUS-R6-v2-OPENWEIGHT`
**Registered (frozen):** 2026-12-25 00:25 KST — before any Stage A or Stage B open-weight run.
**Supersedes (operative version):** v1 `VIGIL-EXTRACTED-STATUS-R6-v1` (`extracted_status_r6_protocol.md`,
commit `dabb6c5`), which stays in the repository unchanged as the original registration.
**Repository base:** `leemgs/vigil` `main` (v1 registration commit `dabb6c5` + the v2 files committed together).

---

## 0. Why v2 — deviation from v1 (recorded, not hidden)

v1 registered a paid OpenRouter path: Stage A `openai/gpt-4o-2024-08-06` (T=0) and Stage B
`openai/gpt-4o-2024-08-06` (T=0.2, seeds 0–1) + `google/gemini-3.5-flash-lite` replication, hard
cap $5.00, using the vault named secret `OPENROUTER_API_KEY`.

On 2026-12-25 00:14 KST the first Stage A call returned **HTTP 401 `{"error":{"message":"User not
found.","code":401}}`**. `GET /api/v1/key` showed the vault key is a **management/provisioning
key** (`is_management_key=true`, `is_provisioning_key=true`), which OpenRouter documents cannot
make inference (chat-completions) calls, and `GET /api/v1/credits` showed
`total_credits=10, total_usage=10.205` (balance exhausted). No paid call succeeded; **spend $0.00**.

**User pivot (2026-12-25):** complete the experiment with **$0 free non-commercial research
compute** — free open-weight models on the Kaggle T4×2 weekly free quota — with **NO paid API
calls**. Therefore:

- **The frozen v1 classifier prompt, masking rules, candidate set, deterministic derivation rule,
  statistical procedures, hypotheses H1/H2/H3 and decision criteria are UNCHANGED.**
- Only the model transport / model families and the result file layout change: **open-weight local
  models** (`Qwen/Qwen2.5-7B-Instruct` primary; `mistralai/Mistral-7B-Instruct-v0.3` replication),
  the same models and decoding configuration as the paper's stored open-weight oracle runs
  (`outputs/openweight/{qwen2.5-7b-instruct,mistral-7b-instruct-v0.3}`, `scripts/run_openweight_eval.py`).
- **No result may be labeled GPT-4o or Gemini.** Every table/figure/paper sentence must say
  *open-weight (non-commercial)* and name Qwen2.5-7B-Instruct / Mistral-7B-Instruct-v0.3.
- Any v1-named GPT-4o/Gemini Stage B files are NOT run; the v1 analysis script
  `scripts/analyze_extracted_status_r6.py` stays frozen and unused for the open-weight run. The v2
  analysis script is `scripts/analyze_extracted_status_openweight_r6.py` and imports the v1
  statistical functions unchanged.

## 1. Compute, models, decoding, cost ($0)

- **Compute:** Kaggle Notebook with free **Nvidia Tesla T4 × 2** GPU (weekly quota ~30 h, free),
  internet enabled. **No paid API, no OpenRouter, no Kaggle AI Models spend ($0).** Other tasks'
  Kaggle tokens (`pickle-vigil-2nd-family-20261221`, `pickle-truthprint-r6-2a-20261224`,
  `KAGGLE_AUTH_CODE`) are not modified or deleted; this run uses its own temporary token
  `pickle-vigil-r6-extracted-20261225` (vault name `KAGGLE_API_TOKEN_403R6`), which is revoked after
  the run.
- **Stage A model:** `Qwen/Qwen2.5-7B-Instruct`, **4-bit NF4** (bitsandbytes, double quant,
  compute dtype bf16), greedy decoding (`do_sample=False`, temperature 0, `torch.manual_seed(0)`),
  `max_new_tokens=192`, one generation per pair (1,170 pairs). Prompt = the frozen v1 prompt
  (`SYSTEM_PROMPT` + `build_user_prompt` in `scripts/extract_authority_edges_r6.py`); only
  `case_name`, `court`, `decision_date`, `holding` of u and v are shown.
- **Stage B models:** `Qwen/Qwen2.5-7B-Instruct` 4-bit, `T=0.2`, `top_p=0.9`, `seed ∈ {0,1}`,
  `max_new_tokens=256`; systems `gate_only_matched`, `gate_only`, `vigil_full` on
  `data/plre_test_100.extracted_status.jsonl` (3 × 2 × 100 = 600 calls). Replication:
  `mistralai/Mistral-7B-Instruct-v0.3` 4-bit, same decoding, `seed ∈ {0,1}`, systems
  `gate_only_matched`, `vigil_full` (2 × 2 × 100 = 400 calls). Both use the existing
  `scripts/run_openweight_eval.py` and the unchanged prompts of `scripts/prompts.py`; the decoding
  configuration is identical to the stored 5-seed open-weight oracle runs.
- `vigil_no_gate` is **status-invariant** (no passage is dropped and no validity label is shown), so
  the stored oracle open-weight `vigil_no_gate` predictions
  (`outputs/openweight/<slug>/preds_vigil_no_gate_seed{0,1}.jsonl`) are the B condition for both
  Qwen and Mistral (same convention as v1). No extra `vigil_no_gate` calls are made.
- Token counts (`tokens_in`, `tokens_out`) and wall-clock seconds are stored per call / in
  `run_info.json`; GPU minutes are reported. `cost_usd = 0.0` throughout.

## 2. Stage A — extraction protocol (frozen v1 rules)

- **Masking:** only `case_name`, `court`, `decision_date`, `holding` (per authority, for u and v).
  Masked: `doc_id`, `docket`, `validity_status`, `treatment_note`, `verification`, all graph/interval/
  query-state files, passage labels, gold labels.
- **Candidate set:** all ordered pairs `(u,v)` of the 49 authorities with
  `decision_date(u) > decision_date(v)` = **1,170** (12 ordered same-date pairs excluded);
  deterministic sort `(decision_date(u), case_name(u), doc_id(u), decision_date(v), case_name(v), doc_id(v))`.
- **Prompt:** frozen v1 `SYSTEM_PROMPT` + `build_user_prompt(u, v)` verbatim (same JSON schema:
  relation ∈ {reverses, vacates, supersedes, not_followed, narrows, distinguishes, none},
  action_date, quote).
- **Parsing / failures (open-weight adaptation):** the generated text is parsed as a JSON object
  (direct `json.loads`, else the first balanced `{...}`); `relation` must be one of the seven strings
  and `action_date` a valid `YYYY-MM-DD` date (else null). Greedy decoding is deterministic, so a
  parse failure is not retried: it is stored as `relation="none"`, `parse_ok=false` and counted.
  `raw_output` is stored for audit.
- **Outputs:** `outputs/extracted_status/edge_extractions.jsonl` (1,170 records: u, v, relation,
  action_date, quote, parse_ok, attempts=1, tokens_in, tokens_out, cost_usd=0.0,
  provider=`hf-local-4bit`, model, temperature=0.0, seed=0, timestamp_utc, raw_output),
  `outputs/extracted_status/edge_extraction_run_meta.json` (model, HF commit hash, quantization,
  elapsed seconds, GPU info, prompt SHA-256), `edge_extraction_prompt.txt`.
- **Derivation:** the frozen v1 rule (`scripts/derive_extracted_status_r6.py`, unchanged):
  `edge_date = action_date if valid else decision_date(u)`; `closing = {reverses, vacates,
  supersedes, not_followed}`, `narrowing = {narrows}`, `cautionary = {distinguishes}`;
  `status(v,t_q) = open if decision_date(v) > t_q; else closed if any closing edge ≤ t_q; else
  narrowed if any narrowing edge ≤ t_q; else cautionary if any cautionary edge ≤ t_q; else open`.
  Writes the NEW file `data/plre_test_100.extracted_status.jsonl` (original confirmed file untouched)
  and sidecars `extracted_status_instances.csv` (243 rows), `extracted_query_states.csv` (1,274
  rows), `extracted_edges.csv`, `derive_meta.json`.

## 3. Stage B — end-to-end inference protocol

- **Input:** `data/plre_test_100.extracted_status.jsonl` only (the oracle file is never used for
  gating or labels in Stage B calls).
- **Qwen2.5-7B-Instruct:** systems `gate_only_matched`, `gate_only`, `vigil_full`; seeds 0–1;
  outputs `outputs/extracted_status/openweight/qwen2.5-7b-instruct/preds_{system}_seed{seed}.jsonl`.
- **Mistral-7B-Instruct-v0.3:** systems `gate_only_matched`, `vigil_full`; seeds 0–1;
  outputs `outputs/extracted_status/openweight/mistral-7b-instruct-v0.3/preds_{system}_seed{seed}.jsonl`.
- `vigil_no_gate` (both models, seeds 0–1) = stored oracle open-weight predictions
  `outputs/openweight/<slug>/preds_vigil_no_gate_seed{seed}.jsonl`.
- Prompts are token-for-token identical to `scripts/prompts.py`; records follow the existing
  `run_openweight_eval.py` schema (`experiment=openweight_plre`, `provider=hf-local`, `model`,
  `temperature=0.2`).
- **Single look:** all Stage A calls complete before derivation; all Stage B calls complete before
  analysis; no prompt/condition change after the first call.

## 4. Statistics, hypotheses and decisions (identical to v1)

- Pair unit `pair_id`, cluster unit `dispute_id` (27 disputes). Pooled seeds 0–1 = concatenated
  stratum-pair observations (n=200), F1 recomputed on pooled predictions; dispute-cluster bootstrap
  resamples disputes within each seed stratum (all pairs of a dispute together).
- Dispute-cluster bootstrap: `N_BOOT=10,000`, `seed=20261224`; 95% CI = [2.5, 97.5] percentiles;
  90% CI = [5, 95] percentiles; bootstrap SD = std(ddof=1).
- TOST at margin **δ=0.08**: `p = max((#boot<=-0.08 +1)/(N+1), (#boot>=+0.08 +1)/(N+1))`;
  **PASS iff TOST p < 0.05** (90% cluster CI inside (−0.08, +0.08)). Smallest supported margin =
  max(|5th pct|, |95th pct|).
- Exact two-sided pair McNemar p; dispute sign-flip (exact when ≤16 informative disputes, else MC
  20,000 seed 20261222); pair bootstrap 95% CI (n=10,000, seed 101) for context.
- **H1 / E1 (confirmatory, primary):**
  `ΔF1 = F1(gate_only_matched_extracted, Qwen2.5-7B, seeds 0–1 pooled) − F1(vigil_no_gate, Qwen2.5-7B, seeds 0–1 pooled)`.
  PASS iff TOST p<0.05 at δ=0.08 → “with the open-weight extracted-status gate, no matched-prompt
  gain is reproduced within ±8 F1 points”. If not PASS: report a positive gain if the 95% cluster
  CI excludes 0 above, a loss if below, else inconclusive (CI + TOST result). Per-seed E1 reported.
- **H2 (confirmatory):** `ΔF1(extracted − oracle | gate_only_matched)`, **Qwen2.5-7B seed 0,
  100 pairs**, paired by pair_id, dispute-cluster bootstrap 10,000 (seed 20261224); **one-sided 95%
  upper bound = 95th percentile of the bootstrap distribution**; **PASS iff upper bound ≤ 0**.
  Seed 1 (100 pairs) and seeds 0–1 pooled are secondary; Mistral seed 0/1 are exploratory.
- **H3 (descriptive):** identical v1 evaluation — edge detection against the 12 gold edges
  (primary L2 kind-consistent P/R/F1 with Wilson 95% CIs; L1 pair, L3 exact secondary; closing 9 /
  weakening 3), 243-instance status accuracy + 4×4 confusion + closed 2×2, 1,274 query-state cells;
  “reproduces P2-level layer” if accuracy ≥ 0.80; “degenerate” if < 0.50.
- **Exploratory:** extracted Qwen `gate_only` vs no gate, `vigil_full` vs no gate, `vigil_full` vs
  `gate_only`; extracted Mistral `gate_only_matched` vs no gate, `vigil_full` vs no gate; Mistral H2;
  oracle counterparts (Qwen/Mistral, stored runs) side by side; input-change decomposition for E1;
  gate mechanism (dropped-set agreement, 243-passage closed 2×2).

## 5. Frozen artifacts (v2)

- Run: `scripts/run_extracted_status_stage_a_openweight_r6.py` (Stage A, local HF 4-bit),
  `scripts/run_openweight_eval.py` (Stage B, unchanged), `scripts/derive_extracted_status_r6.py`
  (v1 frozen, unchanged).
- Analysis: `scripts/analyze_extracted_status_openweight_r6.py` (imports v1 functions from
  `scripts/analyze_extracted_status_r6.py` unchanged).
- Notebook: `notebooks/vigil_extracted_status_r6_kaggle.ipynb`.
- SHA-256 of the v2 files and the unchanged v1 files: `extracted_status_r6_LOCK_v2.sha256`.
- Deviations: `outputs/extracted_status/DEVIATIONS.md` (includes the v1 → v2 pivot and any runtime
  deviations).

## 6. Honest-reporting commitments

- Report H1/H2/H3 outcomes honestly whether pass or fail; print every registered contrast; no
  cherry-picking of seeds/models; no fabricated numbers, annotations, citations, or model outputs.
- State clearly in the paper and summary that this is an **open-weight (non-commercial)
  extracted-status end-to-end evaluation** on the same 100 pairs; the oracle rows remain the
  released-registry gate; the 100-pair/27-dispute MDE (9–18 points) and the wide 12-edge intervals
  remain; the subgraph-only extractor cannot reproduce oracle weakened statuses whose source edge
  lies outside the released 12-edge subgraph.
