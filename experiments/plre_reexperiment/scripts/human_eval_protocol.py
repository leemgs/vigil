#!/usr/bin/env python3
"""Independent 100-pair human-adjudication protocol (frozen; one single-rater return, multi-annotator collection pending).

The VIGIL/PLRE paper reports author-proposed, author-confirmed labels on the
primary 100-pair benchmark (30 YES / 70 NO) and an LLM (Claude)
label-consistency check on a 50-pair kit (not human annotation).  This module
supports the separate, pre-registered *independent
multi-annotator* adjudication of the full 100-pair set:

  - blind packet ``VGL-001`` .. ``VGL-100`` (shuffle seed 20261222):
    query_date, product_attribute, risk_theory, candidate_precedents
    ([P1].. in a per-pair shuffled order) and the validity_question;
  - response columns: annotator_label in {YES, NO} (required on every row),
    annotator_confidence in {High, Medium, Low}, annotator_rationale
    (1-2 sentences, required), annotator_notes (optional);
  - no gold label, rationale, validity status, archetype, dispute, pair id,
    stale flag, model prediction or gate outcome in any blind file;
  - 2-3 independent annotators; pre-adjudication returns are frozen and scored
    first, then disagreements are adjudicated in a second pass with a senior
    reviewer while keeping the pre-adjudication labels on record.

It also contains (i) leak-free schema/return validators and a deterministic
export check (``blind_annotation_kit.build_kit`` with n_pairs=100, seed
20261222 on the committed confirmed 100-pair file) and (ii) purely analytical
design computations quoted in the appendix: Wilson 95% score half-widths, the
delta-method standard error of Cohen's kappa, the exact two-sided McNemar
minimum detectable paired difference at 80% power, and the dispute-cluster
design effect at k=27 clusters (n=100, mean 3.70 pairs per dispute).
Everything is closed-form or an exact binomial sum from the sample size alone;
no human response, annotation, simulated label or model output is created,
stored or read here.  One single non-author response to the 100-pair packet was
received on 2026-12-28 and is scored separately by
``scripts/score_human_100.py`` (one rater, not multi-annotator IAA); the
multi-annotator adjudication is still pending.

Run ``python scripts/human_eval_protocol.py`` to print the analytical design
summary as JSON.
"""
from __future__ import annotations

import json
import math
import sys

Z_95 = 1.959963984540054
Z_80 = 0.8416212335729143

N_PAIRS = 100
N_DISPUTES = 27
N_DISTRACTORS = 20
SEED = 20261222
CONFIRMED_LABEL_DISTRIBUTION = {"YES": 30, "NO": 70}
ARCHETYPE_COUNTS = {
    "privacy / publicity": 20,
    "deployment / product liability": 20,
    "model-weight release": 20,
    "training-data ingestion": 20,
    "output reproduction": 20,
}

BLIND_CASE_COLUMNS = (
    "blinded_id",
    "query_date",
    "product_attribute",
    "risk_theory",
    "candidate_precedents",
    "validity_question",
)
RESPONSE_COLUMNS = (
    "blinded_id",
    "annotator_label",
    "annotator_confidence",
    "annotator_rationale",
    "annotator_notes",
)
ANSWER_COLUMNS = ("annotator_label", "annotator_confidence", "annotator_rationale", "annotator_notes")
ALLOWED_LABELS = {"YES", "NO"}
ALLOWED_CONFIDENCE = {"High", "Medium", "Low"}

# Columns that must never appear in the blind case file or response template.
FORBIDDEN_HEADERS = frozenset(
    {
        "pair_id",
        "dispute_id",
        "gold",
        "confirmed_gold",
        "suggested_gold",
        "product_archetype",
        "archetype",
        "is_stale_distractor",
        "validity_status",
        "treatment_note",
        "rank",
        "score",
        "model_label",
        "prediction",
        "pred",
        "gate",
        "gate_outcome",
    }
)


def _expected_ids(n: int = N_PAIRS) -> list[str]:
    return [f"VGL-{i:03d}" for i in range(1, n + 1)]


