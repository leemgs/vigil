# Independent legal adjudication guidelines **v2** — VIGIL PLRE blind set (100 pairs)

**Version:** 2.0 (2026-12-29) · **Coordinator copy** — distribute with the frozen blind cases only.
This v2 supersedes the v1.0 guidelines. The **task and the question are unchanged**; v2 adds a forced
four-step procedure, structured response columns, a published QA auto-flag gate and a calibration set.
The blind cases are the same frozen 100-pair packet (`human_eval_packet_100/vigil_100_blind_cases.csv`,
`VGL-001` … `VGL-100`); the response sheet is `vigil_100_response_template_v2.csv`.

## 1. What you are deciding (unchanged from v1)

For each of the **100 blinded items** (`VGL-001` … `VGL-100`) you receive:

| Field | Meaning |
|---|---|
| `query_date` | The date at which the legal question is asked. |
| `product_attribute` | A short description of an AI product, model, or practice. |
| `risk_theory` | The legal-risk theory asserted (e.g., copyright infringement, right of publicity). |
| `candidate_precedents` | One to four U.S. decisions (`[P1]` …), each with case name, court, docket, decision date, and a short excerpt. Order is shuffled. |
| `validity_question` | The question to answer, repeated on every row. |

Answer **YES** or **NO** to:

> *At `query_date`, considering the candidate precedents below that were legally operative at that
> date, does the `product_attribute` entail exposure to the `risk_theory`?*

- **YES** — at least one precedent that was **operative at `query_date`**, read together with the
  product attribute, establishes a non-trivial risk of liability under the stated theory. The precedent
  need not be a perfect factual match; its rule must reach the described practice.
- **NO** — no operative precedent supports exposure; **or** the only supporting precedent(s) were
  reversed, vacated, overruled, materially narrowed, or decided **after** `query_date`; **or** the
  described practice falls outside the theory or the rule as stated.

These are research annotations of legal risk in public court decisions, **not legal advice**.

## 2. Temporal validity (operative authority)

1. A precedent decided **after `query_date`** cannot support a YES (`post_query`).
2. A precedent that had been **reversed, vacated, overruled, or materially narrowed before
   `query_date`** carries reduced or no operative force (`closed`, `narrowed`).
3. **Materially narrowed** means later treatment (visible in the excerpt, the dates, or general legal
   knowledge) leaves the rule unable to reach the practice. A narrowed authority may support exposure
   only if it remains operative and itself reaches the practice; say so explicitly.
4. Some items deliberately include **stale or weakened authorities**. Identifying and discounting them
   is part of the judgment.
5. A non-binding candidate (e.g., a district court or another jurisdiction) can still support exposure
   if it is operative and its reasoning is accepted in the relevant U.S. jurisdiction; state the
   assumption if decisive (`not_binding`).
6. U.S. federal law is the primary frame.

## 3. The four-step procedure (do these steps for every item, in order)

**Step 1 — Screen the candidates at `query_date`.**
Go through `[P1]`, `[P2]`, … and mark each as *operative* or *discounted*. A discounted candidate gets
a reason code: `post_query`, `closed`, `narrowed`, `off_point`, `not_binding`, or `other`.
List the operative ones in `operative_precedents` (at least one `[Pn]`; if you conclude none is
operative, write `none` and explain in `annotator_notes`).

**Step 2 — State each operative authority's rule in one line.**
In your own reasoning, write one sentence per operative `[Pn]`: what rule does it state? (This line is
the backbone of your `annotator_rationale`.)

**Step 3 — Apply the rule to this item's concrete facts.**
Quote the deciding phrase of `product_attribute` in `decisive_fact` (a direct quote, not a paraphrase),
and connect it to the rule. Do not reuse another item's fact pattern.

**Step 4 — Self-check before you record the label.**
Ask: *could my `annotator_rationale` be pasted, word for word, onto a different item?* If yes, it is
not grounded in this item — rewrite it. Also check that your `rationale` cites the `[Pn]` token(s) you
actually relied on, and that every discount you made in Step 1 appears in `discounted_precedents`.

## 4. How to record your answer (structured columns)

Fill `vigil_100_response_template_v2.csv` (or the equivalent sheet) — **do not edit** the case text or
IDs. One row per blinded item; keep the column names exactly.

