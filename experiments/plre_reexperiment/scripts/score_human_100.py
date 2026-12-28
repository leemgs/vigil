#!/usr/bin/env python3
"""Score the returned 100-pair non-author annotation (VGL-001 .. VGL-100).

This script scores the single returned response sheet for the frozen 100-pair
blind packet (``human_eval_packet_100/``) against the confirmed gold labels of
the primary benchmark, and compares the annotator with the stored GPT-4o model
conditions on the same 100 pairs.

Inputs (all inputs are read as they are; no answer is edited, imputed or dropped)

  --annotations   returned response CSV (columns: blinded_id, annotator_label,
                  annotator_confidence, annotator_rationale, annotator_notes);
                  default ``human_eval_packet_100/returns/
                  human_100_annotator_responses.csv`` (byte-identical to the
                  file received on 2026-12-28).
  --confirmed     ``data/plre_test_100.confirmed.jsonl`` (committed).
  --key           optional private key JSON (e.g. ``blind_100_key.json``).  When
                  omitted, the key mapping is regenerated deterministically from
                  the committed confirmed file with
                  ``blind_annotation_kit.build_kit(n_pairs=100, seed=20261222)``
                  -- the same deterministic export that produced the frozen
                  packet.  The key file itself is never committed or shipped.
  --outputs-dir   ``outputs/`` with the stored GPT-4o predictions (optional: in
                  a bare clone the model comparison is reported as skipped).
  --model-predictions  optional CSV in the layout of
                  ``model_predictions_key.csv`` (blinded_id, pair_id, gold,
                  s0_vigil_full, s0_gate_only, s0_gate_only_matched, s0_no_gate,
                  s1_vigil_full, s1_gate_only, s1_no_gate).  When supplied and
                  the stored predictions are also present, the two sources must
                  agree on every one of the 100 pairs (checked).

Outputs

  --out-json  full score report (JSON)
  --out-csv   flat summary (one row per scope/subset/condition)
  --out-md    human-readable summary (Markdown/tables)

Statistics reported

  * confusion matrix (rows gold, columns annotator), accuracy with Wilson 95%
    CI and pair-bootstrap 95% CI, Cohen's kappa with pair-bootstrap and
    dispute-cluster bootstrap 95% CIs, YES-class P/R/F1;
  * confidence strata (High / Medium / Low): n, correct, accuracy, Wilson CI,
    confusion, kappa;
  * per-archetype and stale-distractor / non-distractor agreement;
  * dispute-level statistics (27 dispute clusters): dispute accuracy mean +- sd,
    all-correct disputes, majority match, exact two-sided sign test;
  * rationale/notes summary: notes filled, rationale length (min / median / max),
    and the count of Medium-confidence rules-of-thumb wordings
    ("tends ..." / "typically ...");
  * model comparison on the same 100 pairs (GPT-4o seeds 0-1: VIGIL Full,
    gate only, gate only matched [seed 0], no gate): accuracy vs. gold, kappa
    vs. gold, confusion, P/R/F1, agreement and kappa vs. the annotator, and an
    exact two-sided McNemar test of correctness vs. gold (human-only-correct vs.
    model-only-correct discordant pairs).

``--check`` exits non-zero unless the scored file reproduces the registered
headline figures of the returned sheet (71/100; TP 15, FP 14, FN 15, TN 56;
kappa 0.3029; High 23/24; Medium 48/76; 0 notes).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SCRIPTS = HERE / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import blind_annotation_kit as bak  # noqa: E402
import human_eval_protocol as hep  # noqa: E402

N_PAIRS = 100
SEED = 20261222
DEFAULT_ANNOTATIONS = HERE / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv"
DEFAULT_CONFIRMED = HERE / "data" / "plre_test_100.confirmed.jsonl"
DEFAULT_OUTPUTS = HERE / "outputs"

# Stored GPT-4o conditions on the same 100 pairs.  ``file`` is relative to
# outputs/; matched removal is kept in outputs/matched_gate/ so that the
# single-model scripts that glob outputs/preds_*.jsonl never mix it in.
MODEL_CONDITIONS = [
    ("vigil_full", 0, "preds_vigil_full_seed0.jsonl"),
    ("gate_only", 0, "preds_gate_only_seed0.jsonl"),
    ("gate_only_matched", 0, "matched_gate/gpt4o_matched_seed0_full.jsonl"),
    ("no_gate", 0, "preds_vigil_no_gate_seed0.jsonl"),
    ("vigil_full", 1, "preds_vigil_full_seed1.jsonl"),
    ("gate_only", 1, "preds_gate_only_seed1.jsonl"),
    ("no_gate", 1, "preds_vigil_no_gate_seed1.jsonl"),
]

# Column names of the private model_predictions_key.csv layout.
MODEL_KEY_COLUMNS = [
    ("vigil_full", 0, "s0_vigil_full"),
    ("gate_only", 0, "s0_gate_only"),
    ("gate_only_matched", 0, "s0_gate_only_matched"),
    ("no_gate", 0, "s0_no_gate"),
    ("vigil_full", 1, "s1_vigil_full"),
    ("gate_only", 1, "s1_gate_only"),
    ("no_gate", 1, "s1_no_gate"),
]

# Registered headline figures of the returned sheet (read when it was received
# on 2026-12-28; the raw file was not edited).  ``--check`` asserts them.
HEADLINE = {
    "n_scored": 100,
    "accuracy": 71 / 100,
    "confusion": {"TP": 15, "FP": 14, "FN": 15, "TN": 56},
    "cohen_kappa": 0.30288461538461536,
    "high_correct": 23,
    "high_n": 24,
    "medium_correct": 48,
    "medium_n": 76,
    "notes_filled": 0,
    "rationale_filled": 100,
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_csv_rows(path: Path) -> list[dict]:
    csv.field_size_limit(10_000_000)
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_key(confirmed_path: Path, key_path: Path | None) -> tuple[dict, str]:
    """Return (mapping, source) for VGL-xxx -> gold metadata.

    The key is regenerated deterministically from the committed confirmed file
    (seed 20261222, n=100) unless an explicit key JSON is supplied.
    """
    if key_path is not None:
        key = json.loads(key_path.read_text(encoding="utf-8"))
        mapping = key.get("mapping", {})
        source = f"key file: {key_path.name} (sha256 {_sha256(key_path)})"
    else:
        rows = bak.load_jsonl(confirmed_path)
        _, key = bak.build_kit(rows, n_pairs=N_PAIRS, seed=SEED,
                               source_sha256=_sha256(confirmed_path))
        mapping = key["mapping"]
        source = (f"regenerated deterministically from {confirmed_path.name} "
                  f"(blind_annotation_kit.build_kit n_pairs={N_PAIRS}, seed={SEED})")
    if len(mapping) != N_PAIRS:
        raise SystemExit(f"key has {len(mapping)} mappings, expected {N_PAIRS}")
    return mapping, source


def _norm_label(v: str) -> str:
    return bak._norm_label(v)


def _breakdown(joined: list[dict]) -> dict:
    """Agreement statistics of a subset of joined scored rows."""
    if not joined:
        return {"n": 0, "correct": 0, "errors": 0}
    golds = [r["gold"] for r in joined]
    labels = [r["label"] for r in joined]
    tp, fp, fn, tn = bak._confusion(golds, labels)
    po, pe, kappa = bak._kappa_from_counts(tp, fp, fn, tn)
    n = len(joined)
    correct = tp + tn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    lo, hi = hep.wilson_interval(correct, n)
    return {
        "n": n,
        "correct": correct,
        "errors": n - correct,
        "accuracy": correct / n,
        "accuracy_wilson_95ci": [round(lo, 6), round(hi, 6)],
        "cohen_kappa": kappa,
        "observed_agreement": po,
        "expected_agreement": pe,
        "confusion": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
        "precision_yes": precision,
        "recall_yes": recall,
        "f1_yes": f1,
        "gold_distribution": dict(sorted(Counter(golds).items())),
        "annotator_distribution": dict(sorted(Counter(labels).items())),
    }


def _read_model_predictions_from_outputs(outputs_dir: Path, pair_ids: set[str]) -> dict:
    """Return {(condition, seed): {pair_id: pred}} or {} when outputs are absent."""
    if not outputs_dir.exists():
        return {}
    preds: dict[tuple[str, int], dict[str, str]] = {}
    for cond, seed, rel in MODEL_CONDITIONS:
        p = outputs_dir / rel
        if not p.exists():
            continue
        by_pair: dict[str, str] = {}
        with p.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                by_pair[str(rec["pair_id"])] = _norm_label(rec.get("pred", ""))
        if pair_ids.issubset(by_pair):
            preds[(cond, seed)] = by_pair
    return preds


def _read_model_predictions_from_csv(csv_path: Path, mapping: dict) -> dict:
    """Read a model_predictions_key.csv-style file -> {(cond, seed): {pair_id: pred}}."""
    rows = _read_csv_rows(csv_path)
    preds: dict[tuple[str, int], dict[str, str]] = {}
    for cond, seed, col in MODEL_KEY_COLUMNS:
        if rows and col in rows[0]:
            preds[(cond, seed)] = {
                str(mapping[r["blinded_id"]]["pair_id"]): _norm_label(r[col])
                for r in rows if r.get("blinded_id") in mapping
            }
    return preds


def score(annotation_rows: list[dict], mapping: dict, model_preds: dict | None = None,
          n_boot: int = 2000, seed: int = 0) -> dict:
    """Score annotation rows against the key mapping and (optionally) models."""
    joined: list[dict] = []
    skipped = invalid = duplicate = 0
    unknown: list[str] = []
    seen: set[str] = set()
    for row in annotation_rows:
        bid = str(row.get("blinded_id", "")).strip()
        if not bid:
            invalid += 1
            continue
        if bid in seen:
            duplicate += 1
            continue
        seen.add(bid)
        meta = mapping.get(bid)
        if meta is None:
            unknown.append(bid)
            continue
        label = _norm_label(row.get("annotator_label", ""))
        if not label:
            skipped += 1
            continue
        joined.append({
            "blinded_id": bid,
            "pair_id": str(meta["pair_id"]),
            "gold": str(meta["gold"]).upper(),
            "label": label,
            "confidence": str(row.get("annotator_confidence", "") or "").strip(),
            "dispute_id": str(meta.get("dispute_id", "")),
            "product_archetype": str(meta.get("product_archetype", "")),
            "is_stale_distractor": bool(meta.get("is_stale_distractor", False)),
            "rationale": str(row.get("annotator_rationale", "") or "").strip(),
            "notes": str(row.get("annotator_notes", "") or "").strip(),
        })
    missing = sorted(set(mapping) - seen)
    joined.sort(key=lambda r: r["blinded_id"])

    golds = [r["gold"] for r in joined]
    labels = [r["label"] for r in joined]
    groups = [r["dispute_id"] for r in joined]

    overall = _breakdown(joined)
    pair_ci = bak._bootstrap_ci(golds, labels, groups=None, n_boot=n_boot, seed=seed)
    cluster_ci = bak._bootstrap_ci(golds, labels, groups=groups, n_boot=n_boot, seed=seed + 1)

    # Confidence strata (all three levels listed; Low is empty in the return).
    conf_strata: dict[str, dict] = {}
    for c in ("High", "Medium", "Low"):
        sub = [r for r in joined if r["confidence"] == c]
        conf_strata[c] = _breakdown(sub)

    # Per archetype.
    per_arch: dict[str, dict] = {}
    for arch in sorted({r["product_archetype"] for r in joined}):
        per_arch[arch] = _breakdown([r for r in joined if r["product_archetype"] == arch])

    # Stale-authority distractors vs non-distractors.
    stale_breakdown = {
        "stale_distractor": _breakdown([r for r in joined if r["is_stale_distractor"]]),
        "non_distractor": _breakdown([r for r in joined if not r["is_stale_distractor"]]),
    }

    # Dispute-level statistics (same definitions as blind_annotation_kit score).
    by_dispute: dict[str, list[dict]] = defaultdict(list)
    for r in joined:
        by_dispute[r["dispute_id"]].append(r)
    dispute_stats = []
    for did in sorted(by_dispute):
        sub = by_dispute[did]
        correct = sum(r["gold"] == r["label"] for r in sub)
        gold_yes = sum(r["gold"] == "YES" for r in sub)
        label_yes = sum(r["label"] == "YES" for r in sub)
        gold_major = "YES" if gold_yes * 2 > len(sub) else ("NO" if gold_yes * 2 < len(sub) else "TIE")
        label_major = "YES" if label_yes * 2 > len(sub) else ("NO" if label_yes * 2 < len(sub) else "TIE")
        dispute_stats.append({
            "dispute_id": did,
            "n_pairs": len(sub),
            "correct": correct,
            "accuracy": correct / len(sub),
            "all_correct": correct == len(sub),
            "gold_majority": gold_major,
            "annotator_majority": label_major,
            "majority_matches": gold_major == label_major,
            "correct_minus_wrong": correct - (len(sub) - correct),
        })
    n_disputes = len(dispute_stats)
    mean_acc = sum(d["accuracy"] for d in dispute_stats) / n_disputes if n_disputes else 0.0
    sd_acc = (math.sqrt(sum((d["accuracy"] - mean_acc) ** 2 for d in dispute_stats) / n_disputes)
              if n_disputes else 0.0)
    disc_plus = sum(1 for d in dispute_stats if d["correct_minus_wrong"] > 0)
    disc_minus = sum(1 for d in dispute_stats if d["correct_minus_wrong"] < 0)
    dispute_level = {
        "n_disputes": n_disputes,
        "mean_pairs_per_dispute": (len(joined) / n_disputes) if n_disputes else 0.0,
        "dispute_accuracy_mean": mean_acc,
        "dispute_accuracy_sd": sd_acc,
        "disputes_all_correct": sum(d["all_correct"] for d in dispute_stats),
        "disputes_majority_agreement": sum(d["majority_matches"] for d in dispute_stats),
        "disputes_discordant_correct_gt_wrong": disc_plus,
        "disputes_discordant_wrong_gt_correct": disc_minus,
        "disputes_tied": sum(1 for d in dispute_stats if d["correct_minus_wrong"] == 0),
        "dispute_sign_test_p": bak._sign_test((disc_plus, disc_minus)),
        "per_dispute": dispute_stats,
    }

    # Rationale / notes summary (raw text, only length and wording counters).
    r_len = [len(r["rationale"]) for r in joined]
    med_rows = [r for r in joined if r["confidence"] == "Medium"]
    generic = [r for r in med_rows
               if ("tends " in r["rationale"].lower() or "typically " in r["rationale"].lower())]
    rationale = {
        "n_rationale_filled": sum(1 for r in joined if r["rationale"]),
        "n_notes_filled": sum(1 for r in joined if r["notes"]),
        "length_min": min(r_len) if r_len else 0,
        "length_median": statistics.median(r_len) if r_len else 0,
        "length_max": max(r_len) if r_len else 0,
        "length_mean": (sum(r_len) / len(r_len)) if r_len else 0.0,
        "medium_generic_rule_wording": {
            "n_medium": len(med_rows),
            "n_contains_tends_or_typically": len(generic),
        },
    }

    result = {
        "n_rows": len(annotation_rows),
        "key_n_pairs": len(mapping),
        "n_scored": len(joined),
        "n_skipped_blank_or_invalid_label": skipped,
        "n_invalid_rows": invalid,
        "duplicate_ids": duplicate,
        "unknown_ids": unknown,
        "missing_ids": missing,
        "gold_distribution": dict(sorted(Counter(golds).items())),
        "annotator_distribution": dict(sorted(Counter(labels).items())),
        "confidence_distribution": dict(Counter(r["confidence"] for r in joined)),
        "confusion": overall["confusion"],
        "accuracy": overall["accuracy"],
        "accuracy_wilson_95ci": overall["accuracy_wilson_95ci"],
        "accuracy_pair_bootstrap_95ci": [round(pair_ci["accuracy"][0], 6), round(pair_ci["accuracy"][1], 6)],
        "accuracy_cluster_bootstrap_95ci": [round(cluster_ci["accuracy"][0], 6), round(cluster_ci["accuracy"][1], 6)],
        "cohen_kappa": overall["cohen_kappa"],
        "observed_agreement": overall["observed_agreement"],
        "expected_agreement": overall["expected_agreement"],
        "kappa_pair_bootstrap_95ci": [round(pair_ci["kappa"][0], 6), round(pair_ci["kappa"][1], 6)],
        "kappa_cluster_bootstrap_95ci": [round(cluster_ci["kappa"][0], 6), round(cluster_ci["kappa"][1], 6)],
        "precision_yes": overall["precision_yes"],
        "recall_yes": overall["recall_yes"],
        "f1_yes": overall["f1_yes"],
        "n_bootstrap": n_boot,
        "confidence_strata": conf_strata,
        "per_archetype": per_arch,
        "stale_distractor": stale_breakdown,
        "dispute_level": dispute_level,
        "rationale": rationale,
        "model_comparison": _model_comparison(joined, model_preds or {}),
    }
    result["headline_check"] = check_headline(result)
    return result


def _model_comparison(joined: list[dict], model_preds: dict) -> dict:
    """Human vs. model vs. gold on the same 100 pairs."""
    if not model_preds:
        return {"available": False,
                "note": "stored predictions under outputs/ were not found; model comparison skipped"}
    by_bid = {r["blinded_id"]: r for r in joined}
    golds = [r["gold"] for r in joined]
    human = [r["label"] for r in joined]
    out: dict[str, dict] = {}
    for cond, seed, _ in MODEL_CONDITIONS:
        preds = model_preds.get((cond, seed))
        key = f"{cond}_seed{seed}"
        if not preds or not set(r["pair_id"] for r in joined).issubset(preds):
            out[key] = {"available": False}
            continue
        m = [preds[r["pair_id"]] for r in joined]
        assert all(m), f"blank model prediction in {key}"
        tp, fp, fn, tn = bak._confusion(golds, m)
        po, pe, kappa = bak._kappa_from_counts(tp, fp, fn, tn)
        n = len(m)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        # Agreement with the annotator.
        a_tp, a_fp, a_fn, a_tn = bak._confusion(human, m)
        a_po, _, a_kappa = bak._kappa_from_counts(a_tp, a_fp, a_fn, a_tn)
        # Exact two-sided McNemar on correctness vs. gold (human vs. model).
        b = sum(h_correct and not m_correct for h_correct, m_correct in
                ((g == h, g == p) for g, h, p in zip(golds, human, m)))
        c = sum((not h_correct) and m_correct for h_correct, m_correct in
                ((g == h, g == p) for g, h, p in zip(golds, human, m)))
        out[key] = {
            "available": True,
            "condition": cond,
            "seed": seed,
            "n": n,
            "vs_gold": {
                "correct": tp + tn,
                "accuracy": (tp + tn) / n,
                "cohen_kappa": kappa,
                "confusion": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
                "precision_yes": precision,
                "recall_yes": recall,
                "f1_yes": f1,
            },
            "vs_human": {
                "agreement": (a_tp + a_tn) / n,
                "agree_n": a_tp + a_tn,
                "cohen_kappa": a_kappa,
                "confusion": {"TP": a_tp, "FP": a_fp, "FN": a_fn, "TN": a_tn},
            },
            "mcnemar_correctness_vs_gold": {
                "human_only_correct": b,
                "model_only_correct": c,
                "both_correct": sum(1 for g, h, p in zip(golds, human, m) if g == h and g == p),
                "both_wrong": sum(1 for g, h, p in zip(golds, human, m) if g != h and g != p),
                "exact_two_sided_p": bak._sign_test((b, c)),
            },
        }
    return {"available": any(v.get("available") for v in out.values()), "conditions": out}


def check_headline(result: dict) -> dict:
    """Compare the score with the registered headline figures of the return."""
    hs = result["confidence_strata"]
    got = {
        "n_scored": result["n_scored"],
        "accuracy": result["accuracy"],
        "confusion": result["confusion"],
        "cohen_kappa": result["cohen_kappa"],
        "high_correct": hs["High"].get("correct", 0),
        "high_n": hs["High"].get("n", 0),
        "medium_correct": hs["Medium"].get("correct", 0),
        "medium_n": hs["Medium"].get("n", 0),
        "notes_filled": result["rationale"]["n_notes_filled"],
        "rationale_filled": result["rationale"]["n_rationale_filled"],
    }
    checks = {
        "n_scored": got["n_scored"] == HEADLINE["n_scored"],
        "accuracy": abs(got["accuracy"] - HEADLINE["accuracy"]) < 1e-12,
        "confusion": got["confusion"] == HEADLINE["confusion"],
        "cohen_kappa": abs(got["cohen_kappa"] - HEADLINE["cohen_kappa"]) < 1e-9,
        "high": (got["high_correct"], got["high_n"]) == (HEADLINE["high_correct"], HEADLINE["high_n"]),
        "medium": (got["medium_correct"], got["medium_n"]) == (HEADLINE["medium_correct"], HEADLINE["medium_n"]),
        "notes_filled": got["notes_filled"] == HEADLINE["notes_filled"],
        "rationale_filled": got["rationale_filled"] == HEADLINE["rationale_filled"],
    }
    return {"all_match": all(checks.values()), "checks": checks}


def _fmt(x, nd: int = 4) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return ""
    if isinstance(x, bool):
        return str(x)
    if isinstance(x, int):
        return str(x)
    return f"{x:.{nd}f}"


SUMMARY_COLUMNS = [
    "scope", "subset", "n", "correct", "accuracy", "accuracy_wilson_lo", "accuracy_wilson_hi",
    "kappa", "tp", "fp", "fn", "tn", "precision_yes", "recall_yes", "f1_yes",
    "agree_with_human", "kappa_with_human", "mcnemar_b_human_only",
    "mcnemar_c_model_only", "mcnemar_p",
]


def summary_rows(result: dict) -> list[dict]:
    rows: list[dict] = []

    def add(scope: str, subset: str, b: dict, extra: dict | None = None) -> None:
        if not b or b.get("n", 0) == 0:
            return
        c = b["confusion"]
        row = {
            "scope": scope, "subset": subset, "n": b["n"], "correct": b["correct"],
            "accuracy": _fmt(b["accuracy"]), "accuracy_wilson_lo": _fmt(b["accuracy_wilson_95ci"][0]),
            "accuracy_wilson_hi": _fmt(b["accuracy_wilson_95ci"][1]), "kappa": _fmt(b["cohen_kappa"]),
            "tp": c["TP"], "fp": c["FP"], "fn": c["FN"], "tn": c["TN"],
            "precision_yes": _fmt(b.get("precision_yes")), "recall_yes": _fmt(b.get("recall_yes")),
            "f1_yes": _fmt(b.get("f1_yes")),
            "agree_with_human": "", "kappa_with_human": "", "mcnemar_b_human_only": "",
            "mcnemar_c_model_only": "", "mcnemar_p": "",
        }
        if extra:
            row.update(extra)
        rows.append(row)

    overall = {
        "n": result["n_scored"], "correct": result["confusion"]["TP"] + result["confusion"]["TN"],
        "accuracy": result["accuracy"], "accuracy_wilson_95ci": result["accuracy_wilson_95ci"],
        "cohen_kappa": result["cohen_kappa"], "confusion": result["confusion"],
        "precision_yes": result["precision_yes"], "recall_yes": result["recall_yes"],
        "f1_yes": result["f1_yes"],
    }
    add("human", "all", overall)
    for c in ("High", "Medium", "Low"):
        add("human", f"confidence:{c}", result["confidence_strata"].get(c, {}))
    for arch, b in result["per_archetype"].items():
        add("human", f"archetype:{arch}", b)
    for name in ("stale_distractor", "non_distractor"):
        add("human", name, result["stale_distractor"][name])
    mc = result.get("model_comparison", {})
    if mc.get("available"):
        for key, v in mc["conditions"].items():
            if not v.get("available"):
                continue
            vg = v["vs_gold"]
            vh = v["vs_human"]
            mn = v["mcnemar_correctness_vs_gold"]
            c = vg["confusion"]
            rows.append({
                "scope": "model", "subset": key, "n": v["n"], "correct": vg["correct"],
                "accuracy": _fmt(vg["accuracy"]), "accuracy_wilson_lo": "", "accuracy_wilson_hi": "",
                "kappa": _fmt(vg["cohen_kappa"]), "tp": c["TP"], "fp": c["FP"], "fn": c["FN"],
                "tn": c["TN"], "precision_yes": _fmt(vg["precision_yes"]),
                "recall_yes": _fmt(vg["recall_yes"]), "f1_yes": _fmt(vg["f1_yes"]),
                "agree_with_human": _fmt(vh["agreement"]), "kappa_with_human": _fmt(vh["cohen_kappa"]),
                "mcnemar_b_human_only": mn["human_only_correct"],
                "mcnemar_c_model_only": mn["model_only_correct"],
                "mcnemar_p": _fmt(mn["exact_two_sided_p"]),
            })
    return rows


def to_markdown(result: dict, annotations_name: str) -> str:
    L: list[str] = []
    a = L.append
    conf = result["confusion"]
    a("# VIGIL 100-pair non-author annotation — score report")
    a("")
    a(f"- Annotation file: `{annotations_name}` (scored as received; no edit, no imputation)")
    a(f"- Scored pairs: **{result['n_scored']} / {result['key_n_pairs']}** "
      f"(skipped blank/invalid label: {result['n_skipped_blank_or_invalid_label']}; "
      f"missing: {len(result['missing_ids'])}; duplicate: {result['duplicate_ids']})")
    a(f"- Gold distribution: {result['gold_distribution']}; "
      f"annotator distribution: {result['annotator_distribution']}; "
      f"confidence distribution: {result['confidence_distribution']}")
    a(f"- Confusion (rows gold, cols annotator): TP={conf['TP']}, FP={conf['FP']}, "
      f"FN={conf['FN']}, TN={conf['TN']}")
    a(f"- Accuracy: **{result['accuracy']:.3f}** (Wilson 95% CI "
      f"[{result['accuracy_wilson_95ci'][0]:.3f}, {result['accuracy_wilson_95ci'][1]:.3f}]; "
      f"pair bootstrap 95% CI [{result['accuracy_pair_bootstrap_95ci'][0]:.3f}, "
      f"{result['accuracy_pair_bootstrap_95ci'][1]:.3f}]; dispute-cluster bootstrap 95% CI "
      f"[{result['accuracy_cluster_bootstrap_95ci'][0]:.3f}, "
      f"{result['accuracy_cluster_bootstrap_95ci'][1]:.3f}])")
    a(f"- Cohen's kappa: **{result['cohen_kappa']:.4f}** (observed agreement "
      f"{result['observed_agreement']:.3f}, expected {result['expected_agreement']:.3f}; "
      f"pair bootstrap 95% CI [{result['kappa_pair_bootstrap_95ci'][0]:.3f}, "
      f"{result['kappa_pair_bootstrap_95ci'][1]:.3f}]; dispute-cluster bootstrap 95% CI "
      f"[{result['kappa_cluster_bootstrap_95ci'][0]:.3f}, {result['kappa_cluster_bootstrap_95ci'][1]:.3f}])")
    a(f"- YES-class P/R/F1: {result['precision_yes']:.3f} / {result['recall_yes']:.3f} / "
      f"{result['f1_yes']:.3f}")
    rat = result["rationale"]
    a(f"- Rationale: filled {rat['n_rationale_filled']}/100; length min {rat['length_min']}, "
      f"median {rat['length_median']:.0f}, max {rat['length_max']} characters; "
      f"notes filled: {rat['n_notes_filled']}/100; Medium rows with generic rule wording "
      f"('tends ...' / 'typically ...'): {rat['medium_generic_rule_wording']['n_contains_tends_or_typically']} "
      f"of {rat['medium_generic_rule_wording']['n_medium']}")
    a("")
    a("## Confidence strata")
    a("| Confidence | n | Correct | Accuracy | Wilson 95% CI | Kappa | TP/FP/FN/TN |")
    a("|---|---:|---:|---:|---|---:|---|")
    for c in ("High", "Medium", "Low"):
        b = result["confidence_strata"].get(c, {})
        if not b or b.get("n", 0) == 0:
            a(f"| {c} | 0 | - | - | - | - | - |")
            continue
        cc = b["confusion"]
        a(f"| {c} | {b['n']} | {b['correct']} | {b['accuracy']:.3f} | "
          f"[{b['accuracy_wilson_95ci'][0]:.3f}, {b['accuracy_wilson_95ci'][1]:.3f}] | "
          f"{b['cohen_kappa']:.3f} | {cc['TP']}/{cc['FP']}/{cc['FN']}/{cc['TN']} |")
    a("")
    a("## Per archetype")
    a("| Archetype | n | Correct | Accuracy | Kappa | TP/FP/FN/TN |")
    a("|---|---:|---:|---:|---:|---|")
    for arch, b in result["per_archetype"].items():
        cc = b["confusion"]
        a(f"| {arch} | {b['n']} | {b['correct']} | {b['accuracy']:.3f} | {b['cohen_kappa']:.3f} | "
          f"{cc['TP']}/{cc['FP']}/{cc['FN']}/{cc['TN']} |")
    a("")
    a("## Stale-authority distractors")
    a("| Subset | n | Correct | Accuracy | Kappa | TP/FP/FN/TN |")
    a("|---|---:|---:|---:|---:|---|")
    for name, label in (("stale_distractor", "stale distractor"), ("non_distractor", "non-distractor")):
        b = result["stale_distractor"][name]
        cc = b["confusion"]
        a(f"| {label} | {b['n']} | {b['correct']} | {b['accuracy']:.3f} | {b['cohen_kappa']:.3f} | "
          f"{cc['TP']}/{cc['FP']}/{cc['FN']}/{cc['TN']} |")
    a("")
    dl = result["dispute_level"]
    a("## Dispute-level statistics")
    a(f"- Disputes represented: {dl['n_disputes']} (mean {dl['mean_pairs_per_dispute']:.2f} pairs per dispute)")
    a(f"- Dispute accuracy mean +- sd: {dl['dispute_accuracy_mean']:.3f} +- {dl['dispute_accuracy_sd']:.3f}")
    a(f"- Disputes with all pairs correct: {dl['disputes_all_correct']} / {dl['n_disputes']}; "
      f"majority label matches gold: {dl['disputes_majority_agreement']} / {dl['n_disputes']}")
    a(f"- Dispute-level sign test (exact two-sided binomial): correct>wrong in "
      f"{dl['disputes_discordant_correct_gt_wrong']}, wrong>correct in "
      f"{dl['disputes_discordant_wrong_gt_correct']}, tied {dl['disputes_tied']} "
      f"(p = {dl['dispute_sign_test_p']:.4g})")
    mc = result.get("model_comparison", {})
    a("")
    a("## Model comparison on the same 100 pairs (GPT-4o)")
    if not mc.get("available"):
        a(f"- Skipped: {mc.get('note', 'no stored predictions')}")
    else:
        a("| Condition | Seed | Acc vs gold | Kappa vs gold | Acc vs human | Kappa vs human | McNemar human-only / model-only correct (p) |")
        a("|---|---:|---:|---:|---:|---:|---|")
        for key, v in mc["conditions"].items():
            if not v.get("available"):
                continue
            vg, vh, mn = v["vs_gold"], v["vs_human"], v["mcnemar_correctness_vs_gold"]
            a(f"| {v['condition']} | {v['seed']} | {vg['accuracy']:.3f} ({vg['correct']}/100) | "
              f"{vg['cohen_kappa']:.3f} | {vh['agreement']:.2f} ({vh['agree_n']}/100) | "
              f"{vh['cohen_kappa']:.3f} | {mn['human_only_correct']} / {mn['model_only_correct']} "
              f"(p = {mn['exact_two_sided_p']:.4g}) |")
    a("")
    hc = result.get("headline_check", {})
    a(f"Headline check (71/100; TP15/FP14/FN15/TN56; kappa 0.3029; High 23/24; Medium 48/76; "
      f"notes 0): **{'PASS' if hc.get('all_match') else 'FAIL'}**")
    a("")
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--annotations", type=Path, default=DEFAULT_ANNOTATIONS)
    ap.add_argument("--confirmed", type=Path, default=DEFAULT_CONFIRMED)
    ap.add_argument("--key", type=Path, default=None)
    ap.add_argument("--outputs-dir", type=Path, default=DEFAULT_OUTPUTS)
    ap.add_argument("--model-predictions", type=Path, default=None)
    ap.add_argument("--out-json", type=Path, default=None)
    ap.add_argument("--out-csv", type=Path, default=None)
    ap.add_argument("--out-md", type=Path, default=None)
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--check", action="store_true",
                    help="exit non-zero unless the registered headline figures are reproduced")
    args = ap.parse_args(argv)

    if not args.annotations.exists():
        raise SystemExit(f"annotation file not found: {args.annotations}")
    mapping, key_source = load_key(args.confirmed, args.key)
    annotation_rows = _read_csv_rows(args.annotations)

    # Schema-level validation of the return (does not alter it).
    schema_errors, schema_summary = hep.validate_return_sheet(annotation_rows)

    pair_ids = {str(v["pair_id"]) for v in mapping.values()}
    model_preds = _read_model_predictions_from_outputs(args.outputs_dir, pair_ids)
    model_source = "stored predictions under outputs/" if model_preds else "none"
    if args.model_predictions is not None:
        vs = _read_model_predictions_from_csv(args.model_predictions, mapping)
        if model_preds:
            for key, by_pair in vs.items():
                for pid, pred in by_pair.items():
                    if model_preds.get(key, {}).get(pid) != pred:
                        raise SystemExit(f"model prediction mismatch vs stored outputs: {key} {pid}")
            model_source += f" (cross-checked against {args.model_predictions.name})"
        else:
            model_preds = vs
            model_source = f"{args.model_predictions.name} (sha256 {_sha256(args.model_predictions)})"

    result = score(annotation_rows, mapping, model_preds=model_preds,
                   n_boot=args.n_boot, seed=args.seed)
    result["provenance"] = {
        "annotations_file": args.annotations.name,
        "annotations_sha256": _sha256(args.annotations),
        "annotations_bytes": args.annotations.stat().st_size,
        "annotations_columns": list(annotation_rows[0].keys()) if annotation_rows else [],
        "confirmed_file": args.confirmed.name,
        "confirmed_sha256": _sha256(args.confirmed),
        "key_source": key_source,
        "model_prediction_source": model_source,
        "return_sheet_schema_errors": len(schema_errors),
        "return_sheet_summary": schema_summary,
        "registered_headline": HEADLINE,
    }

    md = to_markdown(result, args.annotations.name)
    print(md)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.out_csv:
        args.out_csv.parent.mkdir(parents=True, exist_ok=True)
        with args.out_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=SUMMARY_COLUMNS)
            w.writeheader()
            for row in summary_rows(result):
                w.writerow(row)
    if args.out_md:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(md + "\n", encoding="utf-8")
    if args.check and not result["headline_check"]["all_match"]:
        print("ERROR: headline check failed: " + json.dumps(result["headline_check"]["checks"]),
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
