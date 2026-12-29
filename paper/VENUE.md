# VIGIL submission target

- **Current intended venue:** IJCAI 2027 (International Joint Conference on Artificial Intelligence).
- **Target changed:** 2026-12-29.
- **Current status (2026-12-30):** the IJCAI 2027 submission PDF **is built**:
  `paper/main.pdf` — **9 pages** (at most 7 pages of body content, then Ethical
  Statement, Use of AI and References on the remaining pages), US Letter,
  two-column, line-numbered as in the official IJCAI-27 kit, anonymous
  (`Anonymous IJCAI submission`), no `??` / undefined references, no ACL footer.
  SHA-256 `59ed176156c68e0bee94a812134e1cab0269852b693a8fd544124ca264dfb9fc`.
  The supplementary appendix `paper/appendix_moved/appendix_moved.pdf` was also
  rebuilt in the IJCAI template (36 pp., SHA-256
  `e624bd96c614a0ce6d3f64121f53effb384771c6b35c7aa94ba6541d294a704a`).
  See "IJCAI 2027 build record" below for the toolchain and verification.
- **Previous submission:** status on the earlier venue's submission portal is
  separate and must be verified there (ACL/ARR withdrawal evidence is an
  author-side requirement).
- **Not yet done (author-side):** the anonymous supplementary ZIP
  (`dist/supplementary_anonymous.zip`) was **not** rebuilt in this pass;
  the `[AUTHOR TO FILL]` Use of AI placeholders are intentionally left for the
  human authors; ChairingTool, ORCID, reciprocal reviewer and dual-submission
  items are unchanged (see section C).

## Official deadlines (verify on the IJCAI 2027 CFP / ChairingTool)

- **Abstract deadline:** 2027-01-04 AoE (= 2027-01-05 20:59 KST). No placeholder abstracts.
- **Full paper + author info + supplementary deadline:** 2027-01-11 AoE (= 2027-01-12 20:59 KST).
- **Page limit (official IJCAI-27 instructions, `ijcai27.tex` line 125):** "All
  paper submissions to the main track must have a maximum of seven pages, plus
  at most two for references / acknowledgements / contribution statement /
  ethics statement / use of AI statement." Overlength or template-violating
  papers are rejected without review.
- **Template:** IJCAI 2027 author kit, US Letter, two-column,
  `\pdfinfo{/TemplateVersion (IJCAI.2027.1)}`. The official template keeps
  `\linenumbers` for the submission version (commented out only for camera-ready).
- **Supplementary material:** separate anonymous PDF/ZIP, **≤ 50 MB**.
- **Reviewing / administration:** reciprocal reviewer designation (qualified author),
  ORCID/author registration, per-author 8-submission cap and Primary Paper Initiative fee,
  COI, and confirmation that no other formally published venue is considering the work.

## Verified against the official IJCAI 2027 author kit (2026-12-30)

- Official kit: `https://ijcai.org/sites/default/files/Guidelines/FormattingGuidelines-IJCAI-27.zip`
  (contains `ijcai27.tex`, `ijcai27.sty`, `ijcai27.bib`, `named.bst`, `ijcai27.docx`).
- `ijcai27.sty` SHA-256 `cdf7ca9a28c6b1ba60cde0f42019ccea3722838242b69471db572d21f879d3b2`
  and `named.bst` SHA-256 `72c53a0febca9745a9a6febdc1e49327d2b6ac4f161e1d7a210dd47e5f5dda40`
  — **byte-identical** to `paper/ijcai27.sty` and `paper/named.bst`.
- Therefore the `\typeout{Conference Style, version of November 2018}` header in
  `ijcai27.sty` is part of the official 2027 kit (the 2027 style file still
  carries that 2018 version string); it is not a stale file. No margins or font
  sizes were altered.
- The official template's order of sections: main content (numbered) →
  appendices (optional) → Ethical Statement → Acknowledgements → Contribution
  Statement → Use of AI → References. Ethical Statement and Use of AI are
  unnumbered `\section*` sections that may be placed on the references pages.
- Submission builds keep `\linenumbers`; the official template states "Comment
  out this line in the camera-ready submission".

## Current inventory (IJCAI 2027 build, 2026-12-30)

| Part | Where | Size | Status vs IJCAI 2027 |
|---|---|---:|---|
| Title + abstract + §1–§8 + Limitations | `main.pdf` pp. 1–7 | 7 pp. | **Within the 7-page body limit** (§8 Conclusion ends on p. 7 after line 574; Limitations ends on p. 7, line 640) |
| Ethical Statement + Use of AI | `main.pdf` pp. 7–8 | ~0.5 pp. (0.33 p. on p. 7 + 0.19 p. on p. 8) | Unnumbered statements on the references pages (allowed) |
| References (26 entries cited in the submission) | `main.pdf` pp. 8–9 | ~1.1 pp. | **Within the ≤ 2-page allowance** (References + statements end on p. 9, line 818) |
| Supplementary appendix (moved appendices E, L, Q, U, V, W + material moved from the 9-page main paper) | `appendix_moved/appendix_moved.pdf` | 36 pp. | Separate anonymous supplementary PDF, IJCAI template |
| Slim appendix / full companion build | `110-appendix.tex`, `110-appendix-slim.tex`, `main.tex` | — | Internal companion build only; **not** the submission PDF |

