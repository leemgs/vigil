# Data files

Two things live here: the empty templates for the original experiment, and the
**100-pair small PLRE evaluation set** built for the controlled ARR re-run.

## Released authority-graph exports and data card

The primary set's authority subgraph and benchmark metadata are exported
deterministically by `../scripts/export_authority_graph.py` (offline, no model
call) and summarized in `../DATA_AND_GRAPH_CARD.md`:

- `authority_graph_nodes.csv` — 49 authority nodes (decision date, status, interval end, closing source, degree, pair/passage/rank-1 counts).
- `authority_graph_edges.csv` — 12 edges (9 closing + 3 weakening) transcribed only where the registry `treatment_note` names the source decision; the quote travels with each edge and is verified.
- `authority_validity_intervals.csv` — per-authority `[s_v, e_v)` interval, closing edge, query-date closure counts and premature-closure counts.
- `authority_query_states.csv` — 49 authorities x 26 query dates (1,274 rows): `decided`, `closed_at_tq`, `grounded_closed_at_tq` and instance counts.
- `dispute_clusters.csv` — 27 dispute groupings (pairs, labels, distractors, archetypes, authorities, query-date ranges, caption-derived defendant proxy).
- `archetype_summary.csv` — 5 archetypes with pair/passage/status composition.

These files describe only the primary 100-pair benchmark; the global treatment
graph (1,812 nodes, 4,760 edges) is withheld for publication and is not
reconstructed here. Run `python scripts/export_authority_graph.py --check` to
verify the committed exports and card are current.


## The 100-pair set (`plre_test_100.jsonl`, `plre_test_100.confirmed.jsonl`)

The original 372-pair held-out PLRE test set was lost when a disk failed, and the
per-instance predictions were not retained. This set replaces it at a size that can
be built, checked and run inside one review cycle. **It is not the set the numbers in
the paper's tables were computed on.** Results from it are a separate controlled
re-run and must not be substituted for those tables.

| Item | Value |
|---|---|
| Rows | 100 (`plre_00001`-`plre_00100`) |
| Archetypes | 5 x 20: training-data ingestion, output reproduction, model-weight release, deployment / product liability, privacy / publicity |
| Labels | 30 YES / 70 NO (30% positive, against 28.4% in the original 1,856 pairs) |
| Label status | reviewed by the author and confirmed 100/100 (2026-12-15) |
| Stale-authority distractors | 20 pairs (20%, against 19.7% in the original set) |
| Passages per pair | 2-4 |
| Query dates | 2020-06 to 2025-09 |
| Authorities | 49 documents, all real decisions/orders; see `authorities_2020_2025.csv` |

### The labels are confirmed

There are two files. `plre_test_100.jsonl` is the set as it was proposed;
`plre_test_100.confirmed.jsonl` is the same 100 rows after the author's review, and
it is the file to run.

| Field | `plre_test_100.jsonl` | `plre_test_100.confirmed.jsonl` |
|---|---|---|
| `gold` | the proposed label | the confirmed label |
| `suggested_gold` | the proposed label | kept, unchanged, for the audit trail |
| `confirmed_gold` | absent | the confirmed label (equals `gold`) |
| `label_status` | `"proposed"` | `"confirmed"` on all 100 rows |
| `proposal_rationale` | one or two sentences naming the authority that drives the answer | same |

The author reviewed all 100 rows on 2026-12-15 and confirmed every proposal as it
stood: 0 labels changed, 29 rows carry a `reviewer_notes` entry (mostly confirming
that a stale distractor or a narrowed top passage had been discounted correctly).
The review is recorded in `label_review_sheet.csv` / `.xlsx` and in
`label_review_meta.json` (review date, returned workbook, counts).

The result is an author-reviewed set, not an independently annotated one: treat it
as a small, single-author result and do not describe it as a gold-label result.

Label-source note (2026-12-30): the 50-pair blinded kit file under
`../blind_annotation/` was filled by Claude (an LLM) as a model
label-consistency check, not by a human annotator, and is not counted as human
annotation or agreement. The repository documents the author-confirmed review
of 2026-12-15 (100/100, 0 changed, 29 notes); it does not record who drafted
the 100 proposals beyond that confirmation.

### How the review was applied

```bash
# 1. import the workbook the author returned
python scripts/export_label_review.py --xlsx <returned>.xlsx --reviewed-on 2026-12-15
#    rewrites label_review_sheet.csv / .xlsx / .md and label_review_meta.json

# 2. write the confirmed JSONL
python scripts/apply_label_review.py --review data/label_review_sheet.csv
#    -> data/plre_test_100.confirmed.jsonl, label_status "confirmed" on reviewed rows
```

`build_plre_100.py` keeps the review when it rebuilds: it reads the existing
`label_review_sheet.csv` and `label_review_meta.json`, so a regeneration does not
quietly revert the sheet to the blank, proposed state.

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

`passages[].text` is a short summary of the holding written for this benchmark, not a verbatim
quotation from the opinion. Case names, courts, docket numbers and decision dates
are the real ones; `authorities_2020_2025.csv` records the source used to check
each. Please re-check any docket you intend to cite in the paper.

### Rebuilding and validating

```bash
python scripts/build_plre_100.py      # regenerates the jsonl, the sheets and the registry
python scripts/validate_plre_100.py   # 100 rows, counts, dates, ranks, distractor logic
python scripts/validate_plre_100.py --data data/plre_test_100.confirmed.jsonl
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
