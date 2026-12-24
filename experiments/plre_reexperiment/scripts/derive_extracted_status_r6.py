#!/usr/bin/env python3
"""Stage A derivation (offline, deterministic): predicted edges -> extracted statuses.

Pre-registration: experiments/plre_reexperiment/extracted_status_r6_protocol.md

Rule (frozen):
  edge_date(e) = parsed(action_date) if it is a valid YYYY-MM-DD date,
                 otherwise decision_date(u) of the edge.
  kind(e)      = closing    for relation in {reverses, vacates, supersedes, not_followed}
                 narrowing  for relation == narrows
                 cautionary for relation == distinguishes
  status(v, t_q):
    if decision_date(v) > t_q:                              -> open   (not yet decided)
    elif any closing    edge into v with edge_date <= t_q:  -> closed
    elif any narrowing  edge into v with edge_date <= t_q:  -> narrowed
    elif any cautionary edge into v with edge_date <= t_q:  -> cautionary
    else:                                                   -> open

Inputs
  data/authorities_2020_2025.csv
  data/plre_test_100.confirmed.jsonl          (never modified)
  data/authority_query_states.csv
  data/authority_graph_edges.csv
  data/authorities_2020_2025.csv
  outputs/extracted_status/edge_extractions.jsonl

Outputs
  data/plre_test_100.extracted_status.jsonl   (new file; original fields kept,
                                              validity_status replaced; original
                                              value kept as validity_status_oracle)
  outputs/extracted_status/extracted_status_instances.csv   (243 passage instances)
  outputs/extracted_status/extracted_query_states.csv       (1,274 query-state cells)
  outputs/extracted_status/extracted_edges.csv              (predicted negative edges)
  outputs/extracted_status/derive_meta.json

Usage (from experiments/plre_reexperiment/):
  python scripts/derive_extracted_status_r6.py
"""
from __future__ import annotations

import csv
import datetime
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
EXP_OUT = HERE / "outputs" / "extracted_status"

CLOSING_RELATIONS = ("reverses", "vacates", "supersedes", "not_followed")
NARROWING_RELATIONS = ("narrows",)
CAUTIONARY_RELATIONS = ("distinguishes",)
NEGATIVE_RELATIONS = CLOSING_RELATIONS + NARROWING_RELATIONS + CAUTIONARY_RELATIONS
STATUSES = ("open", "narrowed", "cautionary", "closed")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def valid_iso_date(value) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.date.fromisoformat(value.strip()).isoformat()
    except Exception:  # noqa: BLE001
        return None


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def edge_kind(relation: str) -> str | None:
    if relation in CLOSING_RELATIONS:
        return "closing"
    if relation in NARROWING_RELATIONS:
        return "narrowing"
    if relation in CAUTIONARY_RELATIONS:
        return "cautionary"
    return None


def predicted_edges(authorities: dict[str, dict], records: list[dict]) -> list[dict]:
    edges = []
    for rec in records:
        rel = str(rec.get("relation", "none")).strip().lower()
        if rel not in NEGATIVE_RELATIONS or not rec.get("parse_ok", True):
            continue
        u = authorities[rec["u"]]
        v = authorities[rec["v"]]
        action = valid_iso_date(rec.get("action_date"))
        edge_date = action if action else u["decision_date"]
        edges.append({
            "u": rec["u"],
            "v": rec["v"],
            "relation": rel,
            "kind": edge_kind(rel),
            "action_date": action or "",
            "edge_date": edge_date,
            "edge_date_from_state_date": str(action is None).lower(),
            "quote": rec.get("quote", ""),
            "u_case_name": u["case_name"],
            "v_case_name": v["case_name"],
        })
    edges.sort(key=lambda e: (e["edge_date"], e["u"], e["v"]))
    return edges


def derive_status(doc_id: str, t_q: str, authorities: dict[str, dict],
                  edges_by_target: dict[str, list[dict]]) -> tuple[str, dict | None]:
    if authorities[doc_id]["decision_date"] > t_q:
        return "open", None
    for kind, status in (("closing", "closed"), ("narrowing", "narrowed"), ("cautionary", "cautionary")):
        hits = [e for e in edges_by_target.get(doc_id, []) if e["kind"] == kind and e["edge_date"] <= t_q]
        if hits:
            return status, min(hits, key=lambda e: (e["edge_date"], e["u"]))
    return "open", None


