# Prospective unseen evaluation set — VIGIL-SUPPORT-GATE-PROSPECTIVE-v1 (candidate freeze)

Built 2026-12-23 from the public CourtListener REST API v4. This directory holds the **new unseen candidate set** for the pre-registered confirmatory evaluation of the frozen support gate (`VIGIL-SUPPORT-GATE-v1`, rule SHA-256 `4953d204…`; protocol SHA-256 `d19641de…`). The primary 100-pair benchmark (`data/plre_test_100.confirmed.jsonl`) and `data/support_gate_frozen_rule.json` were **not** modified (their SHA-256 values are checked by `scripts/validate_prospective_candidates.py`).

## Status

- **No prospective model run has been executed** (zero prospective runs at freeze time).
- **Gold labels are proposals** (`label_status: "proposed"`), exactly as in the original 100-pair build; the author confirms them before scoring.
- **Validity statuses are frozen** for the 30 new authorities in `prospective_authorities_registry.csv` (freeze date 2026-12-23; hashes in `prospective_freeze_manifest.json`).
- No `git push` and no `paper/main.pdf` change was made by this work.

## Files

| file | contents |
|---|---|
| `plre_prospective_candidates.jsonl` | 100 candidate pairs (`plre_p00001`–`plre_p00100`), five archetypes × 20 |
| `prospective_authorities_registry.csv` | 30 new authorities with CourtListener id/URL, court, docket, decision date, validity status, holding summary, verification |
| `prospective_dispute_clusters.csv` | 28 new dispute clusters (`dp_*`) with pair counts, archetypes, query-date range |
| `prospective_freeze_manifest.json` | SHA-256 of the three files above + frozen rule/protocol hashes + counts |
| `prospective_courtlistener_verification.json` | live re-verification of all 30 authorities against CourtListener v4 |
| `PROSPECTIVE_PROTOCOL.md` | this document |

## Counts and design

- Pairs: **100**; new dispute clusters: **28** (primary set: 100 pairs / 27 disputes; combined 200 pairs / 55 disputes).
- Archetypes: deployment / product liability 20, model-weight release 20, output reproduction 20, privacy / publicity 20, training-data ingestion 20
- Gold (proposed): YES 42 / NO 58; calibration split 20 pairs (15 YES / 5 NO), held-out 80.
- Authority statuses: cautionary 2, closed 1, narrowed 5, open 22
- Every pair has 2–3 passages, every passage `decision_date <= query_date`, every passage carries `courtlistener_id`, `courtlistener_url`, `verified_at` (2026-12-23T07:01:34Z) and the row carries `primary_courtlistener_id`, `primary_courtlistener_url`, `primary_case_name`, `primary_decision_date`, `verified_at`.
- `prospective_split` is `calibration` for 20 pre-registered pairs (15 gold-YES whose top-ranked authority is open + 5 gold-NO) and `heldout` for the other 80. Acceptance requires **zero gold-YES false abstentions on the calibration split** and ≤ 2% overall.
- No pair has a closed-authority stale distractor: no new dispute yielded a reversed/superseded decision whose direction differs from the operative ruling. Non-open statuses (narrowed/cautionary/closed) still exercise the gate because some pairs cite only narrowed/cautionary passages.

## Overlap check against the primary 100-pair benchmark

Verified by `scripts/validate_prospective_candidates.py`:
- dispute ids: `dp_*` vs the 27 `d_*` — **0 overlap**
- authority doc_ids vs the 49 `authorities_2020_2025.csv` — **0 overlap**
- CourtListener cluster ids vs `outputs/courtlistener_audit.json` — **0 overlap**
- case names and dockets — **0 overlap**

## CourtListener verification

- `scripts/verify_prospective_courtlistener.py` re-queried all 30 cluster ids on 2026-12-23: **30/30 found, 30/30 decision-date match**, docket match 29 (the only authority without a CourtListener docket number is `t_perplexity_news_2025`: the cluster exposes docket id 75187305 but no docket number string; court, date and 797 F. Supp. 3d 305 were confirmed).
- Holding text is an author-written summary of the public opinion (not a verbatim quotation). No commercial citator content is used.

## Frozen hashes

```
frozen_rule_sha256                  4953d2040070d7776dd4a1d0a4796ae16e2c83317f6397dadde10dfe35efe582
prospective_protocol_sha256        d19641de9e8f88b2b82e96baf783d3ad043e321a04c635afba96f6bd578e4130
support_gate_frozen_rule.json sha  26ed88d31614d17294bc549f45c039f4333d59017cf70c3e41fbd4a3c13274d5
plre_test_100.confirmed.jsonl sha  f642fd29879ac2768bfd2359312b64f48c73ed4dca686bc005b18cec7e8de6c6
plre_prospective_candidates.jsonl   7a44911547abc4804648cc37c1703d8023f7f88dc318b2366708b60d312f0c80
prospective_authorities_registry.csv 3f04a195fd275c467411cf9a3e2cef56bfe58beb996b65e223dfd940321c8c7e
prospective_dispute_clusters.csv    32b9ea3ba40e67cbfacc36f9060930ce1723fe5009407d007b21b6ebc8d6f132
```