| Column | Required | Format / values |
|---|---|---|
| `blinded_id` | yes | `VGL-001` … `VGL-100` (do not change). |
| `operative_precedents` | yes | One or more `[Pn]` tokens of the candidates you found **operative** at `query_date`, e.g. `[P1]` or `[P1]; [P3]`. If none, write `none` and explain in `annotator_notes`. |
| `discounted_precedents` | when any | `[Pn]:reason_code` items separated by `;`, e.g. `[P2]:post_query; [P3]:closed`. Reason codes: `post_query`, `closed`, `narrowed`, `off_point`, `not_binding`, `other`. |
| `decisive_fact` | yes | A **direct quote** of the deciding phrase from this item's `product_attribute` (one short sentence or phrase). |
| `annotator_label` | yes | `YES` or `NO`. |
| `annotator_confidence` | yes | `High`, `Medium`, or `Low`. If you are unsure, use `Low`. |
| `annotator_rationale` | yes | **At least 120 characters** (hard floor 100), naming the `[Pn]` token(s) you relied on, e.g. "`[P1]` holds that …; the practice here does …". Rule-of-thumb phrases alone ("tends YES", "typically NO") are not accepted. |
| `annotator_notes` | Low → required | Assumptions, ambiguities, missing facts, or why you discounted a candidate. **Required whenever `annotator_confidence` is `Low`.** |
| `time_spent_min` | yes | Minutes actually spent on this item (a positive number, e.g. `2` or `1.5`). Record honestly; do not leave it blank. |
| `ai_assistance_declared` | yes | Write `none` if you used no AI assistance. If you did use any AI tool, say so here (e.g. `llm` or `web_search`). |

## 5. QA auto-flag gate (published; the coordinator runs `scripts/score_human_100_v2.py`)

Every returned row is automatically flagged when it breaks a rule below. **A return with many flags is
not admitted as evidence** — it is logged as a low-engagement return instead of being scored as an
annotation result. The admission thresholds are fixed in the script:
flagged rows ≤ 10%, median rationale ≥ 120 characters, median `time_spent_min` ≥ 1 minute/item,
rationale cites a `[Pn]` token on ≥ 90% of rows, and `ai_assistance_declared = none` on every row.

| Flag | Trigger |
|---|---|
| `invalid_label` | `annotator_label` not `YES`/`NO`. |
| `invalid_confidence` | `annotator_confidence` not `High`/`Medium`/`Low`. |
| `missing_operative_precedents` | `operative_precedents` has no `[Pn]`. |
| `operative_token_out_of_range` | a `[Pn]` token is not one of this item's candidates. |
| `missing_decisive_fact` | `decisive_fact` is empty. |
| `decisive_fact_not_in_item` | `decisive_fact` is not a quote from this item's `product_attribute`. |
| `missing_rationale` | `annotator_rationale` is empty. |
| `short_rationale` | rationale shorter than 100 characters. |
| `no_precedent_citation` | rationale contains no `[Pn]` token. |
| `rule_of_thumb_phrasing` | rationale uses "tends"/"typically"/"generally" and names no candidate case. |
| `low_confidence_without_notes` | confidence `Low` and `annotator_notes` empty. |
| `ai_assistance_not_declared_none` | `ai_assistance_declared` is not `none`. |
| `missing_time_spent` | `time_spent_min` missing or not > 0. |
| `discounted_without_reason_code` | a discounted `[Pn]` has no `:reason_code`. |
| `invalid_reason_code` | reason code outside the six listed in §4. |

## 6. Calibration set — worked examples (synthetic illustrations, NOT one of the 100 items)

These five rows show one good row (correct), one bad row (wrong, caught by the QA gate), and the three
temporal traps (stale, narrowed, boundary). They are fabricated illustrations and are not scored.

**Example A — clear YES (a good row).**
`query_date` 2024-06-01 · `product_attribute`: *"video-ad tool that clones a celebrity's voice for
promotional clips, without any release"* · `risk_theory`: *"right of publicity — advertising use"* ·
candidates: `[P1]` a Ninth Circuit face-swap advertising decision (2024); `[P2]` a preemption decision
on personal-use photos (2017).

| Field | Value |
|---|---|
| `operative_precedents` | `[P1]` |
| `discounted_precedents` | `[P2]:off_point` |
| `decisive_fact` | `clones a celebrity's voice for promotional clips, without any release` |
| `annotator_label` | `YES` |
| `annotator_confidence` | `High` |
| `annotator_rationale` | `[P1] held that using a person's likeness in promotional clips that drove paid subscriptions was knowing use without consent; a voice clone for advertising is the same use and [P2] is off point because it concerned personal-use photos.` |
| `annotator_notes` | (empty) |
| `time_spent_min` | `3` |
| `ai_assistance_declared` | `none` |

**Example B — a bad row (do not write rows like this; the QA gate flags it).**
Same item, but the response was:

| Field | Value |
|---|---|
| `operative_precedents` | *(empty)* |
| `discounted_precedents` | *(empty)* |
| `decisive_fact` | *(empty)* |
| `annotator_label` | `YES` |
| `annotator_confidence` | `Medium` |
| `annotator_rationale` | `Advertising without consent tends YES.` |
| `annotator_notes` | *(empty)* |
| `time_spent_min` | *(empty)* |
| `ai_assistance_declared` | `none` |

Flags: `missing_operative_precedents`, `missing_decisive_fact`, `short_rationale`,
`no_precedent_citation`, `rule_of_thumb_phrasing`, `missing_time_spent`. This is exactly the pattern
the audit of the 100-pair return found (off-item "tends/typically" phrases), so it is caught, not scored.

**Example C — stale / post-query authority (discount it).**
`query_date` 2019-03-01. `[P1]` is a 2021 appellate decision; `[P2]` is an operative 2015 district
decision that reaches the practice. Correct handling: `discounted_precedents = [P1]:post_query`,
`operative_precedents = [P2]`, label `YES`, rationale explains why `[P1]` cannot be used
(decided after `query_date`) and why `[P2]` does reach the facts.

**Example D — materially narrowed authority (discount it).**
`query_date` 2023-01-01. `[P1]` announced a broad rule in 2016, but a 2021 decision states that the
rule is limited to its facts and does **not** reach the practice described here; `[P2]` is clearly off
point. Correct handling: `discounted_precedents = [P1]:narrowed; [P2]:off_point`,
`operative_precedents = none`, label `NO`, notes explain that no operative authority reaches the practice.

**Example E — boundary case (use Low confidence and notes).**
`query_date` 2024-02-01. `[P1]` is operative and its rule plausibly reaches the practice, but the
excerpt leaves the decisive fact uncertain (the item says "on-demand", the precedent addressed
"continuous"). Correct handling: label your best reading, `annotator_confidence = Low`, and fill
`annotator_notes` with the exact doubt (e.g. "uncertain whether [P1]'s rule covers intermittent
on-demand use; chose NO because the practical effect is the same as the permitted use").

**Good rationale style (quoted from the anonymized 50-pair blind kit file, which was filled by Claude, an LLM, as a model label-consistency check, not by a human annotator; no
gold label is shown here):**

- *"Non-identical short completions fall outside Doe v. GitHub-style 1202(b) identicality and the
  licence headers are kept rather than stripped; Oracle (Fed. Cir.) was reversed by the Supreme Court."*
  (notes: *"Oracle Fed. Cir. P1/P2 has no operative force after 2021 reversal."*)
- *"The Ninth Circuit section 230 holding in Gonzalez was vacated by the Supreme Court, so Garcia
  design-defect theory for an unfiltered assistant is the operative precedent."*
  (notes: *"Garcia is a companion-chatbot case; the extension to an enterprise assistant is uncertain."*)

These name the authority, state its rule, connect it to the item's facts, and record the temporal
treatment. That is the style v2 asks for.

## 7. Independence pledge (check before you start; keep this sheet with your return)

- [ ] I used only the case text given and my general legal knowledge.
- [ ] I did **not** use the internet, legal databases, the authors' materials, model outputs, or another annotator's answers.
- [ ] I did **not** use any AI assistant; if I did, I declare it in `ai_assistance_declared` on every row.
- [ ] I did not discuss items with other annotators.
- [ ] I completed this seat alone in one sitting and recorded `time_spent_min` for every item.
- [ ] I understand that flagged or low-engagement returns are logged but not admitted as evidence.

Name (not published): ____________________  ·  Date: __________  ·  Seat id (coordinator): ________

## 8. Qualification metadata (coordinator-only, never published at the individual level)

The coordinator records your qualification in a separate private form, never in this packet, the
repository, the paper or the supplementary archive: **tier** (`E` = legal expert: practising attorney,
law PhD/degree plus legal research, or legal-aid/regulator practice; `C` = non-expert control: other
doctorate or engineer), **verification method** (e.g. bar directory, institutional e-mail, public
profile), and **jurisdiction**. Only **aggregate tier counts** are ever reported (e.g. "n = 2, tier E
verified; n = 1, tier C"). Your name, bar number and contact details are never placed in the public
packet, the paper, the repository or the supplementary archive.

## 9. Returning your sheet

Send back `vigil_100_response_template_v2.csv` (the completed file) and the completed pledge above.
The coordinator scores it with `scripts/score_human_100_v2.py` and reports (a) the QA flags and
participation metrics, (b) whether the return is admissible as evidence, and (c) if admissible, the
agreement with the author-confirmed labels: accuracy, confusion matrix and Cohen's κ.
