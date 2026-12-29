# VIGIL submission target

- **Current intended venue:** IJCAI 2027 (International Joint Conference on Artificial Intelligence).
- **Target changed:** 2026-12-29.
- **Current status:** preparation; **IJCAI 2027 submission and venue-specific formatting
  compliance are NOT yet established.** The LaTeX sources have been aligned with the IJCAI
  2027 template (`ijcai27.sty`, `named.bst`, `ijcai_main.tex`, `main.tex`, `000-title.tex`)
  and strengthened on 2026-12-29, but `pdflatex` is not available in the work environment, so
  the checked-in `main.pdf` (R28, 44 pp., ACL format) and `appendix_moved/appendix_moved.pdf`
  (R28, 41 pp., ACL format) have **not** been rebuilt and still predate the IJCAI template.
- **Previous submission:** status on the earlier venue's submission portal is separate and must
  be verified there (ACL/ARR withdrawal evidence is an author-side requirement).

## Official deadlines (verify on the IJCAI 2027 CFP / ChairingTool)

- **Abstract deadline:** 2027-01-04 AoE (= 2027-01-05 20:59 KST). No placeholder abstracts.
- **Full paper + author info + supplementary deadline:** 2027-01-11 AoE (= 2027-01-12 20:59 KST).
- **Page limit:** at most **9 pages in total = 7 pages for the body + up to 2 additional pages
  for references**. Overlength or template-violating papers are rejected without review.
- **Template:** IJCAI 2027 author kit, US Letter, two-column, `\pdfinfo{/TemplateVersion (IJCAI.2027.1)}`.
- **Supplementary material:** separate anonymous PDF/ZIP, **≤ 50 MB**.
- **Reviewing / administration:** reciprocal reviewer designation (qualified author),
  ORCID/author registration, per-author 8-submission cap and Primary Paper Initiative fee,
  COI, and confirmation that no other formally published venue is considering the work.

## Current inventory (R28 baseline named in `reviews/vigil_ijcai2027_review.md`, 2026-12-29)

| Part | R28 `main.pdf` location | Size | Target under IJCAI 2027 |
|---|---:|---:|---|
| Body (abstract, Fig. 1, §1–§8 Conclusion) | pp. 1–8 | 8 pp. | **≤ 7 pp.** (must cut ~1 p.) |
| Limitations (`090-limitations.tex`) + Ethical Considerations incl. Use of AI (`085-ethics.tex`) | pp. 9–12 | ~3 pp. | Compress and place only as the IJCAI 2027 CFP allows (inside the 7 body pp. or reference pages); full text in supplement |
| References (`references.bib` → `main.bbl`, 71 entries) | pp. 12–15 | ~4 pp. | **≤ 2 pp.** |
| Appendix Guide + slim appendix (`110-appendix.tex` → `110-appendix-slim.tex`, `appendix_moved/guide.tex`) | pp. 15–44 | ~30 pp. | **Move out** of the 9-page submission PDF into the anonymous supplementary ZIP / separate appendix PDF |
| `appendix_moved/appendix_moved.pdf` (moved appendices E, L, Q, U, V, W) | separate file | 41 pp. | Rebuild in IJCAI template; include in the anonymous supplementary ZIP |

## IJCAI 7+2 Page Trim Checklist (before submission on 2027-01-11 AoE)

### A. Submission PDF — build `ijcai_main.tex` only, total ≤ 9 pages (7 body + 2 references)

- [ ] Rebuild in a LaTeX environment (pdflatex + bibtex + 2× pdflatex). **Not done here:
      `pdflatex` is not installed in this environment.**
- [ ] Use `ijcai_main.tex` (it does **not** input `110-appendix-slim`); do **not** submit
      `main.pdf` / `main.tex` (which is the full companion build with appendix).
- [ ] Verify the rebuilt PDF: US Letter (8.5×11 in), two-column, `TemplateVersion
      IJCAI.2027.1`, no ACL footer ("Anonymous ACL submission"), no line numbers
      (`lineno` removed from `ijcai_main.tex`; confirm against the official 2027 kit),
      anonymous author string (`Anonymous IJCAI submission`), no `??` / undefined references.
