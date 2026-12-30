# VIGIL submission target

- **Current intended venue:** IJCAI 2027 (International Joint Conference on Artificial Intelligence).
- **Target changed:** 2026-12-29.
- **Current status (2026-12-30, after precheck v2 follow-up fixes):** the IJCAI 2027 submission PDF **is built**:
  `paper/main.pdf` — **9 pages** (body ends on p. 7 at line 663; Ethical Statement, Use of AI
  and References on pp. 7–9), US Letter, two-column, line-numbered as in the
  official IJCAI-27 kit, anonymous (`Anonymous IJCAI submission`), 0 `??` /
  undefined references, 0 overfull boxes, 0 `AUTHOR TO FILL` placeholders, no ACL footer.
  SHA-256 `bb27131014dcff8cfa44b5c292860d22d2cb95e7abf720e0e78ad14a2b889177`.
  The supplementary appendix `paper/appendix_moved/appendix_moved.pdf` was also
  rebuilt in the IJCAI template (36 pp., SHA-256
  `1462149a8267ba8f097fb4757e7ad69ccf11b4a293d9562d8e026d39945f4f3d`).
  The anonymous supplementary ZIP is built: `experiments/dist/supplementary_anonymous.zip`
  — 225 files, 1,504,418 bytes (1.44 MB, ≤ 50 MB), SHA-256
  `6e9375cd278514dc711b0d56112dd78ed2f68d2e57233f2435d4617ec4aa4e43`, 0 identifying-string hits.
  See "IJCAI 2027 build record" and "Follow-up fixes from VIGIL_IJCAI2027_precheck_v2" below.
- **Previous submission:** status on the earlier venue's submission portal is
  separate and must be verified there (ACL/ARR withdrawal evidence is an
  author-side requirement).
- **Not yet done (author-side):** ChairingTool, ORCID, reciprocal reviewer and dual-submission items are
  unchanged (see section C); the human-confirmation items P0-B/R1, P0-3/R2 and P1-B/R3 of the
  integrity audit (below) and the P1-C pdfLaTeX/`times` final build remain open.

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
| Title + abstract + §1–§8 + Limitations | `main.pdf` pp. 1–7 | 7 pp. | **Within the 7-page body limit** (§8 Conclusion and Limitations end on p. 7, immediately before the Ethical Statement at p. 7) |
| Ethical Statement + Use of AI | `main.pdf` pp. 7–8 | ~0.6 pp. (p. 7 bottom + p. 8 top) | Unnumbered statements on the references pages (allowed) |
| References (26 entries cited in the submission) | `main.pdf` pp. 8–9 | ~1.1 pp. | **Within the ≤ 2-page allowance** (References start p. 8 line 735 and end on p. 9, line 854) |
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
  five rows Full, gate only, gate only matched, no gate and date filter;
  post-hoc regeneration filter, B5, seed means and paired counts are in the appendix);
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
  `임근식`) 0 hits; URLs/GitHub 0 hits; `??` / `[?]` / `undefined` 0; line numbers
  present (as in the official submission template); 0 overfull boxes;
  `AUTHOR TO FILL` placeholders 0 (the Use of AI statement is complete).
- **Checks on `appendix_moved/appendix_moved.pdf`:** 36 pages, IJCAI template,
  Liberation Serif, 0 overfull, no `??`, no remaining "blind annotator" /
  "human-only" claims; includes the moved main-paper material.
- `python3 paper/make_slim_appendix.py --check` → exit 0 (PASS), after updating
  the claim-map sentence on label-flip counts (`6/100, 0/100, 5/100`) and the
  P2-A tool-wording fix.

## IJCAI 7+2 Page Trim Checklist (executed 2026-12-30)

### A. Submission PDF — `ijcai_main.tex` → `main.pdf`, total ≤ 9 pages

- [x] Rebuilt with tectonic (XeTeX) — `pdflatex` is still not installed here; the
      sources keep the pdfLaTeX path (`\usepackage{times}`, `\pdfinfo`).
- [x] `ijcai_main.tex` does **not** input `110-appendix-slim`; it is the
      submission entry point (`main.tex` is the full companion build only).
- [x] Verified: US Letter (612×792 pt), two-column, `TemplateVersion
      IJCAI.2027.1`, no ACL footer, line numbers as in the official 2027 kit,
      `Anonymous IJCAI submission`, no `??` / undefined references.
