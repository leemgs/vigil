# VIGIL — c88f4cc repair pass (2027-01-01, independent mock review of c88f4cc)

<!-- at-a-glance -->
> **What this page gives you:** the `c88f4cc` repair pass (2027-01-01) — abstract and claim-wording corrections, the fix that brought the PDF back from 10 to 9 pages, the regenerated manifest, repackaging, and the verification record.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Review acted on | independent mock review of `c88f4cc` | header |
| Items fixed | 🔧 **6** (P0-3a, P0-3b, P0-3c, P0-1, P0-2, packaging) | What changed |
| Page count | Tectonic **10 → 9 pp.**; body + Limitations end p.7 (both toolchains) | P0-1 |
| `reproduce_vigil.py --mode bare` | 87/89 FAIL → ✅ **88/88** | P0-2 |
| Manifest | 280 hashed files + 9 absent items | P0-2 |
| Tests | ✅ 149 passed · 154 skipped (repo); 148 / 155 (archive) | Verification |
| Appendix PDFs | unchanged (25 pp. / 36 pp.) | What was NOT changed |

```mermaid
flowchart LR
    T["Tectonic build<br/>10 pages"] --> A["Table 2 to full-width<br/>table* at top of p.8"]
    T --> B["Prose compression<br/>no claim or number removed"]
    A --> N["9 pages<br/>body + Limitations end p.7"]
    B --> N
    N --> X["pdflatex cross-build<br/>also 9 pages"]
```

**Wording corrections** (P0-3):

| Before | After |
|---|---|
| duplicate "Third," in the abstract | three layers: relational validity / oracle-status audit / measurement-validity audit |
| "even with perfect closure handed to it", "the bottleneck is not stale documents" | "even with the curated CSL closure supplied … no large gain detected, not equivalence" |
| "vanish under 5–6 label flips" | single-label flips change CI status in 6/100, 0/100 and 5/100 cases |

---

Source review: `reviews/2027-01-01-1823/vigil-ijcai2027-review-c88f4cc.md` (independent mock review of commit `c88f4cc82664292d65dd06b622d441b9d1c56d74`, IJCAI 2027 Main Track, ChairingTool `#679`).
Ethics rule applied: no number, prediction, label, citation or expert judgement was invented. Only verified artifacts/code/data and precise, checkable wording/formatting changes were made. The three-layer framing (relational validity / oracle-status audit / measurement-validity audit) and the four new citations (Bean 2025, Northcutt 2021, Geifman 2017, Magesh 2025) are preserved.

## What changed in this pass