def verify_deterministic_export(confirmed_rows: list[dict] | None = None, seed: int = SEED) -> dict:
    """Re-export the 100-pair blind kit deterministically and check its design.

    Reads only the committed 100-pair confirmed file through
    ``blind_annotation_kit``; no key or response is stored or invented.
    """
    import blind_annotation_kit as bak  # same directory, imported lazily

    rows = confirmed_rows if confirmed_rows is not None else bak.load_jsonl(bak.DEFAULT_INPUT)
    annotator_rows, key = bak.build_kit(rows, n_pairs=N_PAIRS, seed=seed)
    ids = [r["blinded_id"] for r in annotator_rows]
    responses_blank = all(
        all(str(r.get(c, "") or "") == "" for c in ANSWER_COLUMNS) for r in annotator_rows
    )
    result = {
        "seed": seed,
        "n_rows": len(annotator_rows),
        "ids_sequential": ids == _expected_ids(),
        "label_distribution": key["label_distribution"],
        "archetype_counts": key["archetype_counts"],
        "n_disputes": key["n_disputes"],
        "distractor_count": key["distractor_count"],
        "responses_blank": responses_blank,
        "forbidden_headers_in_annotator_columns": sorted(set(bak.ANNOTATOR_COLUMNS) & FORBIDDEN_HEADERS),
        "counts_match": (
            len(annotator_rows) == N_PAIRS
            and key["label_distribution"] == CONFIRMED_LABEL_DISTRIBUTION
            and key["archetype_counts"] == ARCHETYPE_COUNTS
            and key["n_disputes"] == N_DISPUTES
            and key["distractor_count"] == N_DISTRACTORS
            and ids == _expected_ids()
            and responses_blank
            and not (set(bak.ANNOTATOR_COLUMNS) & FORBIDDEN_HEADERS)
        ),
    }
    return result


def validate_blind_template(rows: list[dict]) -> list[str]:
    """Validate the frozen 100-row blind case template (no key, 6 columns)."""
    errors: list[str] = []
    if not rows:
        return ["empty blind case template"]
    columns = tuple(rows[0].keys())
    if columns != BLIND_CASE_COLUMNS:
        missing = [c for c in BLIND_CASE_COLUMNS if c not in columns]
        extra = [c for c in columns if c not in BLIND_CASE_COLUMNS]
        errors.append(f"column mismatch: missing={missing} extra={extra}")
    leaked = sorted(set(columns) & FORBIDDEN_HEADERS)
    if leaked:
        errors.append(f"leaked columns present: {leaked}")
    if len(rows) != N_PAIRS:
        errors.append(f"expected {N_PAIRS} rows, got {len(rows)}")
    if [str(r.get("blinded_id", "")) for r in rows] != _expected_ids():
        errors.append("blinded ids are not VGL-001..VGL-100 in order")
    for r in rows:
        rid = r.get("blinded_id", "?")
        for c in ("query_date", "product_attribute", "risk_theory", "candidate_precedents", "validity_question"):
            if not str(r.get(c, "") or "").strip():
                errors.append(f"{rid}: empty {c}")
        if "[P1]" not in str(r.get("candidate_precedents", "")):
            errors.append(f"{rid}: candidate_precedents lacks [P1]")
    return errors


def validate_response_template(rows: list[dict]) -> list[str]:
    """Validate the empty 100-row response template (answer columns blank)."""
    errors: list[str] = []
    if not rows:
        return ["empty response template"]
    columns = tuple(rows[0].keys())
    if columns != RESPONSE_COLUMNS:
        errors.append(f"column mismatch: {columns}")
    leaked = sorted(set(columns) & FORBIDDEN_HEADERS)
    if leaked:
        errors.append(f"leaked columns present: {leaked}")
    if len(rows) != N_PAIRS:
        errors.append(f"expected {N_PAIRS} rows, got {len(rows)}")
    if [str(r.get("blinded_id", "")) for r in rows] != _expected_ids():
        errors.append("blinded ids are not VGL-001..VGL-100 in order")
    for r in rows:
        rid = r.get("blinded_id", "?")
        for c in ANSWER_COLUMNS:
            if str(r.get(c, "") or "").strip():
                errors.append(f"{rid}: template column {c!r} is not empty")
    return errors