def main() -> None:
    auth_rows = list(csv.DictReader((DATA / "authorities_2020_2025.csv").open(encoding="utf-8")))
    authorities = {r["doc_id"]: r for r in auth_rows}
    assert len(authorities) == 49

    records = load_jsonl(EXP_OUT / "edge_extractions.jsonl")
    edges = predicted_edges(authorities, records)
    by_target: dict[str, list[dict]] = {}
    for e in edges:
        by_target.setdefault(e["v"], []).append(e)

    # --- 1. new data file (100 pairs, passages validity_status replaced) ---
    confirmed_path = DATA / "plre_test_100.confirmed.jsonl"
    confirmed_sha_before = sha256(confirmed_path)
    rows = load_jsonl(confirmed_path)
    assert len(rows) == 100
    out_rows = []
    instance_rows = []
    for row in rows:
        qd = row["query_date"]
        new_row = {}
        for k, val in row.items():
            if k != "passages":
                new_row[k] = val
        new_row["status_layer"] = "extracted_status_r6"
        new_passages = []
        for p in row["passages"]:
            doc = str(p["doc_id"])
            status, trig = derive_status(doc, qd, authorities, by_target)
            np = dict(p)
            np["validity_status_oracle"] = p.get("validity_status")
            np["validity_status"] = status
            new_passages.append(np)
            instance_rows.append({
                "pair_id": row["pair_id"],
                "dispute_id": row["dispute_id"],
                "query_date": qd,
                "doc_id": doc,
                "decision_date": p.get("decision_date"),
                "oracle_status": p.get("validity_status"),
                "extracted_status": status,
                "match": int(status == p.get("validity_status")),
                "trigger_edge": f"{trig['u']}->{trig['v']}:{trig['relation']}@{trig['edge_date']}" if trig else "",
            })
        new_row["passages"] = new_passages
        out_rows.append(new_row)

    extracted_path = DATA / "plre_test_100.extracted_status.jsonl"
    with extracted_path.open("w", encoding="utf-8") as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # --- 2. sidecars ---
    with (EXP_OUT / "extracted_status_instances.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["pair_id", "dispute_id", "query_date", "doc_id",
                                          "decision_date", "oracle_status", "extracted_status",
                                          "match", "trigger_edge"])
        w.writeheader()
        for r in instance_rows:
            w.writerow(r)

    with (EXP_OUT / "extracted_edges.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["u", "v", "relation", "kind", "action_date", "edge_date",
                                          "edge_date_from_state_date", "quote", "u_case_name", "v_case_name"])
        w.writeheader()
        for e in edges:
            w.writerow(e)

    # --- 3. 1,274 query-state cells (49 authorities x 26 query dates) ---
    qstates = list(csv.DictReader((DATA / "authority_query_states.csv").open(encoding="utf-8")))
    intervals = {r["doc_id"]: r for r in csv.DictReader(
        (DATA / "authority_validity_intervals.csv").open(encoding="utf-8"))}
    cell_rows = []
    for qs in qstates:
        doc = qs["doc_id"]
        qd = qs["query_date"]
        status, trig = derive_status(doc, qd, authorities, by_target)
        oracle_closed = str(qs["closed_at_tq"]).lower() == "true"
        decided = str(qs["decided"]).lower() == "true"
        # Oracle cell status: closed once the oracle interval closes; otherwise the
        # registry validity_status (open/narrowed/cautionary).
        reg_status = authorities[doc]["validity_status"]
        oracle_status = "closed" if oracle_closed else reg_status
        if not decided:
            oracle_status = "open"
            extracted_for_cell = "open"  # status rule already returns open if undecided
        else:
            extracted_for_cell = status
        cell_rows.append({
            "query_date": qd,
            "doc_id": doc,
            "decided": str(decided).lower(),
            "extracted_status": extracted_for_cell,
            "oracle_status": oracle_status,
            "oracle_closed_at_tq": str(oracle_closed).lower(),
            "extracted_closed": str(extracted_for_cell == "closed").lower(),
            "match_4class": int(extracted_for_cell == oracle_status),
            "match_closed_binary": int((extracted_for_cell == "closed") == oracle_closed),
            "trigger_edge": f"{trig['u']}->{trig['v']}:{trig['relation']}@{trig['edge_date']}" if trig else "",
        })
    with (EXP_OUT / "extracted_query_states.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["query_date", "doc_id", "decided", "extracted_status",
                                          "oracle_status", "oracle_closed_at_tq", "extracted_closed",
                                          "match_4class", "match_closed_binary", "trigger_edge"])
        w.writeheader()
        for r in cell_rows:
            w.writerow(r)

    confirmed_sha_after = sha256(confirmed_path)
    assert confirmed_sha_before == confirmed_sha_after, "original confirmed file must not change"
    meta = {
        "stage": "stage_a_derive",
        "protocol": "experiments/plre_reexperiment/extracted_status_r6_protocol.md",
        "n_edge_records": len(records),
        "n_edge_records_parse_failed": sum(1 for r in records if not r.get("parse_ok", True)),
        "n_predicted_negative_edges": len(edges),
        "predicted_relation_counts": {rel: sum(1 for e in edges if e["relation"] == rel)
                                      for rel in NEGATIVE_RELATIONS},
        "n_passage_instances": len(instance_rows),
        "n_passage_instances_match": sum(r["match"] for r in instance_rows),
        "status_counts_extracted": {s: sum(1 for r in instance_rows if r["extracted_status"] == s) for s in STATUSES},
        "status_counts_oracle": {s: sum(1 for r in instance_rows if r["oracle_status"] == s) for s in STATUSES},
        "n_query_state_cells": len(cell_rows),
        "n_query_state_cells_match_4class": sum(r["match_4class"] for r in cell_rows),
        "n_query_state_cells_match_closed_binary": sum(r["match_closed_binary"] for r in cell_rows),
        "confirmed_file_sha256": confirmed_sha_after,
        "extracted_file_sha256": sha256(extracted_path),
        "edge_extractions_sha256": sha256(EXP_OUT / "edge_extractions.jsonl") if (EXP_OUT / "edge_extractions.jsonl").exists() else None,
        "edge_records_file": "outputs/extracted_status/edge_extractions.jsonl",
    }
    (EXP_OUT / "derive_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("n_edge_records", "n_predicted_negative_edges",
                                            "n_passage_instances", "n_passage_instances_match",
                                            "status_counts_extracted", "status_counts_oracle",
                                            "n_query_state_cells_match_4class",
                                            "n_query_state_cells_match_closed_binary")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
