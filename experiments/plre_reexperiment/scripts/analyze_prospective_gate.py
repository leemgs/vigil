#!/usr/bin/env python3
"""Pre-registered single-look analysis of VIGIL-SUPPORT-GATE-v1 on the prospective set.

Applies the frozen support gate (data/support_gate_frozen_rule.json,
rule SHA-256 4953d204...) offline to held-out model runs on
``data/prospective/plre_prospective_candidates.jsonl`` and computes the
endpoints pre-registered in VIGIL-SUPPORT-GATE-PROSPECTIVE-v1:

  * dispute-cluster bootstrap 95% CI of mean dF1 (gated - ungated) over runs
  * dispute-level sign-flip p with D informative disputes
  * gold-YES false-abstention rate (overall <= 2%; zero on the calibration split)
  * registry statuses frozen before scoring (freeze manifest checked)

The gate is one-directional (YES->NO) and is applied only when the prediction
is YES, the cited set is non-empty, every cited id is a released passage of
the pair, and none of the cited passages has validity_status == "open".

This script performs no model call and writes no prediction; it only reads
prediction files produced by run_openweight_eval.py (or another harness with
the same record schema).

Usage
  python scripts/analyze_prospective_gate.py \
      --data data/prospective/plre_prospective_candidates.jsonl \
      --preds-dir outputs/prospective/qwen2.5-7b-instruct-prospective \
      --systems vigil_full,gate_only,gate_only_matched,vigil_no_gate \
      --seeds 0 --out outputs/prospective_gate_summary.md
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from collections import defaultdict
from pathlib import Path


def status_map(pair: dict) -> dict[str, str]:
    return {str(p["doc_id"]): p["validity_status"] for p in pair["passages"]}


def apply_gate(pair: dict, row: dict) -> tuple[str, bool]:
    """Frozen VIGIL-SUPPORT-GATE-v1.  Returns (gated_pred, flipped)."""
    if str(row.get("pred", "")).upper() != "YES":
        return str(row.get("pred", "")).upper(), False
    cited = [str(d) for d in (row.get("supporting_doc_ids") or [])]
    if not cited:
        return "YES", False
    sm = status_map(pair)
    # rule: applies only if every cited id is one of the pair's released passages
    if any(d not in sm for d in cited):
        return "YES", False
    if any(sm[d] == "open" for d in cited):
        return "YES", False
    return "NO", True


def prf(pairs: list[tuple[dict, str]]) -> dict:
    tp = sum(1 for p, pred in pairs if p["gold"] == "YES" and pred == "YES")
    fp = sum(1 for p, pred in pairs if p["gold"] == "NO" and pred == "YES")
    fn = sum(1 for p, pred in pairs if p["gold"] == "YES" and pred == "NO")
    tn = sum(1 for p, pred in pairs if p["gold"] == "NO" and pred == "NO")
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "P": prec, "R": rec, "F1": f1}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.open(encoding="utf-8") if l.strip()]


def percentile(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    if not xs:
        return float("nan")
    i = min(len(xs) - 1, max(0, int(math.floor(q * (len(xs) - 1)))))
    return xs[i]


def signflip_p(contrib: list[int], n_mc: int = 20000, seed: int = 20261223,
               max_exact_d: int = 16) -> tuple[float, str]:
    """Two-sided sign-flip p for the dispute-level statistic."""
    contrib = [c for c in contrib if c != 0]
    d = len(contrib)
    if d == 0:
        return 1.0, "no_informative_disputes"
    obs = abs(sum(contrib))
    if d <= max_exact_d:
        total = 1 << d
        ge = 0
        for mask in range(total):
            s = 0
            for i, c in enumerate(contrib):
                s += -c if (mask >> i) & 1 else c
            if abs(s) >= obs:
                ge += 1
        return ge / total, f"exact({d})"
    rng = random.Random(seed)
    ge = 0
    for _ in range(n_mc):
        s = sum(-c if rng.random() < 0.5 else c for c in contrib)
        if abs(s) >= obs:
            ge += 1
    return (ge + 1) / (n_mc + 1), f"mc({d},{n_mc})"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path,
                    default=Path("data/prospective/plre_prospective_candidates.jsonl"))
    ap.add_argument("--preds-dir", type=Path, required=True)
    ap.add_argument("--systems", default="vigil_full,gate_only,gate_only_matched,vigil_no_gate")
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--n-boot", type=int, default=10000)
    ap.add_argument("--out", type=Path, default=None, help="Markdown summary path")
    ap.add_argument("--out-json", type=Path, default=None)
    ap.add_argument("--allow-mock", action="store_true",
                    help="accept records flagged mock (plumbing test only)")
    args = ap.parse_args()

    data = load_jsonl(args.data)
    pairs = {r["pair_id"]: r for r in data}
    systems = [s.strip() for s in args.systems.split(",") if s.strip()]
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]

    # Freeze check: manifest hashes must match the files currently on disk.
    man_path = args.data.parent / "prospective_freeze_manifest.json"
    freeze_ok = False
    if man_path.exists():
        man = json.loads(man_path.read_text(encoding="utf-8"))
        freeze_ok = all(
            hashlib.sha256((args.data.parent / f).read_bytes()).hexdigest() == h
            for f, h in man.get("files", {}).items()
        )

    runs = []
    mock_seen = False
    for system in systems:
        for seed in seeds:
            p = args.preds_dir / f"preds_{system}_seed{seed}.jsonl"
            if not p.exists():
                print(f"missing {p}")
                continue
            rows = {r["pair_id"]: r for r in load_jsonl(p) if r.get("pair_id") in pairs}
            if any(r.get("mock") for r in rows.values()):
                mock_seen = True
            runs.append((system, seed, p, rows))

    if not runs:
        print("no prediction files found")
        return 1
    if mock_seen and not args.allow_mock:
        print("refusing to report mock predictions as results (use --allow-mock for plumbing tests)")
        return 1

    run_rows = []
    pair_delta = defaultdict(list)          # pair_id -> list of d (correct change) per run
    pair_flip = []
    for system, seed, path, rows in runs:
        base, gated = [], []
        gold_yes_total = gold_yes_flip = gold_no_flip = 0
        cal_yes_total = cal_yes_flip = 0
        for pid, pair in pairs.items():
            if pid not in rows:
                continue
            row = rows[pid]
            base_pred = str(row.get("pred", "")).upper()
            gated_pred, flipped = apply_gate(pair, row)
            base.append((pair, base_pred))
            gated.append((pair, gated_pred))
            # change in correctness: +1 if gated is right where base was wrong, -1 reverse
            d = (int(gated_pred == pair["gold"]) - int(base_pred == pair["gold"]))
            pair_delta[pid].append(d)
            if flipped:
                pair_flip.append({"system": system, "seed": seed, "pair_id": pid,
                                  "gold": pair["gold"], "flipped": True,
                                  "calibration": pair.get("prospective_split") == "calibration"})
                if pair["gold"] == "YES":
                    gold_yes_flip += 1
                else:
                    gold_no_flip += 1
            if pair["gold"] == "YES":
                gold_yes_total += 1
                if pair.get("prospective_split") == "calibration":
                    cal_yes_total += 1
                    if flipped:
                        cal_yes_flip += 1
        b, g = prf(base), prf(gated)
        run_rows.append({
            "system": system, "seed": seed, "file": str(path), "n": len(base),
            "base": b, "gated": g, "dF1": g["F1"] - b["F1"],
            "n_flips": gold_yes_flip + gold_no_flip,
            "gold_yes_flips": gold_yes_flip, "gold_no_flips": gold_no_flip,
            "gold_yes": gold_yes_total,
            "gold_yes_false_abstention_rate": (gold_yes_flip / gold_yes_total) if gold_yes_total else 0.0,
            "calibration_gold_yes_flips": cal_yes_flip,
            "calibration_gold_yes": cal_yes_total,
        })

    n_runs = len(run_rows)
    mean_dF1 = sum(r["dF1"] for r in run_rows) / n_runs
    total_yes = sum(r["gold_yes"] for r in run_rows)
    total_yes_flip = sum(r["gold_yes_flips"] for r in run_rows)
    gy_far = total_yes_flip / total_yes if total_yes else 0.0
    cal_yes_flips = sum(r["calibration_gold_yes_flips"] for r in run_rows)

    # dispute-level contributions: sum of per-pair d over runs
    disputes = sorted({p["dispute_id"] for p in pairs.values()})
    dispute_d = {d: sum(sum(pair_delta[pid]) for pid, p in pairs.items() if p["dispute_id"] == d)
                 for d in disputes}
    informative = [d for d in disputes if dispute_d[d] != 0]
    p_sign, p_method = signflip_p([dispute_d[d] for d in informative])

    # dispute-cluster bootstrap of mean dF1 (resample disputes with replacement;
    # all pairs of a dispute enter together and the statistic is pair-weighted)
    rng = random.Random(20261223)
    dispute_sum = {}
    dispute_n = {}
    for d in disputes:
        vals = []
        for pid, p in pairs.items():
            if p["dispute_id"] == d:
                vals.extend(pair_delta[pid])
        # mean dF1 over runs for each pair in the dispute, summed over pairs
        n_pairs_d = len([pid for pid in pairs if pairs[pid]["dispute_id"] == d])
        dispute_sum[d] = sum(vals) / n_runs
        dispute_n[d] = n_pairs_d
    boots = []
    for _ in range(args.n_boot):
        sample = [rng.choice(disputes) for _ in disputes]
        num = sum(dispute_sum[d] for d in sample)
        den = sum(dispute_n[d] for d in sample)
        boots.append(num / den if den else 0.0)
    ci_lo, ci_hi = percentile(boots, 0.025), percentile(boots, 0.975)

    accepted = (ci_lo > 0 and p_sign < 0.05 and len(informative) >= 8
                and gy_far <= 0.02 and cal_yes_flips == 0 and freeze_ok)

    summary = {
        "protocol_id": "VIGIL-SUPPORT-GATE-PROSPECTIVE-v1",
        "rule_id": "VIGIL-SUPPORT-GATE-v1",
        "freeze_verified": freeze_ok,
        "mock_input": mock_seen,
        "n_runs": n_runs,
        "pairs": len(pairs), "disputes": len(disputes),
        "runs": run_rows,
        "mean_dF1": mean_dF1,
        "dispute_cluster_bootstrap_95ci": [ci_lo, ci_hi],
        "dispute_signflip_p": p_sign, "signflip_method": p_method,
        "informative_disputes": len(informative),
        "dispute_d": dispute_d,
        "gold_yes_total": total_yes,
        "gold_yes_flips": total_yes_flip,
        "gold_yes_false_abstention_rate": gy_far,
        "calibration_gold_yes_flips": cal_yes_flips,
        "acceptance_met": bool(accepted),
        "acceptance_criteria": {
            "cluster_ci_lower_gt_0": ci_lo > 0,
            "signflip_p_lt_0.05_with_D_ge_8": (p_sign < 0.05 and len(informative) >= 8),
            "gold_yes_false_abstention_le_2pct": gy_far <= 0.02,
            "calibration_split_zero_gold_yes_false_abstention": cal_yes_flips == 0,
            "registry_statuses_frozen_before_scoring": freeze_ok,
        },
        "flips": [f for f in pair_flip if f["flipped"]],
    }
    if args.out_json:
        args.out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    lines = [
        "# Prospective single-look support-gate analysis (VIGIL-SUPPORT-GATE-PROSPECTIVE-v1)",
        "",
        f"- Freeze verified: {freeze_ok} | runs: {n_runs} | pairs: {len(pairs)} | disputes: {len(disputes)}",
        f"- Mean dF1 (gated - ungated): {mean_dF1:+.4f}",
        f"- Dispute-cluster bootstrap 95% CI: [{ci_lo:+.4f}, {ci_hi:+.4f}] (n_boot={args.n_boot})",
        f"- Dispute sign-flip p: {p_sign:.4g} ({p_method}); informative disputes D={len(informative)}",
        f"- Gold-YES false abstention: {total_yes_flip}/{total_yes} = {gy_far:.2%}; calibration gold-YES flips: {cal_yes_flips}",
        f"- Acceptance criteria met: {accepted}",
        "",
        "| system | seed | n | F1 base | F1 gated | dF1 | flips | gold-YES flips | gold-YES FA rate |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in run_rows:
        lines.append(
            f"| {r['system']} | {r['seed']} | {r['n']} | {r['base']['F1']:.4f} | {r['gated']['F1']:.4f} | "
            f"{r['dF1']:+.4f} | {r['n_flips']} | {r['gold_yes_flips']} | {r['gold_yes_false_abstention_rate']:.2%} |"
        )
    lines += ["", "## Acceptance criteria", ""]
    for k, v in summary["acceptance_criteria"].items():
        lines.append(f"- {k}: {v}")
    md = "\n".join(lines) + "\n"
    if args.out:
        args.out.write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
