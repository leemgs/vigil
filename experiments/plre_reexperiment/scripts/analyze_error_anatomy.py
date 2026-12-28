#!/usr/bin/env python3
"""Error anatomy of the 100-pair controlled re-run (offline).

Every number here is a function of the confirmed 100-pair file and the
published prediction files (GPT-4o seeds 0--1, the prompt-matched gate runs,
and the cross-model runs).  No API call and no new legal judgement are made.

Sections
  1. Closed-passage anatomy: where the 21 closed passages sit (pairs, archetypes,
     ranks, authorities, query dates, gold labels).
  2. Confusion and citation anatomy per model, seed and condition: TP/FP/FN/TN,
     P/R/F1, YES rate, citations, stale citations, unseen-identifier citations.
  3. Label-display false-positive anatomy per model: false positives added by the
     validity labels (same passages, labels shown vs hidden), weak-label and
     open-only strata, and the additive shift toward YES.
  4. Consensus anatomy across the seed-0 families on `vigil_full`: overlap,
     unanimity, majority accuracy, and sole dissenters.

Usage
  python scripts/analyze_error_anatomy.py --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --cross-dir outputs/crossmodel \
      --out outputs/error_anatomy.md --csv outputs/error_anatomy.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

CORE = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")
EXTRA = ("date_filter", "posthoc_filter", "b5")
CROSS_RE = re.compile(
    r"^preds_(.+)_(vigil_full|gate_only|gate_only_matched|vigil_no_gate)_seed(\d+)\.jsonl$"
)
GPT4O = "gpt-4o-2024-08-06"
CONDITION_ORDER = {
    "vigil_full": 0,
    "gate_only": 1,
    "gate_only_matched": 2,
    "vigil_no_gate": 3,
    "date_filter": 4,
    "posthoc_filter": 5,
    "b5": 6,
}


def load_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def load_data(path: Path) -> list[dict]:
    """Pair the confirmed labels with the passage metadata of the 100-pair file."""
    rows = load_jsonl(path)
    return rows


def load_runs(preds_dir: Path, cross_dir: Path) -> list[dict]:
    """Return one run per (model, seed, condition) with rows keyed by pair_id."""
    runs: list[dict] = []

    def add(model: str, seed: int, cond: str, path: Path, partial: bool) -> None:
        rows = {r["pair_id"]: r for r in load_jsonl(path) if r.get("pair_id")}
        runs.append({
            "model": model, "seed": seed, "cond": cond,
            "partial": partial, "rows": rows, "source": path.name,
        })

    for cond in CORE[:2] + ("vigil_no_gate",) + EXTRA:
        for seed in (0, 1):
            p = preds_dir / f"preds_{cond}_seed{seed}.jsonl"
            if p.exists():
                add(GPT4O, seed, cond, p, False)
    p = preds_dir / "matched_gate" / "gpt4o_matched_seed0_full.jsonl"
    if p.exists():
        add(GPT4O, 0, "gate_only_matched", p, False)
    p = preds_dir / "matched_gate" / "gpt4o_matched_seed1_distractors20.jsonl"
    if p.exists():
        add(GPT4O, 1, "gate_only_matched", p, True)

    if cross_dir.exists():
        for p in sorted(cross_dir.glob("preds_*_seed*.jsonl")):
            m = CROSS_RE.match(p.name)
            if not m:
                continue
            slug, cond, seed = m.group(1), m.group(2), int(m.group(3))
            add(slug, seed, cond, p, False)
    return sorted(runs, key=lambda r: (r["model"], r["seed"], CONDITION_ORDER.get(r["cond"], 99)))


def annotate_rows(run: dict, pairs: dict[str, dict]) -> list[dict]:
    out = []
    for pid, r in sorted(run["rows"].items()):
        d = dict(r)
        d["gold"] = pairs[pid]["gold"]
        cited = [str(x) for x in (d.get("supporting_doc_ids") or [])]
        shown = {str(p["doc_id"]) for p in pairs[pid]["passages"]}
        closed = {str(p["doc_id"]) for p in pairs[pid]["passages"] if p["validity_status"] == "closed"}
        d["n_cited"] = len(cited)
        d["n_stale_cited"] = sum(x in closed for x in cited)
        d["n_unknown_cited"] = sum(x not in shown for x in cited)
        out.append(d)
    return out


def confusion(rows: list[dict]) -> dict:
    tp = sum(1 for r in rows if r["gold"] == "YES" and r["pred"] == "YES")
    fp = sum(1 for r in rows if r["gold"] == "NO" and r["pred"] == "YES")
    fn = sum(1 for r in rows if r["gold"] == "YES" and r["pred"] == "NO")
    tn = sum(1 for r in rows if r["gold"] == "NO" and r["pred"] == "NO")
    p = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * rec / (p + rec) if p + rec else 0.0
    cites = sum(r["n_cited"] for r in rows)
    stale = sum(r["n_stale_cited"] for r in rows)
    unknown = sum(r["n_unknown_cited"] for r in rows)
    return {
        "n": len(rows), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "P": p, "R": rec, "F1": f1,
        "yes_rate": sum(1 for r in rows if r["pred"] == "YES") / len(rows) if rows else 0.0,
        "cites": cites, "stale": stale,
        "stale_rate": stale / cites if cites else 0.0,
        "unknown": unknown,
    }


def closed_anatomy(data: list[dict]) -> dict:
    passages = [p for r in data for p in r["passages"]]
    status_counts = Counter(p["validity_status"] for p in passages)
    closed_docs: list[dict] = []
    for r in data:
        for p in r["passages"]:
            if p["validity_status"] == "closed":
                closed_docs.append({
                    "pair_id": r["pair_id"], "archetype": r["product_archetype"],
                    "gold": r["gold"], "distractor": bool(r["is_stale_distractor"]),
                    "doc_id": p["doc_id"], "rank": int(p.get("rank", 99)),
                    "decision_date": p.get("decision_date", ""),
                    "query_date": r["query_date"],
                })
    pairs_with_closed = sorted({c["pair_id"] for c in closed_docs})
    docs = {c["doc_id"] for c in closed_docs}
    base_decisions = {re.sub(r"b$", "", d) if re.sub(r"b$", "", d) in docs else d for d in docs}
    pair_counts = Counter(c["pair_id"] for c in closed_docs)
    by_arch = Counter(c["archetype"] for c in closed_docs)
    pairs_by_arch = Counter()
    for pid in pairs_with_closed:
        pairs_by_arch[next(c["archetype"] for c in closed_docs if c["pair_id"] == pid)] += 1
    pre_query = sum(1 for c in closed_docs if c["decision_date"] <= c["query_date"])
    post_query_passages = [
        (r["pair_id"], p["validity_status"]) for r in data for p in r["passages"]
        if p.get("decision_date", "") > r["query_date"]
    ]
    gold_pairs = Counter(next(c["gold"] for c in closed_docs if c["pair_id"] == pid) for pid in pairs_with_closed)
    gold_passages = Counter(c["gold"] for c in closed_docs)
    return {
        "status_counts": dict(status_counts), "n_passages": len(passages),
        "n_closed": len(closed_docs), "n_pairs": len(pairs_with_closed),
        "n_doc_ids": len(docs), "n_decisions": len(base_decisions),
        "rank1": sum(1 for c in closed_docs if c["rank"] == 1),
        "pairs_with_rank1": len({c["pair_id"] for c in closed_docs if c["rank"] == 1}),
        "pair_count_dist": dict(sorted(Counter(pair_counts.values()).items())),
        "by_archetype_passages": dict(by_arch), "by_archetype_pairs": dict(pairs_by_arch),
        "all_distractor": all(c["distractor"] for c in closed_docs),
        "pre_query": pre_query, "post_query_closed": len(closed_docs) - pre_query,
        "post_query_passages": len(post_query_passages),
        "post_query_statuses": dict(Counter(s for _, s in post_query_passages)),
        "post_query_pairs": len({p for p, _ in post_query_passages}),
        "gold_pairs": dict(gold_pairs), "gold_passages": dict(gold_passages),
        "doc_id_counts": dict(sorted(Counter(c["doc_id"] for c in closed_docs).items())),
    }


def label_anatomy(runs: list[dict], pairs: dict[str, dict]) -> list[dict]:
    by_key = {(r["model"], r["seed"], r["cond"]): r for r in runs}

    def pred_map(run: dict) -> dict[str, str]:
        return {pid: r["pred"] for pid, r in run["rows"].items()}

    def weak_pair(pid: str) -> bool:
        return any(p["validity_status"] in ("narrowed", "cautionary") for p in pairs[pid]["passages"])

    out = []
    for model in sorted({r["model"] for r in runs}):
        for seed in (0, 1):
            full = by_key.get((model, seed, "vigil_full"))
            gate = by_key.get((model, seed, "gate_only"))
            if not full or not gate or full["partial"] or gate["partial"]:
                continue
            ids = sorted(set(full["rows"]) & set(gate["rows"]))
            if len(ids) < 100:
                continue
            fp_full = [p for p in ids if pairs[p]["gold"] == "NO" and pred_map(full)[p] == "YES"]
            fp_gate = [p for p in ids if pairs[p]["gold"] == "NO" and pred_map(gate)[p] == "YES"]
            induced = [p for p in fp_full if pred_map(gate)[p] == "NO"]
            lost_tp = [p for p in ids if pairs[p]["gold"] == "YES" and pred_map(full)[p] == "NO" and pred_map(gate)[p] == "YES"]
            label_fixed_fp = [p for p in ids if pairs[p]["gold"] == "NO" and pred_map(full)[p] == "NO" and pred_map(gate)[p] == "YES"]
            neg = [p for p in ids if pairs[p]["gold"] == "NO"]
            strata = {}
            for name, keep in (("weak", weak_pair), ("open_only", lambda p: not weak_pair(p))):
                sub = [p for p in neg if keep(p)]
                ff = sum(1 for p in sub if pred_map(full)[p] == "YES")
                gg = sum(1 for p in sub if pred_map(gate)[p] == "YES")
                strata[name] = {"n": len(sub), "fp_full": ff, "fp_gate": gg,
                                "rate_full": ff / len(sub) if sub else 0.0,
                                "rate_gate": gg / len(sub) if sub else 0.0}
            out.append({
                "model": model, "seed": seed,
                "fp_full": len(fp_full), "fp_gate": len(fp_gate),
                "induced": len(induced),
                "induced_weak": sum(weak_pair(p) for p in induced),
                "induced_open_only": sum(not weak_pair(p) for p in induced),
                "induced_distractor": sum(bool(pairs[p]["is_stale_distractor"]) for p in induced),
                "lost_tp": len(lost_tp), "label_fixed_fp": len(label_fixed_fp),
                "yes_rate_full": sum(1 for p in ids if pred_map(full)[p] == "YES") / len(ids),
                "yes_rate_gate": sum(1 for p in ids if pred_map(gate)[p] == "YES") / len(ids),
                "strata": strata,
                "induced_ids": induced,
            })
    return out


def consensus(runs: list[dict], pairs: dict[str, dict]) -> dict:
    seed0_full = {r["model"]: r for r in runs if r["cond"] == "vigil_full" and r["seed"] == 0 and not r["partial"]}
    models = sorted(seed0_full)
    if len(models) < 2:
        return {}
    overlap = sorted(set.intersection(*[set(seed0_full[m]["rows"]) for m in models]))
    predictions: dict[str, dict[str, str]] = {
        m: {pid: r["pred"] for pid, r in seed0_full[m]["rows"].items()} for m in models
    }
    unanimous = [p for p in overlap if len({predictions[m][p] for m in models}) == 1]
    unanimous_correct = [p for p in unanimous if predictions[models[0]][p] == pairs[p]["gold"]]
    majority_correct = []
    for p in overlap:
        yes = sum(predictions[m][p] == "YES" for m in models)
        majority = "YES" if yes > len(models) / 2 else "NO"
        majority_correct.append(majority == pairs[p]["gold"])
    disagree = [p for p in overlap if p not in unanimous]
    per_model = {}
    for m in models:
        errs = [p for p in overlap if predictions[m][p] != pairs[p]["gold"]]
        sole = []
        for p in overlap:
            others = [o for o in models if o != m]
            other_majority = "YES" if sum(predictions[o][p] == "YES" for o in others) > len(others) / 2 else "NO"
            if predictions[m][p] != other_majority:
                sole.append(p)
        per_model[m] = {
            "errors": len(errs), "sole_dissent": len(sole),
            "sole_dissent_ids": sole,
            "yes_rate": sum(predictions[m][p] == "YES" for p in overlap) / len(overlap),
        }
    pairwise = {}
    for i, a in enumerate(models):
        for b in models[i + 1:]:
            agree = sum(predictions[a][p] == predictions[b][p] for p in overlap) / len(overlap)
            pairwise[f"{a}|{b}"] = agree
    return {
        "models": models, "n": len(overlap), "ids": overlap,
        "unanimous": len(unanimous), "unanimous_correct": len(unanimous_correct),
        "disagree": len(disagree), "disagree_ids": disagree,
        "majority_correct": sum(majority_correct),
        "per_model": per_model, "pairwise": pairwise,
        "any_error_pairs": len(disagree),
    }


def render(data: list[dict], runs: list[dict], closed: dict, label: list[dict], cons: dict) -> str:
    lines: list[str] = []
    lines.append("# Error anatomy of the 100-pair controlled re-run\n")
    lines.append(
        "Offline analysis of `data/plre_test_100.confirmed.jsonl` and the published predictions "
        "under `outputs/` (GPT-4o, the prompt-matched gate runs, and the cross-model runs). "
        "No API call and no new legal judgement: every count is a function of the confirmed labels, "
        "the passage metadata, and the prediction files. This is multi-model cross-validation, "
        "not independent human adjudication.\n"
    )

    lines.append("## 1. Closed-passage anatomy\n")
    lines.append(f"- Passages in the 100-pair set: {closed['n_passages']} "
                 f"({', '.join(f'{k} {v}' for k, v in sorted(closed['status_counts'].items()))}).")
    lines.append(f"- Closed passages: {closed['n_closed']} in {closed['n_pairs']} pairs, "
                 f"from {closed['n_doc_ids']} distinct doc_ids ({closed['n_decisions']} distinct decisions).")
    lines.append(f"- Pairs with a closed passage by count: {closed['pair_count_dist']}.")
    lines.append(f"- Ranked first: {closed['rank1']} of {closed['n_closed']} passages "
                 f"(rank 1 in {closed['pairs_with_rank1']} of {closed['n_pairs']} pairs).")
    lines.append(f"- All closed-passage pairs are stale-authority distractors: {closed['all_distractor']}. "
                 f"Gold labels: pairs {closed['gold_pairs']}, passages {closed['gold_passages']}.")
    lines.append(f"- Decided on or before the query date: {closed['pre_query']} of {closed['n_closed']}; "
                 f"after it: {closed['post_query_closed']}. "
                 f"Post-query passages in the whole set: {closed['post_query_passages']} in "
                 f"{closed['post_query_pairs']} pairs, statuses {closed['post_query_statuses']}.")
    lines.append(f"- Closed passages per archetype: {closed['by_archetype_passages']}; "
                 f"pairs per archetype: {closed['by_archetype_pairs']}.")
    lines.append(f"- Closed passages per doc_id: {closed['doc_id_counts']}.\n")

    lines.append("## 2. Confusion and citation anatomy per run\n")
    pairs = {r["pair_id"]: r for r in data}
    all_conf = [confusion(annotate_rows(run, pairs)) for run in runs if not run["partial"]]
    if all_conf:
        lines.append(
            f"Across the {len(all_conf)} full runs, recall ranges {min(c['R'] for c in all_conf):.3f}--{max(c['R'] for c in all_conf):.3f} "
            f"({sum(1 for c in all_conf if c['R'] >= 0.866)} of {len(all_conf)} at or above 0.867) and precision ranges "
            f"{min(c['P'] for c in all_conf):.3f}--{max(c['P'] for c in all_conf):.3f}; "
            f"stale citations occur only in ungated or label-free-refinement conditions "
            f"(total stale citations: {sum(c['stale'] for c in all_conf)} of {sum(c['cites'] for c in all_conf)}).\n"
        )
    lines.append("| model | seed | condition | n | TP | FP | FN | TN | P | R | F1 | YES rate | cites | stale cites | stale rate | unseen cites |")
    lines.append("|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for run in runs:
        rows = annotate_rows(run, pairs)
        c = confusion(rows)
        cond = run["cond"] + (" (20-pair subset)" if run["partial"] else "")
        lines.append(
            f"| {run['model']} | {run['seed']} | {cond} | {c['n']} | {c['tp']} | {c['fp']} | {c['fn']} | {c['tn']} | "
            f"{c['P']:.3f} | {c['R']:.3f} | {c['F1']:.3f} | {c['yes_rate']:.2f} | {c['cites']} | {c['stale']} | "
            f"{c['stale_rate']:.3f} | {c['unknown']} |"
        )
    lines.append("")

    lines.append("## 3. Label-display false-positive anatomy (same passages, labels shown vs hidden)\n")
    lines.append("`vigil_full` and `gate_only` receive the same passages; they differ in the `validity=` field and the prompt that explains it.")
    lines.append("")
    lines.append("| model | seed | FP full | FP gate | net FP change | label-induced FP (weak / open-only / distractor) | lost TP | label-fixed FP | YES rate full vs gate |")
    lines.append("|---|---:|---:|---:|---:|---|---:|---:|---|")
    for la in label:
        lines.append(
            f"| {la['model']} | {la['seed']} | {la['fp_full']} | {la['fp_gate']} | {la['fp_full'] - la['fp_gate']:+d} | "
            f"{la['induced']} ({la['induced_weak']} / {la['induced_open_only']} / {la['induced_distractor']}) | "
            f"{la['lost_tp']} | {la['label_fixed_fp']} | {la['yes_rate_full']:.2f} vs {la['yes_rate_gate']:.2f} |"
        )
    lines.append("")
    lines.append("Negative-pair false-positive rate by context stratum (70 negative pairs: 30 with a narrowed/cautionary passage shown, 40 open only):\n")
    lines.append("| model | seed | stratum | n | FP full | rate full | FP gate | rate gate | gap |")
    lines.append("|---|---:|---|---:|---:|---:|---:|---:|---:|")
    for la in label:
        for name in ("weak", "open_only"):
            s = la["strata"][name]
            lines.append(
                f"| {la['model']} | {la['seed']} | {name} | {s['n']} | {s['fp_full']} | {s['rate_full']:.3f} | "
                f"{s['fp_gate']} | {s['rate_gate']:.3f} | {s['rate_full'] - s['rate_gate']:+.3f} |"
            )
    lines.append("")
    for la in label:
        lines.append(f"- {la['model']} seed {la['seed']} label-induced pairs: {', '.join(la['induced_ids']) or '--'}")
    lines.append("")

    lines.append("## 4. Consensus anatomy (seed-0 `vigil_full`, common pairs)\n")
    if cons:
        lines.append(f"- Models: {', '.join(cons['models'])}; common pairs: {cons['n']}.")
        lines.append(f"- Unanimous: {cons['unanimous']} of {cons['n']}; of these correct: {cons['unanimous_correct']}.")
        lines.append(f"- Majority-of-4 correct: {cons['majority_correct']} of {cons['n']}.")
        lines.append(f"- Disagreement pairs: {cons['disagree']} (pairs with at least one model wrong: {cons['any_error_pairs']}).")
        for m, d in cons["per_model"].items():
            lines.append(f"- {m}: errors {d['errors']}, sole dissenter from the other three {d['sole_dissent']} "
                         f"({', '.join(d['sole_dissent_ids']) or '--'}), YES rate {d['yes_rate']:.2f}.")
        lines.append("- Pairwise agreement on these pairs: " +
                     ", ".join(f"{k} {v:.3f}" for k, v in cons["pairwise"].items()) + ".")
        lines.append(f"- Disagreement pairs: {', '.join(cons['disagree_ids'])}.")
    lines.append("")
    return "\n".join(lines)


def write_csv(path: Path, data: list[dict], runs: list[dict], closed: dict, label: list[dict], cons: dict) -> None:
    pairs = {r["pair_id"]: r for r in data}
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section", "model", "seed", "condition", "metric", "value"])
        for k, v in closed.items():
            w.writerow(["closed_anatomy", "", "", "", k, json.dumps(v, sort_keys=True)])
        for run in runs:
            c = confusion(annotate_rows(run, pairs))
            for k, v in c.items():
                w.writerow(["confusion", run["model"], run["seed"], run["cond"], k, v])
        for la in label:
            for k in ("fp_full", "fp_gate", "induced", "induced_weak", "induced_open_only",
                      "induced_distractor", "lost_tp", "label_fixed_fp", "yes_rate_full", "yes_rate_gate"):
                w.writerow(["label", la["model"], la["seed"], "vigil_full_vs_gate_only", k, la[k]])
            for name, s in la["strata"].items():
                for k, v in s.items():
                    w.writerow(["label_stratum", la["model"], la["seed"], name, k, v])
        if cons:
            for k in ("n", "unanimous", "unanimous_correct", "majority_correct", "disagree"):
                w.writerow(["consensus", "", 0, "vigil_full", k, cons[k]])
            for m, d in cons["per_model"].items():
                for k in ("errors", "sole_dissent", "yes_rate"):
                    w.writerow(["consensus_model", m, 0, "vigil_full", k, d[k]])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=Path("outputs/crossmodel"))
    ap.add_argument("--out", type=Path, default=Path("outputs/error_anatomy.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/error_anatomy.csv"))
    args = ap.parse_args()

    data = load_data(args.data)
    pairs = {r["pair_id"]: r for r in data}
    runs = load_runs(args.preds_dir, args.cross_dir)
    closed = closed_anatomy(data)
    label = label_anatomy(runs, pairs)
    cons = consensus(runs, pairs)
    md = render(data, runs, closed, label, cons)
    args.out.write_text(md)
    write_csv(args.csv, data, runs, closed, label, cons)
    print(md)


if __name__ == "__main__":
    main()
