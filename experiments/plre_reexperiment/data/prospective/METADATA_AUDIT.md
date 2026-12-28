# VIGIL-Dataset / treatment-graph public metadata audit (2026-12-23)

Scope: is any non-copyright public metadata from the withheld **VIGIL-Dataset
(1,247 dockets, 8,934 documents)** or the **global treatment graph (1,812
nodes, 4,760 edges)** present in the repository (working tree and full git
history) or anywhere in the workspace, and what licence/copyright boundary
would allow a future `VIGIL-Dataset-Metadata` release (excluding commercial
citator content)?

## What was searched

- Repository snapshot at commit `4c7f8ca` (working tree)
  and **all git history** (`git log --all --name-only`, `git rev-list --objects
  --all`), including deleted files (the Oct-2026 `Delete paper directory`
  commit and the old `vigil-anon-submission-final*.zip` archives).
- Workspace: `.tmp/`, `.scratch/`, `scratch/`, `.work/`, `work/`, `tmp/`,
  `downloads/`, `download/`, `documents/`, `apps/`, `mini-apps/`, `sheets/`,
  `drafts/`, `reviews/`, `output/`, `scan*/`, `attachments/`.
- Search keys: `risk_label`, `filing_year`, `docket_id`, `1,247 dockets`,
  `8,934 documents`, `1,812 nodes`, `4,760 edges`, `treatment_graph`,
  `VIGIL-Dataset`, plus filename searches (`*docket*`, `*vigil*dataset*`,
  `*treatment*graph*`, `*plre*`).

## Result

**No withheld docket-level or per-edge extraction metadata was found.**

- No CSV/JSONL/JSON/XLSX file in the repo or workspace contains the 1,247-docket
  dataset (`docket_id`, `case_name`, `court`, `filing_year`, `status`,
  `risk_label`, `defendant`, `document ids`, splits/seeds) or the 1,812-node /
  4,760-edge graph (node/edge records, per-edge extraction records).
- The only files matching `docket_id`/`filing_year`/`risk_label` are schema
  templates with no data: `data/dispute_map.template.csv` (header
  `docket_id,dispute_id,case_name,filing_year,notes`), `data/FIELD_DICTIONARY.csv`
  (field descriptions) and `MANIFEST_SHA256.csv` / `ARTIFACT_AVAILABILITY.md` /
  `DATA_AND_GRAPH_CARD.md` descriptions of the withheld items.
- The old `paper/experiment_outputs/*.csv` files deleted in Oct 2026 (recovered
  from git history) are anonymous-ID experiment outputs (`p0000`, `h000`,
  `rq2_c00`, …) with no docket number, court, date or URL.

### What does exist (already released, not withheld)

1. **49-authority subgraph of the primary 100-pair benchmark** — 49 nodes and
   12 edges (9 closing + 3 weakening), 1,274 query-state rows, 27 dispute
   clusters: `data/authority_graph_nodes.csv` (case_name, court, docket,
   decision_date, validity_status, interval_end_date, closing_source,
   closing_relation, counts), `data/authority_graph_edges.csv` (edge_id, kind,
   relation, source/target doc_id, edge_date, statuses, quote),
   `data/authority_validity_intervals.csv`, `data/authority_query_states.csv`,
   `data/dispute_clusters.csv`, `data/archetype_summary.csv`,
   `data/authorities_2020_2025.csv` (49 authorities with docket, holding,
   treatment_note, verification).
2. Templates/schemas (`plre_test.template.jsonl`, `dispute_map.template.csv`,
   `FIELD_DICTIONARY.csv`, `SCHEMA.md`), and the 372 blank shells / 50
   `synthetic: true` pipeline-test records in `tool/*.zip` (not data).
3. The new prospective candidate set (`data/prospective/`): 30 authorities from
   28 new disputes with CourtListener cluster ids/URLs — these are public
   court-record facts for the new set, not the withheld 1,247-docket set.

## Licence / copyright boundary for a `VIGIL-Dataset-Metadata` release

The data card already states the operative boundary: *"CC-BY-4.0 for
first-party annotations/metadata; CourtListener/RECAP terms for the underlying
public docket text; commercial citator content is never redistributed."*
CourtListener's bulk data files are published under a Public Domain Mark
("free of known copyright restrictions"), and its Terms note that judicial
opinions and filings are generally in the public domain while some filings can
contain third-party copyrighted works. Case names, dockets, courts, dates and
public URLs are facts (not copyrightable expression).

**Can be included in `VIGIL-Dataset-Metadata` (public, non-copyright):**

- Docket-level facts: `docket_id`, docket number, `case_name`/caption, court,
  filing/decision year and date, status (Initial/Active/Settled/Dismissed),
  defendant (organisation name), public CourtListener/RECAP URL, document
  counts and document public identifiers, split and seed ids.
- Annotation labels and taxonomy assigned by the authors (`risk_label`,
  `product_archetype`, `dispute_id`, `defendant_proxy`), projected risk-theory
  labels and adjudication status — first-party annotation, not copied content.
- Treatment-graph structure: node `doc_id`, `case_name`, court, decision_date,
  `validity_status`; edge `source_doc_id`, `target_doc_id`, `relation`,
  `edge_date`; interval endpoints — provided the relation/date was derived from
  the public opinion or another public/open source (CourtListener citation
  graph, CAP (CC0), Constitution Annotated (CC0)) and **not** from a commercial
  citator.
- Short quotes/evidence spans taken from public-domain judicial opinions, only
  where the source opinion is public domain and the span is a short quotation
  (fair use / public domain); keep author-written holding summaries instead of
  long verbatim text where possible.

**Must stay out (or be re-derived from a public source before release):**

- Any content copied from a commercial citator: headnotes, key numbers,
  subsequent-history notes, citator treatment labels/quotes, the P2 cross-walk,
  raw agreement records, sampling seeds and agreement statistics tied to the
  citator (withheld-licence, never redistributed; product name omitted).
- Full-text docket documents/opinions from PACER/CourtListener under their own
  terms (docket text remains under CourtListener/RECAP terms; not covered by the
  CC-BY-4.0 metadata licence). For `VIGIL-Dataset-Metadata`, ship only the
  metadata and links, not the underlying document corpus.
- Per-edge extraction records or evidence spans that quote the commercial
  citator or embed third-party copyrighted filings (e.g. exhibits, briefs,
  books attached to filings).
- Unreviewed personal data beyond what appears in the public court record:
  party addresses, contact information, minors, sealed/redacted material, or
  any non-public annotation about individuals. Apply a PII/minimisation pass
  and keep case-level annotations limited to public captions/party names.

**Suggested licence line** (consistent with the current data card): first-party
metadata and annotations under CC-BY-4.0; case-law metadata/docket facts
sourced from CourtListener (Free Law Project, Public Domain Mark for bulk
data) with attribution; underlying opinions/docket text not redistributed and
subject to CourtListener/RECAP terms; no commercial citator content.

**Practical gap:** releasing the 1,247-docket metadata set would require
re-creating the docket table from a public source (CourtListener dockets /
RECAP, PACER, or the authors' original records) because the original file is
not in the repository or workspace. The 30 new prospective authorities already
demonstrate the schema and verification approach on public CourtListener data.
