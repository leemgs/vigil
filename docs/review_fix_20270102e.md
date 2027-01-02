# Review fix pass 2027-01-02 (j / R8): external CourtListener SCOTUS citation-graph validation

<!-- at-a-glance -->
> **What this page gives you:** the R8 pass after the R7 committed-data audits — a real external-data audit on public CourtListener bulk data of the U.S. Supreme Court (45,952 cases, 309,710 cluster citation edges, 72 mined negative-treatment edges over 134 cases), a new appendix subsection (App. P.6), a refreshed claim-number audit (104 checks), and rebuilt `main.pdf` (only the check count changed), `appendix_slim.pdf` and anonymous ZIP. Every external number is computed from committed, SHA-256-recorded real-data exports; no case, citation, label or result number was invented, and no reported benchmark number changed.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Starting `origin/main` | `641976e` (R7 pass) | header |
| New R8 analysis | external SCOTUS citation graph, mined negative-treatment edges, closure min-cut/reinstatement, blast radius, greedy-vs-exact redundancy augmentation (`data/external_citation_graph_audit.json`) | What changed |
| Real external data | CourtListener bulk 2026-12-31 snapshot (`citation-map`, `parentheticals`) + `scotus_caption_data.csv` (2025-07-28); Public Domain Mark 1.0; source URLs, bytes, SHA-256 recorded | What changed |
| Claim-number audit | 87 → **104 checks**, all passing (17 new R8 needles) | Verification |
| Result numbers changed | ❌ none (no product-litigation benchmark number touched) | header |
| `reproduce_vigil.py --mode bare` | ✅ **143/143** (88 + 55 committed-data checks) | Verification |
| Tests | ✅ **202 passed · 155 skipped · 0 failed** (repo) · 200 passed · 157 skipped in the extracted ZIP | Verification |
| `--mode full` | ⏸️ not run (needs the 231 `outputs/` files, absent) | Verification |
| `paper/main.pdf` | **9 pp.**, 177,377 B, SHA-256 `21fbe10541caf2d3b234a8c3d04f33734d741512bdfd237d143ac2b0c35a622d` | Verification |
| `paper/appendix_slim.pdf` | **30 pp.**, 378,152 B, SHA-256 `c39772f1460affe71c824d8e73e32d454993e0527d0562c2c38ae64c6efbe542` | Verification |
| `MANIFEST_SHA256.csv` | **563 rows** = 323 committed + 231 `outputs/` reference + 9 absent (non-repo rows byte-preserved) | Verification |

```mermaid
flowchart LR
    A["641976e R7 HEAD"] --> B["CourtListener bulk data retrieved 2027-01-02<br/>citation-map · parentheticals · scotus_caption_data"]
    B --> C["committed external exports<br/>45,952 cases · 309,710 edges · 72 closing edges"]
    C --> D["Appendix P.6<br/>claim-map row · counts 143/561"]
    D --> E["slim appendix 30 pp.<br/>main 9 pp. (only check count changed)"]
    E --> F["manifest refresh 563 = 323 + 231 + 9<br/>outputs/absent rows preserved"]
    F --> G["anonymous ZIP rebuilt<br/>scan clean"]
    G --> H["bare 143/143<br/>pytest 202 passed"]
```

> [!NOTE]
> The pass reads only committed files (the external-data exports, the 49-authority subgraph exports, the R7 committed audit JSONs, paper/appendix and supplement docs, manifest); no model call, no new annotation, no stored prediction file, and no reported result number is changed.

---

## What changed

- **Real external legal data (CourtListener / Free Law Project, Public Domain Mark 1.0), retrieved 2027-01-02.)** Sources recorded in `data/external_scotus_provenance.json`:
  - `citation-map-2026-12-31.csv.bz2` (80,608,608 rows; 551,187,233 B; SHA-256 `f5ad5ecdd21ac24f4d466751f89e62b5f1ff701be3efdd6e17bdf2f3e7eea2ff`);
  - `parentheticals-2026-12-31.csv.bz2` (6,961,194 rows; 314,817,125 B; SHA-256 `42c41389c7ae9fba99339ac1e778bb3df9740be154345a19f7d7d3c1ce1935e5`);
  - `scotus_caption_data.csv` (521,306 rows; 243,879,573 B; SHA-256 `3da7f0e192b1b76b38fa0d77f62f8d0413fc7c0126fe9c6401cc925736a61330`);
  - `scotus_network.csv` was inspected only (53.24% of its 262,042 pairs coincide with the caption-restricted 2026-12-31 edges); it is not used in any number.
  - Restriction to the caption opinion-id set gives 498,532 opinion-level citation edges → **45,952 cluster-level cases and 309,710 cluster citation edges** (7,036 self-cluster edges dropped; 181,786 duplicate opinion pairs collapsed), filed 1762-04-01 to 2024-03-19, no missing dates.
