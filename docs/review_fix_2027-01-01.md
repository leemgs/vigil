# VIGIL — Loop 2027-01-01, iteration 1 (independent mock review → fixes)

<!-- at-a-glance -->
> **What this page gives you:** loop 2027-01-01 iteration 1 — four checkable fixes from an independent mock review (caption count, table cross-reference, cross-PDF table numbering, ex-post closure disclosure), what was not changed and why, and the verification record.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Review acted on | independent mock review of `5f3bb68` (IJCAI 2027, `#679`) | header |
| Fixes | 🔧 **4** (A1–A4) | What changed |
| Not changed (needs external data) | 5 items (W1, W2, W3, W5, W6) | What was NOT changed |
| Mock-review Overall after fixes | **2.5 (Weak Reject)** | What was NOT changed |
| `paper/main.pdf` | **9 pp.** · body ends p.7 | Verification |
| `appendix_slim.pdf` / `appendix_moved.pdf` | 25 pp. / 36 pp. | Verification |
| Tests | ✅ 149 passed · 154 skipped (repo); 148 / 155 (ZIP) | Verification |
| `reproduce_vigil.py --mode bare` | ✅ 88/88 | Verification |
| Anonymous ZIP | 226 files · 0 scan hits | Verification |

**Table numbering across the two supplementary PDFs after fix A3** — no number is shared any more:

```mermaid
flowchart LR
    S["appendix_slim.pdf<br/>kept appendices<br/>Tables 6-117"] --> M["appendix_moved.pdf<br/>Material Moved<br/>Tables 118-123"]
```

| Fix | Area | Change |
|---|---|---|
| A1 | Appendix Table 87 caption | "46-run" → **66-run** consequence check |
| A2 | Slim appendix cross-reference | audit matrix pointed to the full-length build's Table 4 |
| A3 | Cross-PDF table numbers | Material Moved tables 113–118 → **118–123** |
| A4 | Main paper §2 | discloses the one ex-post CSL closure (81 days after $t_q$) |

---

Source review: `reviews/loop-20270101/vigil_iter1.md` (independent mock review of commit `5f3bb689e516f6e493869055901d3b23d8935609`, IJCAI 2027 Main Track, ChairingTool `#679`).
Ethics rule applied: no number, prediction, label, citation or expert judgement was invented. Only verified artifacts/code/data and precise, checkable wording/formatting/numbering changes were made.

## What changed in this pass

| Item | Status | What changed / evidence |
|---|---|---|
| A1. Appendix Table 87 caption said "the 46-run consequence check" while the table row and the surrounding text report **66 stored runs** (65 NO + 1 YES on `plre_00020`) | **Fixed** | `paper/110-appendix.tex` (canonical) and the regenerated `paper/110-appendix-slim.tex`: "66-run consequence check". `appendix_moved.pdf` has no copy of this caption. |
| A2. Slim appendix said "The verification audit matrix of the main text (Table 4)" even though the 9-page main paper contains only Tables 1–2; the audit matrix is Table 4 of the full-length build and is reproduced in `appendix_moved.pdf` | **Fixed** | `paper/110-appendix.tex` → slim: "The verification audit matrix of the full-length build (Table 4, reproduced in the Material Moved section of `appendix_moved.pdf`)". |
| A3. Cross-PDF table-number collision: `appendix_slim.pdf` Tables 113–117 (prospective evaluation, power, frozen rule, counterfactual predicates, RNLP checklist) were also the numbers of the six Material Moved tables in `appendix_moved.pdf` (Tables 113–118) | **Fixed** | `paper/appendix_moved/appendix_moved.tex`: table counter set to 117 before `ijcai_trimmed_from_main`, so the six moved tables are now **Tables 118–123** and continue the kept-appendices sequence (which ends at Table 117) with no shared number. Guides updated: `paper/appendix_moved/guide.tex`, regenerated slim guide (Table G2 row now `118--123`), `paper/appendix_moved/README.md`; the numbering notes in `guide.tex` now state Tables 1–117 plus Material Moved Tables 118–123. `python3 paper/make_slim_appendix.py --check` PASS. |
| A4. Main paper §2 stated "the gate is *historical* (state at $t_q$)" without disclosing in the body that one of the 21 CSL closures is ex post (closing edge 81 days after $t_q$), a fact previously only in Appendix P / the algebra audit | **Fixed (clarity/transparency)** | `paper/020-problem.tex`: added one sentence after the historical sentence — "One of the 21 CSL closures is ex post (its closing edge postdates $t_q$ by 81 days; dated closure matches 242/243 and changes no decision; App. P of the supplementary material)." To stay inside the 7-page body, `paper/040-dataset.tex` §4.3 compresses the seed-0 filename list to `outputs/preds_*_seed0.jsonl (full, gate-only, no-gate, date-filter)` and `outputs/matched_gate/gpt4o_matched_seed0_full.jsonl`. |

## What was NOT changed (and why)

- **W1 validity reference / strict Eq. (1) gate F1**: the CSL is not a formal-supersession ground truth (literal Eq. (1) covers 4/21 closed instances), and per-run prediction files do not exist in the repository, git history, the archive or the workspace; no number was invented. Legal-expert adjudication of the closing edges remains external.
- **W2 label independence**: single-author confirmed labels (100/100), one non-author return (71/100, κ=0.303), 50-pair LLM check are already disclosed; independent blind legal-expert labels/IAA need new human data.
- **W3 per-run predictions / withheld resources**: absent everywhere (verified again). No file or number fabricated.
- **W5 P2-quality end-to-end run, W6 more disputes/seeds/power**: require new model runs or data not available here (no API credentials; no gold spans).
- **Scores**: honest mock-review Overall remains **2.5 (Weak Reject)** after these fixes; the paper's ceiling here is set by the external items above (see `reviews/loop-20270101/vigil_iter2.md`).

## Verification record (2027-01-01, Tectonic 0.15.0, `SOURCE_DATE_EPOCH=1798588800`)

- `paper/main.pdf`: **9 pp.**, 173,814 bytes, SHA-256 `66386b7960b891f4d2ef6a925bb69f4715d270f1774f4dca3c389853292ce0d5`; body ends p. 7 (line 667), Ethical Statement p. 8 (line 668), References heading p. 8 line 738, last entry p. 9 line 860; 0 overfull, 0 `??`/undefined, 0 anonymity hits, `/TemplateVersion (IJCAI.2027.1)`, empty Title/Author, fixed CreationDate.
- `paper/appendix_slim.pdf`: **25 pp.**, 324,760 bytes, SHA-256 `d75c660759772110d36f7c4cd6c72112d63cf4df9d61faf1300aa885ba7d7f29`; 0 overfull, 0 `??`; captions 6–117 (prospective 113–117).
- `paper/appendix_moved/appendix_moved.pdf`: **36 pp.**, 400,893 bytes, SHA-256 `61451a6e559e334e7354d5259ac4c2fba67285d2ca01ee526374d43f987000b8`; 0 overfull, 0 `??`; Material Moved captions now 118–123.
- `python3 paper/make_slim_appendix.py --check`: PASS; `python3 experiments/plre_reexperiment/scripts/export_authority_graph.py --check`: OK.
- `pytest -q tests` (outputs/ empty): 149 passed, 154 skipped (repo tree); 148 passed, 155 skipped (extracted ZIP); `reproduce_vigil.py --mode bare`: 88/88 both.
- `experiments/dist/supplementary_anonymous.zip` rebuilt with the documented `ANON_PATTERNS` scan: 226 files, 0 scan hits; MANIFEST_SHA256.csv / ARTIFACT_AVAILABILITY.md regenerated after all edits.