def validate_return_sheet(rows: list[dict]) -> tuple[list[str], dict]:
    """Validate a returned response sheet (every row needs a label)."""
    errors: list[str] = []
    summary = {
        "n_rows": len(rows),
        "n_labeled": 0,
        "label_counts": {"YES": 0, "NO": 0},
        "confidence_counts": {"High": 0, "Medium": 0, "Low": 0},
        "n_rationale_filled": 0,
        "n_notes_filled": 0,
    }
    for r in rows:
        rid = r.get("blinded_id", "?")
        label = str(r.get("annotator_label", "") or "").strip().upper()
        if not label:
            errors.append(f"{rid}: missing annotator_label")
        elif label not in ALLOWED_LABELS:
            errors.append(f"{rid}: annotator_label={label!r} not in YES/NO")
        else:
            summary["n_labeled"] += 1
            summary["label_counts"][label] += 1
        conf = str(r.get("annotator_confidence", "") or "").strip()
        if conf not in ALLOWED_CONFIDENCE:
            errors.append(f"{rid}: annotator_confidence={conf!r} not in High/Medium/Low")
        else:
            summary["confidence_counts"][conf] += 1
        if str(r.get("annotator_rationale", "") or "").strip():
            summary["n_rationale_filled"] += 1
        else:
            errors.append(f"{rid}: missing annotator_rationale")
        if str(r.get("annotator_notes", "") or "").strip():
            summary["n_notes_filled"] += 1
    return errors, summary


# ---------------------------------------------------------------------------
# Analytical design quantities (deterministic, no observations)
# ---------------------------------------------------------------------------

def wilson_interval(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 1.0)
    phat = k / n
    den = 1.0 + z * z / n
    centre = (phat + z * z / (2 * n)) / den
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def wilson_half_width(n: float, p: float, z: float = Z_95) -> float:
    den = 1.0 + z * z / n
    return z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den


def kappa_from_cells(cells: tuple[float, float, float, float]) -> float:
    p11, p10, p01, p00 = cells
    r1 = p11 + p10
    r0 = p01 + p00
    c1 = p11 + p01
    c0 = p10 + p00
    po = p11 + p00
    pe = r1 * c1 + r0 * c0
    return (po - pe) / (1 - pe)


