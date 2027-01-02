# VIGIL — Round 3 → Round 4 hardening map (2026-12-31)

<!-- at-a-glance -->
> **What this page gives you:** the Round 3 → Round 4 hardening map (2026-12-31) — the status of every desk-reject check, weakness, question, comment and priority item from the Round-3 mock review, the ACL → IJCAI transition checks, extra consistency fixes, and the verification record.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Review acted on | Round-3 mock review of `8803231` (IJCAI 2027 section) | header |
| `paper/main.pdf` | **9 pp.** · body ends p.7 (Tectonic and pdfLaTeX cross-build) | §1 a, §8 |
| Rows in §1–§4 | **31** → ✅ 10 already satisfied · 🔧 9 fixed · 🟡 4 partially fixed · ⏳ 8 author-action (산출) | §1–§4 |
| Tests | ✅ 149 passed · 154 skipped · 0 failed | §8 |
| `reproduce_vigil.py --mode bare` | ✅ 88/88 | §8 |
| Anonymous ZIP | 225 files · 0 scan hits · no `outputs/` | §1 d, §8 |
| Extra consistency fixes | 6 files/scripts | §7 |

**Status of the 31 tracked rows** (§1 desk 13 · §2 weaknesses 7 · §3 questions 5 · §4 comments 6; 산출 from the status columns):

```mermaid
xychart-beta
    title "Round-4 status by section (rows)"
    x-axis [ "Desk checks", "Weaknesses", "Questions", "Comments" ]
    y-axis "Rows" 0 --> 14
    bar [13, 7, 5, 6]
```

| Section | 🔧 Fixed | 🟡 Partially | ✅ Already satisfied | ⏳ Author-action |
|---|---:|---:|---:|---:|
| §1 Desk-reject checks | 3 | 1 | 5 | 4 |
| §2 Weaknesses | 1 | 2 | 2 | 2 |
| §3 Questions | 2 | 1 | 0 | 2 |
| §4 Comments | 3 | 0 | 3 | 0 |

```mermaid
pie showData
    title 31 rows by Round-4 status
    "Already satisfied" : 10
    "Fixed" : 9
    "Author-action-required" : 8
    "Partially fixed" : 4
```

> [!IMPORTANT]
> The blockers that remain are all author-side: portal items (abstract, reciprocal reviewing, paper cap, COI) and evidence that does not exist in the repository — per-run prediction files and independent legal-expert labels.

---

Source review: `downloads/r3-mock-review-2026-12-31/1a2c9ed3ae12f470_ANGjdJ9G_Review_v3_ACL2027_Truthprint_Semantos_IJCAI2027_VIGIL.md` (VIGIL / IJCAI 2027 section, mock review of commit `880323189f2ce2ff17cfa2381bd5449e42037869`).
Ethics rule applied: no number, prediction, label, annotator identity or author confirmation was invented. Only existing verified artifacts/code/data and honest disclosure were edited.

Status legend: **Fixed** = corrected in the repository in this pass; **Partially fixed** = honest disclosure/clarity improved, underlying evidence gap remains; **Author-action-required** = needs new human data, new runs or portal access; **Already satisfied** = verified present in the current sources/PDF without change.

## 1. Desk-reject checks (§2)

