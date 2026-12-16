# PLRE gate evaluation harness (anonymous supplementary material)

This archive accompanies an anonymous submission. It contains the code used to
compare retrieval-time validity gating with ungated conditions on PLRE pairs,
and the tests that check that code. It contains no results.

## What the harness does

For each held-out PLRE pair (product attribute, legal-risk theory, query date,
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

This is a controlled single-call re-run. It is not the full multi-step system
described in the paper, and numbers produced here must not be compared with the
paper's main tables as if they came from the same system.

## Layout

```
scripts/   run_plre_infer.py  run_b5_plre.py  compute_metrics.py
           error_analysis.py  regex_gate_passages.py  run_all.sh
           config.py  llm_client.py  prompts.py
tests/     offline tests with a mock LLM (no API calls)
data/      SCHEMA.md, field dictionary, file templates, and a three-pair
           example with fictional case names
```

## Running

```bash
pip install -r requirements.txt
python -m pytest -q tests            # offline checks, no API access needed

export OPENAI_API_KEY=...            # or the Azure variables read by scripts/llm_client.py
cd scripts
./run_all.sh ../data/plre_test.jsonl # needs the held-out pairs in the format of data/SCHEMA.md
```

Exact versions used for the controlled re-run (Python 3.12.16 and the
packages in `requirements.txt` with their transitive dependencies) are pinned
in `requirements-lock.txt`.

Environment variables in `scripts/config.py` control the model name, the
temperatures, the seeds, and the iteration or token budget of `b5`.
Predictions are written per system and seed to `outputs/`.

## Data

`data/plre_test.example.jsonl` shows the format with three fictional pairs. It is
not evaluation data. The held-out pairs themselves are not part of this archive
unless listed under "Additional material" below.