### What moved out of the 9-page main paper (source kept, nothing deleted)

The submission build (`ijcai_main.tex`, `\ijcaisubtrue`) omits five floats and
the extra result rows/caption detail; the full companion build (`main.tex`,
`\ijcaisubfalse`) still contains them, and they are stored verbatim in
`appendix_moved/ijcai_trimmed_from_main.tex` (compiled into
`appendix_moved.pdf`, "Material Moved from the 9-Page Main Paper"):

- two-panel Figure 1 (the single-column Panel B remains in the submission);
- Table "Units of analysis" (`tab:units`, now stated in §2 prose);
- Table "Treatment-layer validation" (`tab:treatment`, numbers stated in §3.3);
- Table "VIGIL-Dataset summary statistics" (`tab:dataset`, numbers stated in §4.1);
- Table "Verification audit matrix" (`tab:audit`, stated in §4.3 prose);
- the full seven-row primary controlled-benchmark table (submission keeps the
  four core rows; date filter, post-hoc regeneration filter, B5, seed means and
  paired counts are in the appendix);
- the full end-to-end table panels (a)–(c) (submission keeps panel (a)).

Every number remains in the main text or the full-length appendix.

## IJCAI 2027 build record (2026-12-30)

- **Command:** `cd paper && ./run.sh` (tectonic 0.15.0, XeTeX, fallback path; the
  script uses `pdflatex + bibtex + 2× pdflatex` when `pdflatex` is installed).
- **Fonts in this environment:** the official template's `times` (PSNFSS) package
  is pdfLaTeX-only; under XeTeX/tectonic the preamble loads the
  metric-compatible **Liberation Serif / Sans / Mono** Times clones (fontspec),
  in both `ijcai_main.tex` and `main.tex`. Math fonts stay Computer Modern, as in
  the official template. With pdfLaTeX the same sources use `\usepackage{times}`.
  (Liberation Serif has no true small caps; LaTeX substitutes for the `sc`
  entry of the reference list — cosmetic only.)
- **Metadata:** `\TemplateVersion (IJCAI.2027.1)` present in the PDF Info dict;
  Title/Author empty; `CreationDate D:20261230000000-00'00'` (UTC midnight fixed
  via `SOURCE_DATE_EPOCH=1798588800`; no local timezone offset).
- **Checks on `paper/main.pdf`:** 9 pages; page size 612×792 pt (US Letter);
  two columns; `Anonymous IJCAI submission` present, `Anonymous ACL submission`
  0 hits; author identifiers (`leemgs`, `Geunsik`, `Samsung`, `Sungkyunkwan`,
  `임근식`) 0 hits; `??` / `[?]` / `undefined` 0; line numbers present (as in
  the official submission template); 0 overfull boxes; `AUTHOR TO FILL`
  placeholders 3 (deliberate).
- **Checks on `appendix_moved/appendix_moved.pdf`:** 36 pages, IJCAI template,
  Liberation Serif, no `??`, includes the moved main-paper material.
- `python3 paper/make_slim_appendix.py --check` → exit 0 (PASS), after updating
  the claim-map sentence on label-flip counts (`6/100, 0/100, 5/100`).

## IJCAI 7+2 Page Trim Checklist (executed 2026-12-30)

### A. Submission PDF — `ijcai_main.tex` → `main.pdf`, total ≤ 9 pages

- [x] Rebuilt with tectonic (XeTeX) — `pdflatex` is still not installed here; the
      sources keep the pdfLaTeX path (`\usepackage{times}`, `\pdfinfo`).
- [x] `ijcai_main.tex` does **not** input `110-appendix-slim`; it is the
      submission entry point (`main.tex` is the full companion build only).
- [x] Verified: US Letter (612×792 pt), two-column, `TemplateVersion
      IJCAI.2027.1`, no ACL footer, line numbers as in the official 2027 kit,
      `Anonymous IJCAI submission`, no `??` / undefined references.
- [x] **Body: ≤ 7 pp.** (§8 Conclusion and Limitations end on p. 7: the last body line is 640,
      before the Ethical Statement at line 641). Done by: moving Tables `tab:dataset` and `tab:audit` to the
      supplement; trimming `tab:controlled` to its four core rows and a shorter
      caption; moving `tab:e2e` panels (b)/(c); making Figure 1 single-column
      (Panel B); compressing the abstract (289 → ~190 words), Introduction,
      Related Work, Dataset, Experiments, Related Work citations and Limitations;
      defining MDE/TOST/LODO/B5; fixing all `App. N` prose references.