- **External graph audit (R8 analysis).** `scripts/analyze_external_citation_graph.py` → `data/external_citation_graph_audit.json` (11 tests):
  - **Topology vs the committed VIGIL subgraph (49 authorities, 12 edges, 9 closing, closing in-degree 1, depth 1):** heavy-tailed in-degree max **1,190** (Gregg v. Georgia; then 748, 659, 419, 341, 307, 288, 281, 277, 274), median 4, mean 9.63, Gini 0.6257, top 10% of cited cases hold 46.87% of citations, top 10 hubs 1.54%; **8,937 of 32,157 cited cases (27.79%) have a single citing case**, 23,220 (72.21%) ≥ 2 (citation-support redundancy, unlike the closing support of the small subgraph); temporal order: 306,521 edges (98.97%) strictly forward, 2,353 (0.76%) same-day, **836 (0.27%) backward** (real data are not a strict date DAG); lag median **5,234 days** (14.3 y), p90 22,260, max 86,816 (237.8 y), 60.04% > 10 years; longest strictly forward citation chain **257 hops** (Calvary Chapel Dayton Valley v. Sisolak, 2020 → 1810), median longest chain 48 hops, 64.06% ≥ 10 hops; 95.36% carry a U.S. Reports citation, 67.23% ≥ 2 reporter families (parallel citations);
  - **Closure edges mined from SCOTUS–SCOTUS parentheticals:** 37,443 rows cover 33,102 opinion pairs = **6.64%** of the 498,532 opinion edges (only 263 rows mention "overrul"); a fixed cue lexicon + citation-after-cue resolution gives 279 cue hits → 81 no citation, 9 non-judicial, 4 negated, 11 unresolved/ambiguous → 201 evidence rows (198 committed, 180 distinct parenthetical ids) → **72 unique cluster-level closing edges over 134 cases** (71 targets, 64 sources, 1 both; 67 direct overruling, 3 other grounds, 1 overruled-by, 1 declining to follow); source dates 1930-01-06 to 2010-01-21, target dates 1878-01-21 to 1990-06-27, closing lag median **7,659 days** (21.0 y), max 39,145; 71/72 backed by a direct citation edge; **10/10 landmark overrulings present** (Brown→Plessy, West Coast Hotel→Adkins, Mapp→Wolf, Gideon→Betts, Miranda→Crooker, Katz→Olmstead, Lawrence→Bowers, Citizens United→Austin, Seminole Tribe→Union Gas, Garcia→NLC). Machine-extracted negative-treatment cues, not adjudicated citator flags (one Monell→Classic attribution is likely an extractor artefact; coverage horizon ends 2010, e.g. Dobbs 2022 absent);
  - **Closure min-cut under VIGIL reinstatement semantics** (`closed(v)` iff some closing edge `u→v` has `u` open): **70 of 71 targets actively closed**; 1 reinstated (**Maryland v. Wirtz**, because its only source National League of Cities 1976 is closed by Garcia 1985) — one depth-2 chain; min-cut 1 for **69 of 70 active targets (98.57%)**, min-cut 2 only for Kesler (Swift & Co. v. Wickham 1965; Perez v. Campbell 1971) — matching the benchmark's 19/20 cut-1 + 1 cut-2 profile;
  - **Blast radius:** 1-hop direct citing cases of overruled targets median **28** (min 4, p90 88, max 151 Monroe v. Pape, mean 39.7, total 2,821); 2-hop median 502 (max 2,154); transitive reverse reachability saturates at 27,251–27,828 (59.30–60.56% of 45,952). Reinstatement blast: **61 unique-support sources** cover 69 cut-1 targets; top Monell (2 targets, 234 citers), Katz→Olmstead 138, Shaffer→Pennoyer 131, Mapp→Wolf 103, Edelman→Shapiro 102; union of direct citers of the 69 cut-1 targets = **2,081 cases (4.53%)**;
  - **Minimum redundant augmentation vs greedy:** 69 vulnerable cut-1 targets (69 per-target additions); 133 candidates; uniform greedy set cover 62 actions (55/6/1 covering 1/2/3 targets); weighted budget (weight = 1-hop citers): greedy = exact optimum at B = 1, 2, 3 (**234 / 372 / 503**, gap 0) with exact evaluation counts 133 / 8,778 / **383,306** vs greedy 133 / 266 / **399** (~960.7× fewer at B = 3; B = 4 needs 12,457,445 subsets);
  - **Comparison:** what generalises (cut-1 dominance of closure, reinstatement chains, greedy optimality of per-target augmentation) and what differs (hub citation support, 1.03% same-day/backward residuals, parallel citations, 6.64% treatment coverage, 2010 horizon) is stated in App. P.6.
