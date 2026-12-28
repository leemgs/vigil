# VIGIL R6 Pre-Registered Protocol — Extracted-Status End-to-End Test

**ID:** `VIGIL-EXTRACTED-STATUS-R6-v1`
**Registered (frozen):** 2026-12-25 00:10 KST — before any Stage A or Stage B model call.
**Repository base commit:** `b7fa6cc` (`leemgs/vigil`, `main`, R5 submission state).
**Scope:** one experiment with two stages on the released 100-pair primary benchmark
`data/plre_test_100.confirmed.jsonl`:
- **Stage A** — new extraction of treatment relations from the 49-authority registry using only
  non-oracle fields, then deterministic derivation of point-in-time validity statuses
  (`data/plre_test_100.extracted_status.jsonl`, a NEW file).
- **Stage B** — end-to-end LLM inference on the extracted-status file (GPT-4o seeds 0–1;
  Gemini 3.5 Flash-Lite replication seeds 0–1).

This protocol directly answers R4 **W2** and **Q1** (“no extracted-status end-to-end run exists”).
It creates no human labels, no fabricated numbers, and no new citations.

---

## 1. Budget, provider, models, and pricing

- **Hard spend cap: $5.00 USD total.** Provider: **OpenRouter**
  (`https://openrouter.ai/api/v1/chat/completions`), authenticated with the vault named secret
  **`OPENROUTER_API_KEY`** (its workspace budget on 2026-12-25 was limit $5.00, remaining $5.00,
  reset 2026-12-28T00:00Z). No other vault secret, no OpenReview, no Kaggle.
- **Model slugs and live pricing verified on OpenRouter `/api/v1/models` on 2026-12-25**
  (USD per 1M tokens):
  - `openai/gpt-4o-2024-08-06` — input **$2.50**, output **$10.00** (context 128,000).
  - `google/gemini-3.5-flash-lite` — input **$0.30**, output **$2.50** (context 1,048,576).
    *Model-selection note:* OpenRouter also lists `google/gemini-2.5-flash-lite` ($0.10/$0.40), but
    the repository's cross-model anchor model is **Gemini 3.5 Flash-Lite**
    (`scripts/run_crossmodel.py`, `outputs/crossmodel_summary.md`). The slug
    `google/gemini-3.5-flash-lite` is the exact matching Flash-Lite model (same name and list price
    as the anchor). `google/gemini-2.5-flash-lite` is NOT used.
- **Spend tracking.** Every OpenRouter request sets `"usage": {"include": true}`; the returned
  `usage.cost` (USD) is stored per call as `cost_usd`. If a response omits `cost`, the cost is
  estimated from token counts at the prices above. Each script writes cumulative
  `tokens_in`, `tokens_out`, `cost_usd` (and `run_meta.json`). The OpenRouter `/api/v1/key` usage is
  recorded alongside for a cross-check.
- **Stop rules (abort cleanly, leave a truthful partial record):**
  - Stage A: before submitting a pair, project `spent + remaining × mean_cost_per_call + $0.80`
    (the $0.80 Stage B reserve). `mean_cost_per_call` is the observed mean over completed calls, or
    the conservative prior **$0.0030** before 20 calls. If the projection exceeds `$5.00`, stop
    scheduling; in-flight responses are still drained and written.
  - Stage B: before each condition/seed (or chunk), project total spend including observed token
    means of the oracle runs at the live prices; if `> $5.00`, stop and report the completed part.
  - Any pair without a completed Stage A record is treated as `relation = "none"` (no edge) for
    derivation; the count is reported.
- Expected spend: Stage A ≈ $2.25 (1,170 × ≈550 in / ≈55 out), Stage B GPT-4o ≈ $0.65
  (600 calls), Gemini ≈ $0.07 (400 calls); total ≈ **$3.0**, cap **$5.00**.

### Unchanged frozen files (SHA-256 at registration)

| file | SHA-256 |
|---|---|
| `data/plre_test_100.confirmed.jsonl` | `f642fd29879ac2768bfd2359312b64f48c73ed4dca686bc005b18cec7e8de6c6` |
| `data/authorities_2020_2025.csv` | `87a628001e99884acdbfd3cb144dfaed2de62b168de3490d62a05cf65846e403` |
| `data/authority_graph_edges.csv` | `92ebdd2f6a82ed379ab8499bc32641df3d2c994fa597e5b52986109019d29549` |
| `data/authority_query_states.csv` | `be5a4e8404e8a50f42a47937de0a2af39ca23998a05abe1e9972612a485b6139` |
| `data/support_gate_frozen_rule.json` | `26ed88d31614d17294bc549f45c039f4333d59017cf70c3e41fbd4a3c13274d5` |

