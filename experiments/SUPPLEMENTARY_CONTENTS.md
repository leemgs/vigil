# Supplementary contents and verification boundary (VIGIL, IJCAI 2027 #679)

Snapshot date: 2027-01-02. This anonymous supplementary archive accompanies the
9-page IJCAI 2027 submission (`main.pdf`, uploaded separately). It is a snapshot
of the committed repository assets; the exact file list is in `MANIFEST.txt`.

## What is in this archive

- `appendix_slim.pdf` — kept appendices (registry audit, non-monotonic validity
  algebra, reinstatement boundary and 32-scenario check, human-evaluation
  protocol, prospective evaluation and failure mechanism, and the remaining
  kept appendices).
- `appendix_moved/` — appendices moved out of the main paper (App. E, L, Q, U,
  V, W), the unnumbered material trimmed from the 9-page main paper, and their
  compiled PDF `appendix_moved.pdf`.
- `scripts/` — the evaluation harness and all offline analysis scripts.
- `tests/` — offline tests (mock LLM; no API calls).
- `data/` — the 100-pair confirmed benchmark, pre-review proposals, label
  review records, the 49-authority registry and released subgraph exports, the
  frozen prospective 100-pair set, the derived extracted-status file, the OSV
  mini-benchmark and the schema/templates.
- `blind_annotation/` — the 50-pair blind annotation kit (Claude-completed
  labels are an LLM label-consistency check, not human annotation; the private
  key is excluded).
- `human_eval_packet_100/` and `human_eval_packet_v2/` — the frozen 100-pair
  blind adjudication kit, the single returned non-author response and the v2
  structured response kit (private key excluded).
- `MANIFEST_SHA256.csv` — 547 rows: 307 committed rows (verified in this
  snapshot), 231 stored `outputs/` rows (SHA-256 reference only; see below), and
  9 withheld or lost items with an empty checksum.
- `ARTIFACT_AVAILABILITY.md`, `DATA_AND_GRAPH_CARD.md`, `README.md`,
  `SUPPLEMENTARY_CONTENTS.md`, `REVISION_R28.md`, `verification_environment.txt`.
- `reproduce_vigil.py` and `requirements.txt`, `requirements-lock.txt`,
  `requirements-openweight.txt`.

## What is NOT in this archive: the 231 stored `outputs/` files

The controlled re-run produced 231 files under
`experiments/plre_reexperiment/outputs/`: per-run predictions (`preds_*.jsonl`),
the prompt-matched gate and cross-model predictions, open-weight five-seed
predictions, prospective single-look predictions, the extracted-status records,
and the aggregate summary files (`.md` / `.csv` / `.json` / `.txt`) derived from
them. Those files come from a separate distributed execution environment and are
not present on the build host of this snapshot; they are therefore **not
included in this archive**, and no placeholder, empty or synthesized prediction
file has been created for them.

`MANIFEST_SHA256.csv` preserves the byte size and SHA-256 of all 231 files as
external-verification reference rows. The numbers that depend on them are the
ones printed in the appendix tables (`appendix_slim.pdf`,
`appendix_moved/appendix_moved.pdf`) and in the main-paper tables.

## How to verify this snapshot

From the archive root (the repository path prefix `experiments/plre_reexperiment/`
is stripped in this archive):

```bash
python reproduce_vigil.py --mode bare
# expected: == 118/118 checks passed ==
# (committed manifest rows, data/graph and unit checks; no network, no model call)

python -m pytest -q tests
# expected in this archive: 175 passed, 157 skipped, 0 failed
# (177 passed, 155 skipped in the repository checkout with notebooks/;
#  skips need the stored predictions under outputs/ or optional extras)
```

`python reproduce_vigil.py --mode full` cannot run on this snapshot: it requires
the 231 stored files restored under `outputs/`. Once they are restored it
verifies all manifest hashes and the prediction-dependent numbers (536 checks:
506 output-backed + 30 committed-data). The four deterministic derived summaries
(`outputs/baselines_primary_summary.{csv,md}` and
`outputs/support_gate_sensitivity_summary.{csv,md}`) can be regenerated offline
with `python scripts/analyze_baselines_primary.py` and
`python scripts/analyze_support_gate_sensitivity.py`, or with
`--generate-derived`.

## Withheld, lost or licensed artifacts

See `ARTIFACT_AVAILABILITY.md` and Appendix R (Artifact Availability) of the
appendix PDFs: VIGIL-Dataset, the global treatment graph, the 600 gold spans and
the annotation guidelines are withheld until publication; commercial citator
content is never redistributed; the 372-pair pre-loss test file and its
predictions were lost on a failed disk and are not evidence.
