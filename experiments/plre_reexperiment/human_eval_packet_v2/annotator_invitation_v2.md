# Invitation e-mail / message text — VIGIL v2 independent annotation seat

Subject: Independent legal-annotation request — 100 blind items, v2 structured response (~60–120 min)

---

Hello,

We are looking for independent annotators for a research study on legal-risk labels for AI products
(VIGIL / PLRE). You would receive 100 blinded items (`VGL-001` … `VGL-100`): a query date, a short
product description, a legal-risk theory, and one to four U.S. precedents with short excerpts. For each
item you answer YES or NO — whether, at the query date, an operative precedent entails exposure to the
risk theory for that product — and record a short rationale in the v2 structured layout.

What is included:
- `vigil_100_blind_cases.csv` — the 100 blinded cases (the question is repeated on every row).
- `vigil_100_response_template_v2.csv` — the structured response sheet to fill.
- `annotator_GUIDELINES_v2.md` — the v2 guidelines: the four-step procedure, column rules, worked
  calibration examples, the independence pledge and the published QA auto-flag rules.

Time: about 60–120 minutes for the full 100 items (please record `time_spent_min` per item honestly;
do not rush). You may use only the case text given and your general legal knowledge: no internet,
no legal databases, no AI tools (if you use an AI tool, declare it in `ai_assistance_declared`), and
no discussion with other annotators.

Please send back the completed CSV and the pledge sheet. Your name and contact details are kept
private (never placed in any paper, repository or public packet); the coordinator additionally records
one qualification tier (E: legal expert — practising attorney, law PhD/degree plus legal research, or
legal-aid/regulator practice; C: non-expert control) and only aggregate tier counts are ever reported.
Returns are checked by an automatic QA gate (flagged rows, rationale length, citation of `[Pn]`,
time spent); a low-engagement return is logged but not scored as evidence.

Thank you,
VIGIL study coordinator

---

Notes for the coordinator (not sent):
- Mail merge the blind cases + template + guidelines. Never send the key folder, author labels or
  model outputs.
- Record qualification tier/verification/jurisdiction in a coordinator-only file outside the repo.
- Deadline for analysis: 2027-01-03 (overall submission window closes 2027-01-05 20:59 KST).