`data/plre_test_100.confirmed.jsonl` is never modified; the derived layer is written only to the
new file `data/plre_test_100.extracted_status.jsonl`.

---

## 2. Stage A — extraction protocol (frozen)

### 2.1 Masking (what the extractor may see)

**Shown** for each of the 49 authorities (`data/authorities_2020_2025.csv`), and ONLY these four
fields: `case_name`, `court`, `decision_date`, `holding`.

**Masked (never shown to the extractor):** `doc_id`, `docket`, `validity_status`,
`treatment_note`, `verification`, `data/authority_graph_edges.csv`,
`data/authority_validity_intervals.csv`, `data/authority_query_states.csv`, every passage-level
`validity_status`/`text`/`rank`/`score`, every gold label, and all prediction files.

### 2.2 Candidate set (deterministic, gold-free)

All ordered pairs `(u, v)` of distinct authorities with
`decision_date(u) > decision_date(v)` (u = later/source, v = earlier/target).
49 × 48 = 2,352 ordered pairs minus the 12 ordered pairs with equal dates — 6 unordered same-date
pairs (`t_fox_2015`/`t_fox_2015b` 2015-08-25; `t_oracle_fedcir_2018`/`t_oracle_fedcir_2018b`
2018-03-27; `d_gonzalez_2021`/`d_gonzalez_2021b` 2021-06-22; `t_warhol_2023`/`d_gonzalez_2023`
2023-05-18; `t_rawstory_2024`/`t_rawstory_2024b` 2024-11-07; `t_nyt_2025`/`t_dailynews_2025`
2025-04-04), excluded by the strict inequality — = **1,170 pairs**.
Deterministic order: sort key `(decision_date(u), case_name(u), doc_id(u),
decision_date(v), case_name(v), doc_id(v))` ascending (doc_id breaks ties such as
`t_fox_2015`/`t_fox_2015b`). No gold edge, query date or validity field is used to select pairs.

### 2.3 Frozen classifier prompt (verbatim; 1 presentation, no edits)

**System message**

```
You are a legal citation-graph classifier. Given two judicial authorities, u and v, where u was decided after v, decide whether u negatively treats v and, if so, which treatment relation holds.

Choose exactly one relation:
- reverses: u reverses v (or a judgment of v) on appeal or review.
- vacates: u vacates v (or a judgment of v).
- supersedes: u supersedes v.
- not_followed: u declines to follow v (e.g., another court refuses to follow it).
- narrows: u narrows, limits, or materially restricts a rule or holding of v.
- distinguishes: u distinguishes v without narrowing it.
- none: there is no such negative treatment relation between u and v.

Rules:
- Judge the relation from the authorities' names, courts, decision dates, and holdings, together with your legal knowledge about these authorities and how later courts have treated them.
- Return relation "none" unless a negative treatment relation is supported.
- action_date: the date (YYYY-MM-DD) on which the treatment takes effect. Use u's decision_date if no other date is given; null if relation is "none".
- quote: a verbatim excerpt copied from u's holding that supports the relation; if nothing in u's holding supports it, return "".
- Respond with a single JSON object only:
  {"relation": "reverses"|"vacates"|"supersedes"|"not_followed"|"narrows"|"distinguishes"|"none", "action_date": "YYYY-MM-DD"|null, "quote": "..."}
```

**User message** (built by `build_user_prompt(u, v)` in `scripts/extract_authority_edges_r6.py`)

```
u (later authority):
case_name: {u.case_name}
court: {u.court}
decision_date: {u.decision_date}
holding: {u.holding}

v (earlier authority):
case_name: {v.case_name}
court: {v.court}
decision_date: {v.decision_date}
holding: {v.holding}

Classify how u treats v. Respond with the JSON object only.
```