## 28 new disputes and 30 authorities

| dispute | pairs | gold YES/NO | authorities | court(s) | decision date(s) |
|---|---:|---:|---|---|---|
| dp_google_genai | 14 | 5/9 | `t_google_genai_2025` | N.D. Cal. | 2025-09-11 |
| dp_perplexity_news | 11 | 9/2 | `t_perplexity_news_2025` | S.D.N.Y. | 2025-08-21 |
| dp_reddit_anthropic | 7 | 3/4 | `t_reddit_anthropic_2026` | N.D. Cal. | 2026-03-30 |
| dp_xcorp_brightdata | 4 | 0/4 | `t_xcorp_brightdata_2024`; `t_xcorp_brightdata_2025` | N.D. Cal. | 2024-05-09; 2025-04-18 |
| dp_cengage_google | 8 | 4/4 | `t_cengage_google_2025` | S.D.N.Y. | 2025-06-04 |
| dp_helena_google | 4 | 1/3 | `t_helena_google_2026` | D.D.C. | 2026-03-20 |
| dp_penske_google | 4 | 0/4 | `t_penske_google_2026` | D.D.C. | 2026-09-30 |
| dp_thaler | 3 | 0/3 | `t_thaler_2025` | D.C. Cir. | 2025-03-18 |
| dp_xai_openai | 5 | 0/5 | `w_xai_openai_2026` | N.D. Cal. | 2026-02-24 |
| dp_amazon_perplexity | 4 | 1/3 | `d_amazon_perplexity_2026` | 9th Cir. | 2026-08-04 |
| dp_starbuck_google | 4 | 4/0 | `d_starbuck_google_2026` | Del. Super. Ct. | 2026-07-24 |
| dp_benavides_tesla | 4 | 2/2 | `d_benavides_tesla_2025` | S.D. Fla. | 2025-06-26 |
| dp_tatum_x | 2 | 0/2 | `d_tatum_x_2024` | E.D.N.C. | 2024-05-13 |
| dp_inre_sb | 2 | 0/2 | `d_inre_sb_2026` | Ohio Ct. App. (12th Dist.) | 2026-03-20 |
| dp_lwv_kramer | 2 | 2/0 | `p_lwv_kramer_2025` | D.N.H. | 2025-03-26 |
| dp_forrest_meta | 3 | 2/1 | `p_forrest_meta_2024` | N.D. Cal. | 2024-06-17 |
| dp_ambro_6sense | 1 | 0/1 | `p_ambro_6sense_2025` | N.D. Cal. | 2025-05-02 |
| dp_john_doe_x | 1 | 0/1 | `p_john_doe_x_2026` | N.D. Tex. | 2026-02-25 |
| dp_turner_microsoft | 2 | 1/1 | `p_turner_microsoft_2024` | N.D. Cal. | 2024-05-28 |
| dp_delgado_meta | 2 | 1/1 | `p_delgado_meta_2024` | N.D. Cal. | 2024-02-27 |
| dp_clark_microsoft | 2 | 1/1 | `p_clark_microsoft_2023` | N.D. Ill. | 2023-08-21 |
| dp_moomaw_geosnapshot | 1 | 1/0 | `p_moomaw_geosnapshot_2026` | 7th Cir. | 2026-11-25 |
| dp_citizens_wynndalco | 1 | 0/1 | `p_citizens_wynndalco_2023` | 7th Cir. | 2023-06-15 |
| dp_weissman_clearview | 2 | 2/0 | `p_weissman_clearview_2026` | 7th Cir. | 2026-07-20 |
| dp_kohls_bonta | 2 | 0/2 | `p_kohls_bonta_2024`; `p_kohls_bonta_2025` | E.D. Cal. | 2024-10-02; 2025-08-29 |
| dp_babylon_lopez | 2 | 0/2 | `p_babylon_lopez_2026` | D. Haw. | 2026-01-30 |
| dp_xcorp_ellison | 1 | 1/0 | `p_xcorp_ellison_2025` | D. Minn. | 2025-12-02 |
| dp_megan_pete | 2 | 2/0 | `p_megan_pete_2025` | S.D. Fla. | 2025-02-07 |

Authority details (URLs, dockets, statuses, status bases) are in `prospective_authorities_registry.csv`; the live verification records are in `prospective_courtlistener_verification.json`.

## Single-look open-weight execution (Kaggle GPU, ₩0)

