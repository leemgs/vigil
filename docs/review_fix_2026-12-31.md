# VIGIL — Round 4 review fixes (2026-12-31)

<!-- at-a-glance -->
> **What this page gives you:** the Round-4 review fixes (2026-12-31) — the six task-plan items, status of weaknesses W1–W7, other comments and questions, repository consistency fixes, and the verification record for the 9-page IJCAI build and both appendix PDFs.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Review acted on | mock review of `e95ac1d` (IJCAI 2027 Main Track) | header |
| Task-plan items | 6 → 🔧 5 fixed/verified · ✅ 1 done | §1 |
| Weakness rows W1–W7 | 12 → 🔧 5 fixed · 🟡 1 partially · ⏳ 4 author-action · ⏸️ 2 kept (산출) | §2 |
| `paper/main.pdf` | **9 pp.** · body ends p.7 · 26 references | §1 item 4, §5 |
| `appendix_slim.pdf` / `appendix_moved.pdf` | 25 pp. (new) / 36 pp. | §1 item 3c, §5 |
| Tests | ✅ 149 passed · 154 skipped (repo tree); 148 / 155 (extracted archive) | §1 item 3b, §5 |
| `reproduce_vigil.py --mode bare` | ✅ 88/88 | §5 |
| Anonymous ZIP | 226 files · 0 scan hits | §1 item 4 |

```mermaid
pie showData
    title W1-W7 rows by status
    "Fixed" : 5
    "Author-action-required" : 4
    "Kept" : 2
    "Partially fixed" : 1
```

**Why the two CI bounds differ** (§1 item 2 — two resampling units, not rounding):

```mermaid
flowchart LR
    P["Matched removal contrast"] --> A["analyze_inference.py<br/>10,000 stratified pair-bootstrap draws"]
    P --> B["analyze_dispute_clustered.py<br/>2,000 dispute-cluster draws, seed 101"]
    A --> CA["[-0.043, +0.009]<br/>App. L.9"]
    B --> CB["[-0.044, +0.009]<br/>Table 1, primary"]
```

> [!NOTE]
> Exact bounds were not re-derived because per-run prediction files were absent at this point; both intervals are now stated with their units.

---

Source review: `reviews/acl-ijcai-2026-12-31/vigil_ijcai2027_review.md` (independent mock review of commit `e95ac1d1b4922d3e40a409f4e631ac3833680ce1`, IJCAI 2027 Main Track).
Ethics rule applied: no number, prediction, label, citation or expert judgement was invented. Only existing verified artifacts/code/data and precise, checkable wording/formatting/packaging changes were made.

Status legend: **Fixed** = corrected in the repository in this pass; **Partially fixed** = disclosure/clarity/packaging improved, underlying evidence gap remains; **Author-action-required** = needs new human data, new model runs, prediction files or portal access; **Kept** = considered and deliberately left unchanged with reason.

## 1. Brief items from the task plan

