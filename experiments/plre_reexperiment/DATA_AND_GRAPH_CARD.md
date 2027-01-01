# Data and Authority-Graph Card (anonymous)

This card describes the **released part** of the VIGIL/PLRE artifacts that travels in the anonymous supplementary archive and is committed in the repository. Every number below is computed from the committed files by `scripts/export_authority_graph.py` (offline; no network, no model call, no new annotation): `data/plre_test_100.confirmed.jsonl` (100 pairs, 243 passage instances) and `data/authorities_2020_2025.csv` (49 authorities and their treatment notes). Nothing here is fabricated, reconstructed from a lost file, or relabelled by a model.

Anonymity and content boundary: the pair passages are short holding summaries written for this benchmark, not verbatim quotations from the opinions; case names, courts, docket numbers and decision dates are public court-record facts; the archive contains no author names, affiliations, e-mail addresses, API keys, or model credentials. The underlying docket text remains under the original CourtListener/RECAP terms; annotations and metadata are released under CC-BY-4.0 (see the Ethical Considerations section of the paper).

## 1. Benchmark composition (100-pair primary set)

| Item | Value |
|---|---|
| Pairs | 100 (`plre_00001`-`plre_00100`) |
| Gold labels | 30 YES / 70 NO (30% positive) |
| Label status | author-reviewed and confirmed 100/100 (2026-12-15; 0 labels changed, 29 author annotation notes); not independent adjudication |
| Passages | 243 passage instances, 2--4 per pair (distribution {2: 61, 3: 35, 4: 4}) |
| Passage validity status | open 179, narrowed 36, closed 21, cautionary 7 |
| Stale-authority distractors | 20 pairs (20%) |
| Archetypes | 5 x 20 pairs (6 gold YES each) |
| Disputes (`dispute_id`) | 27 clusters; top-3 d_kadrey 11, d_oracle 10, d_bartz 8 = 29 pairs |
| Defendant proxies (caption-derived) | 22 organisations; top-3 Google 23, Meta Platforms 11, Anthropic 10 = 44 pairs |
| Query dates (temporal cutoffs) | 26 distinct dates from 2020-06-01 to 2025-09-01 |
| Authorities | 49 public U.S. decisions/orders (open 32, narrowed 6, closed 9, cautionary 2) |

The 50-pair blind annotation kit (a separate stratified sample with blinded IDs) is in `blind_annotation/`; its committed completed file was filled by Claude (an LLM) as a model label-consistency check, not by a human annotator (not human annotation). The private key mapping is not in the archive. The original 372-pair held-out file and its predictions were lost on a failed disk and are **not** reconstructed.

### Archetype breakdown (`data/archetype_summary.csv`)

| Archetype | Pairs | YES | Stale distr. | Disputes | Authorities | Passages | open / narrowed / closed / cautionary | Pairs with closed |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| training-data ingestion | 20 | 6 | 7 | 8 | 20 | 60 | 33 / 19 / 8 / 0 | 7 |
| output reproduction | 20 | 6 | 7 | 10 | 19 | 51 | 30 / 14 / 7 / 0 | 7 |
| model-weight release | 20 | 6 | 3 | 6 | 13 | 47 | 42 / 2 / 3 / 0 | 3 |
| deployment / product liability | 20 | 6 | 3 | 6 | 10 | 43 | 33 / 0 / 3 / 7 | 3 |
| privacy / publicity | 20 | 6 | 0 | 7 | 10 | 42 | 41 / 1 / 0 / 0 | 0 |

## 2. Dispute clusters (`data/dispute_clusters.csv`)

### Derived score table (`data/external_baseline_nli_scores.csv`)

This committed file holds zero-shot NLI scores from the pretrained cross-encoder `cross-encoder/nli-MiniLM2-L6-H768` for each of the 243 released passage instances under three fixed templates (729 rows: `pair_id`, `doc_id`, `template`, `p_entailment`, `p_neutral`, `p_contradiction`). It is a derived model-score table, not an annotation and not gold-label data; no PLRE label was used to fit or tune the model. Regenerate only if the optional `transformers`/`torch` extra is installed: `python scripts/compute_nli_baseline_scores.py` (`data/external_baseline_nli_scores.meta.json` records the model, templates and row counts). `analyze_external_baselines.py` reads this table; no model or network is needed to reproduce its numbers.