**Call configuration:** `openai/gpt-4o-2024-08-06`, `temperature = 0`, `seed = 0`,
`response_format = {"type": "json_object"}`, `max_tokens = 300`, one call per pair
(1,170 calls). Transport retries: up to 5 attempts (backoff) for HTTP 429/5xx or network errors.
JSON validation: `relation` must be one of the seven strings; if not, the identical prompt is
retried up to 5 total attempts; a persistently invalid response is stored as
`relation = "none"`, `parse_ok = false` (count reported). `action_date` is kept if it is a valid
`YYYY-MM-DD` date, otherwise `null`. `quote` is stored as returned (free text).
The extractor may use its parametric legal knowledge; that is its general capability, not an
oracle-field leak, and is recorded as a limitation.

### 2.4 Frozen deterministic status derivation

For each **predicted** edge `(u → v, relation)` with `parse_ok = true` and
`relation ∈ {reverses, vacates, supersedes, not_followed, narrows, distinguishes}`:

- `edge_date` = `action_date` if it is a valid ISO `YYYY-MM-DD` date, otherwise
  `decision_date(u)`.
- `kind` = `closing` for `{reverses, vacates, supersedes, not_followed}`;
  `narrowing` for `{narrows}`; `cautionary` for `{distinguishes}`.

For authority `v` at query date `t_q`:

1. if `decision_date(v) > t_q` → **open** (not yet decided);
2. else if any predicted `closing` edge into `v` has `edge_date ≤ t_q` → **closed**;
3. else if any predicted `narrowing` edge into `v` has `edge_date ≤ t_q` → **narrowed**;
4. else if any predicted `cautionary` edge into `v` has `edge_date ≤ t_q` → **cautionary**;
5. else → **open**.

For each of the 243 passage instances in the 100 pairs, `validity_status` is replaced by
`status(doc_id, query_date)`; the original oracle value is retained as
`validity_status_oracle`. The 1,274 query-state cells (49 authorities × 26 query dates) are
derived by the same rule.

### 2.5 Stage A outputs (frozen names)

- `data/plre_test_100.extracted_status.jsonl` (new, committed; 100 rows; original fields unchanged
  except the replaced `validity_status`, plus `validity_status_oracle` and top-level
  `status_layer = "extracted_status_r6"`).
- `outputs/extracted_status/edge_extractions.jsonl` (1,170 raw records: relation, action_date,
  quote, parse_ok, attempts, tokens_in, tokens_out, cost_usd, provider, model, temperature, seed,
  timestamp_utc).
- `outputs/extracted_status/edge_extraction_run_meta.json`, `edge_extraction_prompt.txt`.
- `outputs/extracted_status/extracted_status_instances.csv` (243 rows),
  `extracted_query_states.csv` (1,274 rows), `extracted_edges.csv`, `derive_meta.json`.

### 2.6 Stage A evaluation (H3, descriptive — not confirmatory)

- **Edge detection against the 12 released gold edges** (`data/authority_graph_edges.csv`; 9
  closing + 3 weakening). With `n_pred` = number of predicted negative-treatment edges among the
  1,170 pairs:
  - **L2 kind-consistent (primary):** a gold edge is detected when the same ordered pair `(u,v)`
    is predicted with a relation of the same kind class (`closing` vs `weakening`); precision
    = TP / n_pred, recall = TP / 12, F1; Wilson 95% CIs for recall and precision; also separately
    for the 9 closing and 3 weakening gold edges.
  - **L1 pair match** (any of the 6 negative relations on the gold pair) and **L3 exact relation**
    are reported alongside, as descriptive secondary levels.
- **Point-in-time status accuracy on the 243 passage instances:** compare
  `status_extracted` with the oracle passage `validity_status`; overall accuracy with Wilson 95%
  CI; 4×4 confusion matrix (oracle rows × extracted columns); per-oracle-class recall;
  closed-detection 2×2 (TP/FN/FP/TN).
- **Query-state cells (1,274):** 4-class agreement where the oracle cell is `closed` if
  `closed_at_tq = true` else the registry `validity_status` (and `open` if not decided); plus
  binary closed agreement vs `closed_at_tq`; authority-level agreement at 2025-09-01. Descriptive.
- **Pre-registered H3 reading:** point estimate ≥ 0.80 → “reproduces the P2-level extracted
  layer”; < 0.50 → “degenerate extraction” (Stage B then read as a lower bound only); otherwise
  state the value without either label.