| Brief item | Status | What changed / evidence |
|---|---|---|
| 1. Fix §5.2 p. 5 "pooled over API replications" wording (W7-1) | **Fixed** | `paper/050-experiments.tex`: every dispute-cluster CI now names its replication set: announced prompt pooled over GPT-4o seed 0 + Gemini seeds 0–1 (n=300) `+0.052 [+0.017,+0.093]`; GPT-4o seeds 0–1 (n=200) label display `−0.108 [−0.168,−0.054]` and Full vs. no gate `−0.057 [−0.096,−0.022]`; all four API replications label contrast `−0.043 [−0.089,+0.001]`, which includes zero (p=0.277); Gemini Full vs. no gate `+0.083 [+0.012,+0.156]`. `010-introduction.tex` and `090-limitations.tex` add "on GPT-4o seeds 0–1" for the −0.057 result; the appendix claim-map row states the same and adds the four-replication label CI. All values are from Tab. 52–53 (`tab:dispute`, `tab:dc_main`) and the S2 inference table (`tab:inference`). |
| 2. Fix CI rounding mismatch App. L.9 `[−0.043,+0.009]` vs Table 1 `[−0.044,+0.009]` | **Fixed (reconciled, not re-derived)** | Source scripts show the two values are two different resampling units, not rounding: `analyze_inference.py` (10,000 stratified pair-bootstrap draws) and `analyze_dispute_clustered.py` (2,000 dispute-cluster draws within each stratum, seed 101) give pair-bootstrap `[−0.043,+0.009]` and dispute-cluster `[−0.044,+0.009]`. The S2/`110-appendix.tex` prose for matched removal now states **both** intervals with their units and cites Table 53; the `tab:inference` caption names the scripts and draws; the main text/Table 1 uses the primary dispute-cluster interval. Exact bounds were not re-derived because per-run prediction files are absent (they are not in the repo, history, archive or workspace — no number was fabricated). Stale dispute-cluster prose values `[+0.017,+0.092]`, `[−0.171,−0.055]`, `[−0.090,+0.002]` were aligned to the tabulated `[+0.017,+0.093]`, `[−0.168,−0.054]`, `[−0.089,+0.001]`. |
| 3a. ZIP README line 12 stale sentence | **Fixed** | `experiments/SUPPLEMENTARY_README_EN.md`: the "earlier anonymous draft … IJCAI-specific submission package has not yet been prepared or validated" paragraph is replaced with the current IJCAI 2027 package statement; the availability note now describes both appendix PDFs; stale appendix letters (K→L, U→V, W→P/O, X→Y, S→X, L.16→L.17, O→R) are corrected to the IJCAI numbering. |
| 3b. pytest count mismatch 149/154 vs 148/155 | **Fixed** | Measured both environments (2026-12-31): extracted archive (no `notebooks/`): **148 passed, 155 skipped, 7 subtests passed**; git working tree (with `notebooks/`): **149 passed, 154 skipped**. The one-test difference is `tests/test_openweight_multiseed.py::test_notebook_is_valid_and_wired` (skips when the repo-only notebook is not staged). `SUPPLEMENTARY_README_EN.md`, `ARTIFACT_AVAILABILITY.md` (generator `audit_artifact_availability.py`), root `README.md`, `paper/VENUE.md` state both counts. |
| 3c. Reconcile missing appendix sections / slim cross-references | **Fixed** | New `paper/appendix_slim.tex` wrapper + `paper/build_appendix_slim.sh` build `paper/appendix_slim.pdf` (25 pp.) from `110-appendix-slim.tex` (body-label bridge with full-length numbers; bibliography added so citations resolve; 0 `??`, 0 overfull). It contains the appendices the 9-page paper cites: registry audit (App. M/N), reinstatement/32-scenario (App. O), human-evaluation protocol (App. S), prospective evaluation and mechanism (App. X/Y, including the 81-flip breakdown), artifact availability (App. R) and the rest of the kept appendices. `experiments/make_supplementary.sh` stages it as `supplementary/appendix_slim.pdf`. `guide.tex` Table G1/G2 now name both PDFs and list the unnumbered "Material Moved from the 9-Page Main Paper" section (Tables 113–118 in `appendix_moved.pdf`). Every "supplementary appendix/material" reference in the 9-page paper now resolves to a section in `appendix_slim.pdf` or `appendix_moved/appendix_moved.pdf`. |
| 4. Strict IJCAI 2027 compliance | **Fixed (verified)** | `paper/main.pdf`: 9 pp.; body ends p. 7 (line 666); Ethical Statement p. 8 (line 667); References p. 8 line 738 – p. 9 line 860; 26 entries; US Letter; two-column; line numbers; `/TemplateVersion (IJCAI.2027.1)`; `Anonymous IJCAI submission`; 0 `??`, 0 overfull, 0 `[AUTHOR TO FILL]`; 0 anonymity hits in PDF text/metadata. `ijcai27.sty`/`named.bst` unchanged (byte-identical to official kit). Rebuilt `appendix_moved.pdf` (36 pp.) and `appendix_slim.pdf` (25 pp.), both anonymous with 0 overfull/0 `??`. Rebuilt anonymous ZIP: 226 files, 0 scan hits, <50 MB, no `outputs/` or `preds_*.jsonl`. |
| 5. Run `reproduce_vigil.py --mode bare` and `pytest -q tests` | **Fixed (verified)** | `reproduce_vigil.py --mode bare`: **88/88 checks passed** in the repo and in the extracted ZIP. `pytest -q tests`: **149 passed, 154 skipped** (repo tree, `outputs/` empty); **148 passed, 155 skipped** (extracted ZIP). |
| 6. Commit & push with `docs/review_fix_2026-12-31.md` | **Done** | This file; commit on `origin/main`; exact ZIP byte size/SHA-256 and commit SHA in the task report/commit message (they cannot be embedded in a hashed file without invalidating `MANIFEST_SHA256.csv`). |

