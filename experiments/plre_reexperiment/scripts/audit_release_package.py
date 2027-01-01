#!/usr/bin/env python3
"""Release-package audit: what can be packaged safely and what is withheld, and why (offline).

Review question W1/W6 (reproducibility): the supplement provides the 100-pair
benchmark data, labels, scripts and the stored per-instance prediction files
(outputs/, not included in the 2027-01-02 anonymous snapshot; SHA-256 rows in
MANIFEST_SHA256.csv), while the full treatment graph,
per-edge extraction records, 600 gold spans, VIGIL-Dataset and P2 citator
content are not released.  This script audits the package boundary in literal terms:

  * which release-package artifacts are packaged (committed),
  * which are packaged as anonymized aggregate statistics only
    (data/extractor_span_summary_stats.csv, data/p2_citator_summary_stats.csv),
  * which are absent and the reason category
    (licensing, withheld-publication, lost, privacy/no private data exists),
  * and checks that the packaged summary statistics are internally consistent
    with the paper's reported numbers.

No network access and no model call.

Usage
  python scripts/audit_release_package.py \
      --exp-dir . \
      --out outputs/release_package_audit.md \
      --csv outputs/release_package_audit.csv \
      --json outputs/release_package_audit.json
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"{path}: missing or duplicate CSV headers")
        rows = []
        for line, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path}:{line}: unexpected CSV row width")
            rows.append(row)
        return rows


def num(x):
    try:
        value = float(x)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError):
        return None


def verify_summaries(exp: Path) -> dict:
    span = read_csv(exp / "data" / "extractor_span_summary_stats.csv")
    p2 = read_csv(exp / "data" / "p2_citator_summary_stats.csv")
    def index(rows, fields):
        indexed = {}
        for row in rows:
            key = tuple(row[field] for field in fields)
            if key in indexed:
                raise ValueError(f"Duplicate summary key: {key}")
            indexed[key] = row
        return indexed

    def ratio(row):
        numerator, denominator = num(row["numerator"]), num(row["denominator"])
        if numerator is None or denominator is None or denominator <= 0:
            raise ValueError("Invalid summary numerator or denominator")
        return numerator / denominator

    span_by = index(span, ("source", "relation"))
    p2_by = index(p2, ("metric", "relation_or_item"))
    checks = {}

    def chk(name, got, want, tol=1e-3):
        checks[name] = {"value": got, "expected": want,
                        "ok": (got is not None and abs(got - want) <= tol)}

    chk("gold_span_neg_micro_F1", num(span_by[("gold_600_spans", "Negative treatment (micro)")]["f1"]), 0.80)
    chk("gold_span_neg_micro_recall", num(span_by[("gold_600_spans", "Negative treatment (micro)")]["recall"]), 0.77)
    chk("keyword_baseline_F1", num(span_by[("gold_600_spans", "Keyword heuristic baseline (negative treatment micro)")]["f1"]), 0.52)
    # derived P2 rates recomputed from the raw counts in the summary file
    prec = p2_by[("edge_precision", "Negative treatment (micro)")]
    rec = p2_by[("edge_recall", "Negative treatment (micro)")]
    chk("p2_precision_from_counts", ratio(prec), 129 / 156, 1e-3)
    chk("p2_recall_from_counts", ratio(rec), 129 / 162, 1e-3)
    missed = p2_by[("missed_action_rate", "Negative treatment actions")]
    false = p2_by[("false_action_rate", "Action-changing false actions")]
    chk("p2_missed_rate_from_counts", ratio(missed), 33 / 162, 1e-3)
    chk("p2_false_rate_from_counts", ratio(false), 7 / 156, 1e-3)
    chk("p2_pit_accuracy", num(p2_by[("point_in_time_validity_accuracy", "Validity status")]["value"]), 0.88)
    chk("p2_date_error_median", num(p2_by[("action_date_error_median_days", "Action dates")]["value"]), 18.0)
    return {"span_rows": len(span), "p2_rows": len(p2), "checks": checks,
            "all_ok": all(c["ok"] for c in checks.values())}


def inventory(exp: Path) -> list[dict]:
    """Release-package artifacts and their literal package status."""
    def exists(*rels):
        return any((exp / r).exists() for r in rels)

    rows = [
        # (artifact, what reviewers asked, status, reason_category, evidence)
        ("100-pair confirmed benchmark (labels, passages, query dates)",
         "W1/W3/Q3", "packaged-committed", "public-court-records",
         "data/plre_test_100.confirmed.jsonl (100 pairs, 30 YES, 27 disputes)"),
        ("Per-instance predictions, 7 primary conditions x seeds + cross-model + open-weight + prospective",
         "W1/W4",
         "packaged-archive" if exists("outputs/preds_vigil_full_seed0.jsonl") else "absent",
         "released-archive" if exists("outputs/preds_vigil_full_seed0.jsonl") else "not-in-snapshot",
         "outputs/preds_*.jsonl, outputs/matched_gate/, outputs/crossmodel/, outputs/openweight/, outputs/prospective/ (231 files hashed in MANIFEST_SHA256.csv; not included in this 2027-01-02 snapshot; reproduce_vigil.py --mode full re-derives them once restored)"),
        ("49-authority treatment subgraph (nodes, edges, intervals, query states)",
         "W2", "packaged-committed", "public-court-records",
         "data/authority_graph_nodes.csv, authority_graph_edges.csv, authority_validity_intervals.csv, authority_query_states.csv"),
        ("Exact SHA-256 manifest and one-command reproduction",
         "Reproducibility", "packaged-committed", "derived",
         "experiments/plre_reexperiment/MANIFEST_SHA256.csv; reproduce_vigil.py"),
        ("Analysis and audit scripts (all offline)",
         "Reproducibility", "packaged-committed", "code",
         "experiments/plre_reexperiment/scripts/*.py; tests/*.py"),
        ("600-gold-span extractor aggregate statistics (P/R/F1 per relation + keyword baseline)",
         "W6", "packaged-summary-only", "withheld-publication",
         "data/extractor_span_summary_stats.csv (aggregate only; no span text, no per-span labels)"),
        ("P2 citator aggregate agreement statistics (per-relation P/R/F1, action counts, date error, PIT accuracy)",
         "W6", "packaged-summary-only", "licensing",
         "data/p2_citator_summary_stats.csv (aggregate only; no citator content, product name omitted)"),
        ("600 hand-labeled gold spans with per-span labels and per-span predictions",
         "W6/Q6", "absent", "withheld-publication",
         "not in repo or supplement: released with the dataset at publication; annotator count/guideline/IAA not recorded in retained record"),
        ("Per-edge extraction records and the 1,812-node / 4,760-edge global treatment graph",
         "W1/Q2", "absent", "withheld-publication",
         "not recomputable from the 49-authority subgraph; needed for a real extracted-status end-to-end run"),
        ("P2 citator raw agreement records, crosswalk and seeds",
         "W6", "absent", "licensing",
         "commercial citator content cannot be redistributed; crosswalk/seeds planned at publication"),
        ("VIGIL-Dataset (1,247 dockets, 8,934 documents, splits, seed lists, guidelines)",
         "W3/Reproducibility", "absent", "withheld-publication",
         "not used in any primary PLRE experiment; released at publication"),
        ("372-pair held-out PLRE file and its predictions",
         "Reproducibility", "absent", "lost",
         "lost on a failed disk; blank shells in tool/plre_test_shells_372.zip are not the data"),
        ("Prospective 100-pair / 28-dispute frozen set (proposed labels, 30 new authorities)",
         "W5/Q5", "packaged-committed", "public-court-records",
         "data/prospective/plre_prospective_candidates.jsonl + freeze manifest; its predictions are stored under outputs/prospective/ (SHA-256 in MANIFEST_SHA256.csv; not included in this snapshot)"),
        ("Independent multi-annotator labels for the 100 pairs",
         "W3/Q3", "absent", "requires-human",
         "frozen 100-pair blind packet is committed (human_eval_packet_100/) with one single-rater return (human_eval_packet_100/returns/; 71/100, kappa 0.303); no second rater, so multi-annotator labels are absent"),
        ("Frozen 100-pair blind human-evaluation packet (blank kit, hashes, protocol)",
         "W3", "packaged-committed", "no-private-data",
         "human_eval_packet_100/ + SHA-256 checksums; private key excluded; one single-rater return committed under returns/ with score report"),
    ]
    out = []
    for artifact, asked_by, status, reason, evidence in rows:
        out.append({"artifact": artifact, "asked_by": asked_by, "status": status,
                    "reason_or_category": reason, "evidence": evidence})
    return out


def compute(exp: Path) -> dict:
    ver = verify_summaries(exp)
    inv = inventory(exp)
    docs = []
    for rel, label in (
        ("data/extractor_span_summary_stats.csv", "gold-span summary stats"),
        ("data/p2_citator_summary_stats.csv", "P2 citator summary stats"),
        ("MANIFEST_SHA256.csv", "SHA-256 manifest"),
        ("ARTIFACT_AVAILABILITY.md", "artifact availability record"),
        ("reproduce_vigil.py", "one-command reproduction"),
    ):
        docs.append({"path": rel, "label": label, "present": (exp / rel).exists()})
    return {
        "analysis": "release_package_audit",
        "note": ("Literal package status for release-package artifacts; no file is claimed packaged "
                 "unless it exists in this checkout; aggregate-only summaries contain no citator content and no per-span text."),
        "summary_verification": ver,
        "documents": docs,
        "inventory": inv,
        "counts_by_status": {s: sum(1 for r in inv if r["status"] == s) for s in sorted({r["status"] for r in inv})},
        "counts_by_reason": {s: sum(1 for r in inv if r["reason_or_category"] == s) for s in sorted({r["reason_or_category"] for r in inv})},
    }


def render_md(res: dict) -> str:
    L = ["# Release-package audit: packagable vs. non-redistributable artifacts (offline)", ""]
    v = res["summary_verification"]
    L.append(f"Anonymized aggregate summaries verified: **{v['all_ok']}** "
             f"({len(v['checks'])} checks; span rows {v['span_rows']}, P2 rows {v['p2_rows']}).")
    L.append("")
    L.append("| Check | Value | Expected | OK |")
    L.append("|---|---:|---:|---|")
    for k, c in v["checks"].items():
        val = "n/a" if c["value"] is None else f"{c['value']:.4f}"
        L.append(f"| {k} | {val} | {c['expected']:.4f} | {c['ok']} |")
    L.append("")
    L.append("## Documents present")
    L.append("")
    for d in res["documents"]:
        L.append(f"- `{d['path']}` ({d['label']}): {'present' if d['present'] else 'MISSING'}")
    L.append("")
    L.append("## Artifact inventory")
    L.append("")
    L.append("| Artifact | Asked by | Status | Reason / category | Evidence |")
    L.append("|---|---|---|---|---|")
    for r in res["inventory"]:
        L.append(f"| {r['artifact']} | {r['asked_by']} | {r['status']} | {r['reason_or_category']} | {r['evidence']} |")
    L.append("")
    L.append("## Reading")
    L.append("")
    L.append("- Packaged: the 100-pair benchmark data and labels, the 49-authority subgraph, the prospective frozen set, "
             "the blind 100-pair packet, all scripts/tests and an exact SHA-256 manifest; plus two anonymized aggregate "
             "extractor summary tables in the committed data (per-relation P/R/F1 and P2 action counts — no citator content, no span text). "
             "Per-instance prediction files are stored under outputs/ (git-ignored in the repository) "
             "with SHA-256 rows in MANIFEST_SHA256.csv, but they are not included in this 2027-01-02 snapshot; "
             "reproduce_vigil.py --mode full re-derives the prediction-dependent numbers from them offline once restored.")
    L.append("- Not redistributable: P2 citator raw content and crosswalk (licensing), the global graph and per-edge extraction "
             "records, the 600 gold spans with per-span labels/predictions, and VIGIL-Dataset (all withheld for publication), "
             "the 372-pair file (lost), and independent multi-annotator labels (one single-rater return on the frozen 100-pair packet; no second rater yet, so multi-annotator labels remain pending).")
    L.append("- No private personal data is involved beyond party/counsel names in public court records; the span/P2 summary "
             "tables contain only aggregate numbers already reported in the paper.")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "value"])
        for k, c in res["summary_verification"]["checks"].items():
            w.writerow(["summary_check", k, json.dumps(c)])
        for d in res["documents"]:
            w.writerow(["document", d["path"], json.dumps(d)])
        for r in res["inventory"]:
            w.writerow(["inventory", r["artifact"], json.dumps(r)])
        w.writerow(["counts_by_status", "all", json.dumps(res["counts_by_status"])])
        w.writerow(["counts_by_reason", "all", json.dumps(res["counts_by_reason"])])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp-dir", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=Path("outputs/release_package_audit.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/release_package_audit.csv"))
    ap.add_argument("--json", type=Path, default=Path("outputs/release_package_audit.json"))
    args = ap.parse_args()
    try:
        res = compute(args.exp_dir)
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        ap.error(f"Cannot read release summary: {exc}")
    args.json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.csv, res)
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
