# VIGIL — 2027-01-01d pass (Round 3: $0 readability + Phase-1 narrative, 9-page IJCAI submission)

<!-- at-a-glance -->
> **What this page gives you:** the 2027-01-01d pass (Round 3) — a text-only readability and narrative pass on the 9-page submission: Figure 1 relabelled, §2/§4 split into scannable paragraphs, a decision-flip diagnostic, acronyms defined, duplication trimmed.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Base | Round 2 final `29558db` (9 pp.) | header |
| Numbers changed | ❌ none (checked programmatically) | header, What changed |
| Change areas | 7 | What changed |
| `paper/main.pdf` | **9 pp.** · body + Limitations end p.7 | Verification |
| Appendix PDFs | unchanged (26 pp. / 36 pp.) | What was NOT changed |
| `reproduce_vigil.py --mode full` | ✅ 506/506 | Verification |
| Manifest | 514 hashed files + 9 absent | Verification |

**Figure 1 bars after relabelling** (values unchanged; What changed):

```mermaid
xychart-beta
    title "Figure 1 gate scores (F1)"
    x-axis [ "gate only (announced)", "date filter only", "no gate", "gate only (matched)", "VIGIL Full (labels)" ]
    y-axis "F1" 0.75 --> 0.92
    bar [0.896, 0.870, 0.857, 0.853, 0.806]
```

**Decision flips of the matched gate relative to no gate** (of 100 pair decisions):

| Closure reading | Flips |
|---|---:|
| literal | 0 |
| broad | 1 |
| CSL | 2 |

> [!TIP]
> The tallest bar is the *announced*-prompt gate, the number the paper attributes to prompt wording; the matched gate (0.853) does not beat no gate (0.857).

---

Source: Round 2 final `29558db` (9-page PDF, SHA-256 `23c49635921748da4744080132130fc0759e17486b6370d234109535e35b2542`)
rebuilt from `paper/run.sh` (Tectonic 0.15.0) during this pass and reproduced byte-identically.
Ethics rule: no number, label, citation, prediction or expert judgement was invented or altered.
No model call, no new annotation; every number in the edited text is unchanged from `29558db`.

## What changed (narrative / clarity only)

| Item | What changed |
|---|---|
| Figure 1 retitled and re-labelled | The old title "Gate-only advantage, matched prompt" sat above a tallest bar that is the *announced*-prompt gate only (0.896) — the number the paper attributes to prompt wording. New title "Gate scores: announced vs. matched prompt"; bars now read `gate only (announced) 0.896`, `date filter only 0.870`, `no gate 0.857`, `gate only (matched) 0.853`, `VIGIL Full (labels) 0.806`; caption states what "announced" vs. "matched" means and keeps 0.853 vs. 0.857 (+ MDE 9–18). No value changed. |
| §2 split into scannable run-in paragraphs | The single ~30-line paragraph after Eq. (1) is now three labelled blocks: **Validity reference.** (CSL definition, "oracle" as shorthand, the three closure readings — literal 4/21, broad appellate 19/21, CSL as shipped 21/21 — contested 5/21 (23.8%), the Gonzalez caesura vs. extraction error, reach-only gate F1 0.857/0.870), **Units and the historical gate.** (operative/closed, units, "the gate is historical: it reads the state at $t_q$, not a forecast"), and **Oracle status vs. deployment.** (CSL supplied = oracle assumption, no extraction error; the only deployment-facing run is the extracted-status run, accuracy 0.346; neither bounds all systems). |
| §4.2 / §4.3 paragraph breaks | §4.2 split into benchmark description / label provenance / label-flip sensitivity; §4.3 split into release contents / alternative closure readings / withheld items. |
| Decision-flip diagnostic from the released predictions | New sentence in §4.3, derived from the released per-run predictions through `outputs/closure_reach_sensitivity_summary.*` (`changed_vs_no_gate`): "Relative to no gate the matched gate flips 0 (literal), 1 (broad) and 2 (CSL) of the 100 pair decisions: one false positive removed, and one true positive lost only under the CSL reading." (CSL: `plre_00017` gold-NO YES→NO, `plre_00023` gold-YES YES→NO; literal changes none, broad changes `plre_00017` only — already asserted in `reproduce_vigil.py`.) |
| Acronyms defined at first use | `VIGIL` expands to *Validity-Interval Gating in Litigation* (from README) in §1; `MDE` in the abstract; `IAA` in §4.1; "Cohen's κ" in the abstract. |
| Duplication trimmed (no number lost) | Discussion §7 restated §5/§8 numbers verbatim; it now states the same claims without repeating them. §3.3 no longer repeats the extracted-status numbers (they stay in §1, §5.3, Limitations); §5.2 no longer repeats the label-flip CI figures (they stay in §4.2); §5.4 (one 2-line subsection duplicating the §5 opening sentence) removed; its "five archetypes" phrase folded into §4.2. Limitations/§1/§4.1 word-trims only. Every numeric token of the `29558db` main PDF is present in this build (checked programmatically; the only token that disappears is the removed subsection number "5.4"). |
| Small clarifications | Table 1 caption no longer uses the undefined term "reach-only" ("Recomputed from the released predictions (§4.3)…"); the prospective test set is named as such in §4.2 ("The frozen prospective set for the pre-registered single-look test…"); §2 "historical" gate sentence rephrased. |

## What was NOT changed

- No result, statistic, interval, p-value, label, citation or appendix number was changed; the
  appendix PDFs (`appendix_slim.pdf` 26 pp., `appendix_moved/appendix_moved.pdf` 36 pp.) are
  unchanged (their sources were not edited).
- No new check was added to `reproduce_vigil.py` (the flip counts are already in the released
  `closure_reach_sensitivity_summary.*` and the literal/broad flip lists are asserted there), so
  the check count stays 506/506.
- Open items from `docs/review_fix_2027-01-01c.md` (independent expert labels/IAA, expert review
  of the CSL closing edges, larger benchmark, P2-quality end-to-end extractor) need new human
  data or new model runs and remain open.
- ChairingTool `#679` was not touched.

## Verification record (2027-01-01, Tectonic 0.15.0, `SOURCE_DATE_EPOCH=1798588800`)

- `paper/main.pdf`: 9 pp., 176,322 bytes, SHA-256 `99b3af9ec2d886855f08d160ffbd0a255ee5ea7ccb8578cec02749083b57da6f`;
  rebuild byte-identical; body + Limitations end p. 7 (Limitations last line 675, Ethical Statement
  line 676 on p. 7), Use of AI p. 8 (line 716), References p. 8–9 (heading line 737, last line
  877); 0 overfull, 0 `??`; `/TemplateVersion (IJCAI.2027.1)`; empty Title/Author; CreationDate
  `D:20261230000000-00'00'`.
- pdflatex cross-build (TinyTeX 1.40.29, `times`): 9 pp., Limitations/Ethics p. 7, Use of AI/References
  p. 8, 0 overfull, 0 undefined.
- Anonymity: PDF text 0 hits for the identifying strings; `pdfinfo` metadata Title/Author empty.
- `python3 scripts/audit_artifact_availability.py`: `MANIFEST_SHA256.csv` regenerated
  (514 hashed files + 9 absent items).
- Anonymous supplementary ZIP rebuilt with the documented `ANON_PATTERNS` command; byte size and
  SHA-256 in the commit message / task report.
- `reproduce_vigil.py --mode full` 506/506; `pytest -q tests` as recorded in the task report.