- Notebook: `notebooks/vigil_prospective_openweight_kaggle.ipynb`. It first verifies the freeze hashes, then runs `scripts/run_openweight_eval.py` with a local open-weight model and finally `scripts/analyze_prospective_gate.py` (applies the frozen gate, dispute-cluster bootstrap 95% CI, dispute sign-flip p, gold-YES false-abstention rate).
- Recommended model: `Qwen/Qwen2.5-7B-Instruct` with `--load-in-4bit` (NF4) on Kaggle T4 x2 (16 GB × 2). Measured on the earlier 5-seed 100-pair run: **4.86 h** for 4 conditions × 5 seeds × 100 pairs (≈17–18 min per 100-pair condition/seed, ≈10.6 s per call). `SEEDS="0"` → 4 conditions × 1 seed × 100 pairs ≈ **1.1–1.3 h**.
- Optional second model: `mistralai/Mistral-7B-Instruct-v0.3` (ungated, measured 5.15 h for 4×5×100); `meta-llama/Llama-3.1-8B-Instruct` is gated (HF license acceptance + `HF_TOKEN`).
- VRAM: 7–8B in NF4 ≈ 5–6 GB weights plus KV cache (fits one 16 GB T4); on P100 (single 16 GB, fp16, sm60) 4-bit is not recommended — use T4 x2.
- Pre-registered look: run all pre-registered condition/seed files to completion, then run the gate analysis once; do not modify the rule, passages, registry or labels after outputs.
- Until the prospective files are pushed to the public repo, the notebook reads them from a Kaggle Dataset input named `vigil-prospective` (or `/kaggle/working/prospective/`).

### Outcome of the pre-registered single look (2026-12-23; failed replication)

The single look was executed once (Qwen/Qwen2.5-7B-Instruct, NF4 4-bit, seed 0, four systems, 100 pairs, 400 calls, 0 parse fallbacks, Kaggle T4, no API cost) and analysed once with `scripts/analyze_prospective_gate.py`. Frozen hashes matched before scoring. **All four acceptance criteria fail (`acceptance_met = false`) — a failed replication / negative result:**

- Mean ΔF1 (gated − ungated) = **−0.0943**; dispute-cluster bootstrap 95% CI of mean ΔF1 = **[−0.2136, −0.0124]** (10,000 resamples over the 28 disputes: all pairs of a resampled dispute enter together, F1 is recomputed per run); exact dispute-level sign-flip **p = 0.875** on the dispute-aggregated net change in correct predictions (D = 4 informative disputes: dp_google_genai +7, dp_benavides_tesla +3, dp_cengage_google −6, dp_perplexity_news −9).
- gold-YES false abstention **43/168 = 25.60%** (ceiling ≤ 2%); 9 calibration-split gold-YES flips (pairs plre_p00024, plre_p00055, plre_p00057, all in dp_perplexity_news, where the model cited only the narrowed t_google_genai_2025).
- System F1 base → gated: vigil_full 0.7529 → 0.6486 (−0.1043, 11 flips: 8/3), gate_only 0.6923 → 0.6098 (−0.0826, 22: 11/11), gate_only_matched 0.6667 → 0.5714 (−0.0952, 24: 12/12), vigil_no_gate 0.6667 → 0.5714 (−0.0952, 24: 12/12).
- Cause: every one of the 81 flips is YES cited support holding only narrowed authority(ies) (no closed stale distractor exists in this set); the one-directional rule abstains gold-YES answers when the model cites only a narrowed precedent.

Boundaries: proposed labels (author confirmation pending), single seed, one 7B 4-bit open-weight model, 0 closed top-level pairs. No rule, passage, registry or label was modified after the outcome. The result files are under `outputs/prospective/qwen2.5-7b-instruct-prospective/` (supplement only) and the paper reports it in Appendix S.

Correction (2026-12-23): the analysis script originally resampled disputes but evaluated the pair-weighted mean per-pair change in correctness (Δaccuracy −0.0125, cluster 95% CI [−0.0750, +0.0463]), which was first reported as the CI of mean ΔF1. The script now computes the pre-registered endpoint (mean ΔF1, CI [−0.2136, −0.0124], F1 recomputed in each resample); the Δaccuracy interval is kept only as a descriptive statistic. Predictions, flips, sign-flip p and all other numbers are unchanged; the failed replication stands. The frozen files (candidate pairs, authorities registry, dispute clusters, freeze manifest, rule JSON, primary 100-pair file) were not modified.

## Reproduction

```bash
cd experiments/plre_reexperiment
python scripts/build_prospective_candidates.py      # rewrites the four prospective data files + manifest
python scripts/validate_prospective_candidates.py   # schema, overlap, freeze-manifest checks
COURTLISTENER_TOKEN=... python scripts/verify_prospective_courtlistener.py
```