| Item | Verdict in R3 | R4 status | Evidence / action |
|---|---|---|---|
| a) Body 7 pp. + references 2 pp., total 9 pp. | 충족 | **Fixed (verified)** | Tectonic build: 9 pp., body ends p. 7 (line 657), Ethical Statement p. 7 (line 658), References pp. 8–9 (line 730–852). pdfLaTeX + `times` cross-check: 9 pp., body ends p. 7 (line 647), Ethical Statement p. 7 (line 648). |
| b) Official IJCAI 2027 format | 충족 (reviewer-built pdfLaTeX) | **Fixed (verified)** | Committed `paper/main.pdf` rebuilt with Tectonic (`paper/run.sh`); independent pdfLaTeX + `times` build (TinyTeX, TeX Live 2026) from the same sources: 9 pp., body ends p. 7, 0 overfull, 0 undefined. SHA-256 recorded in `paper/VENUE.md`. |
| c) Double blind (PDF) | 충족 | **Already satisfied** | `Anonymous IJCAI submission` present; author names/handles/emails 0 hits in PDF text; Title/Author metadata empty. |
| d) Anonymous supplement ≤ 50 MB | 충족 (author record) | **Fixed (re-verified)** | Rebuilt `experiments/dist/supplementary_anonymous.zip`: 225 files, 0 identifying-string scan hits (script scan + independent ZIP content/metadata scan); no `outputs/`, no `preds_*.jsonl` inside. |
| e) Self-containedness / rendering | 부분 충족 | **Partially fixed** | Missing per-run prediction files disclosed in §4.3 (now also states no per-run file exists in the repository history), §4.2, Table 1 caption, Limitations, audit matrix, and corrected README/supplementary docs. Contract-filling prediction files themselves are **Author-action-required** (do not exist in repo, git history, legacy zips, archive or workspace; not fabricated). |
| f) Ethics | 충족 | **Already satisfied** | Ethical Statement unchanged; label provenance (single-author, non-author return, LLM 50-pair check) kept distinct. |
| g) Generative-AI policy | 충족 | **Already satisfied** | `086-use-of-ai.tex` discloses all three uses (Grammarly/Claude prose editing; Gemini/Claude code assistance; Claude 50-pair label-consistency check, not human). Author confirmation items P0-B/R1, P0-3/R2, P1-B/R3 remain author-side. |
| h) Fabrication / citation mismatch | 발견 없음 | **Already satisfied** | 71-reference audit (`docs/reference_audit_2026-12-31.md`) retained; no citation change needed. |
| i) ChairingTool abstract/authors/ORCID | 확인 불가 | **Author-action-required** | Portal-only; deadlines 2027-01-05 20:59 KST (abstract), 2027-01-12 20:59 KST (paper). |
| j) Reciprocal reviewing | 확인 불가 | **Author-action-required** | Portal-only. |
| k) 8-paper cap / Primary Paper | 확인 불가 | **Author-action-required** | Portal-only. |
| l) Dual submission | 충족 (author) | **Already satisfied** | ACL/ARR withdrawal author-confirmed 2026-12-30. |
| m) COI / co-author consent / duplication | 확인 불가 | **Author-action-required** | Portal-only. |

## 2. Weaknesses (§4.3)

| ID | R3 summary | R4 status | What changed / what remains |
|---|---|---|---|
| W1 | CSL vs Eq. (1): reach-only sensitivity added; strict Eq. (1) gate F1 not recomputed (no per-run predictions) | **Partially fixed** | (i) Restored accurate Gonzalez sentence: "The Gonzalez criterion **differs from** the extraction error … the CSL closes only the two Ninth Circuit dispositions that the Supreme Court order formally vacated and remanded, whereas the extractor predicted that cautionary 'declined to resolve' passage as Vacates against 13 authorities outside its gold scope" (§2, `020-problem.tex`). (ii) §4.3 now states explicitly that no per-run file exists in the repository history (answers Q5). (iii) Strict Eq. (1) F1 / removal contrasts remain **Author-action-required**: no per-run prediction files exist anywhere in the repo, history, archive or workspace; recomputation is not possible without them. Reach-only counts (4/243 in 4 gold-NO `d_andersen` pairs; 19/243 broad appellate; 19/243 Raw Story open) remain in §2, Table 1 caption and Limitations. |
| W2 | Label reliability: single-author 100/100, one non-author κ=0.303, 50-pair LLM check | **Author-action-required** (disclosure already complete) | Disclosure retained in abstract, §4.2, Table 1 caption, Ethical Statement and Limitations (including High 23/24 κ=0.913 vs Medium 48/76 κ=0.050; rater expertise unverified; no IAA). New independent blind legal-expert adjudication (2–3 raters, ≥76 Medium rows) needs new human data. |
| W3 | Unit mismatch (issue vs case level) | **Already satisfied** | §2 states holding unit is the definition and the released 49-node registry is curated at case/order level; all empirical closure is the case-level CSL. |
| W4 | Power/generality: MDE 9–18 points over 27 disputes | **Author-action-required** | Conclusions remain consistently limited to "no large gain detected" (not equivalence); TOST margins explicitly post hoc/unregistered. More disputes or a pre-specified equivalence margin require new data/runs. |
| W5 | Key numbers not independently checkable: prediction files absent, 372-pair lost, extraction inputs withheld | **Partially fixed** | (i) Extraction F1 (0.80/0.81) is already not claimed as a contribution and marked non-auditable (§1, §3.3, Table 1/audit). (ii) Repo README, experiment README, `SUPPLEMENTARY_README_EN.md`, `ARTIFACT_AVAILABILITY.md`, `DATA_AND_GRAPH_CARD.md` and their generator scripts no longer claim predictions/`outputs/` travel in the archive; they state the archive ships data, labels, scripts and appendix only. (iii) Including the 100-pair per-run prediction files is **Author-action-required** (files absent; not fabricated). |
| W6 | Readability: body mostly fixed in R2 | **Fixed** | Fig. 1 caption changed from "matched removal is null against no gate" to "matched removal detects no large gain over no gate (underpowered for small effects)", matching §5.1. Table 2 (closest-systems comparison), Table 1 date-filter row, CSL terminology unification and question-led abstract verified present in the 9-page PDF. |
| W7 | Depth of formalization | **Already satisfied** | Propositions 1–2 retitled as a document-local-filter lower bound and a conditional error decomposition; §2 states state errors are not F1 bounds; Observation 3 states simulation-only support (0 real reinstatement chains). |

