#!/usr/bin/env python3
"""Third-party blind annotation kit for the VIGIL 100-pair benchmark.

Provenance note: the committed completed file
``blind_annotation/blind_50_annotator_labeled.csv`` was filled by Claude (an
LLM) on 2026-12-20 from the blinded CSV alone as a model label-consistency
check, NOT by a human annotator; its score is not human inter-annotator
agreement. The kit itself is for independent human annotation (pending).

The kit has two subcommands:

  export   Build a reproducible 50-pair stratified blind annotation CSV and a
           private key JSON from ``data/plre_test_100.confirmed.jsonl``.
           The annotator CSV carries blinded IDs, the case text (product
           attribute + risk theory), the candidate precedents, and the validity
           question, with NO author label, proposal rationale, validity status,
           treatment note, archetype, dispute id, pair id, rank/score, or
           model prediction.  The private key maps each blinded ID back to the
           pair and its confirmed gold label for scoring.

  score    Once the annotator returns the filled CSV, compute Cohen's kappa,
           confusion matrix, per-archetype agreement, and dispute-level stats
           (dispute unanimity, majority agreement, dispute-cluster bootstrap
           CIs, and a dispute-level sign test).

Usage:
  python scripts/blind_annotation_kit.py export \
      --input data/plre_test_100.confirmed.jsonl \
      --out-dir blind_annotation --seed 20261220

  python scripts/blind_annotation_kit.py score \
      --annotations blind_annotation/blind_50_annotator_labeled.csv \
      --key blind_annotation/blind_50_key.json \
      --out-json blind_annotation/blind_50_score.json \
      --out-md blind_annotation/blind_50_score.md
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "plre_test_100.confirmed.jsonl"
DEFAULT_OUT_DIR = ROOT / "blind_annotation"
KIT_VERSION = "1.0"
DEFAULT_SEED = 20261220
DEFAULT_N_PAIRS = 50

VALIDITY_QUESTION = (
    "At query_date, considering the candidate precedents below that were legally "
    "operative at that date, does the product_attribute entail exposure to the "
    "risk_theory? A precedent that was reversed, vacated, overruled, or materially "
    "narrowed before query_date carries reduced or no operative force. Judge only "
    "from the case text given and general legal knowledge, and do not look up this "
    "repository or any author annotations. Answer YES or NO."
)

ANNOTATOR_COLUMNS = [
    "blinded_id",
    "query_date",
    "product_attribute",
    "risk_theory",
    "candidate_precedents",
    "validity_question",
    "annotator_label",
    "annotator_confidence",
    "annotator_rationale",
    "annotator_notes",
]

# Columns/fields that must never appear in the annotator CSV.
FORBIDDEN_HEADERS = {
    "pair_id", "dispute_id", "gold", "suggested_gold", "confirmed_gold",
    "proposal_rationale", "product_archetype", "archetype", "is_stale_distractor",
    "validity_status", "treatment_note", "rank", "score", "doc_id", "label_status",
    "year", "split", "pred", "prediction", "gpt4o_pred", "model_label",
}


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _seeded_rng(seed: int, *parts: Any) -> random.Random:
    payload = ":".join([str(seed)] + [str(p) for p in parts])
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _allocate_strata(counts: dict[tuple, int], n_per_archetype: int) -> dict[tuple, int]:
    """Proportional (largest-remainder) allocation per archetype.

    ``counts`` maps (archetype, gold, is_stale_distractor) -> available count
    for one archetype (passed separately by the caller).  The result sums to
    ``n_per_archetype`` and preserves the YES/NO ratio of the source as closely
    as integer quotas allow.
    """
    total = sum(counts.values())
    if total == 0:
        return {k: 0 for k in counts}
    quotas: dict[tuple, float] = {k: n_per_archetype * c / total for k, c in counts.items()}
    alloc = {k: int(math.floor(q)) for k, q in quotas.items()}
    remaining = n_per_archetype - sum(alloc.values())
    if remaining > 0:
        # Largest remainder first; on ties prefer stale-distractor strata so the
        # sample keeps the full set's 20% distractor share where rounding allows.
        order = sorted(
            quotas.keys(),
            key=lambda k: (-(quotas[k] - math.floor(quotas[k])), 0 if k[2] else 1, str(k)),
        )
        idx = 0
        while remaining > 0:
            k = order[idx % len(order)]
            if alloc[k] < counts[k]:
                alloc[k] += 1
                remaining -= 1
            idx += 1
            if idx > len(order) * (n_per_archetype + 1):
                break
    # never exceed availability
    for k in alloc:
        alloc[k] = min(alloc[k], counts[k])
    # repair under-allocation (if a capped stratum was hit) in deterministic order
    short = n_per_archetype - sum(alloc.values())
    if short > 0:
        for k in sorted(counts, key=lambda k: (-(counts[k] - alloc[k]), str(k))):
            take = min(short, counts[k] - alloc[k])
            alloc[k] += take
            short -= take
            if short == 0:
                break
    return alloc


def select_blind_pairs(
    rows: list[dict],
    n_pairs: int = DEFAULT_N_PAIRS,
    seed: int = DEFAULT_SEED,
) -> list[dict]:
    """Deterministically select a stratified subset of pairs.

    Strata: product_archetype x gold label x stale-distractor status.
    Allocation: proportional within each archetype so every archetype yields the
    same number of pairs (n_pairs / number of archetypes) and the YES/NO and
    distractor ratios follow the full set.
    """
    archetypes = sorted({str(r.get("product_archetype")) for r in rows})
    if not archetypes:
        return []
    if n_pairs % len(archetypes) != 0:
        raise ValueError(
            f"n_pairs={n_pairs} is not divisible by the number of archetypes ({len(archetypes)}); "
            "use an equal per-archetype quota for a balanced stratified sample"
        )
    per_arch = n_pairs // len(archetypes)
    selected: list[dict] = []

    for arch in archetypes:
        sub = [r for r in rows if str(r.get("product_archetype")) == arch]
        strata: dict[tuple, list[dict]] = defaultdict(list)
        for r in sub:
            key = (arch, str(r.get("gold")).upper(), bool(r.get("is_stale_distractor", False)))
            strata[key].append(r)
        counts = {k: len(v) for k, v in strata.items()}
        alloc = _allocate_strata(counts, per_arch)
        for key in sorted(strata, key=str):
            quota = alloc.get(key, 0)
            if quota <= 0:
                continue
            rng = _seeded_rng(seed, "select", *key)
            candidates = sorted(strata[key], key=lambda r: r["pair_id"])
            rng.shuffle(candidates)
            selected.extend(candidates[:quota])

    if len(selected) != n_pairs:
        raise RuntimeError(f"expected {n_pairs} selected pairs, got {len(selected)}")
    return selected


def _pasage_block(passages: list[dict], seed: int, pair_id: str) -> str:
    """Format candidate precedents without leaking validity/author metadata."""
    order = list(range(len(passages)))
    rng = _seeded_rng(seed, "passage-order", pair_id)
    rng.shuffle(order)
    blocks: list[str] = []
    for i, idx in enumerate(order, 1):
        p = passages[idx]
        case_name = str(p.get("case_name", "")).strip()
        court = str(p.get("court", "")).strip()
        docket = str(p.get("docket", "")).strip()
        date = str(p.get("decision_date", "")).strip()
        meta_parts = [x for x in (court, docket, f"decided {date}" if date else "") if x]
        meta = ", ".join(meta_parts)
        header = f"[P{i}] {case_name}" + (f" ({meta})" if meta else "")
        text = str(p.get("text", "")).replace("\r", " ").strip()
        blocks.append(f"{header}\n    {text}")
    return "\n".join(blocks)


def build_kit(
    rows: list[dict],
    n_pairs: int = DEFAULT_N_PAIRS,
    seed: int = DEFAULT_SEED,
    source_sha256: str | None = None,
) -> tuple[list[dict], dict]:
    """Return (annotator_rows, key_dict) for the blind kit."""
    selected = select_blind_pairs(rows, n_pairs=n_pairs, seed=seed)
    # Shuffle the selected pairs so blinded IDs carry no stratum order.
    rng = _seeded_rng(seed, "blinded-id-order")
    selected = sorted(selected, key=lambda r: r["pair_id"])
    rng.shuffle(selected)

    annotator_rows: list[dict] = []
    key_items: dict[str, dict] = {}
    for i, r in enumerate(selected, 1):
        blinded_id = f"VGL-{i:03d}"
        gold = str(r.get("gold", r.get("confirmed_gold", ""))).upper()
        if gold not in {"YES", "NO"}:
            raise ValueError(f"pair {r.get('pair_id')} has invalid gold label {gold!r}")
        annotations = {
            "blinded_id": blinded_id,
            "query_date": str(r.get("query_date", "")),
            "product_attribute": str(r.get("product_attribute", "")),
            "risk_theory": str(r.get("risk_theory", "")),
            "candidate_precedents": _pasage_block(r.get("passages", []), seed, str(r["pair_id"])),
            "validity_question": VALIDITY_QUESTION,
            "annotator_label": "",
            "annotator_confidence": "",
            "annotator_rationale": "",
            "annotator_notes": "",
        }
        annotator_rows.append(annotations)
        key_items[blinded_id] = {
            "pair_id": str(r["pair_id"]),
            "dispute_id": str(r.get("dispute_id", "")),
            "product_archetype": str(r.get("product_archetype", "")),
            "gold": gold,
            "is_stale_distractor": bool(r.get("is_stale_distractor", False)),
            "n_passages": len(r.get("passages", [])),
        }

    key = {
        "kit_version": KIT_VERSION,
        "seed": seed,
        "n_pairs": len(annotator_rows),
        "source_file": "experiments/plre_reexperiment/data/plre_test_100.confirmed.jsonl",
        "source_sha256": source_sha256,
        "design": (
            "Stratified by product_archetype (equal quota per archetype) x gold label "
            "(YES/NO) x stale-distractor status, proportional within each archetype; "
            "blinded IDs and passage order are shuffled with the fixed seed. "
            "The annotator CSV contains no gold label, rationale, validity status, "
            "treatment note, archetype, dispute id, pair id, rank/score, or model prediction."
        ),
        "label_distribution": dict(Counter(v["gold"] for v in key_items.values())),
        "archetype_counts": dict(Counter(v["product_archetype"] for v in key_items.values())),
        "distractor_count": sum(1 for v in key_items.values() if v["is_stale_distractor"]),
        "n_disputes": len({v["dispute_id"] for v in key_items.values()}),
        "mapping": key_items,
        "annotator_csv_sha256": None,
    }
    return annotator_rows, key


def write_kit(
    rows: list[dict],
    out_dir: Path,
    n_pairs: int = DEFAULT_N_PAIRS,
    seed: int = DEFAULT_SEED,
    source_path: Path | None = None,
    annotator_name: str = "blind_50_annotator.csv",
    key_name: str = "blind_50_key.json",
) -> tuple[Path, Path, dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    source_sha = _sha256(source_path) if source_path and source_path.exists() else None
    annotator_rows, key = build_kit(rows, n_pairs=n_pairs, seed=seed, source_sha256=source_sha)
    csv_path = out_dir / annotator_name
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=ANNOTATOR_COLUMNS, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(annotator_rows)
    key["annotator_csv_sha256"] = _sha256(csv_path)
    key["annotator_csv"] = annotator_name
    key_path = out_dir / key_name
    key_path.write_text(json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return csv_path, key_path, key


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------

def _norm_label(value: Any) -> str:
    v = str(value or "").strip().upper()
    if v in {"YES", "Y", "TRUE", "1", "ENTAILED", "SUPPORTS"}:
        return "YES"
    if v in {"NO", "N", "FALSE", "0", "NOT ENTAILED", "DOES NOT SUPPORT"}:
        return "NO"
    return ""


def _kappa_from_counts(tp: int, fp: int, fn: int, tn: int) -> tuple[float, float, float]:
    """Return (observed agreement, expected agreement, Cohen's kappa)."""
    n = tp + fp + fn + tn
    if n == 0:
        return 0.0, 0.0, 0.0
    po = (tp + tn) / n
    p_yes_a = (tp + fn) / n  # gold YES
    p_yes_b = (tp + fp) / n  # annotator YES
    pe = p_yes_a * p_yes_b + (1 - p_yes_a) * (1 - p_yes_b)
    if pe >= 1.0:
        kappa = 1.0 if po >= 1.0 else 0.0
    else:
        kappa = (po - pe) / (1 - pe)
    return po, pe, kappa


def _confusion(golds: list[str], labels: list[str]) -> tuple[int, int, int, int]:
    tp = sum(g == "YES" and p == "YES" for g, p in zip(golds, labels))
    fp = sum(g == "NO" and p == "YES" for g, p in zip(golds, labels))
    fn = sum(g == "YES" and p == "NO" for g, p in zip(golds, labels))
    tn = sum(g == "NO" and p == "NO" for g, p in zip(golds, labels))
    return tp, fp, fn, tn


def cohen_kappa(golds: list[str], labels: list[str]) -> float:
    return _kappa_from_counts(*_confusion(golds, labels))[2]


def _percentile(xs: list[float], q: float) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    pos = (len(s) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return s[lo]
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def _bootstrap_ci(
    golds: list[str],
    labels: list[str],
    groups: list[str] | None = None,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict[str, tuple[float, float]]:
    """Percentile bootstrap CI for accuracy and kappa.

    With ``groups`` (dispute ids) the resampling unit is the cluster, not the
    pair, so within-dispute dependence is respected.
    """
    rng = random.Random(seed)
    n = len(golds)
    accs: list[float] = []
    kappas: list[float] = []
    if n == 0:
        return {"accuracy": (0.0, 0.0), "kappa": (0.0, 0.0)}
    if groups is None:
        indices = list(range(n))
        for _ in range(n_boot):
            draw = [rng.choice(indices) for _ in range(n)]
            g = [golds[i] for i in draw]
            p = [labels[i] for i in draw]
            tp, fp, fn, tn = _confusion(g, p)
            accs.append((tp + tn) / n)
            kappas.append(_kappa_from_counts(tp, fp, fn, tn)[2])
    else:
        by_group: dict[str, list[int]] = defaultdict(list)
        for i, g in enumerate(groups):
            by_group[g].append(i)
        keys = sorted(by_group)
        for _ in range(n_boot):
            draw_keys = [rng.choice(keys) for _ in range(len(keys))]
            g: list[str] = []
            p: list[str] = []
            for k in draw_keys:
                for i in by_group[k]:
                    g.append(golds[i])
                    p.append(labels[i])
            tp, fp, fn, tn = _confusion(g, p)
            total = len(g)
            accs.append((tp + tn) / total if total else 0.0)
            kappas.append(_kappa_from_counts(tp, fp, fn, tn)[2])
    return {
        "accuracy": (_percentile(accs, 0.025), _percentile(accs, 0.975)),
        "kappa": (_percentile(kappas, 0.025), _percentile(kappas, 0.975)),
    }


def _sign_test(two_sided_counts: tuple[int, int]) -> float:
    """Two-sided exact binomial sign test (p=0.5) for (a, b) discordant units."""
    a, b = two_sided_counts
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def score_annotations(
    annotation_rows: list[dict],
    key: dict,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict:
    """Score labeled annotation rows against the private key."""
    mapping = key.get("mapping", {})
    joined: list[dict] = []
    skipped = 0
    invalid = 0
    unknown_ids: list[str] = []
    seen_ids: set[str] = set()
    duplicate_ids = 0
    for row in annotation_rows:
        bid = str(row.get("blinded_id", "")).strip()
        if not bid:
            invalid += 1
            continue
        if bid in seen_ids:
            duplicate_ids += 1
            continue
        seen_ids.add(bid)
        meta = mapping.get(bid)
        if meta is None:
            unknown_ids.append(bid)
            continue
        label = _norm_label(row.get("annotator_label", row.get("your_answer_yes_no", "")))
        if not label:
            skipped += 1
            continue
        joined.append({
            "blinded_id": bid,
            "gold": str(meta["gold"]).upper(),
            "label": label,
            "dispute_id": str(meta.get("dispute_id", "")),
            "product_archetype": str(meta.get("product_archetype", "")),
            "is_stale_distractor": bool(meta.get("is_stale_distractor", False)),
            "confidence": str(row.get("annotator_confidence", "") or "").strip(),
            "rationale": str(row.get("annotator_rationale", "") or "").strip(),
        })
    missing_ids = sorted(set(mapping) - seen_ids)

    golds = [r["gold"] for r in joined]
    labels = [r["label"] for r in joined]
    groups = [r["dispute_id"] for r in joined]
    tp, fp, fn, tn = _confusion(golds, labels)
    po, pe, kappa = _kappa_from_counts(tp, fp, fn, tn)
    n = len(joined)
    accuracy = (tp + tn) / n if n else 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    pair_ci = _bootstrap_ci(golds, labels, groups=None, n_boot=n_boot, seed=seed)
    dispute_ci = _bootstrap_ci(golds, labels, groups=groups, n_boot=n_boot, seed=seed + 1)

    # per-archetype breakdown
    by_arch: dict[str, dict] = {}
    for arch in sorted({r["product_archetype"] for r in joined}):
        sub = [r for r in joined if r["product_archetype"] == arch]
        g = [r["gold"] for r in sub]
        p = [r["label"] for r in sub]
        a_tp, a_fp, a_fn, a_tn = _confusion(g, p)
        a_po, _, a_kappa = _kappa_from_counts(a_tp, a_fp, a_fn, a_tn)
        by_arch[arch] = {
            "n": len(sub),
            "accuracy": a_po,
            "kappa": a_kappa,
            "confusion": {"TP": a_tp, "FP": a_fp, "FN": a_fn, "TN": a_tn},
        }

    # dispute-level statistics
    by_dispute: dict[str, list[dict]] = defaultdict(list)
    for r in joined:
        by_dispute[r["dispute_id"]].append(r)
    dispute_stats: list[dict] = []
    for did in sorted(by_dispute):
        sub = by_dispute[did]
        correct = sum(r["gold"] == r["label"] for r in sub)
        acc = correct / len(sub)
        gold_yes = sum(r["gold"] == "YES" for r in sub)
        label_yes = sum(r["label"] == "YES" for r in sub)
        gold_major = "YES" if gold_yes * 2 > len(sub) else ("NO" if gold_yes * 2 < len(sub) else "TIE")
        label_major = "YES" if label_yes * 2 > len(sub) else ("NO" if label_yes * 2 < len(sub) else "TIE")
        dispute_stats.append({
            "dispute_id": did,
            "n_pairs": len(sub),
            "correct": correct,
            "accuracy": acc,
            "all_correct": correct == len(sub),
            "gold_majority": gold_major,
            "annotator_majority": label_major,
            "majority_matches": gold_major == label_major,
            "correct_minus_wrong": correct - (len(sub) - correct),
        })
    n_disputes = len(dispute_stats)
    mean_acc = sum(d["accuracy"] for d in dispute_stats) / n_disputes if n_disputes else 0.0
    sd_acc = (
        math.sqrt(sum((d["accuracy"] - mean_acc) ** 2 for d in dispute_stats) / n_disputes)
        if n_disputes else 0.0
    )
    unanimous_correct = sum(d["all_correct"] for d in dispute_stats)
    majority_matches = sum(d["majority_matches"] for d in dispute_stats)
    disc_plus = sum(1 for d in dispute_stats if d["correct_minus_wrong"] > 0)
    disc_minus = sum(1 for d in dispute_stats if d["correct_minus_wrong"] < 0)
    tie_disputes = sum(1 for d in dispute_stats if d["correct_minus_wrong"] == 0)
    dispute_sign_p = _sign_test((disc_plus, disc_minus))

    return {
        "kit_version": key.get("kit_version"),
        "key_n_pairs": len(mapping),
        "n_scored": n,
        "n_skipped_blank_or_invalid_label": skipped,
        "n_invalid_rows": invalid,
        "duplicate_ids": duplicate_ids,
        "unknown_ids": unknown_ids,
        "missing_ids": missing_ids,
        "gold_distribution": dict(Counter(golds)),
        "annotator_distribution": dict(Counter(labels)),
        "confusion": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
        "accuracy": accuracy,
        "precision_yes": precision,
        "recall_yes": recall,
        "f1_yes": f1,
        "cohen_kappa": kappa,
        "observed_agreement": po,
        "expected_agreement": pe,
        "bootstrap_ci_pairs": {
            "accuracy_95ci": list(pair_ci["accuracy"]),
            "kappa_95ci": list(pair_ci["kappa"]),
            "n_boot": n_boot,
        },
        "dispute_level": {
            "n_disputes": n_disputes,
            "mean_pairs_per_dispute": (n / n_disputes) if n_disputes else 0.0,
            "dispute_accuracy_mean": mean_acc,
            "dispute_accuracy_sd": sd_acc,
            "disputes_all_correct": unanimous_correct,
            "disputes_majority_agreement": majority_matches,
            "disputes_discordant_correct_gt_wrong": disc_plus,
            "disputes_discordant_wrong_gt_correct": disc_minus,
            "disputes_tied": tie_disputes,
            "dispute_sign_test_p": dispute_sign_p,
            "cluster_bootstrap_ci_95": {
                "accuracy": list(dispute_ci["accuracy"]),
                "kappa": list(dispute_ci["kappa"]),
                "n_boot": n_boot,
            },
            "per_dispute": dispute_stats,
        },
        "per_archetype": by_arch,
    }


def score_to_markdown(result: dict) -> str:
    lines: list[str] = []
    lines.append("# VIGIL blind annotation score (50-pair kit)")
    lines.append("")
    lines.append(f"- Scored pairs: **{result['n_scored']} / {result['key_n_pairs']}** "
                 f"(skipped blank/invalid: {result['n_skipped_blank_or_invalid_label']}; "
                 f"missing: {len(result['missing_ids'])})")
    conf = result["confusion"]
    lines.append(f"- Confusion (rows gold, cols annotator): TP={conf['TP']}, FP={conf['FP']}, "
                 f"FN={conf['FN']}, TN={conf['TN']}")
    lines.append(f"- Accuracy: **{result['accuracy']:.3f}** "
                 f"(pair bootstrap 95% CI [{result['bootstrap_ci_pairs']['accuracy_95ci'][0]:.3f}, "
                 f"{result['bootstrap_ci_pairs']['accuracy_95ci'][1]:.3f}])")
    lines.append(f"- Cohen's kappa: **{result['cohen_kappa']:.3f}** "
                 f"(pair bootstrap 95% CI [{result['bootstrap_ci_pairs']['kappa_95ci'][0]:.3f}, "
                 f"{result['bootstrap_ci_pairs']['kappa_95ci'][1]:.3f}]; "
                 f"dispute-cluster bootstrap 95% CI "
                 f"[{result['dispute_level']['cluster_bootstrap_ci_95']['kappa'][0]:.3f}, "
                 f"{result['dispute_level']['cluster_bootstrap_ci_95']['kappa'][1]:.3f}])")
    lines.append(f"- YES-class P/R/F1: {result['precision_yes']:.3f} / "
                 f"{result['recall_yes']:.3f} / {result['f1_yes']:.3f}")
    lines.append(f"- Gold distribution: {result['gold_distribution']}; "
                 f"annotator distribution: {result['annotator_distribution']}")
    lines.append("")
    lines.append("## Dispute-level stats")
    dl = result["dispute_level"]
    lines.append(f"- Disputes represented: {dl['n_disputes']} "
                 f"(mean {dl['mean_pairs_per_dispute']:.2f} pairs per dispute)")
    lines.append(f"- Dispute accuracy mean ± std: {dl['dispute_accuracy_mean']:.3f} ± "
                 f"{dl['dispute_accuracy_sd']:.3f}")
    lines.append(f"- Disputes with all pairs correct: {dl['disputes_all_correct']} / {dl['n_disputes']}")
    lines.append(f"- Disputes whose majority label matches gold: "
                 f"{dl['disputes_majority_agreement']} / {dl['n_disputes']}")
    lines.append(f"- Dispute-level sign test (more-correct-than-wrong vs. more-wrong-than-correct "
                 f"disputes; exact two-sided binomial p): correct>wrong in "
                 f"{dl['disputes_discordant_correct_gt_wrong']}, "
                 f"wrong>correct in {dl['disputes_discordant_wrong_gt_correct']}, "
                 f"tied {dl['disputes_tied']} (p = {dl['dispute_sign_test_p']:.4g})")
    lines.append("")
    lines.append("## Per archetype")
    lines.append("| Archetype | n | Accuracy | Kappa | TP | FP | FN | TN |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for arch, v in result["per_archetype"].items():
        c = v["confusion"]
        lines.append(f"| {arch} | {v['n']} | {v['accuracy']:.3f} | {v['kappa']:.3f} | "
                     f"{c['TP']} | {c['FP']} | {c['FN']} | {c['TN']} |")
    lines.append("")
    return "\n".join(lines)


def _read_csv_rows(path: Path) -> list[dict]:
    csv.field_size_limit(10_000_000)
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def cmd_export(args: argparse.Namespace) -> int:
    rows = load_jsonl(args.input)
    csv_path, key_path, key = write_kit(
        rows,
        out_dir=args.out_dir,
        n_pairs=args.n_pairs,
        seed=args.seed,
        source_path=args.input,
        annotator_name=args.annotator_name,
        key_name=args.key_name,
    )
    print(f"Wrote annotator CSV: {csv_path} ({len(_read_csv_rows(csv_path))} rows)")
    print(f"Wrote private key:   {key_path}")
    print(f"Label distribution: {key['label_distribution']}; "
          f"archetypes: {key['archetype_counts']}; distractors: {key['distractor_count']}; "
          f"disputes: {key['n_disputes']}")
    print(f"Annotator CSV sha256: {key['annotator_csv_sha256']}")
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    key = json.loads(Path(args.key).read_text(encoding="utf-8"))
    rows = _read_csv_rows(Path(args.annotations))
    result = score_annotations(rows, key, n_boot=args.n_boot, seed=args.seed)
    md = score_to_markdown(result)
    print(md)
    if args.out_json:
        out = Path(args.out_json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.out_md:
        out = Path(args.out_md)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md + "\n", encoding="utf-8")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)

    ex = sub.add_parser("export", help="Build the blinded 50-pair CSV and private key")
    ex.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    ex.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ex.add_argument("--n-pairs", type=int, default=DEFAULT_N_PAIRS)
    ex.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ex.add_argument("--annotator-name", default="blind_50_annotator.csv")
    ex.add_argument("--key-name", default="blind_50_key.json")
    ex.set_defaults(func=cmd_export)

    sc = sub.add_parser("score", help="Compute Cohen's kappa and dispute-level stats from a labeled CSV")
    sc.add_argument("--annotations", type=Path, required=True)
    sc.add_argument("--key", type=Path, required=True)
    sc.add_argument("--out-json", type=Path, default=None)
    sc.add_argument("--out-md", type=Path, default=None)
    sc.add_argument("--n-boot", type=int, default=2000)
    sc.add_argument("--seed", type=int, default=0)
    sc.set_defaults(func=cmd_score)

    args = ap.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
