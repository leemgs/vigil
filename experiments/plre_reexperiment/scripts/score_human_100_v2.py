#!/usr/bin/env python3
"""QA auto-flags and scoring for the v2 structured human-annotation kit (100 pairs).

This script is the QA gate for the v2 annotation kit
(``human_eval_packet_v2/``).  It reads a returned response sheet in the v2
structured layout, applies the auto-flag rules published in the v2 guidelines,
reports participation metrics, and (when the gold mapping is available) scores
the labels against the author-confirmed gold labels.

v2 response columns (exactly this order)::

  blinded_id, operative_precedents, discounted_precedents, decisive_fact,
  annotator_label, annotator_confidence, annotator_rationale, annotator_notes,
  time_spent_min, ai_assistance_declared

Auto-flag rules (row level; a flagged return is NOT admitted as evidence when
the flagged-row share exceeds 10%, or when the median rationale length is below
120 characters, or when the median per-item time is below 1 minute, or when the
rationale cites no `[Pn]` token on some rows, or when AI assistance is declared
as anything other than ``none``):

  invalid_label                    annotator_label not in {YES, NO}
  invalid_confidence               annotator_confidence not in {High, Medium, Low}
  missing_operative_precedents     operative_precedents contains no [Pn] token
  operative_token_out_of_range     a [Pn] token is not a candidate in the item
  missing_decisive_fact            decisive_fact is empty
  decisive_fact_not_in_item        decisive_fact is not a quote from product_attribute
  missing_rationale                annotator_rationale is empty
  short_rationale                  rationale shorter than 100 characters
  no_precedent_citation            rationale contains no [Pn] token
  rule_of_thumb_phrasing           "tends"/"typically"/"generally" and no candidate
                                   case name appears in the rationale
  low_confidence_without_notes     confidence Low and annotator_notes empty
  ai_assistance_not_declared_none  ai_assistance_declared is not "none"
  missing_time_spent               time_spent_min missing or not > 0
  discounted_without_reason_code   a discounted [Pn] token has no :reason_code
  invalid_reason_code              reason code not in {post_query, closed,
                                   narrowed, off_point, not_binding, other}

Usage::

  python scripts/score_human_100_v2.py --responses <returned_v2.csv> \
      [--out-json score.json] [--out-md score.md] [--no-gold]
  python scripts/score_human_100_v2.py --check-template
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SCRIPTS = HERE / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import blind_annotation_kit as bak  # noqa: E402

PKT = HERE / "human_eval_packet_v2"
CASES = HERE / "human_eval_packet_100" / "vigil_100_blind_cases.csv"
CONFIRMED = HERE / "data" / "plre_test_100.confirmed.jsonl"
DEFAULT_RESPONSES = PKT / "returns" / "human_100_v2_annotator_responses.csv"
TEMPLATE = PKT / "vigil_100_response_template_v2.csv"

V2_COLUMNS = [
    "blinded_id",
    "operative_precedents",
    "discounted_precedents",
    "decisive_fact",
    "annotator_label",
    "annotator_confidence",
    "annotator_rationale",
    "annotator_notes",
    "time_spent_min",
    "ai_assistance_declared",
]

REASON_CODES = {"post_query", "closed", "narrowed", "off_point", "not_binding", "other"}
LABELS = {"YES", "NO"}
CONFIDENCES = {"High", "Medium", "Low"}

# Thresholds published in the v2 guidelines (module constants so a test can see them).
MIN_RATIONALE_CHARS = 100
GUIDELINE_RATIONALE_CHARS = 120
ADMISSIBLE_MAX_FLAGGED_FRACTION = 0.10
ADMISSIBLE_MIN_MEDIAN_RATIONALE = 120
ADMISSIBLE_MIN_MEDIAN_TIME_MIN = 1.0
ADMISSIBLE_MIN_CITATION_RATE = 0.90

_RULE_OF_THUMB = re.compile(r"\b(tends?|typically|generally)\b", re.I)
_TOKEN_RE = re.compile(r"\[P(\d+)\]")
_CASE_LINE_RE = re.compile(r"\[P(\d+)\]\s*([^\n(]+?)\s*\(")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def _read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load_cases(path: Path = CASES) -> dict[str, dict]:
    rows = _read_csv(path)
    out = {}
    for r in rows:
        cp = r["candidate_precedents"]
        tokens = sorted(int(m) for m in _TOKEN_RE.findall(cp))
        names = []
        for m in re.finditer(r"\[P(\d+)\]\s*([^\n(]+?)\s*\(", cp):
            caption = m.group(2).strip()
            first = re.split(r"\s+v\.?\s+|\s+vs\.?\s+", caption, flags=re.I)[0].strip()
            toks = [t.strip(".,;:()").lower() for t in first.split() if t.strip(".,;:()")]
            if toks:
                names.append(toks[0])
        out[r["blinded_id"]] = {
            "product_attribute": r["product_attribute"],
            "candidate_tokens": tokens,
            "candidate_case_names": sorted(set(names)),
        }
    return out


def _discounted_items(text: str) -> list[tuple[int | None, str | None]]:
    """Return [(token_number, reason_code)] for each item of discounted_precedents."""
    items = []
    for part in re.split(r"[;\n]", text or ""):
        part = part.strip()
        if not part:
            continue
        m = _TOKEN_RE.search(part)
        pn = int(m.group(1)) if m else None
        code = None
        cm = re.search(r":\s*([A-Za-z_]+)", part)
        if cm:
            code = cm.group(1).strip().lower()
        items.append((pn, code))
    return items


def analyse_row(row: dict, case: dict) -> tuple[list[str], dict]:
    flags: list[str] = []
    label = (row.get("annotator_label") or "").strip().upper()
    conf = (row.get("annotator_confidence") or "").strip()
    rationale = (row.get("annotator_rationale") or "").strip()
    notes = (row.get("annotator_notes") or "").strip()
    op = row.get("operative_precedents") or ""
    disc = row.get("discounted_precedents") or ""
    decisive = (row.get("decisive_fact") or "").strip()
    ai = (row.get("ai_assistance_declared") or "").strip().lower()
    time_raw = (row.get("time_spent_min") or "").strip()

    if label not in LABELS:
        flags.append("invalid_label")
    if conf not in CONFIDENCES:
        flags.append("invalid_confidence")

    op_tokens = [int(m) for m in _TOKEN_RE.findall(op)]
    if not op_tokens:
        flags.append("missing_operative_precedents")
    elif any(t not in case["candidate_tokens"] for t in op_tokens):
        flags.append("operative_token_out_of_range")

    if not decisive:
        flags.append("missing_decisive_fact")
    elif _norm(decisive) not in _norm(case["product_attribute"]):
        flags.append("decisive_fact_not_in_item")

    if not rationale:
        flags.append("missing_rationale")
    else:
        if len(rationale) < MIN_RATIONALE_CHARS:
            flags.append("short_rationale")
        if not _TOKEN_RE.search(rationale):
            flags.append("no_precedent_citation")
        mentions_case = any(n in rationale.lower() for n in case["candidate_case_names"])
        if _RULE_OF_THUMB.search(rationale) and not mentions_case:
            flags.append("rule_of_thumb_phrasing")

    if conf == "Low" and not notes:
        flags.append("low_confidence_without_notes")

    if ai != "none":
        flags.append("ai_assistance_not_declared_none")

    try:
        tval = float(time_raw)
        if tval <= 0:
            raise ValueError
    except (TypeError, ValueError):
        tval = None
        flags.append("missing_time_spent")

    for pn, code in _discounted_items(disc):
        if pn is None or code is None:
            flags.append("discounted_without_reason_code")
            continue
        if code not in REASON_CODES:
            flags.append("invalid_reason_code")
        if pn not in case["candidate_tokens"]:
            flags.append("operative_token_out_of_range")

    info = {
        "label": label,
        "confidence": conf,
        "rationale_chars": len(rationale),
        "has_citation": bool(_TOKEN_RE.search(rationale)),
        "mentions_candidate_case": any(n in rationale.lower() for n in case["candidate_case_names"]),
        "time_spent_min": tval,
        "notes_filled": bool(notes),
        "ai_assistance_declared": ai,
        "n_discounted": len(_discounted_items(disc)),
        "discount_reason_codes": [c for _, c in _discounted_items(disc) if c],
    }
    return flags, info


def _median(xs: list[float]) -> float:
    return statistics.median(xs) if xs else 0.0


def score(responses: list[dict], cases: dict[str, dict], mapping: dict | None = None) -> dict:
    n = len(responses)
    ids = [ (r.get("blinded_id") or "").strip() for r in responses ]
    expected_ids = [f"VGL-{i:03d}" for i in range(1, 101)]
    flag_counts: Counter = Counter()
    row_flags: list[dict] = []
    infos: list[dict] = []
    missing_case = []
    for r in responses:
        bid = (r.get("blinded_id") or "").strip()
        case = cases.get(bid)
        if case is None:
            missing_case.append(bid)
            row_flags.append({"blinded_id": bid, "flags": ["unknown_blinded_id"]})
            flag_counts["unknown_blinded_id"] += 1
            continue
        flags, info = analyse_row(r, case)
        row_flags.append({"blinded_id": bid, "flags": flags})
        for f in flags:
            flag_counts[f] += 1
        infos.append(info)

    flagged_rows = sum(1 for rf in row_flags if rf["flags"])
    clean_rows = n - flagged_rows
    rationale_lens = [i["rationale_chars"] for i in infos]
    times = [i["time_spent_min"] for i in infos if i["time_spent_min"] is not None]
    cited = sum(1 for i in infos if i["has_citation"])
    mentions = sum(1 for i in infos if i["mentions_candidate_case"])
    notes = sum(1 for i in infos if i["notes_filled"])
    ai_counts = Counter(i["ai_assistance_declared"] for i in infos)
    conf_counts = Counter(i["confidence"] for i in infos)
    label_counts = Counter(i["label"] for i in infos)
    discount_codes = Counter(c for i in infos for c in i["discount_reason_codes"])

    flagged_fraction = flagged_rows / n if n else 0.0
    median_rationale = _median(rationale_lens)
    median_time = _median(times) if times else 0.0
    citation_rate = cited / len(infos) if infos else 0.0

    reasons = []
    if flagged_fraction > ADMISSIBLE_MAX_FLAGGED_FRACTION:
        reasons.append(f"flagged_rows_fraction {flagged_fraction:.3f} > {ADMISSIBLE_MAX_FLAGGED_FRACTION}")
    if median_rationale < ADMISSIBLE_MIN_MEDIAN_RATIONALE:
        reasons.append(f"median_rationale_chars {median_rationale:.1f} < {ADMISSIBLE_MIN_MEDIAN_RATIONALE}")
    if median_time < ADMISSIBLE_MIN_MEDIAN_TIME_MIN:
        reasons.append(f"median_time_spent_min {median_time:.2f} < {ADMISSIBLE_MIN_MEDIAN_TIME_MIN}")
    if citation_rate < ADMISSIBLE_MIN_CITATION_RATE:
        reasons.append(f"citation_rate {citation_rate:.3f} < {ADMISSIBLE_MIN_CITATION_RATE}")
    if n and ai_counts.get("none", 0) != n:
        reasons.append("ai_assistance_not_declared_none")
    if len(set(ids)) != len(ids) or sorted(ids) != expected_ids:
        reasons.append("blinded_id_set_mismatch")

    out = {
        "n_rows": n,
        "n_expected_rows": 100,
        "missing_blinded_ids": sorted(set(expected_ids) - set(ids)),
        "duplicate_blinded_ids": len(ids) - len(set(ids)),
        "unknown_blinded_ids": missing_case,
        "flagged_rows": flagged_rows,
        "clean_rows": clean_rows,
        "flagged_row_fraction": flagged_fraction,
        "flags_by_type": dict(sorted(flag_counts.items())),
        "row_flags": row_flags,
        "engagement": {
            "rationale_chars_min": min(rationale_lens) if rationale_lens else 0,
            "rationale_chars_median": median_rationale,
            "rationale_chars_mean": (sum(rationale_lens) / len(rationale_lens)) if rationale_lens else 0.0,
            "rationale_chars_max": max(rationale_lens) if rationale_lens else 0,
            "rationale_under_100": sum(1 for x in rationale_lens if x < 100),
            "rationale_under_120": sum(1 for x in rationale_lens if x < GUIDELINE_RATIONALE_CHARS),
            "citation_rate": citation_rate,
            "candidate_case_mention_rate": (mentions / len(infos)) if infos else 0.0,
            "notes_filled": notes,
            "notes_rate": (notes / len(infos)) if infos else 0.0,
            "time_spent_total_min": sum(times) if times else 0.0,
            "time_spent_median_min": median_time,
            "time_rows_under_1min": sum(1 for t in times if t < 1.0),
            "time_rows_missing": n - len(times),
            "label_counts": dict(label_counts),
            "confidence_counts": dict(conf_counts),
            "ai_assistance_counts": dict(ai_counts),
            "discount_reason_codes": dict(discount_codes),
        },
        "admissible_as_evidence": len(reasons) == 0,
        "inadmissibility_reasons": reasons,
        "thresholds": {
            "min_rationale_chars_flag": MIN_RATIONALE_CHARS,
            "guideline_rationale_chars": GUIDELINE_RATIONALE_CHARS,
            "admissible_max_flagged_fraction": ADMISSIBLE_MAX_FLAGGED_FRACTION,
            "admissible_min_median_rationale": ADMISSIBLE_MIN_MEDIAN_RATIONALE,
            "admissible_min_median_time_min": ADMISSIBLE_MIN_MEDIAN_TIME_MIN,
            "admissible_min_citation_rate": ADMISSIBLE_MIN_CITATION_RATE,
        },
    }
    if mapping is not None:
        golds, preds = [], []
        for r in responses:
            bid = (r.get("blinded_id") or "").strip()
            if bid in mapping:
                golds.append(mapping[bid]["gold"])
                preds.append((r.get("annotator_label") or "").strip().upper())
        n_sc = len(golds)
        correct = sum(1 for g, p in zip(golds, preds) if g == p)
        tp = sum(1 for g, p in zip(golds, preds) if g == "YES" and p == "YES")
        fp = sum(1 for g, p in zip(golds, preds) if g == "NO" and p == "YES")
        fn = sum(1 for g, p in zip(golds, preds) if g == "YES" and p == "NO")
        tn = sum(1 for g, p in zip(golds, preds) if g == "NO" and p == "NO")
        kappa = bak.cohen_kappa(golds, preds) if n_sc else 0.0
        out["vs_author_gold"] = {
            "n_scored": n_sc,
            "correct": correct,
            "accuracy": correct / n_sc if n_sc else 0.0,
            "kappa": kappa,
            "confusion": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
        }
    return out


def to_markdown(result: dict, name: str = "") -> str:
    e = result["engagement"]
    lines = [
        "# VIGIL v2 structured annotation return — QA flags and scoring",
        "",
        f"File: `{name}`",
        "",
        "## Admissibility",
        "",
        f"- admissible_as_evidence: **{result['admissible_as_evidence']}**",
        f"- reasons: {', '.join(result['inadmissibility_reasons']) or 'none'}",
        f"- flagged rows: {result['flagged_rows']} / {result['n_rows']} "
        f"({result['flagged_row_fraction']:.3f}); clean rows: {result['clean_rows']}",
        "",
        "## Flags by type",
        "",
    ]
    for k, v in result["flags_by_type"].items() or [("none", 0)]:
        lines.append(f"- {k}: {v}")
    lines += [
        "",
        "## Participation metrics",
        "",
        f"- rationale chars: min {e['rationale_chars_min']}, median {e['rationale_chars_median']:.1f}, "
        f"mean {e['rationale_chars_mean']:.1f}, max {e['rationale_chars_max']} "
        f"(<100: {e['rationale_under_100']}, <120: {e['rationale_under_120']})",
        f"- rationale cites [Pn]: {e['citation_rate']:.3f}; mentions a candidate case name: "
        f"{e['candidate_case_mention_rate']:.3f}",
        f"- notes filled: {e['notes_filled']} ({e['notes_rate']:.3f})",
        f"- time spent: total {e['time_spent_total_min']:.1f} min, median {e['time_spent_median_min']:.2f} min/item, "
        f"items under 1 min: {e['time_rows_under_1min']}, missing: {e['time_rows_missing']}",
        f"- labels: {e['label_counts']}; confidence: {e['confidence_counts']}",
        f"- ai_assistance_declared: {e['ai_assistance_counts']}",
        f"- discount reason codes: {e['discount_reason_codes']}",
    ]
    if "vs_author_gold" in result:
        s = result["vs_author_gold"]
        lines += ["", "## Against author-confirmed gold (not independent labels)", "",
                  f"- accuracy {s['accuracy']:.3f} ({s['correct']}/{s['n_scored']}); kappa {s['kappa']:.4f}; "
                  f"TP/FP/FN/TN {s['confusion']['TP']}/{s['confusion']['FP']}/{s['confusion']['FN']}/{s['confusion']['TN']}"]
    return "\n".join(lines) + "\n"


def check_template(path: Path = TEMPLATE) -> dict:
    rows = _read_csv(path)
    assert len(rows) == 100, len(rows)
    assert list(rows[0].keys()) == V2_COLUMNS, list(rows[0].keys())
    assert [r["blinded_id"] for r in rows] == [f"VGL-{i:03d}" for i in range(1, 101)]
    for r in rows:
        for c in V2_COLUMNS[1:]:
            assert (r[c] or "").strip() == "", (r["blinded_id"], c, r[c])
    return {"n_rows": len(rows), "columns": V2_COLUMNS}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--responses", type=Path, default=DEFAULT_RESPONSES)
    ap.add_argument("--cases", type=Path, default=CASES)
    ap.add_argument("--confirmed", type=Path, default=CONFIRMED)
    ap.add_argument("--out-json", type=Path, default=None)
    ap.add_argument("--out-md", type=Path, default=None)
    ap.add_argument("--no-gold", action="store_true", help="skip the gold-mapping comparison")
    ap.add_argument("--check-template", action="store_true")
    args = ap.parse_args(argv)

    if args.check_template:
        print(json.dumps(check_template(), ensure_ascii=False))
        return 0

    cases = load_cases(args.cases)
    responses = _read_csv(args.responses)
    mapping = None
    if not args.no_gold and args.confirmed.exists():
        import score_human_100 as sh
        mapping, _ = sh.load_key(args.confirmed, None)
    result = score(responses, cases, mapping)
    result["responses_file"] = args.responses.name
    result["responses_sha256"] = bak._sha256(args.responses)
    if args.out_json is not None:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.out_md is not None:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(to_markdown(result, args.responses.name), encoding="utf-8")
    summary = {
        "n_rows": result["n_rows"],
        "flagged_rows": result["flagged_rows"],
        "admissible_as_evidence": result["admissible_as_evidence"],
        "flags_by_type": result["flags_by_type"],
        "engagement": result["engagement"],
    }
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