- [x] **Body: ≤ 7 pp.** (§8 Conclusion and Limitations end on p. 7: the last body line is 663,
      before the Ethical Statement at line 664). Done by: moving Tables `tab:dataset` and `tab:audit` to the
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
      bibliography starts on p. 8 line 735 and ends on p. 9 line 854. Every `\cite` in the body resolves.
- [x] Page count checked directly on the compiled PDF: body ends p. 7;
      statements + references ≤ 2 pp.; total = 9 pp.

### B. Supplementary archive — separate anonymous PDF/ZIP, ≤ 50 MB

- [x] Appendix Guide and slim appendix are NOT in the submission PDF.
- [x] `appendix_moved/appendix_moved.tex` rebuilt with the IJCAI template
      (36 pp., SHA-256 `1462149a8267ba8f097fb4757e7ad69ccf11b4a293d9562d8e026d39945f4f3d`)
      and includes the moved main-paper floats.
- [x] Ran the anonymous staging builder (2026-12-30):
      `cd experiments && ANON_PATTERNS='leemgs|geunsik|hyeonjun|samsung|skku|sungkyunkwan|임근식|임현준|gmail\.com|AUTHOR TO FILL|blind annotator|/workspace/' bash make_supplementary.sh -o dist/supplementary_anonymous.zip`
      → **OK: 225 files** → `experiments/dist/supplementary_anonymous.zip`.
      `make_supplementary.sh` now excludes the official IJCAI-27 style file
      (`ijcai27.sty`, byte-identical to the public kit) from the text scan
      because its comments carry upstream template maintainer e-mail addresses.
- [x] Verified the ZIP: **1,504,418 bytes** (1.44 MB ≤ 50 MB), SHA-256
      `6e9375cd278514dc711b0d56112dd78ed2f68d2e57233f2435d4617ec4aa4e43`;
      filenames + contents scanned for `leemgs`, `geunsik`, `hyeonjun`,
      `samsung`, `skku`, `gmail.com`, `github.com/leemgs`, `/home/`, `/Users/`,
      `/workspace/`, `AUTHOR TO FILL`, `blind annotator` → **0 hits** (xlsx XML
      parts and PDF text/metadata also checked: `appendix_moved.pdf` 36 pp.,
      title/author empty; no e-mails outside `ijcai27.sty`). The staging output
      excludes `paper/VENUE.md`, `paper/REVIEW_TODO.md`,
      `paper/REVIEWER_ACCEPT_TODO.md`, `paper/SUPPLEMENTARY_CHECKLIST.md`,
      top-level `README.md` and `.git`; `dist/` is git-ignored and not committed.
- [x] PDF metadata hygiene checked on `main.pdf`: anonymous author/title, no
      creation-timezone leak (UTC `-00'00'`), `\TemplateVersion` set.
- [x] `python3 paper/make_slim_appendix.py --check` → PASS (2026-12-30).

### C. Author-side items that cannot be fixed by editing the repository

- [ ] **ACL/ARR withdrawal evidence** from the earlier submission portal (dual-submission risk).
- [x] **Use of AI statement** rewritten 2026-12-30 with the tools documented in
      the repository (Grammarly and Claude (Anthropic) for editing/restructuring;
      Google Gemini and Claude for code/pilot assistance; Claude for the 50-pair
      label-consistency check); no `[AUTHOR TO FILL]` placeholders remain.
- [ ] **P0-B/R1 (author confirmation):** confirm whether any generative-AI tool
      produced manuscript prose beyond editing/restructuring (IJCAI policy
      allows polishing but not AI-drafted text); if any prose or abstract was
      AI-drafted, rewrite it in the authors' own words.
- [ ] **P0-3/R2 (author confirmation):** confirm whether Claude drafted the
      100-pair pairs/passages/proposed labels on 12/14–12/15 (the repository
      documents only the single author confirmation of 2026-12-15); if yes,
      disclose this in §4.2 and in Use of AI and correct the provenance wording.
- [ ] **P1-B/R3 (author confirmation):** confirm the provenance and consent of
      the one non-author 100-pair return (71/100, κ=0.303) and archive the
      received response email/file. The consent sentence (institutional staff,
      paid duties, verbal consent) is now attached only to the three 400-case
      VIGIL-Dataset specialists, not to this rater.
- [ ] **P1-C (author-side build):** final build with official pdfLaTeX +
      `times` (not installed here; the current PDF uses XeTeX/tectonic with the
      Liberation Serif Times clone) and re-check 9 pages.