| Item | Status | What changed / evidence |
|---|---|---|
| P0-3a. Abstract duplicate `Third,` (two consecutive items both numbered "Third") | **Fixed** | `paper/005-abstract.tex`: the four findings are now the three layers — First, relational validity; Second, the oracle-status audit; Third, the measurement-validity audit (prospective test failure, extracted-status failure and label cap grouped under the third). `Third,` now appears once. |
| P0-3b. Overclaim "even with perfect closure handed to it" (Abstract) / "Even with perfect closure supplied" (§7) / "the bottleneck is not stale documents" (Abstract, §1) / "The bottleneck is therefore evidence use … not stale documents" (§7) contradicted §2 (CSL is not a formal-supersession ground truth: literal Eq. (1) 4/21, at least 5/21 contested) and §8 (MDE 9–18, "no large gain detected, not equivalence") | **Fixed** | Abstract: "even with the curated CSL closure supplied, matched removal detects no large gain over no gate (0.853 vs.\ 0.857), at an 80%-power minimum detectable effect of 9–18 points---no large gain detected, not equivalence---and the apparent gate-only gain is prompt wording." §1 layer (ii): "even with the curated CSL closure supplied, matched removal detects no large gain (MDE 9–18: no large gain detected, not equivalence)". §7: "Even with the curated CSL closure supplied, matched removal detects no large gain (MDE 9–18; not equivalence), the gate-only advantage does not survive the matched prompt, and the Full-label effect is not confirmatory: within this audit's power the apparent gain is prompt wording, not evidence of staleness." The word "perfect closure" and the "bottleneck is not stale documents" claim no longer occur in the paper sources. |
| P0-3c. "vanish under 5--6 label flips" (§1), "5--6-flip CI fragility" (§6, §7) misread the appendix's 6/100, 0/100 and 5/100 single-label-flip rates as "5–6 flips" | **Fixed** | §1: "random single-label flips change CI status in 6/100, 0/100 and 5/100 cases, 1--2 targeted flips remove each exclusion, and the all-29 relabeling removes all three". §6: "label-flip CI fragility". §7: "label-flip CI fragility (6/100, 0/100 and 5/100 single-label flips; 1--2 targeted flips per exclusion)". These match Appendix `tab:label_flip_sensitivity` and §4.2 as already stated in `paper/040-dataset.tex`. README.md carried the same stale "5–6 single-label flips" wording and was corrected in the same way. |
| P0-1. Tectonic rebuild was 10 pages (Limitations spilled to p. 8; references reached p. 10), pdflatex Limitations spilled to p. 8 | **Fixed (9 pp. in both toolchains; body + Limitations end p. 7)** | `paper/main.pdf` rebuilt with Tectonic 0.15.0 through `paper/run.sh` (`SOURCE_DATE_EPOCH=1798588800`): **9 pages**, body §8 ends p. 7 line 624, Limitations p. 7 line 625–670, Ethical Statement starts p. 7 line 671 and continues p. 8, Use of AI p. 8 line 712, References p. 8 line 733 – p. 9 line 873. pdflatex (`times`, TinyTeX 1.40.29) cross-build: **9 pages**, Limitations ends p. 7 line 663, Ethics p. 7 line 664, References p. 8 line 724 – p. 9 line 865. 0 overfull, 0 `??`/undefined in both. How the space was found: (a) Table 2 (`tab:closest`, closest systems) changed from a one-column `table` to a full-width `table*` float at the top of p. 8 (same content and rows; it no longer consumes ~18 lines of the p. 7 left column); (b) prose compressed without changing any claim or number in §1–§7 (duplicate sentence removed from §1, duplicated per-label instance counts kept only in §4.2 with a cross-reference from §2, repeated warnings kept once at their primary location, long table captions shortened). Every number that was cut from one location remains at its primary location elsewhere in the paper. |
| P0-2. `MANIFEST_SHA256.csv` stale after c88f4cc → `reproduce_vigil.py --mode bare` 87/89 FAIL (11 mismatches), pytest 1 failed | **Fixed** | `experiments/plre_reexperiment/MANIFEST_SHA256.csv` regenerated with `python3 scripts/audit_artifact_availability.py` (280 hashed files + 9 absent items, includes the new `paper/main.pdf` hash and this note). `reproduce_vigil.py --mode bare`: **88/88 checks passed** in the git tree and in the extracted anonymous archive. `pytest -q tests`: **149 passed, 154 skipped, 7 subtests passed** in the git tree; **148 passed, 155 skipped, 7 subtests passed** in the extracted archive (`outputs/` empty in both). |
| Packaging. Committed `paper/main.pdf` was byte-identical to the `f6c8b28` build and contained none of the c88f4cc sentences; ZIP was an `f6c8b28`-era archive | **Fixed** | New `paper/main.pdf` (9 pp., 176,249 bytes, SHA-256 `de2eb8a4c3543d9669aaee4bc9a2debc550ee2edbf1e7a241423e9cd19cdd4e4`, Tectonic 0.15.0, `/TemplateVersion (IJCAI.2027.1)`, empty Title/Author, fixed CreationDate `D:20261230000000-00'00'`) committed. `experiments/dist/supplementary_anonymous.zip` rebuilt with the documented `ANON_PATTERNS` scan from the HEAD tree (includes the latest `MANIFEST_SHA256.csv`, `paper/references.bib`-derived copies and both appendix PDFs; `dist/` stays git-ignored). APPENDIX PDFs are unchanged (`appendix_slim.pdf` 25 pp., `appendix_moved.pdf` 36 pp.). |

## What was NOT changed (and why)

- Appendix PDFs and appendix sources: the appendix did not contain the corrected phrases; no appendix source was edited, so `appendix_slim.pdf` and `appendix_moved/appendix_moved.pdf` are byte-identical to c88f4cc.
- `magesh2024hallucination` citation-key year (editorial suggestion P2-2 of the review): left unchanged; renaming the key would touch `references.bib`, `main.bbl`, `appendix_moved/references.bib` and both appendix builds without changing any claim. Bibliographic data for the entry is already year 2025.
- Per-run prediction files, independent legal-expert labels/IAA, P2-quality end-to-end run, more disputes/seeds: these require data or human annotation that do not exist in the repository; no number was invented.
- ChairingTool `#679` re-upload is out of scope of this pass (author-side action).

## Verification record (2027-01-01, Tectonic 0.15.0, `SOURCE_DATE_EPOCH=1798588800`)

- `paper/main.pdf`: **9 pp.**, 176,249 bytes, SHA-256 `de2eb8a4c3543d9669aaee4bc9a2debc550ee2edbf1e7a241423e9cd19cdd4e4`; Conclusion ends p. 7 line 624, Limitations p. 7 line 625–670, Ethical Statement p. 7 line 671 – p. 8, Use of AI p. 8 line 712, References heading p. 8 line 733, last entry p. 9 line 873; 0 overfull, 0 `??`/undefined, 0 anonymity hits, `/TemplateVersion (IJCAI.2027.1)`, empty Title/Author, fixed CreationDate.
- `pdflatex` (`times`, TinyTeX 1.40.29, 4 passes): 9 pp., Limitations ends p. 7 line 663, References p. 8 line 724 – p. 9 line 865; 0 overfull, 0 undefined, 0 `??`.
- `python3 paper/make_slim_appendix.py --check`: PASS; `python3 scripts/export_authority_graph.py --check`: OK (run from `experiments/plre_reexperiment`).
- `reproduce_vigil.py --mode bare`: 88/88 (git tree and extracted archive); `pytest -q tests`: 149 passed / 154 skipped (git tree), 148 passed / 155 skipped (extracted archive).
- `experiments/dist/supplementary_anonymous.zip`: rebuilt from HEAD with the documented `ANON_PATTERNS` scan; 0 scan hits; no `outputs/`, no `preds_*.jsonl`; entry timestamps 1980-01-01; exact byte size / SHA-256 in the commit message and the task report.
