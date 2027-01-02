# vigil docs

> **What this folder is:** the dated, author-side records of the IJCAI 2027 review loop for this submission — a Round 3 → 4 hardening map, eleven review-fix passes, and two live reference audits (the audits are written in Korean). Read it to see what each round checked and changed, how the reproducibility boundary moved, and what still needs new data.

## At a glance

| Item | Value | Source |
|---|---|---|
| Records | **14** markdown files (1 hardening map · 11 review-fix passes · 2 reference audits) (산출) | file list below |
| Period covered | **2026-12-31 → 2027-01-02** | file names |
| Submission PDF | **9 pages** at the end of every round (body + Limitations end p.7) | all records |
| Latest checks | ✅ `reproduce_vigil.py --mode bare` 143/143 · `pytest` 202 passed, 155 skipped, 0 failed | [`review_fix_20270102e.md`](review_fix_20270102e.md) |
| Bibliography | **73** entries live-verified, 0 retracted; 30 cited in the 9-page PDF | [`reference_audit_2027-01-02.md`](reference_audit_2027-01-02.md) |
| Stored predictions | 231 `outputs/` files hashed in the manifest, not in the current snapshot | [`review_fix_20270102.md`](review_fix_20270102.md) |
| Last stated mock-review Overall | 3.5 (Weak Accept 경계; author-side R5–R8 estimate; last independent review on `c88f4cc` 2.0 Reject) | [`review_fix_20270102d.md`](review_fix_20270102d.md) |

> [!NOTE]
> These are working records for the authors, not part of the submission PDF. Each pass states that no number, prediction, label, citation or expert judgement was invented.

## Structure map

```mermaid
flowchart TD
    subgraph D1["2026-12-31"]
        RA1["reference_audit_2026-12-31<br/>71 entries, 3 fixes"] --> H3["r3_hardening<br/>Round 3 to 4 map"]
        H3 --> F0["review_fix_2026-12-31<br/>Round 4 fixes, slim appendix"]
    end
    subgraph D2["2027-01-01"]
        F1["review_fix_2027-01-01<br/>loop iteration 1"] --> FB["review_fix_2027-01-01b<br/>10 to 9 pages, manifest"]
        FB --> FC["review_fix_2027-01-01c<br/>outputs restored, full 506/506"]
        FC --> FD["review_fix_2027-01-01d<br/>Round 3 readability"]
        FD --> FE["review_fix_20270101e<br/>Round 4 closure ladder"]
    end
    subgraph D3["2027-01-02"]
        FF["review_fix_20270102<br/>snapshot without outputs"] --> RA2["reference_audit_2027-01-02<br/>73 entries + claim alignment"]
        RA2 --> FG["review_fix_20270102b<br/>R5 gate-exposure audit, manifest refresh, ZIP rebuild"]
        FG --> FH["review_fix_20270102c<br/>R6 edge criticality, statistics, claim audit"]
        FH --> FI["review_fix_20270102d<br/>R7 design space, fault tolerance, decision risk"]
        FI --> FJ["review_fix_20270102e<br/>R8 external CourtListener citation-graph validation"]
    end
    F0 --> F1
    FE --> FF
```

**The loop each pass follows** (as the records describe it):

```mermaid
flowchart LR
    R["Mock review / strict audit"] --> C{"Checkable from<br/>committed files?"}
    C -- yes --> E["Wording, numbering,<br/>packaging or recomputation"]
    C -- no --> A["Author-action-required<br/>nothing fabricated"]
    E --> B["Tectonic rebuild<br/>+ pdflatex cross-build"]
    B --> P{"9 pages,<br/>body ends p.7?"}
    P -- no --> T["Compress prose / move float"] --> B
    P -- yes --> V["reproduce_vigil + pytest<br/>+ manifest + anonymous ZIP scan"]
    V --> R
```

## Timeline