## 3. Questions (§4.4)

| Q | R4 status | Response |
|---|---|---|
| Q1 strict Eq. (1) effect on Table 1 / removal contrasts | **Author-action-required** | Not computable without per-run prediction files (absent). Reach-only scope given: only 4/243 passages in 4 gold-NO pairs (all `d_andersen`); no gold-YES recall can change there, and whether those four predictions change is untested. |
| Q2 Gonzalez error criterion | **Fixed** | §2 now states the criterion **differs from** the extraction error and explains why (CSL closes only the two formally vacated-and-remanded Ninth Circuit dispositions; the extractor predicted the cautionary "declined to resolve" passage as Vacates into 13 out-of-scope authorities). |
| Q3 Raw Story open | **Partially fixed** | Already answered in §2/Table 1/Limitations: treating the two Raw Story not-followed rulings as open leaves 19/21 dated closed (19/243 in 19 pairs). F1 effect remains **Author-action-required** (no prediction files). |
| Q4 Independent expert adjudication | **Author-action-required** | Needs new human annotation; not fabricated. |
| Q5 Why prediction files are not in the supplement | **Fixed (disclosure)** | §4.3 states the git-ignored `outputs/` directory is empty and no per-run file exists in the repository history; README and supplementary docs corrected to stop implying the archive contains them; ZIP verified to contain none. |

## 4. Comments / suggestions (§4.5)

| Comment | R4 status | Action / evidence |
|---|---|---|
| Related Work very short; comparison table against temporal RAG / legal version retrieval | **Already satisfied** | Table 2 (`tab:closest`) compares CAR, CaseFacts, SAT-Graph RAG, LawInForce-eCFR, LegalSearch-R1 and VIGIL; verified in p. 7 PDF. |
| Reduce duplication between Fig. 1 caption and abstract | **Fixed** | Fig. 1 caption has no duplicated F1 numbers and now uses precise "no large gain … (underpowered for small effects)" wording. |
| Table 1 omits the date-filter row (0.870) | **Already satisfied** | Table 1 includes "Date filter only" P 0.769 / R 1.000 / F1 0.870 / YES 39 (30/9) / Stale 0.85 / ΔF1 +0.064 [+0.003, +0.136]. |
| Unify "oracle", "reference", "released-registry closed", "curated status layer" | **Already satisfied** | Body uses "curated status layer (CSL)"; "oracle" appears only as title shorthand explicitly defined in §1/§2. |
| Update `main.pdf` SHA-256 in `VENUE.md` | **Fixed** | `paper/VENUE.md` header and build section updated with new SHA-256 and both build results. |
| [R3 new] §2 Gonzalez sentence "is consistent with … whereas" self-contradiction | **Fixed** | Restored the round-2 accurate "differs from" framing (`020-problem.tex`); verified in the rebuilt PDF. |

## 5. Priority table (§5.5) and Phase-1 risks

| Priority / item | R4 status |
|---|---|
| P0 portal (abstract, camera-ready upload) | **Author-action-required** (portal-only). |
| P1 strict Eq. (1) / Raw Story-open F1 recomputation | **Author-action-required** — no per-run prediction files exist; no number invented. |
| P1 include 100-pair per-run prediction files in anonymous ZIP | **Author-action-required** — files absent from repo/history/archive/workspace; disclosure corrected and verified. |
| P1 independent legal-expert blind adjudication + IAA | **Author-action-required** — new human data needed. |
| P2 related-work comparison table | **Already satisfied** — Table 2 present. |
| P1 Gonzalez sentence | **Fixed** — "differs from". |
| Phase-1 risk 1 (strict Eq. (1) not recomputed) | Remains, disclosed; blocked by absent predictions. |
| Phase-1 risk 2 (human label evidence) | Remains, disclosed; needs new expert annotation. |
| Phase-1 risk 3 (US federal 100 pairs / 27 disputes, MDE 9–18) | Remains, disclosed as scope/power limitation; needs new data. |

