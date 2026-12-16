# PLRE gate evaluation harness (anonymous supplementary material)

This archive accompanies an anonymous submission. It contains the code used to
compare retrieval-time validity gating with ungated conditions on PLRE pairs,
the tests that check that code, and the 100-pair replacement evaluation set
with its author-reviewed labels and review sheets. It contains no model
predictions or aggregate results; the numbers in the paper's controlled re-run
follow from running the harness described below on
`data/plre_test_100.confirmed.jsonl`.

## What the harness does

For each PLRE pair (product attribute, legal-risk theory, query date,
retrieved passages with a validity status), one LLM call produces a YES/NO label
and the passages it relies on. Conditions differ only in which passages the
model is shown and whether it sees validity labels:

| System | Passages shown | Validity labels shown |
|---|---|---|
| `vigil_full` | closed passages removed | yes |
| `gate_only` | closed passages removed | no |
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

This is a controlled single-call re-run. It is not the full multi-step system
described in the paper, and numbers produced here must not be compared with the
paper's main tables as if they came from the same system. The 100-pair set is a
separate replacement for the lost 372-pair held-out file, not a subset of it;
the labels are author-reviewed (single reviewer), not independently annotated.

## Layout

```
scripts/   run_plre_infer.py  run_b5_plre.py  compute_metrics.py
           error_analysis.py  analyze_label_effect.py
           regex_gate_passages.py  run_all.sh
           config.py  llm_client.py  prompts.py
tests/     offline tests with a mock LLM (no API calls)
data/      plre_test_100.confirmed.jsonl (the 100 pairs to run),
           plre_test_100.jsonl (pre-review proposals, kept for audit),
           label_review_sheet.{csv,xlsx,md}, label_review_meta.json,
           authorities_2020_2025.csv (the 49 cited authorities),
           SCHEMA.md, FIELD_DICTIONARY.csv, file templates, and a three-pair
           example with fictional case names
```

## Running

```bash
pip install -r requirements.txt
python -m pytest -q tests            # offline checks, no API access needed

export OPENAI_API_KEY=...            # or the Azure variables read by scripts/llm_client.py
cd scripts
./run_all.sh ../data/plre_test_100.confirmed.jsonl   # the controlled re-run
```

The harness writes predictions to `outputs/`; that directory is not part of
this archive. Exact versions used for the controlled re-run (Python 3.12.16
and the packages in `requirements.txt` with their transitive dependencies) are
pinned in `requirements-lock.txt`.

Environment variables in `scripts/config.py` control the model name, the
temperatures, the seeds, and the iteration or token budget of `b5`.

## Data

`data/plre_test_100.confirmed.jsonl` is the 100-pair set with the author's
confirmed labels (`label_status: "confirmed"` on all 100 rows; 30 YES / 70 NO,
20 stale-authority distractors, five archetypes of 20 pairs each).
`data/plre_test_100.jsonl` preserves the pre-review proposed labels for audit.
`data/label_review_sheet.csv` records the review verdict and the reviewer notes.
The passage texts are short author-written summaries of the holdings; case
names, courts, dockets, and decision dates are those of the real public
authorities listed in `data/authorities_2020_2025.csv`.

`data/plre_test.example.jsonl` shows the format with three fictional pairs. It
is not evaluation data. The original 372-pair held-out set is not part of this
archive.