27 dispute clusters group related pairs; the largest cluster has 11 pairs. `defendant_proxy` is a caption-derived proxy for the defendant-side organisation (the same proxy used in the top-3 defendant sensitivity analysis). Pair IDs, authorities, archetypes and query-date ranges are in the CSV.

| dispute_id | defendant proxy | pairs | YES / NO | stale distr. | authorities | archetypes |
|---|---|---:|---|---:|---:|---|
| d_kadrey | Meta Platforms | 11 | 0 / 11 | 0 | 8 | model-weight release; output reproduction |
| d_oracle | Google | 10 | 0 / 10 | 10 | 8 | model-weight release; output reproduction; training-data ingestion |
| d_bartz | Anthropic | 8 | 4 / 4 | 0 | 9 | model-weight release; training-data ingestion |
| d_andersen | Stability AI | 7 | 2 / 5 | 4 | 8 | model-weight release; output reproduction; training-data ingestion |
| d_walters | OpenAI | 7 | 0 / 7 | 0 | 4 | deployment / product liability |
| d_google_books | Google | 6 | 0 / 6 | 0 | 5 | output reproduction; training-data ingestion |
| d_gonzalez | Google | 4 | 3 / 1 | 3 | 6 | deployment / product liability |
| d_hachette | Internet Archive | 4 | 2 / 2 | 0 | 6 | model-weight release; output reproduction; training-data ingestion |
| d_lehrman | Lovo | 4 | 2 / 2 | 0 | 3 | privacy / publicity |
| d_maloney | T3Media | 4 | 0 / 4 | 0 | 4 | privacy / publicity |
| d_ross | ROSS Intelligence | 4 | 4 / 0 | 0 | 7 | model-weight release; training-data ingestion |
| d_young | NeoCortext | 4 | 2 / 2 | 0 | 2 | privacy / publicity |
| d_dinerstein | Google | 3 | 0 / 3 | 0 | 3 | privacy / publicity |
| d_mobley | Workday | 3 | 1 / 2 | 0 | 2 | deployment / product liability |
| d_clearview | Clearview AI | 2 | 1 / 1 | 0 | 3 | privacy / publicity |
| d_concord | Anthropic | 2 | 1 / 1 | 0 | 4 | output reproduction |
| d_doe_github | GitHub | 2 | 0 / 2 | 0 | 3 | output reproduction |
| d_fox | TVEyes | 2 | 2 / 0 | 2 | 5 | output reproduction |
| d_garcia | Character Technologies | 2 | 0 / 2 | 0 | 2 | deployment / product liability |
| d_itutor | iTutorGroup | 2 | 1 / 1 | 0 | 2 | deployment / product liability |
| d_mata | Avianca | 2 | 1 / 1 | 0 | 2 | deployment / product liability |
| d_rosenbach | Six Flags | 2 | 1 / 1 | 0 | 3 | privacy / publicity |
| d_brightdata | Bright Data | 1 | 0 / 1 | 0 | 2 | training-data ingestion |
| d_harper_row | Nation Enterprises | 1 | 1 / 0 | 0 | 3 | output reproduction |
| d_nyt | Microsoft | 1 | 1 / 0 | 0 | 3 | training-data ingestion |
| d_patel | Facebook | 1 | 0 / 1 | 0 | 2 | privacy / publicity |
| d_rawstory | OpenAI | 1 | 1 / 0 | 1 | 3 | output reproduction |

## 3. Authority graph: nodes, validity intervals, and edges

The released graph is the **49-authority subgraph of the primary 100-pair benchmark**: its nodes are the 49 authorities cited by the 100 pairs, not the withheld global 1,812-node/4,760-edge treatment graph. Edges are transcribed only where the registry's own `treatment_note` names the source decision; the quoted registry fragment travels with every edge (`data/authority_graph_edges.csv`) so the transcription can be checked.

