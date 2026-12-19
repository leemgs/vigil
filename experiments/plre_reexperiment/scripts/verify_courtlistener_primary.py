#!/usr/bin/env python3
"""Validate and render the primary-record check of closed authorities.

outputs/courtlistener_audit.json is produced by ``audit_courtlistener.py``
(CourtListener REST API v4: bibliographic lookup and the citing-opinion graph).
That graph contains only the citations CourtListener extracted from opinion
text; a later opinion that refers to the earlier decision by slip-opinion name,
docket, or an unusual citation spelling can be absent from it.

outputs/courtlistener_primary_verification.json records a manual reading of the
CourtListener public opinion pages for the five distinct closed decisions of
the registry: whether a formal closing record exists, whether the primary text
records it, and why the citation graph does or does not hold the edge.  It is
evidence entered by hand from public pages (no API call, no commercial
citator), and this script checks it against the registry and the API audit so
that the two cannot drift apart.

Usage
  python scripts/verify_courtlistener_primary.py \
      --registry data/authorities_2020_2025.csv \
      --audit outputs/courtlistener_audit.json \
      --verification outputs/courtlistener_primary_verification.json \
      --out-md outputs/courtlistener_primary_verification.md
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() == "true"
    return bool(value)


def closed_clusters(audit_rows: list[dict]) -> dict[str, list[dict]]:
    """distinct closed clusters in the API audit -> the audit rows for them."""
    out: dict[str, list[dict]] = {}
    for r in audit_rows:
        if r.get("validity_status") != "closed":
            continue
        cid = str(r.get("cl_cluster_id") or r.get("cl_cluster_id", ""))
        if not cid:
            continue
        out.setdefault(cid, []).append(r)
    return out


def validate(registry: list[dict], audit: list[dict], verification: dict) -> list[str]:
    """Return a list of consistency problems (empty when the record is sound)."""
    problems: list[str] = []
    clusters = closed_clusters(audit)
    entries = verification.get("decisions", [])
    by_cluster = {str(d.get("cluster_id")): d for d in entries}

    if set(by_cluster) != set(clusters):
        problems.append(
            f"closed clusters in audit {sorted(clusters)} != verification {sorted(by_cluster)}"
        )

    closed_doc_ids = {r["doc_id"] for r in registry if r.get("validity_status") == "closed"}
    covered: list[str] = []
    for d in entries:
        cid = str(d.get("cluster_id"))
        covered.extend(d.get("doc_ids", []))
        rows = clusters.get(cid, [])
        if not rows:
            continue
        if not any(_as_bool(r.get("superseding_in_citing_graph")) == _as_bool(d.get("in_citing_graph"))
                   for r in rows):
            problems.append(f"cluster {cid}: in_citing_graph disagrees with the API audit")
        cites = {int(r["citing_fetched"]) for r in rows if str(r.get("citing_fetched", "")).strip()}
        if cites and int(d.get("citing_opinions_retrieved", -1)) not in cites:
            problems.append(f"cluster {cid}: citing_opinions_retrieved {d.get('citing_opinions_retrieved')} not in audit {sorted(cites)}")
        if not d.get("evidence"):
            problems.append(f"cluster {cid}: no evidence quotes recorded")
        if not d.get("relationship"):
            problems.append(f"cluster {cid}: relationship missing")
        if _as_bool(d.get("formal_supersession")):
            if not _as_bool(d.get("primary_text_confirms_closing")):
                problems.append(f"cluster {cid}: formal supersession without primary-text confirmation")
            if not _as_bool(d.get("in_citing_graph")) and not str(d.get("gap_reason", "")).strip():
                problems.append(f"cluster {cid}: absent from citation graph without a gap reason")
        else:
            if _as_bool(d.get("primary_text_confirms_closing")):
                problems.append(f"cluster {cid}: non-formal relationship cannot confirm a closing event")
            if not str(d.get("gap_reason", "")).strip():
                problems.append(f"cluster {cid}: conflict entry without an explanation")

    if sorted(covered) != sorted(closed_doc_ids):
        problems.append(
            f"closed doc_ids in registry {sorted(closed_doc_ids)} != verification {sorted(covered)}"
        )
    duplicates = sorted({x for x in covered if covered.count(x) > 1})
    if duplicates:
        problems.append(f"doc_ids listed more than once: {duplicates}")

    summary = verification.get("summary", {})
    confirmed = sum(1 for d in entries if _as_bool(d.get("formal_supersession"))
                    and _as_bool(d.get("primary_text_confirms_closing")))
    in_graph = sum(1 for d in entries if _as_bool(d.get("in_citing_graph")))
    conflicts = sum(1 for d in entries if not _as_bool(d.get("formal_supersession")))
    expected = {
        "distinct_closed_decisions": len(entries),
        "in_citation_graph": in_graph,
        "closing_event_confirmed_by_primary_text": confirmed,
        "same_district_conflict_not_formal_supersession": conflicts,
        "unresolved": len(entries) - confirmed - conflicts,
    }
    for key, want in expected.items():
        if summary.get(key) != want:
            problems.append(f"summary {key}={summary.get(key)!r}, recomputed {want}")
    return problems


def render_md(verification: dict) -> str:
    s = verification["summary"]
    lines: list[str] = []
    lines.append("# CourtListener primary-record check of the five closed decisions\n")
    lines.append(f"Accessed: {verification.get('accessed', '')}. "
                 f"{verification.get('source', '')}\n")
    lines.append(verification.get("note", "") + "\n")
    lines.append("## Summary\n")
    lines.append(f"- Distinct closed decisions: {s['distinct_closed_decisions']}")
    lines.append(f"- Closing record present in the API citation graph: {s['in_citation_graph']} / {s['distinct_closed_decisions']}")
    lines.append(f"- Closing event confirmed from the primary opinion text: "
                 f"{s['closing_event_confirmed_by_primary_text']} / {s['distinct_closed_decisions']}")
    lines.append(f"- Same-district contrary ruling (not a formal supersession): "
                 f"{s['same_district_conflict_not_formal_supersession']} / {s['distinct_closed_decisions']}")
    lines.append(f"- Unresolved: {s['unresolved']}\n")
    lines.append("## Decisions\n")
    lines.append("| Closed decision | CL cluster | Citing opinions | In citing graph | Closing record | Relationship | Primary text |")
    lines.append("|---|---:|---:|---|---|---|---|")
    for d in verification.get("decisions", []):
        lines.append(
            f"| {d.get('decision', '')} | {d.get('cluster_id', '')} | "
            f"{d.get('citing_opinions_retrieved', '')} | "
            f"{'yes' if _as_bool(d.get('in_citing_graph')) else 'no'} | "
            f"{d.get('closing_record', '')} | {d.get('relationship', '')} | "
            f"{'yes' if _as_bool(d.get('primary_text_confirms_closing')) else 'no'} |"
        )
    lines.append("")
    lines.append("## Evidence quoted from the primary records\n")
    for d in verification.get("decisions", []):
        lines.append(f"### {d.get('decision', '')}")
        if d.get("url"):
            lines.append(f"- Closed decision page: {d['url']}")
        if d.get("closing_url"):
            lines.append(f"- Closing record page: {d['closing_url']}")
        lines.append(f"- Registry treatment note: {d.get('treatment_note', '')}")
        for quote in d.get("evidence", []):
            lines.append(f"- \u201c{quote}\u201d")
        if d.get("gap_reason"):
            lines.append(f"- Why the citation graph lacks the edge: {d['gap_reason']}")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", type=Path, default=Path("data/authorities_2020_2025.csv"))
    ap.add_argument("--audit", type=Path, default=Path("outputs/courtlistener_audit.json"))
    ap.add_argument("--verification", type=Path, default=Path("outputs/courtlistener_primary_verification.json"))
    ap.add_argument("--out-md", type=Path, default=Path("outputs/courtlistener_primary_verification.md"))
    args = ap.parse_args()

    with args.registry.open(newline="") as f:
        registry = list(csv.DictReader(f))
    audit = json.loads(args.audit.read_text())
    verification = json.loads(args.verification.read_text())
    problems = validate(registry, audit, verification)
    if problems:
        for p in problems:
            print("PROBLEM:", p)
        raise SystemExit(1)
    md = render_md(verification)
    args.out_md.write_text(md)
    print(f"ok: {len(verification['decisions'])} closed decisions; wrote {args.out_md}")
    print(md)


if __name__ == "__main__":
    main()