```mermaid
timeline
    title Review and audit rounds
    2026-12-31 : Reference audit, 71 entries : Round 3 to 4 hardening map : Round 4 review fixes
    2027-01-01 : Loop iteration 1 : c88f4cc repair, back to 9 pages : Stored predictions restored : Round 3 readability : Round 4 closure-reading ladder
    2027-01-02 : Snapshot availability alignment : Reference audit + claim alignment, 73 entries : R5 gate-exposure audit and manifest refresh : R6 edge criticality, statistics and claim audit : R7 closure design space, fault tolerance and decision risk : R8 external CourtListener citation-graph validation
```

**Reproducibility checks per round** (values stated in each record; "—" = not stated):

| Round | `--mode bare` | `--mode full` | pytest passed / skipped | Record |
|---|---:|---:|---|---|
| Round 3 → 4 map | 88/88 | — | 149 / 154 | [`r3_hardening_2026-12-31.md`](r3_hardening_2026-12-31.md) |
| Round 4 fixes | 88/88 | — | 149 / 154 | [`review_fix_2026-12-31.md`](review_fix_2026-12-31.md) |
| Loop iteration 1 | 88/88 | — | 149 / 154 | [`review_fix_2027-01-01.md`](review_fix_2027-01-01.md) |
| c88f4cc repair | 88/88 | — | 149 / 154 | [`review_fix_2027-01-01b.md`](review_fix_2027-01-01b.md) |
| Outputs restored | 88/88 | 506/506 | 303 / 2 (with `outputs/`) | [`review_fix_2027-01-01c.md`](review_fix_2027-01-01c.md) |
| Round 3 readability | — | 506/506 | — | [`review_fix_2027-01-01d.md`](review_fix_2027-01-01d.md) |
| Round 4 ladder | 95/95 | not run | 154 / 155 | [`review_fix_20270101e.md`](review_fix_20270101e.md) |
| Snapshot alignment | 95/95 | not run | 154 / 155 | [`review_fix_20270102.md`](review_fix_20270102.md) |
| Reference audit 01-02 | 95/95 | exit 2 (no `outputs/`) | 154 / 155 | [`reference_audit_2027-01-02.md`](reference_audit_2027-01-02.md) |
| R5 exposure audit | **103/103** | not run | **161 / 155** | [`review_fix_20270102b.md`](review_fix_20270102b.md) |
| R6 research audit | **118/118** | not run | **177 / 155** | [`review_fix_20270102c.md`](review_fix_20270102c.md) |
| R7 design-space audit | **134/134** | not run | **191 / 155** | [`review_fix_20270102d.md`](review_fix_20270102d.md) |
| R8 external citation-graph audit | **143/143** | not run | **202 / 155** | [`review_fix_20270102e.md`](review_fix_20270102e.md) |

```mermaid
xychart-beta
    title "reproduce_vigil --mode bare checks passed"
    x-axis [ "R3 to 4", "R4 fix", "loop 1", "repair b", "pass c", "pass e", "pass f", "ref 01-02", "R5", "R6", "R7", "R8" ]
    y-axis "Checks" 80 --> 150
    bar [88, 88, 88, 88, 88, 95, 95, 95, 103, 119, 134, 143]
```

## Document catalog