## 2. Weaknesses (review §4.3)

| ID | R4 status | Detail |
|---|---|---|
| W1 CSL legal legitimacy / strict Eq. (1) sensitivity | **Partially fixed** (recomputation author-action-required) | Body already states CSL is not a formal-supersession ground truth (literal Eq. (1) 4/21, broad 19/21, Raw Story open 19/21, ≥5/21 contested); Table 1 caption now adds the unit (passage-instance, case/order-level CSL) and retains reach-only sensitivity. Strict/broad/Raw-Story-open gate F1 still requires per-run prediction files, which do not exist anywhere in the repository, history, archive or workspace. |
| W2 label reliability | **Author-action-required** (disclosure complete) | Single-author 100/100, one non-author return 71/100 (κ=0.303; High 23/24 κ=0.913 vs Medium 48/76 κ=0.050), Claude 50-pair kit is not human annotation — all already disclosed in abstract, §4.2, Table 1 caption, Ethical Statement and Limitations. New independent blind expert labels/IAA need new human data. |
| W3 per-run prediction files / withheld resources | **Author-action-required** (disclosure complete) | Files absent from repo, git history, archive and workspace (verified again). No prediction file or number was fabricated; disclosure stays in §4.3, Table 1 caption, Limitations, audit matrix and archive docs. |
| W4 packaging | **Fixed** | See §1 item 3: slim appendix PDF added to ZIP, guide/README/counts corrected, moved appendix rebuilt with consistent numbers. |
| W5 P2-quality end-to-end run | **Author-action-required** | Requires a P2-quality extractor run / gold spans; cannot be produced from released files. Paper keeps the honest degenerate-operating-point framing. |
| W6 statistical power/scope | **Author-action-required** | More disputes/seeds and pre-specified equivalence margins need new runs/data; null remains "no large gain detected", not equivalence. |
| W7-1 §5.2 "pooled over API replications" | **Fixed** | See §1 item 1. |
| W7-2 CI rounding | **Fixed (reconciled)** | See §1 item 2. |
| W7-3 title "oracle-status" | **Kept** | Title unchanged: it is registered on ChairingTool `#679`; §1 and §2 explicitly define "oracle" as shorthand for the curated status layer (CSL) and state it is not a formal-supersession ground truth. Changing the title is an author/portal decision. |
| W7-4 test counts | **Fixed** | See §1 item 3b. |
| W7-5 Table 2 readability | **Fixed** | `060-related.tex`: Table 2 split into `Validity treatment` and `Limit` columns (ragged-right columns; 0 overfull). |
| W7-6 abstract density | **Kept** | Abstract unchanged (173 words, question-led, headline results only); editing it would risk the 7-page body budget without a clear gain. |

## 3. Other review comments and questions

