#!/usr/bin/env python3
"""Build and verify the public reproducibility mini-benchmark from OSV/GHSA advisories.

Scope and honesty notes
-----------------------
This is a *reproducibility-reinforcement* mini-benchmark in the software-security
domain, with **author-applied labels**.  It is not an independent human-expert
evaluation and it does not address label independence.

Source: GitHub Advisory Database (CC BY 4.0) as republished by OSV.dev in the
per-ecosystem snapshots ``https://osv-vulnerabilities.storage.googleapis.com/
<ecosystem>/all.zip`` (retrieved 2026-12-29, snapshot SHA-256 recorded).

What a pair is: an advisory (GHSA record), a package version, and a query date.
The gold label applies the *same validity-interval rule* as the paper's Eq. (3)
gate to the advisory record: an advisory is operative at ``t_q`` iff
``published <= t_q < withdrawn`` (with ``withdrawn = +inf`` when absent), and it
applies to the listed version iff the version is in the advisory's affected
version list.  A pair is YES iff both hold.

Strata (60 pairs, seed 20261229):
  * ``operative``      20 pairs, gold YES -- published <= t_q, not withdrawn,
                       version listed as affected;
  * ``withdrawn``      20 pairs, gold NO  -- withdrawn before t_q (the
                       "closed authority / stale distractor" analogue);
  * ``post_query``     10 pairs, gold NO  -- t_q is before the publication date
                       (removed by the date filter);
  * ``fixed_version``  10 pairs, gold NO  -- t_q inside the validity window but
                       the version is the advisory's fixed (patched) version,
                       which is not in the affected version list.

Usage
-----
Build (needs the downloaded per-ecosystem OSV zip snapshots)::

  python scripts/build_osv_mini_benchmark.py build \
      --snapshot-dir /path/to/osv_zips --out-dir data/osv_mini_benchmark \
      --seed 20261229 --retrieved-at 2026-12-29T06:12:00Z

Verify the committed freeze (offline, no zip needed)::

  python scripts/build_osv_mini_benchmark.py check --dir data/osv_mini_benchmark
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import zipfile
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "osv_mini_benchmark"
FROZEN_JSONL = "osv_advisory_mini_60.jsonl"
MANIFEST_JSON = "manifest.json"
SOURCE_MD = "SOURCE_AND_LICENSE.md"

ECOSYSTEMS = ("PyPI", "NuGet", "RubyGems")
SNAPSHOT_URL = "https://osv-vulnerabilities.storage.googleapis.com/{eco}/all.zip"
LICENSE_NAME = "CC BY 4.0 (GitHub Advisory Database)"
LICENSE_URL = "https://spdx.org/licenses/CC-BY-4.0.html"  # canonical CC BY 4.0 text; GitHub Advisory Database LICENSE.md declares this license
ATTRIBUTION = "GitHub Advisory Database (GitHub, Inc.), licensed CC BY 4.0; copied from the OSV.dev per-ecosystem snapshots."
RETRIEVED_AT = "2026-12-29T06:12:00Z"
SEED = 20261229
TODAY = date(2026, 12, 29)

STRATA_QUOTA = {
    "operative": 20,
    "withdrawn": 20,
    "post_query": 10,
    "fixed_version": 10,
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_dt(ts: str | None) -> datetime | None:
    if not ts:
        return None
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _advisory_record(v: dict, eco: str, snapshot_sha: str) -> dict | None:
    """Extract the fields used by the mini-benchmark from one OSV record."""
    if not str(v.get("id", "")).startswith("GHSA-"):
        return None
    aff = v.get("affected") or []
    if len(aff) != 1:
        return None
    a = aff[0]
    versions = a.get("versions") or []
    if not versions:
        return None
    record = {
        "advisory_id": v["id"],
        "ecosystem": eco,
        "package": (a.get("package") or {}).get("name"),
        "published": v.get("published"),
        "withdrawn": v.get("withdrawn"),
        "modified": v.get("modified"),
        "aliases": list(v.get("aliases") or []),
        "summary": (v.get("summary") or "").strip(),
        "severity": (v.get("database_specific") or {}).get("severity"),
        "affected_events": [],
        "affected_versions": list(versions),
        "first_patched_version": None,
        "source_url": f"https://osv.dev/vulnerability/{v['id']}",
        "source_snapshot": f"{eco}/all.zip",
        "source_snapshot_sha256": snapshot_sha,
    }
    for rng in a.get("ranges") or []:
        for ev in rng.get("events") or []:
            record["affected_events"].append(ev)
            if "fixed" in ev and record["first_patched_version"] is None:
                record["first_patched_version"] = ev["fixed"]
    return record


def load_snapshot(snapshot_dir: Path) -> dict[str, dict]:
    """Return {advisory_id: record}; one record per GHSA id (first ecosystem
    in ECOSYSTEMS order wins) from single-affected-entry records only."""
    advisories: dict[str, dict] = {}
    for eco in ECOSYSTEMS:
        zp = snapshot_dir / f"{eco}.zip"
        if not zp.exists():
            raise SystemExit(f"missing snapshot zip: {zp}")
        snap_sha = sha256_file(zp)
        with zipfile.ZipFile(zp) as z:
            for name in sorted(z.namelist()):
                if not name.endswith(".json"):
                    continue
                v = json.loads(z.read(name))
                rec = _advisory_record(v, eco, snap_sha)
                if rec is None:
                    continue
                if rec["advisory_id"] not in advisories:
                    rec["_retrieved_from_snapshot"] = True
                    advisories[rec["advisory_id"]] = rec
    return advisories


def _mid_version(versions: list[str]) -> str:
    return versions[len(versions) // 2]


def _iso(d: date) -> str:
    return d.isoformat()


def _label_basis(stratum: str) -> str:
    if stratum == "operative":
        return ("operative: published <= query_date; not withdrawn; version in the affected-version list "
                "(author-applied interval-gate rule)")
    if stratum == "withdrawn":
        return ("withdrawn: withdrawn date < query_date; version in the affected-version list "
                "(author-applied interval-gate rule)")
    if stratum == "post_query":
        return ("post_query: query_date < published date; version in the affected-version list "
                "(author-applied interval-gate rule)")
    if stratum == "fixed_version":
        return ("fixed_version: published <= query_date; not withdrawn; version is the first fixed "
                "(patched) version, not in the affected-version list (author-applied interval-gate rule)")
    raise ValueError(stratum)


def select_pairs(advisories: dict[str, dict], seed: int = SEED, today: date = TODAY) -> list[dict]:
    """Deterministically select the 60 pairs with a fixed random seed."""
    pools: dict[str, list[dict]] = {k: [] for k in STRATA_QUOTA}
    for aid in sorted(advisories):
        r = advisories[aid]
        pub = _parse_dt(r["published"])
        wd = _parse_dt(r["withdrawn"])
        if pub is None:
            continue
        pubd = pub.date()
        base = {
            "advisory_id": r["advisory_id"],
            "ecosystem": r["ecosystem"],
            "package": r["package"],
            "published": r["published"],
            "withdrawn": r["withdrawn"],
            "modified": r["modified"],
            "aliases": r["aliases"],
            "summary": r["summary"],
            "severity": r["severity"],
            "affected_events": r["affected_events"],
            "affected_versions_count": len(r["affected_versions"]),
            "first_patched_version": r["first_patched_version"],
            "source_url": r["source_url"],
            "source_snapshot": r["source_snapshot"],
            "source_snapshot_sha256": r["source_snapshot_sha256"],
            "version": _mid_version(r["affected_versions"]),
            "version_in_affected_list": True,
        }
        if wd is not None and wd.date() > pubd:
            tq = wd.date() + timedelta(days=30)
            if tq <= today:
                pools["withdrawn"].append({**base, "stratum": "withdrawn", "gold": "NO",
                                           "query_date": _iso(tq)})
        if wd is None:
            tq = pubd + timedelta(days=30)
            if tq <= today:
                pools["operative"].append({**base, "stratum": "operative", "gold": "YES",
                                           "query_date": _iso(tq)})
                fx = r["first_patched_version"]
                if fx and fx not in r["affected_versions"]:
                    pools["fixed_version"].append({**base, "stratum": "fixed_version", "gold": "NO",
                                                   "query_date": _iso(tq), "version": fx,
                                                   "version_in_affected_list": False})
            tq_post = pubd - timedelta(days=30)
            pools["post_query"].append({**base, "stratum": "post_query", "gold": "NO",
                                        "query_date": _iso(tq_post)})

    rng = random.Random(seed)
    used: set[str] = set()
    selected: list[dict] = []
    for stratum in ("operative", "withdrawn", "post_query", "fixed_version"):
        pool = sorted((r for r in pools[stratum] if r["advisory_id"] not in used),
                      key=lambda r: (r["advisory_id"], r["ecosystem"]))
        want = STRATA_QUOTA[stratum]
        if len(pool) < want:
            raise SystemExit(f"pool {stratum} too small: {len(pool)} < {want}")
        picks = rng.sample(pool, want)
        for r in picks:
            used.add(r["advisory_id"])
            selected.append(r)

    # Pair ids are assigned in stratum order; labels/basis are derived by rule.
    out = []
    for i, r in enumerate(selected, 1):
        rec = {"pair_id": f"OSV-V1-{i:03d}", **r}
        rec["label_basis"] = _label_basis(r["stratum"])
        rec["label_source"] = "author-applied deterministic rule from the frozen public advisory fields; not independent expert labels"
        rec["license"] = LICENSE_NAME
        rec["retrieved_at"] = RETRIEVED_AT
        out.append(rec)
    return out


def derive_gold(rec: dict) -> str:
    """Recompute the gold label of a frozen pair from its public fields."""
    pub = date.fromisoformat(rec["published"][:10])
    wd = date.fromisoformat(rec["withdrawn"][:10]) if rec.get("withdrawn") else None
    tq = date.fromisoformat(rec["query_date"])
    operative = pub <= tq and (wd is None or tq < wd)
    in_range = bool(rec["version_in_affected_list"])
    return "YES" if (operative and in_range) else "NO"


def write_freeze(pairs: list[dict], snapshot_dir: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    jl = out_dir / FROZEN_JSONL
    with jl.open("w", encoding="utf-8") as f:
        for r in pairs:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    snaps = {}
    for eco in ECOSYSTEMS:
        zp = snapshot_dir / f"{eco}.zip"
        snaps[f"{eco}/all.zip"] = {
            "url": SNAPSHOT_URL.format(eco=eco),
            "sha256": sha256_file(zp),
            "bytes": zp.stat().st_size,
        }
    manifest = {
        "benchmark": "VIGIL-OSV public reproducibility mini-benchmark (author labels; security-advisory domain)",
        "purpose": "reproducibility reinforcement only; not an independent human evaluation and not external validity for the legal domain",
        "license": LICENSE_NAME,
        "license_url": LICENSE_URL,
        "license_statement": "GitHub Advisory Database LICENSE.md declares Attribution 4.0 International (CC BY 4.0).",
        "attribution": ATTRIBUTION,
        "retrieved_at": RETRIEVED_AT,
        "selection_seed": SEED,
        "selection_rule": ("GHSA-authored OSV records with exactly one affected entry and a non-empty version list from the "
                           "PyPI, NuGet and RubyGems OSV snapshots; 20 operative YES / 20 withdrawn NO / 10 post-query NO / "
                           "10 fixed-version NO pairs sampled with random.seed(20261229); distinct advisory per pair; "
                           "query_date = published + 30d (operative, fixed_version), withdrawn + 30d (withdrawn), "
                           "published - 30d (post_query)."),
        "strata_quota": STRATA_QUOTA,
        "n_pairs": len(pairs),
        "gold_counts": dict(Counter(r["gold"] for r in pairs)),
        "stratum_counts": dict(Counter(r["stratum"] for r in pairs)),
        "ecosystem_counts": dict(Counter(r["ecosystem"] for r in pairs)),
        "snapshots": snaps,
        "frozen_jsonl": FROZEN_JSONL,
        "frozen_jsonl_sha256": sha256_file(jl),
        "frozen_jsonl_bytes": jl.stat().st_size,
        "label_source": "author-applied deterministic rule from the frozen public advisory fields; not independent expert labels",
        "withdrawn_reason_counts": dict(Counter(_withdrawn_reason(r) for r in pairs if r["stratum"] == "withdrawn")),
    }
    (out_dir / MANIFEST_JSON).write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / SOURCE_MD).write_text(_source_md(pairs, manifest), encoding="utf-8")


def _withdrawn_reason(r: dict) -> str:
    s = (r.get("summary") or "").lower()
    if s.startswith("duplicate advisory"):
        return "duplicate"
    if s.startswith("withdrawn advisory"):
        return "withdrawn"
    if "disputed" in s:
        return "disputed"
    return "other"


def _source_md(pairs: list[dict], manifest: dict) -> str:
    lines = [
        "# VIGIL-OSV public reproducibility mini-benchmark (author labels; security-advisory domain)",
        "",
        "This folder is a small, **fully public, fully reproducible** companion set built from the",
        "GitHub Advisory Database (republished by OSV.dev).  It is included only as **reproducibility",
        "reinforcement** for the paper's validity-interval rule.  It is NOT an independent human",
        "evaluation, NOT external validity for the legal domain, and its labels are author-applied",
        "(deterministic rule from public advisory metadata), not independent expert labels.",
        "",
        "## Source and license",
        "",
        f"- Source: GitHub Advisory Database, licensed **CC BY 4.0** (LICENSE.md of the advisory database; canonical license text {LICENSE_URL}).",
        f"- Attribution: {manifest['attribution']}",
        "- Snapshot URL pattern: `https://osv-vulnerabilities.storage.googleapis.com/<ecosystem>/all.zip`",
        f"- Retrieved: {manifest['retrieved_at']} (UTC).",
        "",
        "| Snapshot | SHA-256 | Bytes |",
        "|---|---|---:|",
    ]
    for name, info in manifest["snapshots"].items():
        lines.append(f"| `{name}` | `{info['sha256']}` | {info['bytes']:,} |")
    lines += [
        "",
        "## Pair definition",
        "",
        "Each JSONL row is one pair: an advisory (GHSA id), a package version and a query date.",
        "The gold label is the paper's validity-interval rule applied to the public advisory record:",
        "an advisory is operative at `t_q` iff `published <= t_q < withdrawn` (with `withdrawn = +inf`",
        "when absent), and it applies to the listed version iff that version is in the advisory's",
        "affected-version list.  A pair is `YES` iff both hold.",
        "",
        "| Stratum | n | gold | definition |",
        "|---|---:|---|---|",
        "| `operative` | 20 | YES | `published <= t_q`, not withdrawn, version listed as affected |",
        "| `withdrawn` | 20 | NO | withdrawn before `t_q` (the closed-authority / stale-distractor analogue) |",
        "| `post_query` | 10 | NO | `t_q` before the publication date (removed by a date filter) |",
        "| `fixed_version` | 10 | NO | `t_q` inside the validity window, version is the first fixed (patched) version |",
        "",
        f"Selection seed: {manifest['selection_seed']}.  Counts: {manifest['gold_counts']}.",
        "Per-pair provenance (advisory id, ecosystem, package, snapshot SHA-256, source URL,",
        "`retrieved_at`, `label_basis`) is carried in every JSONL row.",
        "",
        "## Files",
        "",
        f"- `{FROZEN_JSONL}` — the frozen 60 pairs (SHA-256 `{manifest['frozen_jsonl_sha256']}`).",
        f"- `{MANIFEST_JSON}` — snapshot hashes, selection rule and counts.",
        "- `osv_mini_benchmark_summary.json` — deterministic evaluation of the paper's gate criteria (from `scripts/evaluate_osv_mini_benchmark.py`).",
        "- `SOURCE_AND_LICENSE.md` — this file.",
        "",
        "## Rebuild / verify",
        "",
        "```bash",
        "# offline verification of the committed freeze",
        "python scripts/build_osv_mini_benchmark.py check --dir data/osv_mini_benchmark",
        "python scripts/evaluate_osv_mini_benchmark.py --check",
        "# rebuild from downloaded snapshots",
        "python scripts/build_osv_mini_benchmark.py build --snapshot-dir <dir> --out-dir data/osv_mini_benchmark",
        "```",
        "",
    ]
    return "\n".join(lines)


def check_freeze(data_dir: Path) -> dict:
    jl = data_dir / FROZEN_JSONL
    man = json.loads((data_dir / MANIFEST_JSON).read_text(encoding="utf-8"))
    rows = [json.loads(l) for l in jl.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(rows) == 60, len(rows)
    assert sha256_file(jl) == man["frozen_jsonl_sha256"]
    assert [r["pair_id"] for r in rows] == [f"OSV-V1-{i:03d}" for i in range(1, 61)]
    assert len({r["advisory_id"] for r in rows}) == 60
    assert Counter(r["stratum"] for r in rows) == Counter(STRATA_QUOTA)
    assert Counter(r["gold"] for r in rows) == Counter({"YES": 20, "NO": 40})
    assert man["gold_counts"] == {"YES": 20, "NO": 40}
    for r in rows:
        assert derive_gold(r) == r["gold"], r["pair_id"]
        pub = date.fromisoformat(r["published"][:10])
        wd = date.fromisoformat(r["withdrawn"][:10]) if r.get("withdrawn") else None
        tq = date.fromisoformat(r["query_date"])
        if r["stratum"] == "operative":
            assert tq == pub + timedelta(days=30) and wd is None and r["version_in_affected_list"]
        elif r["stratum"] == "withdrawn":
            assert wd is not None and tq == wd + timedelta(days=30) and r["version_in_affected_list"]
        elif r["stratum"] == "post_query":
            assert tq == pub - timedelta(days=30) and wd is None and r["version_in_affected_list"]
        elif r["stratum"] == "fixed_version":
            assert tq == pub + timedelta(days=30) and wd is None and not r["version_in_affected_list"]
            assert r["version"] == r["first_patched_version"]
        assert r["license"] == LICENSE_NAME
        assert r["retrieved_at"] == RETRIEVED_AT
        assert r["source_url"].endswith(r["advisory_id"])
    for name, info in man["snapshots"].items():
        eco = name.split("/")[0]
        assert eco in ECOSYSTEMS
        assert len(info["sha256"]) == 64
    return {"n_pairs": len(rows), "strata": dict(Counter(r["stratum"] for r in rows)),
            "gold": dict(Counter(r["gold"] for r in rows)),
            "ecosystems": dict(Counter(r["ecosystem"] for r in rows)),
            "sha256": man["frozen_jsonl_sha256"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--snapshot-dir", type=Path, required=True)
    b.add_argument("--out-dir", type=Path, default=DATA_DIR)
    b.add_argument("--seed", type=int, default=SEED)
    c = sub.add_parser("check")
    c.add_argument("--dir", type=Path, default=DATA_DIR)
    args = ap.parse_args()
    if args.cmd == "build":
        advisories = load_snapshot(args.snapshot_dir)
        pairs = select_pairs(advisories, seed=args.seed)
        write_freeze(pairs, args.snapshot_dir, args.out_dir)
        print(json.dumps(check_freeze(args.out_dir), ensure_ascii=False))
        return 0
    print(json.dumps(check_freeze(args.dir), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