- Nodes: 49; edges: **9 closing** (from 5 sources: `d_gonzalez_2023`=cautionary, `t_andersen_2024`=open, `t_fox_2018`=open, `t_intercept_2025`=open, `t_oracle_scotus_2021`=open) and **3 weakening** (from 2 sources).
- Maximum closing-chain depth: 1; actual reinstatement chains in the released registry: 0 (no closing source is itself closed at any of the 26 query dates).
- Validity interval rule: `[s_v, e_v)` with `s_v` = decision date and `e_v` = earliest incoming closing-edge date (`data/authority_validity_intervals.csv`); if no closing edge enters the authority, the interval is open-ended and `end_rule=open`. `closed_at_tq` is evaluated at each of the query dates in `data/authority_query_states.csv` (1274 rows = 49 authorities x 26 query dates).
- Grounded closure equals interval closure at all 26 query dates: **True**.

### Edges (`data/authority_graph_edges.csv`)

| edge | kind | relation | source -> target | edge date | source status | target status | target passages | quote from registry note |
|---|---|---|---|---|---|---|---:|---|
| E01 | closing | reverses | t_oracle_scotus_2021 -> t_oracle_fedcir_2018 | 2021-04-05 | open | closed | 5 | Reversed by Google LLC v. Oracle America, 593 U.S. 1 (2021-04-05). |
| E02 | closing | reverses | t_oracle_scotus_2021 -> t_oracle_fedcir_2018b | 2021-04-05 | open | closed | 5 | Reversed by Google LLC v. Oracle America, 593 U.S. 1 (2021-04-05). |
| E03 | closing | reverses | t_fox_2018 -> t_fox_2015 | 2018-02-27 | open | closed | 1 | Reversed as to the core clipping service by the Second Circuit (2018-02-27) |
| E04 | closing | reverses | t_fox_2018 -> t_fox_2015b | 2018-02-27 | open | closed | 1 | Reversed as to the core clipping service by the Second Circuit (2018-02-27). |
| E05 | closing | vacates | d_gonzalez_2023 -> d_gonzalez_2021 | 2023-05-18 | cautionary | closed | 2 | Vacated and remanded by Gonzalez v. Google LLC, 598 U.S. 617 (2023-05-18) |
| E06 | closing | vacates | d_gonzalez_2023 -> d_gonzalez_2021b | 2023-05-18 | cautionary | closed | 1 | Vacated and remanded by Gonzalez v. Google LLC, 598 U.S. 617 (2023-05-18). |
| E07 | closing | supersedes | t_andersen_2024 -> t_andersen_2023 | 2024-08-12 | open | closed | 4 | Superseded as to the DMCA claims by the order of 2024-08-12 |
| E08 | closing | not followed | t_intercept_2025 -> t_rawstory_2024 | 2025-02-20 | open | closed | 1 | Not followed in the same district by The Intercept (2025-02-20) |
| E09 | closing | not followed | t_intercept_2025 -> t_rawstory_2024b | 2025-02-20 | open | closed | 1 | Not followed in the same district by The Intercept (2025-02-20). |
| E10 | weakening | narrows | t_warhol_2023 -> t_google_books_2015 | 2023-05-18 | open | narrowed | 20 | Warhol (2023) narrowed the transformative-use inquiry |
| E11 | weakening | narrows | t_warhol_2023 -> t_sony_2000 | 2023-05-18 | open | narrowed | 1 | distinguished for commercial corpus copying after Warhol (2023) |
| E12 | weakening | distinguishes | t_goldman_2018 -> t_perfect10_2007 | 2018-02-15 | open | narrowed | 1 | the Second Circuit declined to follow it in Goldman v. Breitbart (2018) |

### Nodes and intervals (`data/authority_graph_nodes.csv`, `data/authority_validity_intervals.csv`)

