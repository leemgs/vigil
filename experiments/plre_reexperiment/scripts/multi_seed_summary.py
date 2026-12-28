#!/usr/bin/env python3
"""Per-seed and across-seed summary of the controlled re-run (offline).

``compute_metrics.py`` reports point estimates for one seed and the F1 mean and
standard deviation over every seed it finds.  This script prints the same
quantities per seed side by side, so that the across-seed spread reported in the
paper can be read condition by condition and re-derived from the published
predictions alone.  No API call is made and no threshold is chosen.

The spread is decoding variation only (temperature 0.2 with a different seed and
a different exemplar order).  It is not a confidence interval and does not
cover label, harness, or subset variation.

Stale citations are measured as in ``compute_metrics.py``: a citation is stale
when the cited ``doc_id`` has ``validity_status == "closed"`` in the pair file.

Usage:
  python scripts/multi_seed_summary.py \
      --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --seeds 0,1 \
      --out outputs/metrics_multiseed.txt
"""
from __future__ import annotations

import argparse
import glob
import json
import math
from pathlib import Path


def load_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def closed_ids_by_pair(data: list[dict]) -> dict[str, set[str]]:
    return {
        r["pair_id"]: {str(p.get("doc_id")) for p in r.get("passages", []) if p.get("validity_status") == "closed"}
        for r in data
    }


def annotate(rows: list[dict], closed: dict[str, set[str]]) -> list[dict]:
    out = []
    for r in rows:
        r = dict(r)
        ids = [str(i) for i in r.get("supporting_doc_ids") or []]
        cl = closed.get(r["pair_id"], set())
        r["n_cited"] = len(ids)
        r["n_stale_cited"] = sum(i in cl for i in ids)
        r["stale_pair"] = r["n_stale_cited"] > 0
        out.append(r)
    return out


def prf(rows: list[dict]) -> tuple[float, float, float]:
    tp = sum(r["gold"] == "YES" and r["pred"] == "YES" for r in rows)
    fp = sum(r["gold"] == "NO" and r["pred"] == "YES" for r in rows)
    fn = sum(r["gold"] == "YES" and r["pred"] == "NO" for r in rows)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return prec, rec, f1


def stale_rates(rows: list[dict]) -> tuple[float, float]:
    cites = sum(r["n_cited"] for r in rows)
    cite_rate = sum(r["n_stale_cited"] for r in rows) / cites if cites else 0.0
    pair_rate = sum(r["stale_pair"] for r in rows) / len(rows) if rows else 0.0
    return cite_rate, pair_rate


def mean_std(xs: list[float]) -> tuple[float, float]:
    if not xs:
        return 0.0, 0.0
    m = sum(xs) / len(xs)
    return m, math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True, help="Pair file with passage validity_status")
    ap.add_argument("--preds-dir", type=Path, default=Path("../outputs"))
    ap.add_argument("--seeds", default="0,1", help="Comma list of seeds to summarise")
    ap.add_argument("--reference", default="vigil_full", help="System that differences are taken against")
    ap.add_argument("--out", type=Path, default=None, help="Write the report here as well as to stdout")
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    closed = closed_ids_by_pair(load_jsonl(args.data))
    rows_by_seed: dict[int, dict[str, list[dict]]] = {}
    for seed in seeds:
        paths = sorted(glob.glob(str(args.preds_dir / f"preds_*_seed{seed}.jsonl")))
        if not paths:
            raise SystemExit(f"No prediction files for seed {seed} under {args.preds_dir}")
        rows_by_seed[seed] = {}
        for p in paths:
            for r in annotate(load_jsonl(Path(p)), closed):
                rows_by_seed[seed].setdefault(r["system"], []).append(r)

    systems = sorted({s for d in rows_by_seed.values() for s in d})
    for seed in seeds:
        missing = [s for s in systems if s not in rows_by_seed[seed]]
        if missing:
            raise SystemExit(f"seed {seed} is missing predictions for {missing}")
    ref = args.reference
    if ref not in systems:
        raise SystemExit(f"reference system {ref!r} not found (have {systems})")

    lines: list[str] = []
    lines.append(f"Primary controlled benchmark (100-pair prompt-matched set): {len(seeds)} seed(s) {seeds}")
    lines.append("Spread over seeds is decoding variation only (temperature, exemplar order); it is not a confidence interval.")
    lines.append("")
    header = f"{'system':15s} " + " ".join(f"{'F1@' + str(s):>8s}" for s in seeds) + f" {'F1 mean':>8s} {'std':>6s} {'dF1@' + str(seeds[0]):>9s}"
    lines.append(header)
    for s in systems:
        f1s = [prf(rows_by_seed[seed][s])[2] for seed in seeds]
        m, sd = mean_std(f1s)
        d0 = f1s[0] - prf(rows_by_seed[seeds[0]][ref])[2]
        cells = " ".join(f"{v:8.3f}" for v in f1s)
        lines.append(f"{s:15s} {cells} {m:8.3f} {sd:6.3f} {d0:+9.3f}")
    lines.append("")

    lines.append(f"{'system':15s} " + " ".join(f"{'P/R@' + str(s):>18s}" for s in seeds) + f" {'mean P':>7s} {'mean R':>7s}")
    for s in systems:
        prs = [prf(rows_by_seed[seed][s])[:2] for seed in seeds]
        cells = " ".join(f"{p:8.3f}/{r:8.3f}" for p, r in prs)
        mp, _ = mean_std([p for p, _ in prs])
        mr, _ = mean_std([r for _, r in prs])
        lines.append(f"{s:15s} {cells} {mp:7.3f} {mr:7.3f}")
    lines.append("")

    lines.append(f"{'system':15s} " + " ".join(f"{'stale(cite/pair)@' + str(s):>26s}" for s in seeds))
    for s in systems:
        cells = []
        for seed in seeds:
            cite, pair = stale_rates(rows_by_seed[seed][s])
            cells.append(f"{cite:11.3f}/{pair:11.3f}")
        lines.append(f"{s:15s} " + " ".join(f"{c:>26s}" for c in cells))
    lines.append("")

    lines.append(f"Paired difference against {ref} (same pairs, same seed):")
    for s in systems:
        if s == ref:
            continue
        ds = []
        for seed in seeds:
            a = {r["pair_id"]: r for r in rows_by_seed[seed][ref]}
            b = {r["pair_id"]: r for r in rows_by_seed[seed][s]}
            ids = sorted(set(a) & set(b))
            ds.append(prf([a[i] for i in ids])[2] - prf([b[i] for i in ids])[2])
        m, sd = mean_std(ds)
        lines.append(f"  {ref} minus {s:15s} " + " ".join(f"{d:+.3f}" for d in ds) + f"   mean {m:+.3f} (sd {sd:.3f})")

    text = "\n".join(lines) + "\n"
    print(text, end="")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)


if __name__ == "__main__":
    main()