- [ ] **ChairingTool portal items:** real abstract by 2027-01-04 AoE; authors,
      ORCID verification, author order, title, keywords (≤ 3), full paper and
      supplementary by 2027-01-11 AoE; reciprocal reviewer designation;
      per-author 8-paper cap / Primary Paper Initiative fee; COI and
      dual-submission declarations.
- [x] **Anonymous supplementary ZIP** built and scanned (section B / P2-B below).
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
  `086-use-of-ai.tex` (`\section*{Use of AI}`); the earlier `[AUTHOR TO FILL]`
  placeholders were replaced in the 2026-12-30 integrity pass (0 remaining);
  `050-experiments` footnote points to "Use of AI".
- `ijcai_main.tex`: `\linenumbers` restored for the submission version,
  `\pdfinfo` guarded for XeTeX, `\ifijcaisubtrue` switch; `main.tex` sets
  `\ifijcaisubfalse` and inputs `086-use-of-ai` as well.

## Integrity audit fixes (2026-12-30, after `VIGIL_IJCAI2027_precheck.md`)

### P0-1 — the 50-pair "blind annotator" file was filled by an LLM (Claude)
- The precheck finding is confirmed: `experiments/plre_reexperiment/blind_annotation/blind_50_annotator_labeled.csv` matches Claude's 2026-12-20 output; it is **not** human annotation. The CSV/score files were left byte-identical; every statement about them was corrected:
  - `040-dataset.tex` §4.2, `085-ethics.tex`, `086-use-of-ai.tex`, `090-limitations.tex`: reported only as an **LLM (Claude) label-consistency check against the author-confirmed labels (49/50, κ=0.953)**, not human annotation and not human inter-annotator agreement; κ=0.953 is never presented as human agreement.
  - `appendix_moved/S2_primary_100pair_full_results.tex` Appendix `app:blind` retitled "LLM label-consistency check (50-pair kit)"; its tables, captions, `guide.tex`, `appendix_moved.tex` and `README.md` updated.
  - `110-appendix.tex` (+ regenerated `110-appendix-slim.tex`; `make_slim_appendix.py --check` PASS): same fixes; "human-only" removed.
  - `README.md`, `experiments/plre_reexperiment/README.md`, `blind_annotation/README.md` (provenance banner), `experiments/SUPPLEMENTARY_README_EN.md`, `human_eval_packet_100/returns/README.md`, `human_eval_packet_v2/annotator_GUIDELINES_v2.md`, `DATA_AND_GRAPH_CARD.md`, `ARTIFACT_AVAILABILITY.md`, script docstrings; correction banners added to the historical logs `REVIEW_TODO.md`, `REVIEWER_ACCEPT_TODO.md`, `SUPPLEMENTARY_CHECKLIST.md`.
- `MANIFEST_SHA256.csv` regenerated (`audit_artifact_availability.py`); `pytest -q` 149 passed / 154 skipped; `reproduce_vigil.py --mode bare` **88/88 checks passed**; `export_authority_graph.py --check` OK.

### P0-2 — `086-use-of-ai.tex` completeness
- Now discloses: (a) Grammarly and Claude (Anthropic) for editing, restructuring and polishing author-written text (the P0-A follow-up replaced the unnamed "AI writing assistants"); (b) Google Gemini and Claude (incl. Claude Code) for evaluation/protocol/P1 pilot code, repository maintenance and data checks documented in the repository history; (c) the Claude 50-pair label-consistency check (not human annotation). No AI system is an author; the author-verification sentence is kept. Items verified from repository history vs items needing author confirmation are separated (P0-B/R1, P0-3/R2, P1-B/R3).

### P0-3 — provenance wording
- "human-only" removed from Appendix S; "author-written summaries" softened to "short summaries written for this benchmark" in paper-facing docs/card/README; `data/README_DATA.md` explains the confirmation record and notes the repository does not document who drafted the proposals. R2 remains an author-confirmation item.