- **Comment 2 (Table 1 units / issue-level examples)**: Table 1 caption now says "passage instances (case/order-level CSL)"; §2 already states the issue-scoped holding definition vs case/order-level registry. No new issue-level annotation exists to add examples without fabrication.
- **Comment 4 (descriptive vs confirmatory)**: Table 1 caption already marks the seed-0 pair-bootstrap CI "descriptive"; §5.2 reports the dispute-clustered primary inference; no confirmatory claim is made for the three fragile exclusions (relabeling voids them; §4.2).
- **Comment 5 (Figure 1 annotations)**: caption now states 27 disputes, 80%-power MDE 9–18 points, n=100, and that the gate-only bar uses the announced-removal prompt.
- **Comment 7 (`main.bbl` uncited entries)**: `paper/main.bbl` regenerated from the full companion build (40 entries matching the companion sources, replacing the stale 71-entry file).
- **Comment 10 ("all 81 flips" evidence)**: Appendix X (in the new `appendix_slim.pdf` in the ZIP) contains the full 81-flip breakdown; the claim is now backed by a file present in the archive.
- **Comments 1, 3, 6, 8, 9**: related-work comparison rows and stated limits are present; "unrecognized citations are never closing evidence" is defined in §2 and the support gate in Eq. (5) uses the recognized cited set; terminology is unified on CSL with "oracle" only as title shorthand; cosmetic extra analyses (forest plot, main-text power panel) were not added because they would consume the 7-page body budget without new evidence.
- **Q1–Q5**: Q1/Q4/Q5 (strict-closure recomputation, prospective label confirmation/model details, multi-expert adjudication status) remain **author-action-required** (no data exist in the release). Q2 Gonzalez criterion is already answered in §2 ("differs from" wording restored in Round 3). Q3 (missing appendix) is **Fixed** by adding `appendix_slim.pdf` to the ZIP and naming both appendix PDFs in the guide and README.

## 4. Additional repository consistency fixes

- `paper/appendix_moved/appendix_moved.tex`: bridge labels corrected to the full-length companion numbering (`tab:audit` 3→4, `tab:controlled` 4→5, `tab:e2e` 5→6, `sec:plre_recovery` 4.3→4.2); "Tables 1–115" → "Tables 1–118"; stale "not yet been rebuilt" header fixed.
- `paper/appendix_moved/ijcai_trimmed_from_main.tex`: subsection table numbers corrected (dataset 3, audit 4, controlled 5, e2e 6) and Figure caption "(Table 3 of the full-length build)" → "(Table 5 of the full-length build)".
- `paper/main.tex`: stale "main.pdf has not yet been rebuilt" comment replaced with the accurate companion-build description.
- `paper/VENUE.md`, root `README.md`: build/verification records updated with both appendix PDFs and both test environments.

## 5. Verification record (2026-12-31)

- `paper/main.pdf` (Tectonic 0.15.0, `paper/run.sh`, `SOURCE_DATE_EPOCH=1798588800`): **9 pp.**, 173,550 bytes, SHA-256 `c3087c7bb8150bc5cd1bc8fdca6e0f10a78b142c352c2e1021ef3611ec80fb7e`; body ends p. 7 (line 666), Ethical Statement p. 8 (line 667), References p. 8 line 738 – p. 9 line 860; 0 overfull, 0 `??`/undefined, 0 `[AUTHOR TO FILL]`, 0 anonymity hits; metadata: Creator `LaTeX with hyperref`, Producer `xdvipdfmx`, `/TemplateVersion (IJCAI.2027.1)`, CreationDate `D:20261230000000-00'00'`, no Title/Author.
- `paper/appendix_slim.pdf`: **25 pp.**, 325,034 bytes, SHA-256 `ac2b37cd85a9aa215ef9057b7eeb783756ce55a8558822e5ea7bce26860b49fb`; 0 overfull, 0 `??`, 0 anonymity hits.
- `paper/appendix_moved/appendix_moved.pdf`: **36 pp.**, 400,878 bytes, SHA-256 `853d2e7ccbe624cdcf3bc37f783e7eef0672d826f9e43f621b9a7b839d2639a0`; 0 overfull, 0 `??`, 0 anonymity hits.
- `python3 paper/make_slim_appendix.py --check`: PASS.
- `python3 scripts/export_authority_graph.py --check`: OK.
- `python3 -m pytest -q tests` (outputs/ empty): repo tree 149 passed, 154 skipped, 7 subtests passed; extracted archive 148 passed, 155 skipped, 7 subtests passed.
- `python3 reproduce_vigil.py --mode bare`: 88/88 checks passed (repo tree and extracted archive).
- `audit_artifact_availability.py`: regenerated `MANIFEST_SHA256.csv` and `ARTIFACT_AVAILABILITY.md` after all edits; `make_supplementary.sh` anonymous ZIP rebuilt (226 files, 0 scan hits; exact byte size/SHA-256 in the commit message and task report).
