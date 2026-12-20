# VIGIL 50-pair blind annotation kit

This folder holds the third-party blind annotation kit for the VIGIL 100-pair
prompt-matched benchmark (`data/plre_test_100.confirmed.jsonl`).

## Files

| File | Audience | Contents |
|---|---|---|
| `blind_50_annotator.csv` | Annotator (send only this file) | 50 stratified pairs with blinded IDs `VGL-001`–`VGL-050`: query date, product attribute, risk theory, candidate precedents (case, court, docket, date, excerpt), the validity question, and four empty columns (`annotator_label`, `annotator_confidence`, `annotator_rationale`, `annotator_notes`). |
| `blind_50_key.json` | Private (do not send to the annotator) | Mapping `blinded_id -> {pair_id, dispute_id, product_archetype, gold, is_stale_distractor, n_passages}`, the sampling design, source/CSV SHA-256, and label distribution. **Git-ignored** and regenerable deterministically with the fixed seed. |
| `scripts/blind_annotation_kit.py` | Reproducibility | `export` builds the CSV and key; `score` computes Cohen's κ and dispute-level statistics once the annotator returns the filled CSV. |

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
repository (for this round: `/workspace/downloads/vigil-blind-50.csv`). Never
send `blind_50_key.json`.
