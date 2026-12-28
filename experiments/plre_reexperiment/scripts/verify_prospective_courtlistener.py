#!/usr/bin/env python3
"""Re-verify the prospective authority registry against the CourtListener REST API v4.

For every row of ``data/prospective/prospective_authorities_registry.csv`` this
script fetches ``/api/rest/v4/clusters/<courtlistener_id>/`` and its docket and
checks case name (token overlap), decision date, docket number (where the
registry has one) and court id.  It writes a JSON report and exits non-zero if
any authority is missing or its decision date disagrees.

Requires COURTLISTENER_TOKEN in the environment.

Usage
  python scripts/verify_prospective_courtlistener.py \
      --registry data/prospective/prospective_authorities_registry.csv \
      --out data/prospective/prospective_courtlistener_verification.json
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://www.courtlistener.com/api/rest/v4"
STOP = {"inc", "llc", "ltd", "corp", "co", "the", "of", "v", "no", "in", "re",
        "pbc", "company", "corporation"}


def _get(token: str, url: str) -> dict:
    req = urllib.request.Request(url, headers={"Authorization": f"Token {token}"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode())
        except Exception:
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))
    return {}


def tokens(name: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", (name or "").lower())
            if w not in STOP and len(w) > 1}


def numtoks(s: str) -> list[str]:
    return [t.lstrip("0") or "0" for t in re.findall(r"\d+", s or "")]


def _name_overlap(reg: str, cl: str) -> float:
    tr, tc = tokens(reg), tokens(cl)
    if tr:
        return round(len(tr & tc) / len(tr), 3)
    # short captions such as "In re S.B." have no token after stop-word removal
    norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
    return 1.0 if norm(reg) == norm(cl) else 0.0


def overlap_docket(a: str, b: str) -> bool:
    na, nb = numtoks(a), numtoks(b)
    if not na or not nb:
        return False
    return any(len(x) >= 2 and x in nb for x in na) or any(len(y) >= 2 and y in na for y in nb)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", type=Path,
                    default=Path("data/prospective/prospective_authorities_registry.csv"))
    ap.add_argument("--out", type=Path,
                    default=Path("data/prospective/prospective_courtlistener_verification.json"))
    args = ap.parse_args()
    token = os.environ.get("COURTLISTENER_TOKEN")
    if not token:
        raise SystemExit("COURTLISTENER_TOKEN is not set")

    rows = list(csv.DictReader(args.registry.open(encoding="utf-8")))
    out = []
    failures = []
    for i, a in enumerate(rows, 1):
        cid = a["courtlistener_id"]
        rec = {"doc_id": a["doc_id"], "courtlistener_id": cid,
               "registry_case_name": a["case_name"], "registry_date": a["decision_date"],
               "registry_docket": a.get("docket", ""), "checked_at":
               datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        try:
            c = _get(token, f"{API}/clusters/{cid}/")
            dk = _get(token, c["docket"]) if c.get("docket") else {}
            court_id = ""
            if dk.get("court"):
                m = re.search(r"/courts/([^/]+)/?$", dk["court"])
                court_id = m.group(1) if m else ""
            rec.update({
                "cl_case_name": c.get("case_name"),
                "cl_date_filed": c.get("date_filed"),
                "cl_docket_number": dk.get("docket_number", ""),
                "cl_court_id": court_id,
                "cl_citation": ", ".join(
                    f"{x.get('volume')} {x.get('reporter')} {x.get('page')}"
                    for x in c.get("citations", []) if isinstance(x, dict)),
                "cl_url": "https://www.courtlistener.com" + (c.get("absolute_url") or ""),
                "found": bool(c.get("id")),
                "match_date": c.get("date_filed") == a["decision_date"],
                "name_overlap": _name_overlap(a["case_name"], c.get("case_name", "")),
                "match_docket": (overlap_docket(a.get("docket", ""), dk.get("docket_number", ""))
                                 if a.get("docket") else None),
            })
            if not rec["found"]:
                failures.append(f"{a['doc_id']}: cluster {cid} not found")
            if not rec["match_date"]:
                failures.append(f"{a['doc_id']}: date {rec['cl_date_filed']} != {a['decision_date']}")
            if rec["name_overlap"] < 0.5:
                failures.append(f"{a['doc_id']}: weak case-name match {rec['name_overlap']}")
            if a.get("docket") and rec["match_docket"] is False:
                failures.append(f"{a['doc_id']}: docket {rec['cl_docket_number']} != {a['docket']}")
        except Exception as e:  # noqa: BLE001
            rec["error"] = repr(e)
            failures.append(f"{a['doc_id']}: {e!r}")
        out.append(rec)
        print(f"[{i}/{len(rows)}] {a['doc_id']}: {rec.get('cl_case_name','?')[:70]} "
              f"date={rec.get('cl_date_filed')} match={rec.get('match_date')}", flush=True)
        time.sleep(0.3)

    report = {
        "checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "registry": str(args.registry),
        "n_authorities": len(rows),
        "n_found": sum(1 for r in out if r.get("found")),
        "n_date_match": sum(1 for r in out if r.get("match_date")),
        "n_docket_match": sum(1 for r in out if r.get("match_docket") is True),
        "failures": failures,
        "authorities": out,
    }
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"found {report['n_found']}/{report['n_authorities']}, "
          f"date match {report['n_date_match']}/{report['n_authorities']}, "
          f"docket match {report['n_docket_match']}, failures {len(failures)}")
    print("wrote", args.out)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