## 6. ACL → IJCAI transition checks (§5.6)

| Check | R4 status |
|---|---|
| IJCAI format | **Fixed (verified)** — both Tectonic and pdfLaTeX + `times` builds are 9 pp., body ends p. 7. |
| 7-page body / ≤2-page references | **Fixed (verified)** — body ends p. 7 (Tectonic line 657; pdfLaTeX line 647); References end p. 9. |
| Body self-containedness | **Partially fixed** — prediction-file gap disclosed precisely; remaining gap is author-action. |
| Anonymous supplement | **Fixed (verified)** — 225 files, 0 hits, no `outputs/`/`preds_*.jsonl`. |
| Use of AI statement | **Already satisfied** — complete; author confirmations remain. |
| Previous-venue withdrawal | **Already satisfied** (author-confirmed). |
| Content changes beyond retitling | Not applicable (content changes documented throughout). |

## 7. Additional repository consistency fixes (not in the review, found during this pass)

- `README.md`: removed the false claim that `outputs/` "travels inside the anonymous supplementary zip"; corrected reproducibility-boundary wording, test/reproduce counts, stale `[AUTHOR TO FILL]`/ZIP statements, and PDF SHA-256.
- `experiments/plre_reexperiment/README.md`: corrected "Prediction and aggregate files are also included in the anonymous supplementary zip"; added availability note.
- `experiments/SUPPLEMENTARY_README_EN.md`: added a prominent availability note; corrected the claim that per-instance predictions/aggregate results are in the archive and that "every number can be re-derived from this archive alone"; updated manifest/test/reproduce counts.
- `experiments/plre_reexperiment/scripts/audit_artifact_availability.py` → regenerated `ARTIFACT_AVAILABILITY.md` and `MANIFEST_SHA256.csv`: narrative now conditional on `outputs/` being empty; no longer claims predictions are staged into the archive; updated test/reproduce measurements (149 passed / 154 skipped; 88/88 bare).
- `experiments/plre_reexperiment/scripts/export_authority_graph.py` → regenerated `DATA_AND_GRAPH_CARD.md`: removed "predictions … fully reproducible from this supplement" and corrected the `outputs/authority_evidence_summary` note.
- `paper/run.sh`: added the fourth pdfLaTeX pass needed to settle cross-references ("Label(s) may have changed" warning after 3 passes).

## 8. Verification record (2026-12-31)

- `paper/main.pdf` (Tectonic 0.15.0, `paper/run.sh`): 9 pp.; body ends p. 7 (line 657); Ethical Statement p. 7 line 658; References p. 8 line 730 – p. 9 line 852; 0 overfull, 0 `??`/undefined, 0 `AUTHOR TO FILL`, 0 anonymity hits; SHA-256 `d3d2484476105cf9c635738385d435a501b0e72b87c80be0e5a814f147ae1bd1`.
- pdfLaTeX + `times` build (TinyTeX, TeX Live 2026; `pdflatex → bibtex → pdflatex ×3`): 9 pp.; body ends p. 7 line 647; Ethical Statement p. 7 line 648; 0 overfull, 0 undefined; SHA-256 `4dc907753a5dc2ad6676537ffd376627b80a11489d1dd91d0ec6b7635abf368d`.
- `paper/appendix_moved/appendix_moved.pdf`: unchanged, 36 pp., SHA-256 `1462149a8267ba8f097fb4757e7ad69ccf11b4a293d9562d8e026d39945f4f3d`.
- `python3 paper/make_slim_appendix.py --check`: PASS.
- `python3 scripts/export_authority_graph.py --check`: OK.
- `python3 -m pytest -q tests` (bare, `outputs/` empty): 149 passed, 154 skipped, 0 failed.
- `python3 reproduce_vigil.py --mode bare`: 88/88 checks passed.
- `audit_artifact_availability.py`: regenerated `MANIFEST_SHA256.csv` (274 hashed files + 9 absent items = 283 rows) and `ARTIFACT_AVAILABILITY.md`.
- Anonymous supplementary ZIP: rebuilt with the documented `ANON_PATTERNS` scan; 225 files; 0 hits; no `outputs/` directory, no `preds_*.jsonl` (independent ZIP verification). Exact byte size and SHA-256 are recorded in the commit message and the task report (they cannot be embedded in a hashed file without invalidating the manifest).
