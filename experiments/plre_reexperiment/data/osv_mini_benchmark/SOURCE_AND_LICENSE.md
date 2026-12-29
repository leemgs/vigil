# VIGIL-OSV public reproducibility mini-benchmark (author labels; security-advisory domain)

This folder is a small, **fully public, fully reproducible** companion set built from the
GitHub Advisory Database (republished by OSV.dev).  It is included only as **reproducibility
reinforcement** for the paper's validity-interval rule.  It is NOT an independent human
evaluation, NOT external validity for the legal domain, and its labels are author-applied
(deterministic rule from public advisory metadata), not independent expert labels.

## Source and license

- Source: GitHub Advisory Database, licensed **CC BY 4.0** (LICENSE.md of the advisory database; canonical license text https://spdx.org/licenses/CC-BY-4.0.html).
- Attribution: GitHub Advisory Database (GitHub, Inc.), licensed CC BY 4.0; copied from the OSV.dev per-ecosystem snapshots.
- Snapshot URL pattern: `https://osv-vulnerabilities.storage.googleapis.com/<ecosystem>/all.zip`
- Retrieved: 2026-12-29T06:12:00Z (UTC).

| Snapshot | SHA-256 | Bytes |
|---|---|---:|
| `PyPI/all.zip` | `de5a2558069bffc297176433d811973a20b9b5b0a3922a76b6e5f8644439d85e` | 39,129,721 |
| `NuGet/all.zip` | `dd79ae5586ca53542cab05bba6563cb6d9650b337a737f3e313dea232c2dba4c` | 2,948,869 |
| `RubyGems/all.zip` | `06d53ddbb212a5999abf465f53a48edb5b1bc6e139e5cb4361db3843ce91d112` | 5,491,514 |

## Pair definition

Each JSONL row is one pair: an advisory (GHSA id), a package version and a query date.
The gold label is the paper's validity-interval rule applied to the public advisory record:
an advisory is operative at `t_q` iff `published <= t_q < withdrawn` (with `withdrawn = +inf`
when absent), and it applies to the listed version iff that version is in the advisory's
affected-version list.  A pair is `YES` iff both hold.

| Stratum | n | gold | definition |
|---|---:|---|---|
| `operative` | 20 | YES | `published <= t_q`, not withdrawn, version listed as affected |
| `withdrawn` | 20 | NO | withdrawn before `t_q` (the closed-authority / stale-distractor analogue) |
| `post_query` | 10 | NO | `t_q` before the publication date (removed by a date filter) |
| `fixed_version` | 10 | NO | `t_q` inside the validity window, version is the first fixed (patched) version |

Selection seed: 20261229.  Counts: {'YES': 20, 'NO': 40}.
Per-pair provenance (advisory id, ecosystem, package, snapshot SHA-256, source URL,
`retrieved_at`, `label_basis`) is carried in every JSONL row.

## Files

- `osv_advisory_mini_60.jsonl` — the frozen 60 pairs (SHA-256 `756e061b54345d1f32154139f7bb1f72233db8a34782509755ebe461c8b4733e`).
- `manifest.json` — snapshot hashes, selection rule and counts.
- `osv_mini_benchmark_summary.json` — deterministic evaluation of the paper's gate criteria (from `scripts/evaluate_osv_mini_benchmark.py`).
- `SOURCE_AND_LICENSE.md` — this file.

## Rebuild / verify

```bash
# offline verification of the committed freeze
python scripts/build_osv_mini_benchmark.py check --dir data/osv_mini_benchmark
python scripts/evaluate_osv_mini_benchmark.py --check
# rebuild from downloaded snapshots
python scripts/build_osv_mini_benchmark.py build --snapshot-dir <dir> --out-dir data/osv_mini_benchmark
```