def kappa_grad(cells: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    p11, p10, p01, p00 = cells
    r1 = p11 + p10
    r0 = p01 + p00
    c1 = p11 + p01
    c0 = p10 + p00
    po = p11 + p00
    pe = r1 * c1 + r0 * c0
    n_den = 1 - pe
    dpo = (1.0, 0.0, 0.0, 1.0)
    dpe = (c1 + r1, c1 + r0, c0 + r1, c0 + r0)
    return tuple((n_den * dpo[i] - (1 - po) * dpe[i]) / (n_den * n_den) for i in range(4))


def kappa_symmetric_cells(prevalence: float, kappa: float) -> tuple[float, float, float, float]:
    p = prevalence
    p11 = p * p + kappa * p * (1 - p)
    p10 = p * (1 - p) * (1 - kappa)
    p00 = (1 - p) ** 2 + kappa * p * (1 - p)
    return (p11, p10, p10, p00)


def kappa_se(n: float, prevalence: float, kappa: float) -> float:
    cells = kappa_symmetric_cells(prevalence, kappa)
    g = kappa_grad(cells)
    var = 0.0
    for i in range(4):
        for j in range(4):
            cov = (cells[i] * (1.0 if i == j else 0.0) - cells[i] * cells[j]) / n
            var += g[i] * g[j] * cov
    return math.sqrt(var)


def _two_sided_exact_crit(m: int, alpha: float = 0.05) -> int:
    if m <= 0:
        return -1
    c = -1
    for k in range(0, m // 2 + 1):
        tail = 2.0 * sum(math.comb(m, j) for j in range(0, k + 1)) / (2 ** m)
        if tail <= alpha + 1e-15:
            c = k
        else:
            break
    return c


def _binom_pmf(k: int, n: int, p: float) -> float:
    return math.comb(n, k) * (p ** k) * ((1 - p) ** (n - k))


def mcnemar_exact_power(
    n: int,
    discordant_rate: float,
    delta: float,
    alpha: float = 0.05,
    _cache: dict | None = None,
) -> float:
    if discordant_rate <= 0:
        return 0.0
    cache = _cache if _cache is not None else {}
    p_hi = (1.0 + delta) / 2.0
    power = 0.0
    for m in range(n + 1):
        pm = _binom_pmf(m, n, discordant_rate)
        if pm < 1e-14:
            continue
        if m not in cache:
            cache[m] = _two_sided_exact_crit(m, alpha)
        c = cache[m]
        if c < 0:
            continue
        prob = 0.0
        for k in range(0, c + 1):
            prob += _binom_pmf(k, m, p_hi)
        for k in range(m - c, m + 1):
            prob += _binom_pmf(k, m, p_hi)
        power += pm * prob
    return power


def mcnemar_min_detectable_delta(
    n: int,
    discordant_rate: float,
    alpha: float = 0.05,
    target_power: float = 0.80,
    step: float = 0.005,
) -> float | None:
    cache: dict = {}
    steps = int(round(1.0 / step))
    for i in range(0, steps + 1):
        delta = i * step
        if mcnemar_exact_power(n, discordant_rate, delta, alpha, cache) >= target_power:
            return round(delta, 3)
    return None


def design_effect(n: int, k: int, icc: float) -> float:
    """Cluster design effect with equal-sized clusters (n items, k clusters)."""
    mbar = n / k
    return 1.0 + (mbar - 1.0) * icc


def effective_n(n: int, k: int, icc: float) -> float:
    return n / design_effect(n, k, icc)


def cluster_paired_mde_sd(k: int = N_DISPUTES, alpha: float = 0.05, power: float = 0.80) -> float:
    """Normal-approximation MDE of a paired cluster-level mean, in SD units."""
    z_alpha = Z_95 if alpha == 0.05 else None
    z_beta = Z_80 if power == 0.80 else None
    if z_alpha is None or z_beta is None:
        raise ValueError("only alpha=0.05 and power=0.80 are tabulated")
    return (z_alpha + z_beta) / math.sqrt(k)


def design_summary() -> dict:
    n = N_PAIRS
    summary = {
        "n_pairs": n,
        "n_disputes": N_DISPUTES,
        "pairs_per_dispute": round(n / N_DISPUTES, 3),
        "z_95": Z_95,
        "wilson_half_width_by_p": {
            f"{p:.2f}": round(wilson_half_width(n, p), 3) for p in (0.5, 0.7, 0.85, 0.9)
        },
        "kappa_ci95_half_width": {
            f"prevalence_{p:.1f}": {
                f"kappa_{k:.1f}": round(Z_95 * kappa_se(n, p, k), 3)
                for k in (0.6, 0.7, 0.8, 0.9)
            }
            for p in (0.5, 0.7)
        },
        "mcnemar_exact_mde": {
            f"discordant_rate_{d:.1f}": {
                "delta": mcnemar_min_detectable_delta(n, d),
                "implied_rate_difference": (
                    None
                    if mcnemar_min_detectable_delta(n, d) is None
                    else round(d * mcnemar_min_detectable_delta(n, d), 3)
                ),
                "max_power_at_delta_1": round(mcnemar_exact_power(n, d, 1.0), 3),
            }
            for d in (0.1, 0.2, 0.3)
        },
        "dispute_clusters": {
            f"icc_{rho:.2f}": {
                "design_effect": round(design_effect(n, N_DISPUTES, rho), 3),
                "effective_n": round(effective_n(n, N_DISPUTES, rho), 1),
                "wilson_half_width_p_0.7": round(wilson_half_width(effective_n(n, N_DISPUTES, rho), 0.7), 3),
                "wilson_half_width_p_0.5": round(wilson_half_width(effective_n(n, N_DISPUTES, rho), 0.5), 3),
            }
            for rho in (0.0, 0.05, 0.1, 0.2, 0.3)
        },
        "cluster_paired_mde_sd": round(cluster_paired_mde_sd(), 3),
        "min_one_way_discordant_clusters_for_sign_test": next(
            m for m in range(1, N_DISPUTES + 1) if 2.0 / (2 ** m) <= 0.05
        ),
    }
    return summary


def main(argv: list[str] | None = None) -> int:
    import csv

    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "--verify-export":
        print(json.dumps(verify_deterministic_export(), ensure_ascii=False, indent=2))
        return 0
    if argv and argv[0] in {"--validate-cases", "--validate-responses"}:
        mode, path = argv[0], argv[1]
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        if mode == "--validate-cases":
            errors = validate_blind_template(rows)
            print(json.dumps({"mode": "cases", "rows": len(rows), "errors": errors}, ensure_ascii=False, indent=2))
            return 1 if errors else 0
        errors = validate_response_template(rows)
        print(json.dumps({"mode": "responses", "rows": len(rows), "errors": errors}, ensure_ascii=False, indent=2))
        return 1 if errors else 0
    print(json.dumps(design_summary(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