### W1 — reference status vs Eq. (1), Gonzalez, Raw Story
- New verifiable script `experiments/plre_reexperiment/scripts/analyze_reference_sensitivity.py` (committed data only; included in the regenerated 272-file manifest) computes reach-only counts: released CSL ex-post 21/243 (20 pairs), dated 20/243 (20 pairs); strict Eq. (1) (Overrules/Supersedes only) **4/243 in 4 pairs**; broad appellate (adds Reverses, Vacates) **19/243 in 19 pairs**; broad appellate minus the cautionary Gonzalez vacatur 16/243 (16 pairs); Raw Story "not followed" open **19/243 in 19 pairs** (dated).
- Added to §2, the Table 1 caption and Limitations; the Gonzalez criterion difference (the CSL closes only the two Ninth Circuit dispositions the Supreme Court order vacated and remanded, while the extractor predicted the "declined to resolve" passage as Vacates into 13 out-of-scope authorities) is stated in §2; the 2 Raw Story closures are labelled contested boundary closures.
- **Not computed:** per-run prediction files are not in the repository or the release (`outputs/` is git-ignored and absent), so gate F1 and the matched-removal contrasts cannot be recomputed under strict Eq. (1) or Raw Story-open; the paper states this instead of inventing numbers.

### W3, W4, W5, W6, W7
- W3: §2 units paragraph states that the holding unit is the definition and that the released 49-node registry is curated at the case/order level (case-level benchmark summary), matching §3.3.
- Terminology: one term, "curated status layer (CSL)", defined in §2; "oracle" kept only as title shorthand (defined in §2); abstract, introduction, method, dataset, experiments, Table 1 caption, discussion and limitations unified; "released-registry" wording removed from the body.
- Table 1: added the verified date-filter row (P 0.769, R 1.000, F1 0.870, YES 39 (30/9), Stale 0.85, ΔF1 +0.064 [+0.003,+0.136]; from the appendix moved table).
- W7: Proposition 1 retitled "Lower bound for any document-local filter"; Proposition 2 "Conditional error decomposition of the interval gate"; §2 keeps "state errors, not F1 bounds"; Observation 3 (non-monotone closure) is explicit that its support is simulation-only (0 real reinstatement chains).
- W6: abstract rewritten (188 words; leads with the question and three findings; headline numbers only); Fig. 1 caption de-duplicated; duplicated caveats consolidated in Limitations; §6 adds a compact "Closest systems compared" paragraph (CAR, CaseFacts, SAT-Graph RAG, LawInForce-eCFR, LegalSearch-R1 vs VIGIL).
- Per-run prediction files: confirmed absent from the repository and release (`outputs/` git-ignored; the supplementary archive ships data, labels and scripts only) — stated in §4.3 and the appendix.

### Build after these edits (first pass, 2026-12-30; superseded by Final build below)
- `paper/main.pdf`: 9 pages, body ends p. 7 (Ethical Statement starts p. 7), References end p. 9 line 847; 0 overfull, 0 `??`/undefined, 0 anonymity hits, 0 `AUTHOR TO FILL`; SHA-256 `bea2e458d0141a33ecbda7e439ccfe20c3a3a9a81a3e0ee329b6e7fc644de4ee`.
- `paper/appendix_moved/appendix_moved.pdf`: 36 pages; 0 overfull; SHA-256 `86ddc5563a996032d76051cbc8d1f1af50b4351da00feff63d118cc42da130ec`.
- Still open at this point (superseded by the precheck-v2 follow-up below): R1/R2/R3 author confirmations, anonymous ZIP rebuild/scan, ChairingTool portal items, and the final pdfLaTeX + `times` build.

## Follow-up fixes from `VIGIL_IJCAI2027_precheck_v2.md` (2026-12-30)

### P0-A — Use of AI (a) names the tools
- `paper/086-use-of-ai.tex` (a): the unnamed "AI writing assistants" was replaced with the tools documented in the repository: "Grammarly checked grammar, spelling and reference formatting; Claude (Anthropic) edited, restructured, and polished author-written text. These tools did not generate scientific claims, analyses or citations." No other named writing tool is documented in the repository; ChatGPT was not invented or added.

### P2-A — leftover "blind annotator" in appendix sources
- `paper/110-appendix.tex` line 29 (claim map) and `paper/110-appendix-slim.tex` line 136: "one blind annotator on the 50-pair kit" → "an LLM (Claude) label-consistency check on the 50-pair kit (not human annotation)"; `python3 paper/make_slim_appendix.py` regenerated and `--check` PASS.
- Repo-wide grep for `blind annotator`: 0 remaining misattributions. The only occurrences left are historical correction banners in `paper/REVIEW_TODO.md` and `paper/REVIEWER_ACCEPT_TODO.md`, plus `paper/VENUE.md` descriptions of the corrected error.