---

## 3. Stage B — end-to-end inference protocol (frozen)

- **Input:** `data/plre_test_100.extracted_status.jsonl` (only file read; the oracle file is not
  used for gating or label display in any Stage B call).
- **Systems and prompts:** existing `scripts/run_plre_infer.py` and `scripts/prompts.py` are
  unchanged; prompts are token-for-token identical to the oracle run
  (`SYSTEM_PLRE_GATED`, `SYSTEM_PLRE_GATE_ONLY`, `SYSTEM_PLRE_UNGATED`, `user_plre`).
  - `gate_only_matched`: drop passages with `validity_status == "closed"`; no labels; no-gate
    system prompt (the **E1** condition).
  - `gate_only`: drop extracted-closed passages; gate-only system prompt (exploratory).
  - `vigil_full`: drop extracted-closed passages; show extracted labels (exploratory).
- **GPT-4o run:** `openai/gpt-4o-2024-08-06`, `temperature = 0.2` (`PLRE_TEMP_CTRL`),
  `seed ∈ {0, 1}`, 100 pairs → 3 systems × 2 seeds = 600 calls; `max_tokens = 400`;
  outputs in `outputs/extracted_status/preds_{system}_seed{seed}.jsonl`.
- **Gemini replication:** `google/gemini-3.5-flash-lite`, `temperature = 0.2`, `seed ∈ {0, 1}`,
  systems `gate_only_matched`, `vigil_full` (400 calls); outputs in
  `outputs/extracted_status/crossmodel/preds_gemini-3.5-flash-lite_{system}_seed{seed}.jsonl`.
- **`vigil_no_gate` comparison condition is status-invariant** (`validity_status` is never
  displayed and no passage is dropped), so the stored oracle `vigil_no_gate` predictions
  (`outputs/preds_vigil_no_gate_seed{0,1}.jsonl` for GPT-4o;
  `outputs/crossmodel/preds_gemini-3.5-flash-lite_vigil_no_gate_seed{0,1}.jsonl` for Gemini) are
  the B condition. No extra `vigil_no_gate` calls are made.
- OpenRouter transport adaptation lives in `scripts/llm_client.py` (env `PLRE_PROVIDER=openrouter`),
  `scripts/run_plre_infer.py` (adds `--out-dir/--seeds/--workers/--max-seconds`; same prompts and
  per-pair logic) and `scripts/run_crossmodel.py` (OpenRouter key + usage cost). Prompts unchanged.
- **Single look:** all Stage A calls complete before derivation; all Stage B calls complete before
  analysis. No prompt/condition change is made after the first call. Any deviation is appended to
  `outputs/extracted_status/DEVIATIONS.md` (and a new `_v2` file if rules change; v1 stays the
  primary decision).

### 3.1 Contrast definitions and statistics (identical to `analyze_dispute_clustered.py` / `analyze_equivalence_tost.py`)