- [x] **Limitations + Ethical Statement + Use of AI** now finish inside the
      references-page allowance (p. 7 bottom – p. 8 top); Use of AI is its own
      `\section*{Use of AI}` section; placeholders preserved verbatim for the
      human authors.
- [x] **References: ≤ 2 pp.** — the submission cites 26 entries (the
      background-only citations flagged by VENUE were trimmed from the body); the
      bibliography ends on p. 9 line 818. Every `\cite` in the body resolves.
- [x] Page count checked directly on the compiled PDF: body ends p. 7;
      statements + references ≤ 2 pp.; total = 9 pp.

### B. Supplementary archive — separate anonymous PDF/ZIP, ≤ 50 MB

- [x] Appendix Guide and slim appendix are NOT in the submission PDF.
- [x] `appendix_moved/appendix_moved.tex` rebuilt with the IJCAI template
      (36 pp.) and includes the moved main-paper floats.
- [ ] Run the anonymous staging builder:
      `cd experiments && ANON_PATTERNS='\bLim\b|Geunsik|leemgs|임근식|Samsung|Sungkyunkwan|성균관' ./make_supplementary.sh -o dist/supplementary_anonymous.zip`
      — **not run in this pass** (staging outputs are not in this workspace).
- [ ] Verify the ZIP is ≤ 50 MB, the text scan reports 0 hits, and it contains
      only the anonymous staging output: **exclude** `paper/VENUE.md`,
      `paper/REVIEW_TODO.md`, `paper/REVIEWER_ACCEPT_TODO.md`,
      `paper/SUPPLEMENTARY_CHECKLIST.md`, `README.md`, `.git` and any other
      files containing author-identifying strings.
- [x] PDF metadata hygiene checked on `main.pdf`: anonymous author/title, no
      creation-timezone leak (UTC `-00'00'`), `\TemplateVersion` set.
- [x] `python3 paper/make_slim_appendix.py --check` → PASS (2026-12-30).

### C. Author-side items that cannot be fixed by editing the repository

- [ ] **ACL/ARR withdrawal evidence** from the earlier submission portal (dual-submission risk).
- [ ] **Use of AI placeholders** in `paper/086-use-of-ai.tex`: fill every
      `[AUTHOR TO FILL: ...]` with the real tool names/versions, uses and
      verification procedures; confirm the drafting history contains no
      AI-generated manuscript text.
- [ ] **ChairingTool**: real abstract by 2027-01-04 AoE; authors, ORCIDs, author
      order, title, full paper and supplementary by 2027-01-11 AoE.
- [ ] **Reciprocal reviewer** designation, per-author 8-paper cap / Primary Paper
      Initiative fee, COI and dual-submission declarations.
- [ ] **Anonymous supplementary ZIP** build/scan (section B).
- [ ] **Research gaps raised by the review that editing alone cannot close**:
      independent multi-expert blind adjudication and IAA (W3), strict
      formal-closure reclassification (W2), P2-quality extraction end-to-end run
      (W4), larger prospective sample / powered replication (W3), and
      legal-expert verification of the curated status layer.

## Source fixes applied in the same pass (2026-12-30)

- `040-dataset.tex`: the label-flip sentence now matches Appendix Table
  `tab:label_flip_sensitivity`: single-label flips change the CI status in
  **6/100 (announced prompt), 0/100 (label display), 5/100 (Full vs. no gate)**;
  1–2 targeted pair flips remove each exclusion; the all-29 relabeling removes
  all three. (Previously said "5–6 single-label flips … remove each of them".)
  The same wrong "5–6/100" wording in the appendix claim map
  (`110-appendix.tex`, regenerated into `110-appendix-slim.tex`) is corrected.
- `020-problem.tex`, `040-dataset.tex`: literal "App. N" prose references
  replaced by "supplementary appendix, registry audit" (the submission PDF has
  no appendix; no `\ref{app:...}` remains in the body).
- `020-problem.tex`, `090-limitations.tex`: state 4/21 literal, 17/21 outside
  the literal set, 19/21 broad appellate invalidation, ≥5/21 non-Overrules/
  Supersedes explicitly.
- `050-experiments.tex`: define MDE, TOST, LODO and B5 at first use.
- `085-ethics.tex` → `\section*{Ethical Statement}`; Use of AI split into a new
  `086-use-of-ai.tex` (`\section*{Use of AI}`), all three `[AUTHOR TO FILL]`
  placeholders kept verbatim; `050-experiments` footnote points to "Use of AI".
- `ijcai_main.tex`: `\linenumbers` restored for the submission version,
  `\pdfinfo` guarded for XeTeX, `\ifijcaisubtrue` switch; `main.tex` sets
  `\ifijcaisubfalse` and inputs `086-use-of-ai` as well.