- [ ] **Body: 8 pp. → ≤ 7 pp.** (Conclusion must end on p. 7). Candidate moves, in priority order:
      - [ ] `paper/040-dataset.tex`: move Table 2 (`tab:dataset`, VIGIL-Dataset summary; the
            dataset is not used in the primary PLRE claims) and Table 3 (`tab:audit`,
            verification audit matrix) to the supplement; keep 2–3 summarizing sentences.
      - [ ] `paper/050-experiments.tex`: move Table 5 (`tab:e2e`) panels (b) and (c) to the
            supplement (retain panel (a) or a 2-line text summary); move Table 4
            (`tab:controlled`) rows "Date filter only", "Post-hoc regeneration filter" and
            "B5 (three iterations)" to the supplement, leaving the four core rows
            (VIGIL Full; closed-status gate only; gate only, matched prompt; no gate).
      - [ ] `paper/015-figure1.tex`: shrink Figure 1 from `figure*` (two-column) to a
            single-column figure, or keep Panel B in the body and move Panel A detail.
      - [ ] `paper/060-related.tex`: compress Related Work to ≤ 1/3 page (full comparison stays
            in the supplement).
      - [ ] `paper/040-dataset.tex` §4.1: shorten the dataset-statistics paragraph (keep the
            `tab:dataset` numbers in the supplement).
      - [ ] `paper/050-experiments.tex` §5.3/§5.4: merge the pre-loss 372-pair paragraph into
            one sentence (full record in supplement).
- [ ] **Limitations + Ethical Considerations + Use of AI:** currently ~3 pp. (`090-limitations.tex`
      and `085-ethics.tex`, R28 pp. 9–12). Confirm the IJCAI 2027 rule for required statements;
      compress to fit within the 7-page body (target ≤ 0.5–0.75 p.) or place only where the CFP
      allows; keep the full versions in the supplement.
- [ ] **References: ~4 pp. → ≤ 2 pp.** (`main.bbl` has 71 entries). Trim citations that are not
      load-bearing for the five claims (e.g. overview/background-only citations, keeping every
      citation used in the body valid), then re-run BibTeX; confirm the bibliography ends by
      p. 9.
- [ ] Check the compiled page count directly: body ends ≤ p. 7; references ≤ 2 pp.; total ≤ 9 pp.

### B. Supplementary archive — separate anonymous PDF/ZIP, ≤ 50 MB

- [ ] Remove the Appendix Guide and slim appendix from the submission PDF (they are the
      ~30 pp. R28 pp. 15–44: `110-appendix.tex` / `110-appendix-slim.tex` and
      `appendix_moved/guide.tex`). They live only in the supplement / separate appendix PDF.
- [ ] Rebuild `paper/appendix_moved/appendix_moved.tex` (and `paper/main.tex` if distributing
      the kept appendices as a PDF) with the IJCAI template in a LaTeX environment.
- [ ] Run the anonymous staging builder:
      `cd experiments && ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관' ./make_supplementary.sh -o dist/supplementary_anonymous.zip`
- [ ] Verify the ZIP is ≤ 50 MB, the text scan reports 0 hits, and it contains only the
      anonymous staging output: **exclude** `paper/VENUE.md`, `paper/REVIEW_TODO.md`,
      `paper/REVIEWER_ACCEPT_TODO.md`, `paper/SUPPLEMENTARY_CHECKLIST.md`, `README.md`, `.git`
      and any other files containing author-identifying strings (`Geunsik`, `leemgs`, `Samsung`,
      `Sungkyunkwan`, `임근식`).
- [ ] Verify PDF metadata hygiene: anonymous author/title, no creation-timezone leak.
      `ijcai_main.tex` sets `\pdfinfoomitdate=1` and `\pdfsuppressptexinfo=-1` under pdfTeX;
      verify the produced PDF metadata explicitly.
- [ ] Confirm `python3 paper/make_slim_appendix.py --check` passes (PASS on 2026-12-29).

### C. Author-side items that cannot be fixed by editing the repository

- [ ] **ACL/ARR withdrawal evidence** from the earlier submission portal (dual-submission risk).
- [ ] **Use of AI placeholders** in `paper/085-ethics.tex`: fill every
      `[AUTHOR TO FILL: exact tool name/version ...]` and `[AUTHOR TO FILL: exact verification steps ...]`
      with the real tool names, versions, uses, and verification procedures; confirm the
      drafting history contains no AI-generated manuscript text.
- [ ] **ChairingTool**: real abstract by 2027-01-04 AoE; authors, ORCIDs, author order, title,
      full paper and supplementary by 2027-01-11 AoE.
- [ ] **Reciprocal reviewer** designation, per-author 8-paper cap / Primary Paper Initiative fee,
      COI and dual-submission declarations.
- [ ] **Research gaps raised by the review that editing alone cannot close**: independent
      multi-expert blind adjudication and IAA (W3), strict formal-closure reclassification
      (W2), P2-quality extraction end-to-end run (W4), larger prospective sample / powered
      replication (W3), and legal-expert verification of the curated status layer.