- Pair unit: `pair_id`; cluster unit: `dispute_id` (27 disputes in the 100-pair set).
- **Pooled seeds 0–1 convention** (same as the paper's API-pooled rows): the stratum-pair
  observations of seed 0 and seed 1 are concatenated (n = 200), F1 is recomputed on the pooled
  predictions of each condition; the dispute-cluster bootstrap resamples disputes with replacement
  *within each seed stratum* (all pairs of a dispute enter together) and recomputes pooled ΔF1.
- **Dispute-cluster bootstrap:** `N_BOOT = 10,000`, `seed = 20261224` (as `analyze_equivalence_tost.py`).
  95% CI = 2.5/97.5 percentiles; 90% CI = 5/95 percentiles; bootstrap SD = std(ddof=1).
- **TOST (H1):** equivalence margin **δ = 0.08**. `p_lower = (#boot <= -0.08 + 1)/(N+1)`,
  `p_upper = (#boot >= +0.08 + 1)/(N+1)`, `TOST p = max(p_lower, p_upper)`.
  **PASS iff TOST p < 0.05** (equivalently, the 90% cluster CI lies inside (−0.08, +0.08)).
  “Smallest supported margin” = max(|5th pct|, |95th pct|), reported as the attained band.
- **Pair inference:** exact two-sided McNemar p from discordant counts `b` (A=YES, B=NO) and
  `c` (A=NO, B=YES); fixed/broken = pairs where A is correct and B is not, and inversely.
  Pair-level paired bootstrap 95% CI (`n_boot = 10,000`, seed 101) is reported for context.
- **Dispute sign-flip:** each dispute contributes its net discordant count summed over strata;
  exact enumeration when ≤ 16 informative disputes, otherwise fixed-seed Monte Carlo 20,000 (seed 20261222).

### 3.2 Hypotheses and pre-registered decisions

- **H1 (confirmatory, primary endpoint E1).**
  `ΔF1 = F1(gate_only_matched_extracted, GPT-4o seeds 0–1 pooled) − F1(vigil_no_gate, GPT-4o seeds 0–1 pooled)`.
  - **PASS:** TOST p < 0.05 at δ = 0.08 (90% cluster CI inside ±0.08) → “with deployed
    extracted-status gating, no matched-prompt gain is reproduced within ±8 F1 points”.
  - If not PASS: if the 95% cluster CI excludes 0 and ΔF1 > 0 → report a measured positive gain
    (claim upgraded); if it excludes 0 and ΔF1 < 0 → report a measured loss; otherwise
    **inconclusive** (report CI and TOST result).
  - Per-seed E1 estimates are reported alongside (exploratory).
- **H2 (confirmatory upper-bound consistency).**
  `ΔF1(extracted − oracle | gate_only_matched)`, GPT-4o seed 0, 100 pairs, paired by pair_id.
  Dispute-cluster bootstrap 10,000 (seed 20261224); **one-sided 95% upper bound = 95th percentile
  of the bootstrap distribution**. **PASS iff upper bound ≤ 0** (the extracted gate is not better
  than the oracle gate). If it fails, report the violation and inspect for leakage or chance
  (the seed-1 20-pair distractor subset is descriptive only).
- **H3 (descriptive, Stage A):** see §2.6.

### 3.3 Exploratory (non-confirmatory) analyses

- Extracted `gate_only` (announced prompt) vs `vigil_no_gate`, extracted `vigil_full` vs
  `vigil_no_gate`, extracted `vigil_full` vs `gate_only` (label display), GPT-4o pooled seeds 0–1.
- Oracle counterpart contrasts on the same statistics for side-by-side comparison.
- Gemini 3.5 Flash-Lite replication: extracted `gate_only_matched` vs `vigil_no_gate`,
  extracted `vigil_full` vs `vigil_no_gate` (pooled seeds 0–1), and Gemini H2 (seed 0 and seed 1,
  100 pairs each, extracted vs oracle `gate_only_matched`).
- Input-change decomposition for E1: pairs where extracted and no-gate shown passages are
  identical vs different, and discordant-answer counts in each cell.
- Gate mechanism: counts of pairs with the same/extra/fewer dropped passages and the 243-passage
  closed 2×2 (extracted vs oracle).

---

## 4. Frozen artifacts

- Extraction script: `scripts/extract_authority_edges_r6.py` (prompt constant + `build_user_prompt`).
- Derivation script: `scripts/derive_extracted_status_r6.py`.
- Analysis script: `scripts/analyze_extracted_status_r6.py` (all decision rules above).
- Stage B runner: `scripts/run_plre_infer.py`, `scripts/run_crossmodel.py`, `scripts/llm_client.py`
  (OpenRouter transport only; prompts unchanged).
- SHA-256 of every frozen file: `experiments/plre_reexperiment/extracted_status_r6_LOCK.sha256`.

## 5. Deviations

Recorded in `outputs/extracted_status/DEVIATIONS.md` in time order (empty until execution).

## 6. Honest-reporting commitments

- Report the pre-registered verdicts whether they pass or fail; no cherry-picking of seeds or
  outcomes; all contrasts listed in §3 are printed.
- No fabricated numbers, annotations, citations, or model outputs; every number is derived from
  stored JSON/CSV files and reproduced by `scripts/analyze_extracted_status_r6.py`.
- Limitations stated in the paper: the extraction sees only registry holding summaries (not full
  opinions); parametric legal knowledge is allowed and noted; the 49-authority subgraph misses
  oracle weakening statuses whose source edge lies outside the released 12-edge subgraph; 12 gold
  edges give wide Wilson intervals; the 100-pair/27-dispute design keeps its 9–18 point MDE.
