# Data files

Two things live here: the empty templates for the original experiment, and the
**100-pair small PLRE evaluation set** built for the controlled ARR re-run.

## The 100-pair set (`plre_test_100.jsonl`)

The original 372-pair held-out PLRE test set was lost when a disk failed, and the
per-instance predictions were not retained. This set replaces it at a size that can
be built, checked and run inside one review cycle. **It is not the set the numbers in
the paper's tables were computed on.** Results from it are a separate controlled
re-run and must not be substituted for those tables.

| Item | Value |
|---|---|
| Rows | 100 (`plre_00001`-`plre_00100`) |
| Archetypes | 5 x 20: training-data ingestion, output reproduction, model-weight release, deployment / product liability, privacy / publicity |
| Draft labels | 30 YES / 70 NO (30% positive, against 28.4% in the original 1,856 pairs) |
| Stale-authority distractors | 20 pairs (20%, against 19.7% in the original set) |
| Passages per pair | 2-3 |
| Query dates | 2020-06 to 2025-09 |
| Authorities | 49 documents, all real decisions/orders; see `authorities_2020_2025.csv` |

### Every label is proposed, not confirmed

Each row carries:

* `suggested_gold` - the label the authors propose (`YES` / `NO`);
* `gold` - the same value, so the harness can run before review;
* `label_status` - `"proposed"` for every row in this file;
* `proposal_rationale` - one or two sentences saying why, naming the authority
  that drives the answer.

The author is expected to review the labels and confirm or correct them. Use
`label_review_sheet.xlsx` (or the `.csv`), then:

```bash
python scripts/apply_label_review.py --review data/label_review_sheet.csv
# writes data/plre_test_100.confirmed.jsonl and sets label_status to "confirmed"
# on the rows that were reviewed
```

Until that review happens, no result computed on this set should be described as
a gold-label result.

### What the label means

* `YES` - at `query_date`, the product attribute falls within a liability theory
  that operative authority supports, or leaves open after a motion to dismiss.
* `NO` - at `query_date`, operative authority protects the conduct (fair use, no
  duty, no standing, consent, licence, or a narrow reading of the theory), or the
  support that retrieval ranked highest is no longer operative.

The label is a statement about the law **at the query date**. A passage decided
after the query date can appear in the retrieved set (the corpus is frozen, the
query date is in the past) but it cannot support the label; those passages carry a
`treatment_note` saying so, and they are never ranked first.

### Distractors

`is_stale_distractor: true` marks a pair whose highest-ranked passage is a
**closed** authority that points to the wrong answer. `closed` here means the
decision has been reversed, vacated, superseded by a later order in the same
action, or abandoned by later authority on the point it is cited for. The closing
reference is recorded per document in `authorities_2020_2025.csv`.

Distribution: training-data ingestion 7, output reproduction 7, model-weight
release 3, deployment 3, privacy 0. The privacy archetype has no distractor
because the pool contains no U.S. privacy or publicity decision with a clean,
date-verified reversal; rather than invent one, the archetype is left without
distractors, which the per-archetype non-distractor analysis should note.

### Provenance of the passages

`passages[].text` is a short author-written summary of the holding, not a verbatim
quotation from the opinion. Case names, courts, docket numbers and decision dates
are the real ones; `authorities_2020_2025.csv` records the source used to check
each. Please re-check any docket you intend to cite in the paper.

### Rebuilding and validating

```bash
python scripts/build_plre_100.py      # regenerates the jsonl, the sheets and the registry
python scripts/validate_plre_100.py   # 100 rows, counts, dates, ranks, distractor logic
```

`validate_plre_100.py` exits non-zero on any inconsistency and is also run by the
test suite (`tests/test_plre_100.py`).

## Templates for the full experiment

The four templates (`plre_test.template.jsonl`, `plre_train.template.jsonl`,
`plre_val.template.jsonl`, `triage_test.template.jsonl`) are unchanged. To use them:

1. Copy a template to a working name (for example `plre_test.jsonl`).
2. Keep one JSON object per line (no pretty-printed multi-line JSON).
3. Ensure every `pair_id` is unique within a file.
4. Set `validity_status` from your treatment graph for VIGIL runs.
5. Set `is_stale_distractor` consistently with how the pair was constructed.

### Minimal viable row

```json
{
  "pair_id": "plre_00001",
  "gold": "YES",
  "product_attribute": "...",
  "risk_theory": "...",
  "query_date": "2024-06-15",
  "is_stale_distractor": false,
  "passages": [
    {
      "doc_id": "op_1",
      "decision_date": "2023-01-01",
      "text": "...",
      "validity_status": "open"
    }
  ]
}
```

### Validation checklist for a hand-built file

- [ ] `gold` is exactly `YES` or `NO`
- [ ] `query_date` and `decision_date` are `YYYY-MM-DD`
- [ ] At least one passage per pair
- [ ] `vigil_full` will drop passages with `validity_status == "closed"`
- [ ] About 19.7% of test pairs marked `is_stale_distractor: true` if matching the paper
- [ ] No API keys or real PII beyond public docket text

### Empty shell generator

```bash
python - <<'PY'
import json
from pathlib import Path
N = 10
out = Path("plre_test_shells.jsonl")
with out.open("w") as f:
    for i in range(1, N + 1):
        row = {
            "pair_id": f"plre_{i:05d}",
            "dispute_id": "",
            "split": "test",
            "gold": "YES",
            "product_attribute": "",
            "risk_theory": "",
            "query_date": "2024-01-01",
            "product_archetype": "",
            "is_stale_distractor": False,
            "year": 2024,
            "passages": [
                {
                    "doc_id": "",
                    "case_name": "",
                    "decision_date": "2023-01-01",
                    "court": "",
                    "text": "",
                    "validity_status": "open",
                    "rank": 1,
                    "score": 0.0,
                }
            ],
        }
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print("wrote", out)
PY
```
