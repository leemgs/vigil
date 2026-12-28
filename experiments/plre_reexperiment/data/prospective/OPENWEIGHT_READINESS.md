# Open-weight (Kaggle GPU) prospective-run readiness check — 2026-12-23

Scope: verify that `scripts/run_openweight_eval.py` and
`requirements-openweight.txt` can run the frozen `VIGIL-SUPPORT-GATE-v1`
single-look evaluation on `data/prospective/plre_prospective_candidates.jsonl`
with a local open-weight model on a free Kaggle GPU (no paid API calls).

## Verdict

**Ready.** The harness reads the prospective JSONL unchanged (tested with
`--mock` on all 100 pairs, 4 systems, seed 0), the requirements file is
sufficient for a Kaggle T4 x2 GPU image, and the prior free-Kaggle runs give
measured timings for the same 100-pair harness.

## What was checked

- `scripts/run_openweight_eval.py` accepts `--input <jsonl> --model <hf id>
  --seeds 0 --systems vigil_full,gate_only,gate_only_matched,vigil_no_gate
  --out-dir <dir> [--load-in-4bit] [--limit N]`; it reuses the same
  `run_plre_infer.run_one` prompts/scoring record schema (pair_id, dispute_id,
  seed, gold, pred, confidence, supporting_doc_ids, shown_doc_ids, …), is
  resumable (skips pair_ids already present in each output file), and writes
  `preds_{system}_seed{seed}.jsonl`. Extra provenance fields in the new pairs
  (`courtlistener_id`, `verified_at`, `prospective_split`, …) are ignored
  harmlessly by the prompt formatter.
- `scripts/run_openweight_eval.py --input data/prospective/plre_prospective_candidates.jsonl
  --mock --seeds 0 --systems vigil_full,gate_only,gate_only_matched,vigil_no_gate
  --out-dir <tmp>` completed 4 × 100 mock records (plumbing only; mock records
  carry `mock: true` and are refused by `scripts/analyze_prospective_gate.py`
  unless `--allow-mock`).
- `scripts/analyze_prospective_gate.py` (new) applies the frozen rule and the
  pre-registered endpoints: dispute-cluster bootstrap 95% CI, dispute sign-flip
  p, gold-YES false-abstention rate, calibration-split zero check, and the
  freeze-manifest hash check. Tested against the mock records.
- `requirements-openweight.txt` contains `transformers>=4.46`, `accelerate>=1.0`,
  `bitsandbytes>=0.44`, `sentencepiece>=0.2`, `protobuf>=4.25`, `numpy>=1.26`;
  Kaggle/Colab GPU images already ship a CUDA PyTorch build (the file assumes
  that, as stated in its header).
- `notebooks/vigil_prospective_openweight_kaggle.ipynb` (new) verifies the
  freeze hashes, runs a 2-pair smoke test, the pre-registered run, the
  single-look gate analysis, and zips the results.

## Measured timings (earlier free-Kaggle runs on Tesla T4 ×2, 16 GB each)

| model | settings | total | per 100-pair condition/seed |
|---|---|---|---|
| Qwen/Qwen2.5-7B-Instruct (4-bit NF4) | 4 systems × seeds 0–4 × 100 pairs | 4.86 h | ≈ 16–18 min (≈10.6 s/call) |
| mistralai/Mistral-7B-Instruct-v0.3 (4-bit NF4) | 4 systems × seeds 0–4 × 100 pairs | 5.15 h | ≈ 16–18 min |

Extrapolation for the prospective set (100 pairs, same harness):

| pre-registered runs | calls | estimated time (T4 ×2) |
|---|---:|---:|
| 4 systems × seed 0 | 400 | ≈ 1.1–1.3 h |
| 4 systems × seeds 0–1 | 800 | ≈ 2.2–2.6 h |
| 4 systems × seeds 0–4 | 2,000 | ≈ 4.8–5.2 h |
| 2 systems × seed 0 (minimum) | 200 | ≈ 0.6–0.7 h |

## Models (1–2 recommended)

1. **`Qwen/Qwen2.5-7B-Instruct`** — default in `run_openweight_eval.py`;
   already validated end-to-end on the same 100-pair harness on Kaggle T4 ×2
   with `--load-in-4bit`. Best first choice (strong JSON adherence in the prior
   run; 4.86 h for the 5-seed run).
2. **`mistralai/Mistral-7B-Instruct-v0.3`** — ungated Apache-2.0; already
   validated on Kaggle T4 ×2 (5.15 h for the 5-seed run). Good independent
   second model.
   `meta-llama/Llama-3.1-8B-Instruct` also fits (8B NF4 ≈ 5.5 GB) but its HF
   repo is gated: accept Meta's license and add `HF_TOKEN` to Kaggle secrets.

## VRAM and settings

- 7–8B parameters in NF4 4-bit ≈ 4.5–6 GB weights; with the ~2–4 k-token
  prompts (2–3 passages) KV cache stays small → fits a single 16 GB T4.
  Without `--load-in-4bit`, bf16 weights ≈ 15 GB → use T4 ×2 (30 GB).
- Kaggle accelerator: choose **GPU T4 x2** (P100 is a single 16 GB fp16 card
  without bf16; bitsandbytes NF4 is not recommended on it).
- Seeds: the protocol is a **single pre-registered look after all runs
  complete**. Minimal design: `SEEDS="0"` × 4 systems (≈1.2 h); a stronger
  design mirroring the GPT-4o two-seed re-run: `SEEDS="0,1"` (≈2.4 h); full
  5 seeds for consistency with the earlier open-weight table: `SEEDS="0,1,2,3,4"`
  (≈4.9–5.2 h per model, one Kaggle session).
- Cost: ₩0 (Kaggle free GPU quota; no OpenRouter/GPT-4o key used).

## Getting the prospective files onto Kaggle (without a git push)

The prospective data is not yet pushed to the public repository. Add the four files in
`data/prospective/` (`plre_prospective_candidates.jsonl`,
`prospective_authorities_registry.csv`, `prospective_dispute_clusters.csv`,
`prospective_freeze_manifest.json`) as a Kaggle Dataset input named
`vigil-prospective` (or upload them to `/kaggle/working/prospective/`). The
notebook clones the public repo for the scripts and reads the data from that
input path; it checks the manifest SHA-256 before any model call.

`KAGGLE_AUTH_CODE` is stored in the vault for Kaggle CLI login; do not run
Kaggle until the freeze hashes are confirmed (they are frozen in
`prospective_freeze_manifest.json`).
