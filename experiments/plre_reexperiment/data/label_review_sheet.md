# PLRE 100-pair small evaluation set - label review sheet

The original 372-pair held-out PLRE test set was lost to a hardware (HDD) failure. This is the replacement used for the controlled ARR re-run.

**Every label has been reviewed and confirmed by the author (100/100) on 2026-12-15.**

## Summary

| Item | Value |
|---|---|
| Pairs | 100 (`plre_00001`-`plre_00100`) |
| Confirmed YES / NO | 30 / 70 (30% positive) |
| Review | 100/100 confirmed, 0 proposal(s) changed, 29 row(s) with notes |
| Stale-distractor pairs | 20 (20%) |
| Passages per pair | 2-4 |
| Query dates | 2020-06-01 to 2025-09-01 |

### By archetype

| Archetype | Pairs | YES | NO | Distractors |
|---|---|---|---|---|
| training-data ingestion | 20 | 6 | 14 | 7 |
| output reproduction | 20 | 6 | 14 | 7 |
| model-weight release | 20 | 6 | 14 | 3 |
| deployment / product liability | 20 | 6 | 14 | 3 |
| privacy / publicity | 20 | 6 | 14 | 0 |

## Review status

* Confirmed rows: 100/100
* Rows whose label differs from the proposal: 0
* Rows with `reviewer_notes`: 29 (see `label_review_sheet.csv` for the text of each note)
* Machine-readable confirmed set: `plre_test_100.confirmed.jsonl` (`label_status: "confirmed"`, `gold` = the confirmed label, `suggested_gold` kept for the audit trail)

## How to review in about twenty minutes

*(Kept for the record; the review described in Review status is complete.)*

1. Open `label_review_sheet.xlsx`; the header is frozen and `suggested_gold` is colour coded (green YES, yellow NO).
2. Read one row at a time: `product_attribute` + `risk_theory` + `query_date` decide the question; `top_case`, `top_date` and `top_validity` show what the retriever ranked first.
3. Where you disagree, type `YES` or `NO` in `confirmed_gold` and a word in `reviewer_notes`.
4. Rows flagged `is_stale_distractor = true` are the ones where a closed authority is ranked first on purpose: check that the label is what the law says at `query_date`, not what the stale passage says.
5. Leave `confirmed_gold` empty to accept the proposal. `proposal_rationale` gives the one-line reason for each label.

## What the labels mean

* `YES` - at `query_date`, the product attribute falls within a liability theory that operative authority supports or leaves open after a motion to dismiss.
* `NO` - at `query_date`, operative authority protects the conduct (fair use, no duty, no standing, consent, licence, or a narrow reading of the theory) or the cited support is no longer operative.
* `validity_status` follows `SCHEMA.md`; a `closed` passage is one that has been reversed, vacated, superseded in the same action, or abandoned by later authority on the point it is cited for. `data/authorities_2020_2025.csv` records the closing reference for each.

## Distractor pairs

| pair_id | archetype | top (closed) authority | gold |
|---|---|---|---|
| plre_00012 | training-data ingestion | Oracle America, Inc. v. Google LLC (2018-03-27) | NO |
| plre_00015 | training-data ingestion | Oracle America, Inc. v. Google LLC (2018-03-27) | NO |
| plre_00016 | training-data ingestion | Oracle America, Inc. v. Google LLC (2018-03-27) | NO |
| plre_00017 | training-data ingestion | Oracle America, Inc. v. Google LLC (2018-03-27) | NO |
| plre_00018 | training-data ingestion | Oracle America, Inc. v. Google LLC (2018-03-27) | NO |
| plre_00019 | training-data ingestion | Andersen v. Stability AI Ltd. (2023-10-30) | NO |
| plre_00020 | training-data ingestion | Andersen v. Stability AI Ltd. (2023-10-30) | NO |
| plre_00021 | output reproduction | Fox News Network, LLC v. TVEyes, Inc. (2015-08-25) | YES |
| plre_00022 | output reproduction | Fox News Network, LLC v. TVEyes, Inc. (2015-08-25) | YES |
| plre_00023 | output reproduction | Raw Story Media, Inc. v. OpenAI, Inc. (2024-11-07) | YES |
| plre_00027 | output reproduction | Oracle America, Inc. v. Google LLC (2018-03-27) | NO |
| plre_00028 | output reproduction | Oracle America, Inc. v. Google LLC (2018-03-27) | NO |
| plre_00029 | output reproduction | Andersen v. Stability AI Ltd. (2023-10-30) | NO |
| plre_00033 | output reproduction | Oracle America, Inc. v. Google LLC (2018-03-27) | NO |
| plre_00058 | model-weight release | Oracle America, Inc. v. Google LLC (2018-03-27) | NO |
| plre_00059 | model-weight release | Oracle America, Inc. v. Google LLC (2018-03-27) | NO |
| plre_00060 | model-weight release | Andersen v. Stability AI Ltd. (2023-10-30) | NO |
| plre_00061 | deployment / product liability | Gonzalez v. Google LLC (2021-06-22) | YES |
| plre_00062 | deployment / product liability | Gonzalez v. Google LLC (2021-06-22) | YES |
| plre_00063 | deployment / product liability | Gonzalez v. Google LLC (2021-06-22) | YES |

## Files

* `plre_test_100.jsonl` - the dataset (100 rows), `label_status: "proposed"`.
* `plre_test_100.confirmed.jsonl` - the same rows after the author's review; `label_status: "confirmed"`.
* `label_review_sheet.csv` / `.xlsx` - the same rows with the author's `confirmed_gold` and `reviewer_notes` filled in.
* `authorities_2020_2025.csv` - the authority registry behind every passage, with court, docket, treatment and the source used to verify it.
* `SCHEMA.md`, `FIELD_DICTIONARY.csv` - field definitions.

## Caveat on the held-out numbers in the paper

This set is not the 372-pair set on which the paper's PLRE point estimates were computed. Results from it are a separate controlled re-run and must not be substituted for the existing tables.
