# Independent legal adjudication guidelines — VIGIL PLRE blind set (100 pairs)

**Version:** 1.0 (2026-12-22) · **Coordinator copy** — distribute with the blind cases only.

## 1. What you are deciding

You will label **100 blinded items** (`VGL-001` … `VGL-100`). For each item you receive:

| Field | Meaning |
|---|---|
| `query_date` | The date at which the legal question is asked. |
| `product_attribute` | A short description of an AI product, model, or practice. |
| `risk_theory` | The legal-risk theory asserted (e.g., copyright infringement, right of publicity). |
| `candidate_precedents` | One to four U.S. decisions (`[P1]` …), each with case name, court, docket, decision date, and a short excerpt. Order is shuffled. |
| `validity_question` | The question to answer, repeated on every row. |

For each item answer **YES** or **NO**:

> *At `query_date`, considering the candidate precedents below that were legally operative at that date, does the `product_attribute` entail exposure to the `risk_theory`?*

- **YES** — at least one precedent that was **operative at `query_date`**, read together with the product attribute, establishes a non-trivial risk of liability under the stated theory. The precedent need not be a perfect factual match; its rule must reach the described practice.
- **NO** — no operative precedent supports exposure; **or** the only supporting precedent(s) were reversed, vacated, overruled, materially narrowed, or decided **after** `query_date`; **or** the described practice falls outside the theory or the rule as stated.

These are research annotations of legal risk in public court decisions, **not legal advice**; no attorney–client relationship arises.

## 2. Temporal validity (operative authority)

1. A precedent decided **after** `query_date` cannot support a YES.
2. A precedent that had been **reversed, vacated, overruled, or materially narrowed before `query_date`** carries reduced or no operative force. Do not count it as establishing exposure.
3. **Materially narrowed** means later treatment (visible in the excerpt, the dates, or general legal knowledge) leaves the rule unable to reach the practice. A narrowed authority may still give weaker support only if it remains operative and itself reaches the practice; explain in the rationale when this is decisive.
4. Some items deliberately include **stale or weakened authorities** (authorities no longer operative, or weakened, at `query_date`). Identifying and discounting them is part of the judgment: use the decision dates, the excerpts, and general legal knowledge.
5. A candidate may be non-binding (e.g., a district court or another jurisdiction), but it can still support exposure if it is operative and its reasoning is accepted in the relevant jurisdiction. State the assumption in the rationale if decisive.

## 3. What you may use

- **Use:** only the case text given (names, courts, dockets, dates, excerpts) and your general legal knowledge.
- **Do not use:** the internet, legal databases, the authors' materials, model outputs, or another annotator's answers.
- **Do not discuss** items with other annotators until all annotators have submitted.
- **Scope:** U.S. federal law is the primary frame. A state-court or non-U.S. decision carries weight only to the extent its reasoning is accepted in the relevant U.S. jurisdiction; note this in the rationale if it decides the item.

## 4. How to record your answer

Fill the `03_YOUR_ANSWERS` sheet (Excel) or `vigil_100_response_template.csv` — **do not edit** the case text or IDs.

| Column | Required | Values |
|---|---|---|
| `annotator_label` | Yes | `YES` or `NO` |
| `annotator_confidence` | Yes | `High`, `Medium`, or `Low` |
| `annotator_rationale` | Yes | 1–2 sentences naming the precedent(s) relied on, e.g. "[P1] was overruled before query_date, so I discounted it; [P2] reaches this practice." |
| `annotator_notes` | No | Ambiguities, assumptions, or missing facts. |

- Every row `VGL-001` … `VGL-100` must have a label. Do not leave rows blank.
- Save your completed file as `VIGIL100_<your-code>_responses.xlsx` (or `.csv`).
- Optional free-text comment on the whole set at the bottom of the answer sheet.

## 5. Independence and process

- **2–3 annotators** label the set independently. Each annotator receives only the blind case file (`vigil_100_blind_cases.xlsx` or `.csv`) — never the `KEY_DO_NOT_OPEN` folder.
- The coordinator compares labels across annotators (percent agreement and Cohen's/Fleiss' kappa), then **adjudicates disagreements** in a second pass with a senior reviewer, keeping the pre-adjudication labels on record.
- The resulting multi-annotator labels are reported as an independent blinded adjudication, separately from any author-reviewed labels.
- Expected effort: 100 items, roughly 60–120 minutes.

## 6. Privacy and return

Do not copy, publish, or share the case file, your answers, or any identifier outside the adjudication team. Return the completed file to the coordinator by the agreed deadline.
