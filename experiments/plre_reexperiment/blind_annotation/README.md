# VIGIL 50-pair blind annotation kit

This folder holds the third-party blind annotation kit for the VIGIL 100-pair
prompt-matched benchmark (`data/plre_test_100.confirmed.jsonl`).

> **Provenance of the committed completed file (2026-12-30).** The completed
> file `blind_50_annotator_labeled.csv` was filled by Claude (an LLM) on
> 2026-12-20 from the blinded CSV alone. It is a **model label-consistency
> check** against the author-confirmed labels, **not** a human annotation and
> **not** human inter-annotator agreement. The paper reports it only as an
> LLM (Claude) label-consistency check (49/50, κ = 0.953); no human-agreement
> or independent-adjudication claim rests on it (see the paper's §4.2 and Use
> of AI statement).

## Files

| File | Audience | Contents |
|---|---|---|
| `blind_50_annotator.csv` | Annotator (send only this file) | 50 stratified pairs with blinded IDs `VGL-001`–`VGL-050`: query date, product attribute, risk theory, candidate precedents (case, court, docket, date, excerpt), the validity question, and four empty columns (`annotator_label`, `annotator_confidence`, `annotator_rationale`, `annotator_notes`). |
| `blind_50_annotator_labeled.csv` | Completed file (filled by Claude, an LLM — not a human annotator) | All 50 rows filled from the blinded CSV alone (16 YES / 34 NO; 29 High / 19 Medium / 2 Low confidence; 17 rows with notes). Used as a model label-consistency check against the author-confirmed labels. |
| `blind_50_score.json` / `blind_50_score.md` | Score report | Output of `blind_annotation_kit.py score` against the private key (agreement of the LLM-filled file with the author-confirmed labels, not human agreement). |
| `blind_50_key.json` | Private (do not send to the annotator) | Mapping `blinded_id -> {pair_id, dispute_id, product_archetype, gold, is_stale_distractor, n_passages}`, the sampling design, source/CSV SHA-256, and label distribution. **Git-ignored** and regenerable deterministically with the fixed seed. |
| `scripts/blind_annotation_kit.py` | Reproducibility | `export` builds the CSV and key; `score` computes Cohen's κ and dispute-level statistics once a filled CSV is returned (from a human annotator in future collections, or from the LLM check reported here). |

## Blinding and stratification

- Source: the confirmed 100-pair set (5 archetypes × 20 pairs; 30 YES / 70 NO;
  20 stale-authority distractors; 27 disputes).
- Sample: 50 pairs, **10 per archetype** (3 YES + 7 NO in every archetype,
  following the 6/14 YES/NO ratio of the full set), proportional allocation
  across stale-distractor status. The exported seed `20261220` yields 10 pairs
  per archetype, 15 YES / 35 NO, 12 distractors (24% vs. 20% in the full set),
  and 20 disputes.
- Blind: the annotator CSV carries no gold label, proposal rationale, validity
  status, treatment note, archetype, dispute id, pair id, retrieval rank/score,
  or GPT-4o/model prediction. Precedents are relabelled `[P1]…[Pk]` and their
  order is shuffled per pair; blinded IDs are assigned in a shuffled order.
- Determinism: `export --seed 20261220` reproduces the CSV and key byte for
  byte (hashes are recorded in the key).

## Completed file and score (LLM check, not human annotation)

The committed completed file was filled by Claude (an LLM) on 2026-12-20 from
the blinded CSV alone; it is a model label-consistency check, not a human
annotator. Scoring the file against `blind_50_key.json` gives:

| Metric | Value |
|---|---:|
| Scored pairs | 50 / 50 (0 skipped, 0 missing, 0 duplicate) |
| Accuracy | 0.980 (49/50; pair bootstrap 95% CI [0.940, 1.000]) |
| Cohen's κ | 0.953 (pair bootstrap 95% CI [0.841, 1.000]; dispute-cluster bootstrap 95% CI [0.840, 1.000]) |
| Confusion (gold rows × model columns) | TP 15, FP 1, FN 0, TN 34 |
| YES-class P / R / F1 | 0.938 / 1.000 / 0.968 |
| Per-archetype | deployment / product liability 0.900 (κ 0.783, FP 1); other four archetypes 1.000 (κ 1.000) |
| Stale-authority distractors | 12 / 12 correct (non-distractor 37 / 38) |
| Dispute level (20 disputes, 2.50 pairs each) | accuracy 0.990 ± 0.044; 19 / 20 all-correct; majority 20 / 20; exact two-sided sign test p = 1.907e-06 (20 vs 0) |

The single disagreement is VGL-015 (`plre_00071`, dispute `d_walters`,
deployment / product liability): gold NO, model YES (Medium confidence).
Because this file was filled by an LLM, the agreement is a model
label-consistency check: it does not establish label correctness, is not human
verification, and is not independent multi-annotator adjudication. Human
multi-annotator adjudication remains pending (see `human_eval_packet_100/`).

## Regenerate

```bash
cd experiments/plre_reexperiment
python scripts/blind_annotation_kit.py export \
  --input data/plre_test_100.confirmed.jsonl \
  --out-dir blind_annotation --seed 20261220
```

## Annotator instructions

1. Fill `annotator_label` with `YES` or `NO` for every row (`VGL-001`–`VGL-050`).
2. Optionally add `annotator_confidence` (`High`/`Medium`/`Low`), a one-sentence
   `annotator_rationale`, and `annotator_notes`.
3. Do not consult this repository, the authors, or model outputs. Judge from the
   case text given and general legal knowledge.

## Score once labeled

```bash
python scripts/blind_annotation_kit.py score \
  --annotations blind_annotation/blind_50_annotator_labeled.csv \
  --key blind_annotation/blind_50_key.json \
  --out-json blind_annotation/blind_50_score.json \
  --out-md blind_annotation/blind_50_score.md
```

The score reports overall accuracy, Cohen's κ (pair bootstrap 95% CI and
dispute-cluster bootstrap 95% CI), the 2×2 confusion matrix, YES-class P/R/F1,
per-archetype agreement/κ, and dispute-level statistics: disputes represented,
dispute accuracy mean ± sd, disputes with all pairs correct, disputes whose
majority label matches gold, and an exact two-sided dispute-level sign test.
Blank or invalid labels are skipped and listed in the JSON report.

To ship the kit to an annotator, copy `blind_50_annotator.csv` out of the
repository. Never send `blind_50_key.json`.