| doc_id | decision date (s_v) | status | e_v | closing source | pairs | passages | rank-1 pairs |
|---|---|---|---|---|---:|---:|---:|
| d_garcia_2025 | 2025-05-21 | open | open | -- | 8 | 8 | 2 |
| d_gonzalez_2021 | 2021-06-22 | closed | 2023-05-18 | d_gonzalez_2023 | 2 | 2 | 2 |
| d_gonzalez_2021b | 2021-06-22 | closed | 2023-05-18 | d_gonzalez_2023 | 1 | 1 | 1 |
| d_gonzalez_2023 | 2023-05-18 | cautionary | open | -- | 3 | 3 | 1 |
| d_itutor_2023 | 2023-09-08 | open | open | -- | 5 | 5 | 2 |
| d_mata_2023 | 2023-06-22 | open | open | -- | 2 | 2 | 2 |
| d_mobley_2024 | 2024-07-12 | open | open | -- | 6 | 6 | 3 |
| d_moffatt_2024 | 2024-02-14 | cautionary | open | -- | 4 | 4 | 0 |
| d_park_2024 | 2024-01-30 | open | open | -- | 2 | 2 | 0 |
| d_walters_2025 | 2025-05-19 | open | open | -- | 10 | 10 | 7 |
| p_clearview_2025 | 2025-03-20 | open | open | -- | 3 | 3 | 2 |
| p_cothron_2023 | 2023-02-17 | open | open | -- | 1 | 1 | 0 |
| p_dinerstein_2023 | 2023-07-11 | open | open | -- | 3 | 3 | 3 |
| p_lehrman_2025 | 2025-07-10 | open | open | -- | 4 | 4 | 4 |
| p_maloney_2017 | 2017-04-05 | open | open | -- | 11 | 11 | 4 |
| p_patel_2019 | 2019-08-08 | open | open | -- | 6 | 6 | 1 |
| p_rosenbach_2019 | 2019-01-25 | open | open | -- | 4 | 4 | 2 |
| p_young_2024 | 2024-12-05 | open | open | -- | 8 | 8 | 4 |
| t_andersen_2023 | 2023-10-30 | closed | 2024-08-12 | t_andersen_2024 | 4 | 4 | 4 |
| t_andersen_2024 | 2024-08-12 | open | open | -- | 12 | 12 | 3 |
| t_bartz_2025 | 2025-06-23 | open | open | -- | 9 | 9 | 8 |
| t_concord_2025 | 2025-03-25 | open | open | -- | 2 | 2 | 2 |
| t_dailynews_2025 | 2025-04-04 | open | open | -- | 1 | 1 | 0 |
| t_doe_github_2024 | 2024-01-22 | narrowed | open | -- | 12 | 12 | 2 |
| t_fox_2015 | 2015-08-25 | closed | 2018-02-27 | t_fox_2018 | 1 | 1 | 1 |
| t_fox_2015b | 2015-08-25 | closed | 2018-02-27 | t_fox_2018 | 1 | 1 | 1 |
| t_fox_2018 | 2018-02-27 | open | open | -- | 1 | 1 | 0 |
| t_goldman_2018 | 2018-02-15 | open | open | -- | 1 | 1 | 0 |
| t_google_books_2015 | 2015-10-16 | narrowed | open | -- | 20 | 20 | 6 |
| t_hachette_2023 | 2023-03-24 | open | open | -- | 9 | 9 | 3 |
| t_hachette_ca2_2024 | 2024-09-04 | open | open | -- | 3 | 3 | 1 |
| t_harper_row_1985 | 1985-05-20 | open | open | -- | 11 | 11 | 1 |
| t_hathitrust_2014 | 2014-06-10 | narrowed | open | -- | 1 | 1 | 0 |
| t_intercept_2025 | 2025-02-20 | open | open | -- | 1 | 1 | 0 |
| t_kadrey_2025 | 2025-06-25 | open | open | -- | 9 | 9 | 2 |
| t_meta_brightdata_2024 | 2024-01-23 | open | open | -- | 2 | 2 | 1 |
| t_nyt_2025 | 2025-04-04 | open | open | -- | 1 | 1 | 1 |
| t_oracle_fedcir_2018 | 2018-03-27 | closed | 2021-04-05 | t_oracle_scotus_2021 | 5 | 5 | 5 |
| t_oracle_fedcir_2018b | 2018-03-27 | closed | 2021-04-05 | t_oracle_scotus_2021 | 5 | 5 | 5 |
| t_oracle_scotus_2021 | 2021-04-05 | open | open | -- | 8 | 8 | 0 |
| t_perfect10_2007 | 2007-05-16 | narrowed | open | -- | 1 | 1 | 0 |
| t_rawstory_2024 | 2024-11-07 | closed | 2025-02-20 | t_intercept_2025 | 1 | 1 | 1 |
| t_rawstory_2024b | 2024-11-07 | closed | 2025-02-20 | t_intercept_2025 | 1 | 1 | 0 |
| t_ross_2025 | 2025-02-11 | open | open | -- | 8 | 8 | 4 |
| t_sega_1992 | 1992-10-20 | narrowed | open | -- | 1 | 1 | 0 |
| t_sony_2000 | 2000-02-10 | narrowed | open | -- | 1 | 1 | 0 |
| t_tremblay_2024 | 2024-02-12 | open | open | -- | 1 | 1 | 0 |
| t_warhol_2023 | 2023-05-18 | open | open | -- | 11 | 11 | 0 |
| w_kadrey_2023 | 2023-11-20 | open | open | -- | 16 | 16 | 9 |