| Document | What it holds (1 line) | Date | Read when |
|---|---|---|---|
| [`reference_audit_2026-12-31.md`](reference_audit_2026-12-31.md) | (Korean) Live check of 71 entries: 3 fixes, 16 DOIs and 3 URLs added, 3 conflicts kept | 2026-12-31 | you check the first bibliography audit |
| [`r3_hardening_2026-12-31.md`](r3_hardening_2026-12-31.md) | Round 3 → 4 status of desk checks, W1–W7, Q1–Q5, comments, priorities | 2026-12-31 | you need the status of each Round-3 point |
| [`review_fix_2026-12-31.md`](review_fix_2026-12-31.md) | Round 4 fixes: CI wording, test counts, new slim appendix PDF, W1–W7 status | 2026-12-31 | you ask where an appendix or CI number comes from |
| [`review_fix_2027-01-01.md`](review_fix_2027-01-01.md) | Loop iteration 1: 4 fixes (66-run caption, table numbering 118–123, ex-post closure) | 2027-01-01 | you check cross-PDF numbering |
| [`review_fix_2027-01-01b.md`](review_fix_2027-01-01b.md) | Abstract/claim wording fixes, 10 → 9 pages, manifest regenerated | 2027-01-01 | you ask how the page limit was met |
| [`review_fix_2027-01-01c.md`](review_fix_2027-01-01c.md) | 231 stored predictions restored; full mode 506/506; reach-only closure F1 | 2027-01-01 | you need the closure-reading recomputation |
| [`review_fix_2027-01-01d.md`](review_fix_2027-01-01d.md) | Text-only readability pass; Figure 1 relabelled; decision flips 0/1/2 | 2027-01-01 | you compare Figure 1 bars |
| [`review_fix_20270101e.md`](review_fix_20270101e.md) | Closure-reading ladder Table 2, literal bound ≤ 0.909, agreement diagnostics | 2027-01-01 | you need the latest analysis |
| [`review_fix_20270102.md`](review_fix_20270102.md) | "Stored, not included" wording for the 231 `outputs/` files | 2027-01-02 | you check what the snapshot ships |
| [`reference_audit_2027-01-02.md`](reference_audit_2027-01-02.md) | (Korean) 73 entries live + claim alignment; 3 wording fixes in related work | 2027-01-02 | you need the latest bibliography state |
| [`review_fix_20270102b.md`](review_fix_20270102b.md) | R5: manifest refresh after docs edits, gate-exposure audit (Table 2 columns, App. P.3), rebuilt main/slim PDFs and anonymous ZIP | 2027-01-02 | you need the Table 2 exposure or the R5 pass record |
| [`review_fix_20270102c.md`](review_fix_20270102c.md) | R6: edge criticality, four-rung ladder, exposure-constrained F1 envelopes, committed statistics/multiplicity, claim-number audit, W7 manifest guard, App. P.4 | 2027-01-02 | you need the R6 edge-criticality or statistics audit |
| [`review_fix_20270102d.md`](review_fix_20270102d.md) | R7: full 512-subset closure design space and Pareto gold-safe set, min-cuts/minimal-redundancy augmentation, aggregation stress tests, exact sign-flip power, label-flip and decision-risk envelopes, App. P.5 | 2027-01-02 | you need the R7 design-space audit |
| [`review_fix_20270102e.md`](review_fix_20270102e.md) | R8: real CourtListener SCOTUS citation graph (45,952 cases / 309,710 edges), 72 mined overruling edges, closure min-cut/reinstatement, blast radius, greedy-vs-exact augmentation, App. P.6 | 2027-01-02 | you need the current check count, App. P.6, or the latest ZIP/PDF state |

## Where to start

1. **Latest state in 2 minutes** → the *At a glance* block of [`review_fix_20270102e.md`](review_fix_20270102e.md), then [`review_fix_20270102d.md`](review_fix_20270102d.md), [`review_fix_20270102c.md`](review_fix_20270102c.md), [`review_fix_20270102b.md`](review_fix_20270102b.md), [`review_fix_20270101e.md`](review_fix_20270101e.md) and [`reference_audit_2027-01-02.md`](reference_audit_2027-01-02.md).
2. **Review history** → [`r3_hardening_2026-12-31.md`](r3_hardening_2026-12-31.md) → [`review_fix_2026-12-31.md`](review_fix_2026-12-31.md) → the 2027-01-01 passes in alphabetical order (iteration 1, b, c, d, e).
3. **Reproducibility boundary** → pass c (predictions restored, full mode 506/506), then pass e, f, R5, R6, R7 and R8 (predictions not on disk; bare mode only, 143/143 at R8).
4. **Citations** → the two reference audits in date order; the 2027-01-02 one adds the claim-to-reference layer.
5. **What still needs the authors** → the *What was NOT changed* / *Author-action-required* rows: independent legal-expert labels, a larger benchmark, a P2-quality extractor run, and portal actions.
