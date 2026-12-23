#!/usr/bin/env python3
"""Validate the prospective (unseen) PLRE candidate set and its freeze manifest.

Checks:
  * 100 rows, pair_id plre_p00001..plre_p00100, unique
  * five archetypes x 20 rows
  * gold / suggested_gold in {YES, NO}; label_status == "proposed"
  * non-empty proposal_rationale on every row
  * 28 dispute clusters (>= 27 required by the 200-pair/54-dispute design),
    with zero overlap with the 27 disputes, 49 authority doc_ids, CourtListener
    cluster ids, case names and dockets of the primary 100-pair benchmark
  * >=1 passage per row, valid validity_status, ranks contiguous, scores
    strictly decreasing, every passage decision_date <= query_date
  * every passage carries courtlistener_id, courtlistener_url, verified_at
    that agree with the prospective authority registry
  * every registry authority is a real CourtListener cluster id (URL pattern)
  * calibration split = 20 rows and contains both gold classes
  * freeze manifest SHA-256 values match the committed files and the frozen
    rule / prospective protocol hashes are the unchanged committed values
  * the primary 100-pair file and support_gate_frozen_rule.json keep their
    original SHA-256 (they must not be modified)

Exit code 0 on success, 1 on any failure.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PROSP = DATA / "prospective"
DEFAULT = PROSP / "plre_prospective_candidates.jsonl"

ARCHETYPES = {
    "training-data ingestion",
    "output reproduction",
    "model-weight release",
    "deployment / product liability",
    "privacy / publicity",
}
VALIDITY = {"open", "closed", "narrowed", "cautionary", "unknown"}
PRIMARY_100_SHA = "f642fd29879ac2768bfd2359312b64f48c73ed4dca686bc005b18cec7e8de6c6"
FROZEN_RULE_FILE_SHA = "26ed88d31614d17294bc549f45c039f4333d59017cf70c3e41fbd4a3c13274d5"
RULE_SHA = "4953d2040070d7776dd4a1d0a4796ae16e2c83317f6397dadde10dfe35efe582"
PROTO_SHA = "d19641de9e8f88b2b82e96baf783d3ad043e321a04c635afba96f6bd578e4130"
THEORIES = {"YES", "NO"}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_sha256(obj) -> str:
    s = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def parse_iso(value: str, where: str, errors: list[str]):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except Exception:
        errors.append(f"{where}: invalid ISO date {value!r}")
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=DEFAULT)
    args = ap.parse_args()
    errors: list[str] = []
    rows: list[dict] = []
    with args.data.open(encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                errors.append(f"line {i}: invalid JSON ({exc})")

    # --- files present -----------------------------------------------------
    paths = {
        "jsonl": args.data,
        "registry": PROSP / "prospective_authorities_registry.csv",
        "disputes": PROSP / "prospective_dispute_clusters.csv",
        "manifest": PROSP / "prospective_freeze_manifest.json",
    }
    for name, p in paths.items():
        if not p.exists():
            errors.append(f"missing {name}: {p}")
    if errors:
        print("\n".join(errors))
        return 1

    # --- primary files untouched ------------------------------------------
    if sha256_file(DATA / "plre_test_100.confirmed.jsonl") != PRIMARY_100_SHA:
        errors.append("data/plre_test_100.confirmed.jsonl SHA-256 changed")
    if sha256_file(DATA / "support_gate_frozen_rule.json") != FROZEN_RULE_FILE_SHA:
        errors.append("data/support_gate_frozen_rule.json file SHA-256 changed")
    rule_doc = json.loads((DATA / "support_gate_frozen_rule.json").read_text(encoding="utf-8"))
    if canonical_sha256(rule_doc["frozen_rule"]) != RULE_SHA:
        errors.append("frozen rule canonical hash changed")
    if canonical_sha256(rule_doc["prospective_protocol"]) != PROTO_SHA:
        errors.append("prospective protocol canonical hash changed")

    # --- registry ----------------------------------------------------------
    registry = {r["doc_id"]: r for r in csv.DictReader(
        (PROSP / "prospective_authorities_registry.csv").open(encoding="utf-8"))}
    if len(registry) != 30:
        errors.append(f"registry has {len(registry)} authorities, expected 30")
    for doc_id, a in registry.items():
        if a["validity_status"] not in VALIDITY:
            errors.append(f"authority {doc_id}: bad validity_status {a['validity_status']!r}")
        if not a["courtlistener_id"].isdigit():
            errors.append(f"authority {doc_id}: bad courtlistener_id {a['courtlistener_id']!r}")
        if a["courtlistener_id"] not in a["courtlistener_url"]:
            errors.append(f"authority {doc_id}: URL does not contain cluster id")
        if not a["verified_at"] or not a["case_name"] or not a["decision_date"]:
            errors.append(f"authority {doc_id}: missing provenance field")
        parse_iso(a["decision_date"], f"authority {doc_id}", errors)

    # --- primary overlap ---------------------------------------------------
    primary = [json.loads(l) for l in
               (DATA / "plre_test_100.confirmed.jsonl").open(encoding="utf-8") if l.strip()]
    p_disputes = {r["dispute_id"] for r in primary}
    p_docs = {p["doc_id"] for r in primary for p in r["passages"]}
    p_auth = {r["doc_id"] for r in csv.DictReader(
        (DATA / "authorities_2020_2025.csv").open(encoding="utf-8"))}
    p_case = {r["case_name"].lower().strip() for r in csv.DictReader(
        (DATA / "authorities_2020_2025.csv").open(encoding="utf-8"))}
    p_dock = {r["docket"].lower().strip() for r in csv.DictReader(
        (DATA / "authorities_2020_2025.csv").open(encoding="utf-8")) if r["docket"]}
    audit_path = ROOT / "outputs" / "courtlistener_audit.json"
    p_cl = set()
    if audit_path.exists():
        try:
            p_cl = {str(r.get("cl_cluster_id")) for r in json.loads(audit_path.read_text())
                    if r.get("cl_cluster_id")}
        except Exception:
            pass
    n_disputes = {r.get("dispute_id") for r in rows}
    n_docs = {p.get("doc_id") for r in rows for p in r.get("passages", [])}
    n_cl = {p.get("courtlistener_id") for r in rows for p in r.get("passages", [])}
    if p_disputes & n_disputes:
        errors.append(f"dispute overlap with primary set: {sorted(p_disputes & n_disputes)}")
    if (p_docs | p_auth) & n_docs:
        errors.append(f"doc_id overlap with primary set: {sorted((p_docs | p_auth) & n_docs)}")
    if p_cl & n_cl:
        errors.append(f"CourtListener cluster overlap with primary set: {sorted(p_cl & n_cl)}")
    n_case = {a["case_name"].lower().strip() for a in registry.values()}
    if p_case & n_case:
        errors.append(f"case-name overlap with primary registry: {sorted(p_case & n_case)}")
    n_dock = {a["docket"].lower().strip() for a in registry.values() if a["docket"]}
    if p_dock & n_dock:
        errors.append(f"docket overlap with primary registry: {sorted(p_dock & n_dock)}")
    if len(n_disputes) < 27:
        errors.append(f"only {len(n_disputes)} new dispute clusters, need >= 27")

    # --- shape -------------------------------------------------------------
    if len(rows) != 100:
        errors.append(f"expected 100 rows, found {len(rows)}")
    expected_ids = [f"plre_p{i:05d}" for i in range(1, 101)]
    if [r.get("pair_id") for r in rows] != expected_ids:
        errors.append("pair_id sequence is not plre_p00001..plre_p00100")

    arch_counts = Counter(r.get("product_archetype") for r in rows)
    for arch in ARCHETYPES:
        if arch_counts.get(arch, 0) != 20:
            errors.append(f"archetype {arch!r}: {arch_counts.get(arch, 0)} rows, expected 20")
    if set(arch_counts) - ARCHETYPES:
        errors.append(f"unknown archetypes: {sorted(set(arch_counts) - ARCHETYPES)}")

    cal = [r for r in rows if r.get("prospective_split") == "calibration"]
    if len(cal) != 20:
        errors.append(f"calibration split has {len(cal)} rows, expected 20")
    if {r.get("gold") for r in cal} != {"YES", "NO"}:
        errors.append("calibration split must contain both YES and NO gold rows")
    if any(r.get("prospective_split") not in {"calibration", "heldout"} for r in rows):
        errors.append("bad prospective_split value")

    # --- per row -----------------------------------------------------------
    for r in rows:
        pid = r.get("pair_id", "<no id>")
        for field in ("dispute_id", "product_attribute", "risk_theory", "query_date",
                      "product_archetype", "proposal_rationale", "primary_courtlistener_id",
                      "primary_courtlistener_url", "primary_case_name",
                      "primary_decision_date", "verified_at"):
            if not r.get(field):
                errors.append(f"{pid}: empty field {field}")
        if r.get("label_status") != "proposed":
            errors.append(f"{pid}: label_status is not 'proposed'")
        if r.get("gold") not in THEORIES or r.get("suggested_gold") != r.get("gold"):
            errors.append(f"{pid}: bad gold/suggested_gold")
        qd = parse_iso(r.get("query_date", ""), f"{pid}.query_date", errors)
        passages = r.get("passages") or []
        if not (2 <= len(passages) <= 4):
            errors.append(f"{pid}: {len(passages)} passages (expected 2-4)")
        if len({p.get("doc_id") for p in passages}) != len(passages):
            errors.append(f"{pid}: duplicate passage doc_id")
        prev_score = None
        for j, p in enumerate(passages, start=1):
            for field in ("doc_id", "case_name", "decision_date", "court", "text",
                          "validity_status", "courtlistener_id", "courtlistener_url",
                          "verified_at"):
                if not p.get(field):
                    errors.append(f"{pid}.passage{j}: empty field {field}")
            if p.get("rank") != j:
                errors.append(f"{pid}.passage{j}: rank {p.get('rank')} != {j}")
            if p.get("validity_status") not in VALIDITY:
                errors.append(f"{pid}.passage{j}: bad validity_status {p.get('validity_status')!r}")
            if prev_score is not None and not (float(p.get("score", 0)) < prev_score):
                errors.append(f"{pid}.passage{j}: scores not strictly decreasing")
            prev_score = float(p.get("score", 0))
            pd = parse_iso(p.get("decision_date", ""), f"{pid}.passage{j}", errors)
            if qd and pd and pd > qd:
                errors.append(f"{pid}.passage{j}: decision_date {pd} > query_date {qd}")
            reg = registry.get(p.get("doc_id"))
            if reg is None:
                errors.append(f"{pid}.passage{j}: doc_id {p.get('doc_id')} not in registry")
            else:
                for k_row, k_reg in (("case_name", "case_name"), ("decision_date", "decision_date"),
                                     ("court", "court"), ("validity_status", "validity_status"),
                                     ("courtlistener_id", "courtlistener_id"),
                                     ("courtlistener_url", "courtlistener_url")):
                    if str(p.get(k_row)) != str(reg.get(k_reg)):
                        errors.append(f"{pid}.passage{j}: {k_row} disagrees with registry")
        # first passage provenance must match the row-level provenance
        if passages:
            first = passages[0]
            if (r.get("primary_courtlistener_id") != first.get("courtlistener_id")
                    or r.get("primary_courtlistener_url") != first.get("courtlistener_url")
                    or r.get("primary_case_name") != first.get("case_name")
                    or r.get("primary_decision_date") != first.get("decision_date")):
                errors.append(f"{pid}: row-level provenance does not match passage 1")

    if len(list(csv.DictReader((PROSP / "prospective_dispute_clusters.csv").open(encoding="utf-8")))) != len(n_disputes):
        errors.append("dispute cluster CSV count disagrees with the rows")

    # --- freeze manifest ---------------------------------------------------
    man = json.loads((PROSP / "prospective_freeze_manifest.json").read_text(encoding="utf-8"))
    if man.get("frozen_rule_sha256") != RULE_SHA:
        errors.append("manifest frozen_rule_sha256 mismatch")
    if man.get("prospective_protocol_sha256") != PROTO_SHA:
        errors.append("manifest prospective_protocol_sha256 mismatch")
    for fname, digest in man.get("files", {}).items():
        p = PROSP / fname
        if not p.exists():
            errors.append(f"manifest file missing: {fname}")
        elif sha256_file(p) != digest:
            errors.append(f"manifest hash mismatch for {fname}")
    if man.get("counts", {}).get("pairs") != len(rows):
        errors.append("manifest pair count mismatch")
    if man.get("counts", {}).get("disputes") != len(n_disputes):
        errors.append("manifest dispute count mismatch")

    # all authorities must be used at least once
    used = {p.get("doc_id") for r in rows for p in r.get("passages", [])}
    unused = sorted(set(registry) - used)
    if unused:
        errors.append(f"registry authorities never used: {unused}")

    if errors:
        print(f"FAILED ({len(errors)} errors)")
        for e in errors:
            print(" -", e)
        return 1

    print("OK: 100 prospective pairs,", len(n_disputes), "disputes,", len(registry),
          "authorities; no overlap with the primary 100-pair set; freeze manifest verified.")
    print("archetypes:", dict(arch_counts))
    print("gold:", dict(Counter(r.get("gold") for r in rows)),
          "| calibration:", len(cal),
          "| statuses:", dict(Counter(a["validity_status"] for a in registry.values())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