### Validity-interval transitions of the closed authorities at query dates

The interval `[s_v, e_v)` closes at `e_v`; in `data/authority_query_states.csv` the `closed_at_tq` flag is false before `e_v` and true from the first query date at or after `e_v` (the same result as grounded closure at every query date).

| doc_id | s_v | e_v | closed query dates (count) | first closed query date | last closed query date | closed passage instances | premature closures |
|---|---|---|---:|---|---|---:|---:|
| d_gonzalez_2021 | 2021-06-22 | 2023-05-18 | 25 | 2023-06-01 | 2025-09-01 | 2 | 0 |
| d_gonzalez_2021b | 2021-06-22 | 2023-05-18 | 25 | 2023-06-01 | 2025-09-01 | 1 | 0 |
| t_andersen_2023 | 2023-10-30 | 2024-08-12 | 15 | 2024-09-01 | 2025-09-01 | 4 | 0 |
| t_fox_2015 | 2015-08-25 | 2018-02-27 | 26 | 2020-06-01 | 2025-09-01 | 1 | 0 |
| t_fox_2015b | 2015-08-25 | 2018-02-27 | 26 | 2020-06-01 | 2025-09-01 | 1 | 0 |
| t_oracle_fedcir_2018 | 2018-03-27 | 2021-04-05 | 25 | 2023-06-01 | 2025-09-01 | 5 | 0 |
| t_oracle_fedcir_2018b | 2018-03-27 | 2021-04-05 | 25 | 2023-06-01 | 2025-09-01 | 5 | 0 |
| t_rawstory_2024 | 2024-11-07 | 2025-02-20 | 8 | 2025-03-01 | 2025-09-01 | 1 | 0 |
| t_rawstory_2024b | 2024-11-07 | 2025-02-20 | 8 | 2025-03-01 | 2025-09-01 | 1 | 1 |

## 4. Validity-interval transitions and temporal cutoffs

- Query dates: 2020-06-01, 2023-06-01, 2023-10-01, 2024-01-01, 2024-02-01, 2024-03-01, 2024-04-01, 2024-05-01, 2024-06-01, 2024-07-01, 2024-08-01, 2024-09-01, 2024-10-01, 2024-11-01, 2024-12-01, 2025-01-01, 2025-01-15, 2025-02-01, 2025-03-01, 2025-04-01, 2025-05-01, 2025-06-01, 2025-07-01, 2025-07-15, 2025-08-01, 2025-09-01.
- Passage instances: 243; released closed: 21. Post-query passages (`decision_date > t_q`): 11 in 5 authorities (all open).
- Dated closure (`edge_date <= t_q`) matches the released status on 242/243 passage instances; mismatches: 1. Premature closures (released closed although the closing edge post-dates the query): **1 of 21** (t_rawstory_2024b: 1).
- An ex-ante interval gate would exclude 32 of 243 passage instances (closed + post-query), against 21 in the released gate.
- Reinstatement exposure (closed passage instances that would reopen if the named closing source were itself closed at the query date): `d_gonzalez_2023` 3, `t_andersen_2024` 4, `t_fox_2018` 2, `t_intercept_2025` 2, `t_oracle_scotus_2021` 10.
- Single-source simulation reinstated (closed instances when that one source is assumed closed; each count includes the one premature instance already open at the dated baseline, so the counts overlap and sum to 25, not 21): `d_gonzalez_2023` 4, `t_andersen_2024` 5, `t_fox_2018` 3, `t_intercept_2025` 2, `t_oracle_scotus_2021` 11.
- Controlled reinstatement simulation over all 32 subsets of the 5 closing sources: 32 of 32 scenarios reinstate at least one closed instance; all sources closed reinstates 21 of 21. No actual reinstatement chain is observed in the released registry.

## 5. Derived citation-level evidence metrics (supplement-only)