### P1-A — κ=0.74 vs κ=0.71
- **Exact sources.** (1) **κ=0.74** is the VIGIL-Dataset **400-case adjudication** inter-annotator agreement (mean pairwise Cohen's κ=0.74; Fleiss' κ=0.72), reported in §4.1 (`paper/040-dataset.tex`) and the appendix dataset-adjudication paragraph (`paper/110-appendix.tex` / slim). It is a summary-only provenance statistic: no per-record labels, stratification frame, per-rater returns, agreement computation or rater-level file is in the repository (stated in the appendix); the wording is present since the initial import commit `dd27e5f`. (2) **κ=0.71** is attached to the **pre-loss 372-pair PLRE labels** in the appendix scope subsection (`paper/110-appendix.tex` and `paper/appendix_moved/S2_primary_100pair_full_results.tex`, `app:scope`). Its sample and raters are undocumented; historical records (`REVIEW_TODO.md` §36 / `REVIEWER_ACCEPT_TODO.md` P1-2) state the repository has no basis for them.
- **Harmonized.** `040-dataset.tex` now attaches κ=0.74 explicitly to the 400-case adjudication (with the 91% 5% spot-check stated separately for the remaining 847 pre-labels); `085-ethics.tex` adds the summary-only provenance statement and separates the two statistics; `110-appendix.tex` (+ regenerated slim) and `appendix_moved/S2_primary_100pair_full_results.tex` (prose and `tab:scope` row) explicitly label each target and mark κ=0.71 as a separate statistic from the 400-case VIGIL-Dataset κ=0.74. Correction notes were added to the historical logs `REVIEW_TODO.md` and `REVIEWER_ACCEPT_TODO.md`.
- **Author-side:** archive the 400-case review guidelines, dates and consent record (P1-A also asks for these); the repository currently retains only the summary statement.

### P2-B — anonymous supplementary ZIP
- Built with:
  `cd experiments && ANON_PATTERNS='leemgs|geunsik|hyeonjun|samsung|skku|sungkyunkwan|임근식|임현준|gmail\.com|AUTHOR TO FILL|blind annotator|/workspace/' bash make_supplementary.sh -o dist/supplementary_anonymous.zip`
- `experiments/make_supplementary.sh` now scans with `--exclude=ijcai27.sty`: the official IJCAI-27 style file (byte-identical to the public kit) has upstream template maintainer e-mail addresses in its comments, which are not author identifiers. No other scan exemption was added.
- **Result:** `experiments/dist/supplementary_anonymous.zip` — **225 files**, **1,504,418 bytes** (1.44 MB ≤ 50 MB), SHA-256 `6e9375cd278514dc711b0d56112dd78ed2f68d2e57233f2435d4617ec4aa4e43`. The script's own scan passed with 0 hits. Independent scan of all ZIP filenames and contents for `leemgs`, `geunsik`, `hyeonjun`, `samsung`, `skku`, `gmail.com`, `github.com/leemgs`, `/home/`, `/Users/`, `/workspace/`, `AUTHOR TO FILL`, `blind annotator`: **0 hits** (all text files, both xlsx XML parts and PDF text/metadata checked; `appendix_moved.pdf` 36 pp., title/author empty; no e-mail addresses outside `ijcai27.sty`). A raw compressed-stream byte match `skkU` in the PDF is binary stream noise and does not occur in the extracted PDF text. `dist/` is git-ignored, so the ZIP is not committed.

### Final build after follow-up fixes (2026-12-30)
- `paper/main.pdf`: **9 pages**, body ends p. 7 (last body line 663; Ethical Statement starts line 664), References p. 8 line 735 – p. 9 line 854; 0 overfull, 0 `??`/undefined, 0 anonymity hits, 0 `AUTHOR TO FILL`; SHA-256 `bb27131014dcff8cfa44b5c292860d22d2cb95e7abf720e0e78ad14a2b889177`.
- `paper/appendix_moved/appendix_moved.pdf`: 36 pages, 0 overfull, 0 `??`, 0 "blind annotator"; SHA-256 `1462149a8267ba8f097fb4757e7ad69ccf11b4a293d9562d8e026d39945f4f3d`.
- **Author-only confirmations still open:** P0-B/R1 (confirm or rewrite any AI-drafted prose/abstract in the authors' own words for IJCAI policy); P0-3/R2 (confirm whether Claude drafted the 100-pair/proposed labels on 12/14–12/15 and disclose in §4.2 + Use of AI if yes); P1-B/R3 (archive the non-author 100-pair response email); P1-C (final pdflatex + `times` build); ChairingTool portal items (abstract, authors/ORCID, keywords, reciprocal reviewer, 8-paper cap/fee, COI, dual submission, full paper + supplementary).
