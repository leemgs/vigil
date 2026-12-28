# PLRE re-experiment data schema

All files are **JSON Lines** (`.jsonl`): one JSON object per line, UTF-8.

## Required for the four priority experiments

| File | Required? | Purpose |
|------|-----------|---------|
| `plre_test.jsonl` | **Yes** | Held-out PLRE pairs (main evaluation) |
| `plre_test_100.jsonl` | Optional | 100-pair small evaluation set for the controlled re-run (see `README_DATA.md`) |
| `plre_train.jsonl` | Optional | Few-shot exemplars / threshold tuning |
| `plre_val.jsonl` | Optional | Threshold selection |
| `dispute_map.csv` | Optional | Dispute-level split audit |
| `triage_test.jsonl` | Optional | Severity triage $n{=}82$ (secondary) |
| `authorities_2020_2025.csv` | Optional | Registry of the authorities cited by `plre_test_100.jsonl` |

## `validity_status` values

| Value | Meaning |
|-------|---------|
| `open` | Still fully operative |
| `closed` | Overruled / superseded (hard-exclude under `vigil_full`) |
| `narrowed` | Material narrowing (down-weight; still allowed as support) |
| `cautionary` | Distinguishes / weak negative (down-weight) |
| `unknown` | No treatment info (treat as open unless you prefer stricter rules) |

For `plre_test_100.jsonl`, `closed` means the decision was reversed, vacated,
superseded by a later order in the same action, or abandoned by later authority on
the point it is cited for. The closing reference is recorded for each document in
`authorities_2020_2025.csv` (`treatment_note`).

## `gold` / `pred` labels

- PLRE: `YES` or `NO` (uppercase)
- Triage severity (if used): `High` | `Medium` | `Low`

## Label-proposal and review fields (used by `plre_test_100.jsonl` and `plre_test_100.confirmed.jsonl`)

These are optional for the templates and required for the 100-pair set.

| Field | Type | Meaning |
|-------|------|---------|
| `suggested_gold` | `"YES"` / `"NO"` | The label the authors propose; kept in the confirmed file for the audit trail |
| `label_status` | `"proposed"` / `"confirmed"` | `proposed` in `plre_test_100.jsonl`; `confirmed` on every row of `plre_test_100.confirmed.jsonl` |
| `proposal_rationale` | string | One or two sentences giving the reason for the proposal |
| `confirmed_gold` | `"YES"` / `"NO"` | The label the author confirmed; written by `apply_label_review.py` |

`gold` is set to the proposed value while `label_status` is `proposed`, so the
harness can run; `apply_label_review.py` sets `gold` to `confirmed_gold` and flips
`label_status` to `confirmed` on reviewed rows. In `plre_test_100.confirmed.jsonl`
all 100 rows are confirmed (reviewed 2026-12-15; no proposal was changed).

## Passage metadata (optional)

| Field | Type | Meaning |
|-------|------|---------|
| `passages[].treatment_note` | string | Why the passage is `closed`/`narrowed`, or that it post-dates `t_q` |
| `passages[].docket` | string | Docket number, for audit against the public record |