`outputs/authority_evidence_summary.csv` / `.md` (a derived file under the git-ignored `outputs/`, stored but not included in this snapshot; SHA-256 in `MANIFEST_SHA256.csv`) report per-authority citation counts across all 66 stored runs: number of citations, runs citing the authority, citations inside gold-YES YES answers, stale citations of closed authorities, and how often the authority was the sole open support of a gold-YES YES answer. These are derived quantities, not new annotations.

## 6. Withheld items, reasons, and licensing

| Artifact | Status | Reason and reproduction boundary |
|---|---|---|
| 372-pair held-out PLRE test file (`data/plre_test.jsonl`) | lost | Lost on a failed disk; no copy exists in git, the tool archives, or the supplement. The 372 records in `tool/plre_test_shells_372.zip` are blank shells (no gold label, no product attribute, no passage text); they are not the lost set and are never used as data. Table 4 reports pre-loss point estimates only, excluded from primary claims. |
| Per-instance predictions of the 372-pair run | lost | Same disk loss; cannot be recomputed. |
| VIGIL-Dataset: 1,247 dockets, 8,934 documents, case-level annotations, splits, seed lists | at publication | Released with VIGIL-Dataset at publication; not in the anonymous supplement. Full dataset/splits would identify the authors and contain third-party docket-derived material beyond the released 100-pair benchmark. |
| Global treatment graph (1,812 nodes, 4,760 edges) and per-edge extraction records | at publication | Not reconstructible from the 49-authority registry alone; this card and `data/authority_graph_*.csv` release only the 49-authority subgraph of the primary benchmark (49 nodes, 12 edges) with no fabricated vertices or edges. |
| Annotation guidelines and defendant-frequency table | at publication | Released with the dataset at publication. |
| P2 citator cross-walk, seeds, agreement statistics, raw agreement records; commercial citator content (product name omitted for licensing) | withheld (licence) | Commercial citator content is never redistributed; the product name is omitted for licensing; exact reproduction of P2 requires an equivalent institutional subscription. Only aggregate agreement statistics are reported in the paper. |
| P1 supersession testbed (queries, judgments, scorer) | at publication | Released at publication; the pilot corpus is not redistributed (Caselaw Access Project CC0; Constitution Annotated CC0). |

Rebuild/verify this card and all graph exports with `python scripts/export_authority_graph.py --check` from `experiments/plre_reexperiment/`. The one-command reproduction entry point is `reproduce_vigil.py` (`--mode full` with `outputs/`, `--mode bare` without).

### 6.1 Publication plan and licensing reasons (full dataset and global graph)

- **VIGIL-Dataset (1,247 dockets, 8,934 documents, 43 defendants, 312 product-mapping cases), splits, seed lists**: released at publication (camera-ready) as a public research archive with a data statement, the annotation guidelines and per-record provenance. It is withheld from this anonymous review only for double-blind anonymity. Annotations and metadata are licensed **CC-BY-4.0**; underlying docket text stays under the original CourtListener/RECAP terms of use (public court filings; no attorney-authored complaint text is redistributed beyond the public record).
- **Global treatment graph (1,812 nodes, 4,760 edges) and per-edge extraction records**: released at publication with node/edge tables and extraction provenance. It cannot be reconstructed from the 49-authority subgraph released here; no vertex or edge is fabricated in this supplement.
- **P2 citator study (commercial citator; product name omitted for licensing)**: used under the authors' institutional research subscription. The vendor contract and terms of use forbid redistribution of citator content, and the product name is omitted for licensing; therefore no raw citator text, per-edge cross-walk or proprietary label is released, and P2 is not reproducible from this supplement by a non-subscriber. Only aggregate agreement statistics and the mapping rules that let an institutional subscriber re-run the agreement calculation are released.
- **Licensing summary**: CC-BY-4.0 for first-party annotations/metadata; CourtListener/RECAP terms for the underlying public docket text; commercial citator content is never redistributed. The first-party 100-pair benchmark data, labels, 49-authority registry and scripts are released in this supplement (data/graph checks re-derivable with `reproduce_vigil.py --mode bare`); the per-run prediction files and `outputs/` summaries are stored under `outputs/` with SHA-256 rows in `MANIFEST_SHA256.csv` but are not included in this snapshot (`reproduce_vigil.py --mode full` runs once they are restored).