- **Paper appendices.** `paper/110-appendix.tex`: new App. P.6 subsection “External Federal Citation-Graph Validation: 45,952 U.S. Supreme Court Cases (CourtListener Bulk Data)” (six paragraphs, label `app:external_graph`), new Claim–Evidence–Verification Summary row (re-derivable: yes), check counts updated (134→143 bare; 552→561 full = 506 + 55 committed-data; forty-six→fifty-five committed-data; refs to `app:external_graph`); `paper/040-dataset.tex` bare count 134→143. No prediction-dependent number changed. `paper/appendix_moved/guide.tex` App. P description and bare count updated; `paper/110-appendix-slim.tex` regenerated; `paper/appendix_slim.pdf` 30 pp. (App. P.6 at p. 18).
- **Claim-number audit.** `scripts/audit_claim_numbers.py` → `data/claim_number_audit.json`: 87 → **104 checks** (17 new R8 needles built from the external audit JSON); all pass.
- **Code and tests.** New `scripts/analyze_external_citation_graph.py`; new `data/external_citation_graph_audit.json`, `data/external_scotus_cases.csv` (45,952 rows), `data/external_scotus_cluster_edges.csv.gz` (309,710 edges), `data/external_scotus_closure_edges.csv` (72 edges), `data/external_scotus_closure_evidence.csv` (198 rows), `data/external_scotus_provenance.json`; new tests `tests/test_external_citation_graph.py` (11); `reproduce_vigil.py` gained `external_citation_graph_checks` (9) → bare 134→143.
- **Docs**: `README.md`, `docs/README.md`, `experiments/SUPPLEMENTARY_CONTENTS.md`, `experiments/SUPPLEMENTARY_README_EN.md`, `experiments/plre_reexperiment/README.md`, `ARTIFACT_AVAILABILITY.md` updated; this record added.

## Not changed / limits

- No product-litigation benchmark number, label, citation or annotation was edited; `--mode full` (561 checks) cannot run on this snapshot because the 231 `outputs/` files are not included (as disclosed in paper §4.3).
- The external validation is SCOTUS-only, from 2026-12-31 (`citation-map`, `parentheticals`) and 2025-07-28 (`scotus_caption_data.csv`) snapshots; the 72 closing edges are machine-extracted negative-treatment cues (not adjudicated citator flags) and are a lower bound on true overrulings; the parenthetical coverage is 6.64% of opinion edges and its source horizon ends in 2010.
- `paper/appendix_moved/appendix_moved.pdf` is unchanged (36 pp., 401,610 B, SHA-256 `a3db798ed4036e5111d797f5bdbbd62075e1f1f94be2981c6fc58f8e923e092a`).
- `paper/main.pdf` changed only in the two occurrences of the bare check count (134/134 → 143/143); normalized text diff against R7 is exactly those two changes; page boundaries are unchanged.
- `experiments/dist/supplementary_anonymous.zip` was rebuilt from this final snapshot (no `outputs/`): 259 files, about 4.0 MB, all entries timestamped 1980-01-01 00:00:00, `MANIFEST.txt` 259 lines; `ANON_PATTERNS` scan clean with one documented exception in `make_supplementary.sh` (the real public SCOTUS case name “Samsung Electronics Co. v. Apple Inc.”, 580 U.S. 53 (2016), is a party name in the CourtListener metadata, not an author identifier); extracted archive: `--mode bare` 143/143, `pytest` 200 passed / 157 skipped, 0 failed, PDF metadata clean, 0 `??`; exact bytes and SHA-256 are in the commit message and the task report.

## Verification

- `python reproduce_vigil.py --mode bare`: **143/143 checks passed** (manifest committed rows, R5–R8 committed-data checks, data/graph/unit checks, doc-count consistency).
- `python -m pytest -q tests`: **202 passed, 155 skipped, 0 failed** in the repository checkout; inside the extracted anonymous archive **200 passed, 157 skipped, 0 failed**.
- `paper/main.pdf` rebuilt with Tectonic 0.15.0 (double rebuild byte-identical): 9 pp., 177,377 B, SHA-256 `21fbe10541caf2d3b234a8c3d04f33734d741512bdfd237d143ac2b0c35a622d`; body + Limitations end p. 7, Ethical Statement p. 7, Use of AI p. 8, References pp. 8–9 (identical to R7); 0 overfull, 0 `??`, 0 undefined; pdflatex cross-build (TinyTeX, `times`) 9 pp., same section pages, 0 overfull, 0 undefined, 0 LaTeX Warning.
- `paper/appendix_slim.pdf` rebuilt: 30 pp., 378,152 B, SHA-256 `c39772f1460affe71c824d8e73e32d454993e0527d0562c2c38ae64c6efbe542`, 0 overfull, 0 `??`; `python3 paper/make_slim_appendix.py --check` PASS.
- `MANIFEST_SHA256.csv`: 563 rows = 323 committed (all verified) + 231 `outputs/` (reference only, byte-preserved) + 9 absent (byte-preserved).
- `--mode full`: not run (requires `outputs/`, absent). `python reproduce_vigil.py --mode full` exits 2 on this snapshot by design.
