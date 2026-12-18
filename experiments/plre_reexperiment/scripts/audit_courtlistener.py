#!/usr/bin/env python3
"""Audit the 49-authority registry against the CourtListener REST API (v4).

For every authority in data/authorities_2020_2025.csv this script resolves the
decision on CourtListener (reporter citation lookup first, case-name search
second) and compares the returned cluster with the registry: decision date,
court, docket number, case name.  For the closed authorities it also reads the
citing-opinion list (``/opinions-cited/``) and checks whether the superseding
decision named in the registry's treatment note appears as a citing opinion in
CourtListener's citation graph.

CourtListener is a public federal/state case database with a citation graph;
it is not a commercial citator and its citation edges are incomplete (see the
report), so the output is a bibliographic cross-check, not a citator verdict.
State-court and non-US authorities in the registry are expected not to be
covered.

Requires COURTLISTENER_TOKEN in the environment (network access).

Usage
  python scripts/audit_courtlistener.py \
      --registry data/authorities_2020_2025.csv --out-dir outputs
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API = "https://www.courtlistener.com/api/rest/v4"
# Free-text query for the opinion that the registry's treatment note names as
# superseding the closed decision (search terms + court + date window).
SUPERSEDING = {
    "t_oracle_fedcir_2018": {
        "query": "Google Oracle America", "court": "scotus",
        "filed_after": "2021-04-01", "filed_before": "2021-04-10",
        "label": "Google LLC v. Oracle America, Inc. (2021-04-05)",
    },
    "t_fox_2015": {
        "query": "Fox News TVEyes", "court": "ca2",
        "filed_after": "2018-02-20", "filed_before": "2018-03-05",
        "label": "Fox News Network v. TVEyes (2d Cir. 2018-02-27)",
    },
    "d_gonzalez_2021": {
        "query": "Gonzalez Google", "court": "scotus",
        "filed_after": "2023-05-15", "filed_before": "2023-05-25",
        "label": "Gonzalez v. Google LLC (2023-05-18)",
    },
    "t_andersen_2023": {
        "query": "Andersen Stability AI", "court": "cand",
        "filed_after": "2024-08-01", "filed_before": "2024-08-20",
        "label": "Andersen v. Stability AI (2024-08-12)",
    },
    "t_rawstory_2024": {
        "query": "Intercept OpenAI", "court": "nysd",
        "filed_after": "2025-02-15", "filed_before": "2025-02-25",
        "label": "The Intercept Media v. OpenAI (2025-02-20)",
    },
}
CITATION_RE = re.compile(
    r"\b\d+\s+(?:F\.\s?(?:2d|3d|4th|Supp\.\s?(?:2d|3d)?)|U\.S\.|S\.\s?Ct\.)\s+\d+\b"
)
COURT_IDS = {
    "U.S. Supreme Court": "scotus", "2d Cir.": "ca2", "9th Cir.": "ca9", "Fed. Cir.": "cafc",
    "7th Cir.": "ca7", "N.D. Cal.": "cand", "S.D.N.Y.": "nysd", "D. Del.": "ded",
    "M.D. Fla.": "flmd", "E.D.N.Y.": "nyed", "N.D. Ill.": "ilnd", "Supreme Court of Illinois": "ill",
    "Superior Court of Gwinnett County, Georgia": "gagwinnett", "Civil Resolution Tribunal of British Columbia": "bccrt",
}
STOP = {"inc", "llc", "ltd", "corp", "co", "the", "of", "v", "no", "in", "re", "media", "group", "l.p."}


def _get(token: str, url: str) -> dict:
    req = urllib.request.Request(url, headers={"Authorization": f"Token {token}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def _post(token: str, url: str, body: dict) -> Any:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Authorization": f"Token {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def tokens(name: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", name.lower())
    return {w for w in words if w not in STOP and len(w) > 1}


def digits_docket(d: str) -> str:
    return re.sub(r"[^0-9a-z]", "", (d or "").lower())


def norm_court(c: str) -> str:
    return re.sub(r"[^a-z]", "", (c or "").lower())


def _numtoks(s: str) -> list[str]:
    return [t.lstrip("0") or "0" for t in re.findall(r"\d+", s or "")]


def overlap_docket(a: str, b: str) -> bool:
    """Compare docket strings ignoring punctuation and leading zeros.

    CourtListener writes dockets as ``C 24-05417 WHA`` or ``24 Civ. 01514``
    where the registry writes ``No. 3:24-cv-05417 (Alsup, J.)``; the numeric
    core (24 + 5417) is what has to agree.
    """
    na, nb = _numtoks(a), _numtoks(b)
    if not na or not nb:
        return False
    ca, cb = "".join(na), "".join(nb)
    if ca and cb and (ca == cb or ca in cb or cb in ca):
        return True
    return any(len(x) >= 3 and x in nb for x in na) or any(len(x) >= 3 and x in na for x in nb)


def search_opinions(token: str, query: str, extra: dict | None = None) -> list[dict]:
    params = {"q": query, "type": "o"}
    if extra:
        params.update(extra)
    url = f"{API}/search/?" + urllib.parse.urlencode(params)
    return _get(token, url).get("results", [])


def choose_cluster(row: dict, candidates: list[dict]) -> dict | None:
    """Pick the search cluster matching the registry row by date/name/docket."""
    want_tokens = tokens(row["case_name"])
    want_date = row["decision_date"]
    best = None
    best_score = -1
    for c in candidates:
        ct = tokens(c.get("caseName") or "")
        common = len(want_tokens & ct) / max(1, len(want_tokens))
        score = 0.0
        if c.get("dateFiled") == want_date:
            score += 4.0
        score += 2.0 * common
        if overlap_docket(row.get("docket", ""), c.get("docketNumber") or ""):
            score += 2.0
        if norm_court(row.get("court", ""))[:6] in norm_court(c.get("court_citation_string") or c.get("court") or ""):
            score += 1.0
        if score > best_score:
            best_score, best = score, c
    if best is None:
        return None
    # require date equality or strong name+docket agreement
    if best.get("dateFiled") == want_date or best_score >= 4.5:
        return best
    return None


def citing_opinion_ids(token: str, opinion_id: int, max_pages: int = 8) -> tuple[list[int], bool]:
    url = f"{API}/opinions-cited/?cited_opinion={opinion_id}"
    ids: list[int] = []
    pages = 0
    while url and pages < max_pages:
        d = _get(token, url)
        for r in d.get("results", []):
            m = re.search(r"/opinions/(\d+)/", r.get("citing_opinion", ""))
            if m:
                ids.append(int(m.group(1)))
        url = d.get("next")
        pages += 1
        time.sleep(0.1)
    return ids, bool(url)


def audit_row(token: str, row: dict, cache: dict) -> dict:
    key = row["doc_id"]
    hit = cache.get(key)
    if hit is not None:
        # A cached lookup is reusable only while the registry row it describes
        # is unchanged; if the registry was corrected, resolve the row again.
        if all(hit.get(k) == row.get(k) for k in
               ("case_name", "court", "docket", "decision_date", "validity_status")):
            if hit.get("cl_found"):
                hit["match_docket"] = overlap_docket(row.get("docket", ""), hit.get("cl_docket", ""))
            return hit
        cache.pop(key, None)

    result: dict[str, Any] = {
        "doc_id": key,
        "case_name": row["case_name"],
        "court": row["court"],
        "docket": row["docket"],
        "decision_date": row["decision_date"],
        "validity_status": row["validity_status"],
        "reporter_citation": "",
        "method": "",
        "cl_found": False,
        "cl_case_name": "",
        "cl_date": "",
        "cl_court": "",
        "cl_court_id": "",
        "cl_docket": "",
        "cl_citations": "",
        "cl_cluster_id": "",
        "cl_url": "",
        "match_date": False,
        "match_court": False,
        "match_docket": False,
        "match_name_overlap": 0.0,
        "cite_count": "",
        "citing_fetched": "",
        "citing_truncated": "",
        "superseding_label": "",
        "superseding_cluster_id": "",
        "superseding_in_citing_graph": "",
    }

    m = CITATION_RE.search(row.get("verification", ""))
    cands: list[dict] = []
    if m:
        result["reporter_citation"] = m.group(0).replace("  ", " ")
        try:
            payload = _post(token, f"{API}/citation-lookup/", {"text": result["reporter_citation"]})
            clusters = payload[0].get("clusters", []) if payload else []
            for cl in clusters:
                cands.append({
                    "caseName": cl.get("case_name", ""),
                    "dateFiled": cl.get("date_filed", ""),
                    "court_citation_string": "",
                    "court": "",
                    "docketNumber": "",
                    "citation": [f"{c.get('volume')} {c.get('reporter')} {c.get('page')}" for c in cl.get("citations", [])],
                    "cluster_id": cl.get("id"),
                    "absolute_url": cl.get("absolute_url", ""),
                    "opinions": [{"id": int(re.search(r"/opinions/(\d+)/", u).group(1))}
                                 for u in cl.get("sub_opinions", []) if re.search(r"/opinions/(\d+)/", u)],
                })
                # enrich with docket number and court id from the docket endpoint
                if cl.get("docket_id"):
                    try:
                        dk = _get(token, f"{API}/dockets/{cl['docket_id']}/")
                        cands[-1]["docketNumber"] = dk.get("docket_number", "")
                        cm = re.search(r"/courts/([^/]+)/?$", dk.get("court") or "")
                        cands[-1]["court_id"] = cm.group(1) if cm else ""
                    except Exception:  # noqa: BLE001
                        pass
            result["method"] = "citation-lookup"
        except Exception:  # noqa: BLE001
            result["method"] = "citation-lookup-error"

    # also run a name search (gives docketNumber, citeCount, opinion ids)
    q = " ".join(list(tokens(row["case_name"]))[:6])
    try:
        res = search_opinions(token, q, {
            "filed_after": row["decision_date"], "filed_before": row["decision_date"],
        })
        if not res:
            # widen by two days if the filer date differs by a day
            import datetime as _dt
            d0 = _dt.date.fromisoformat(row["decision_date"])
            res = search_opinions(token, q, {
                "filed_after": (d0 - _dt.timedelta(days=3)).isoformat(),
                "filed_before": (d0 + _dt.timedelta(days=3)).isoformat(),
            })
        if not result["cl_found"]:
            cands = cands + res
            if not result["method"]:
                result["method"] = "name-search"
    except Exception:  # noqa: BLE001
        res = []

    chosen = choose_cluster(row, cands)
    if chosen is not None:
        result["cl_found"] = True
        result["cl_case_name"] = chosen.get("caseName") or chosen.get("case_name") or ""
        result["cl_date"] = chosen.get("dateFiled") or chosen.get("date_filed") or ""
        result["cl_court"] = chosen.get("court_citation_string") or chosen.get("court_citation_string") or chosen.get("court") or ""
        court_id = chosen.get("court_id") or ""
        if not court_id and chosen.get("court"):
            mcid = re.search(r"/courts/([^/]+)/?$", str(chosen.get("court")))
            court_id = mcid.group(1) if mcid else ""
        result["cl_court_id"] = court_id
        want_id = COURT_IDS.get(row["court"], "")
        if want_id and court_id:
            result["cl_court"] = f"{result['cl_court']} ({court_id})" if result["cl_court"] else court_id
            result["match_court"] = (court_id == want_id)
        result["cl_docket"] = chosen.get("docketNumber") or ""
        result["cl_citations"] = "; ".join(chosen.get("citation") or [])
        result["cl_cluster_id"] = chosen.get("cluster_id") or chosen.get("id") or ""
        result["cl_url"] = chosen.get("absolute_url") or ""
        result["cite_count"] = chosen.get("citeCount", "")
        result["match_date"] = result["cl_date"] == row["decision_date"]
        if "cl_court_id" not in result:
            result["match_court"] = bool(result["cl_court"]) and (
                norm_court(row["court"])[:5] in norm_court(result["cl_court"])
                or norm_court(result["cl_court"])[:5] in norm_court(row["court"])
            )
        result["match_docket"] = overlap_docket(row.get("docket", ""), result["cl_docket"])
        result["match_name_overlap"] = round(
            len(tokens(row["case_name"]) & tokens(result["cl_case_name"])) / max(1, len(tokens(row["case_name"]))), 3
        )
        result["opinion_ids"] = [o.get("id") for o in chosen.get("opinions", []) if o.get("id")]

    # closed authorities: citing graph and the superseding decision
    if row["validity_status"] == "closed" and result["cl_found"] and result.get("opinion_ids"):
        op_ids = result["opinion_ids"]
        all_citing: set[int] = set()
        truncated = False
        for op in op_ids:
            try:
                ids, more = citing_opinion_ids(token, op)
                all_citing.update(ids)
                truncated = truncated or more
            except Exception:  # noqa: BLE001
                pass
        result["citing_fetched"] = len(all_citing)
        result["citing_truncated"] = truncated
        spec = SUPERSEDING.get(key) or SUPERSEDING.get(key.rstrip("b"))
        if spec:
            result["superseding_label"] = spec["label"]
            try:
                sup = search_opinions(token, spec["query"], {
                    "court": spec["court"], "filed_after": spec["filed_after"], "filed_before": spec["filed_before"],
                })
                if sup:
                    top = sup[0]
                    result["superseding_cluster_id"] = top.get("cluster_id", "")
                    sup_ids = {o.get("id") for o in top.get("opinions", []) if o.get("id")}
                    result["superseding_in_citing_graph"] = bool(sup_ids & all_citing)
            except Exception:  # noqa: BLE001
                pass

    cache[key] = result
    time.sleep(0.25)
    return result


def render_md(rows: list[dict]) -> str:
    found = [r for r in rows if r["cl_found"]]
    lines = [
        "# CourtListener audit of the 49-authority registry\n",
        "Bibliographic cross-check of `data/authorities_2020_2025.csv` against the CourtListener "
        "REST API v4 (citation lookup + opinion search + citing-opinion graph). "
        "CourtListener is a public case database, not a commercial citator; uncovered state or "
        "non-US decisions are expected.\n",
        f"- Authorities audited: {len(rows)}",
        f"- Resolved on CourtListener: {len(found)} / {len(rows)}",
        f"- Matched decision date: {sum(1 for r in found if r['match_date'])}",
        f"- Matched court: {sum(1 for r in found if r['match_court'])}",
        f"- Matched docket: {sum(1 for r in found if r['match_docket'])}",
        f"- Closed authorities resolved: {sum(1 for r in rows if r['validity_status']=='closed' and r['cl_found'])} / "
        f"{sum(1 for r in rows if r['validity_status']=='closed')}",
        f"- Closed authorities whose superseding decision appears in the citing graph: "
        f"{sum(1 for r in rows if r.get('superseding_in_citing_graph') is True)} / "
        f"{sum(1 for r in rows if r.get('superseding_label'))} (doc_id rows); distinct closed "
        f"decisions: {len({r['cl_cluster_id'] for r in rows if r['validity_status']=='closed' and r['cl_cluster_id']})}, "
        f"of which corroborated: {len({r['cl_cluster_id'] for r in rows if r.get('superseding_in_citing_graph') is True})}",
        f"- Docket strings that still differ after normalising punctuation and leading zeros: "
        f"{sum(1 for r in found if not r['match_docket'])}",
        "",
    ]
    docket_diffs = [r for r in found if not r["match_docket"]]
    if docket_diffs:
        lines.append("Docket strings that differ (registry vs CourtListener):")
        lines.append("")
        for r in docket_diffs:
            lines.append(f"- {r['doc_id']}: `{r['docket']}` vs `{r['cl_docket']}`")
    else:
        lines.append("Docket strings that differ (registry vs CourtListener): none")
    lines.append("")
    name_diffs = [r for r in found
                  if isinstance(r.get("match_name_overlap"), (int, float))
                  and r["match_name_overlap"] < 1.0]
    lines.append("Resolved records whose CourtListener caption differs from the registry case name:")
    lines.append("")
    if name_diffs:
        for r in name_diffs:
            lines.append(f"- {r['doc_id']}: `{r['case_name']}` vs `{r['cl_case_name']}` "
                         f"(cluster {r['cl_cluster_id']}, docket `{r['cl_docket']}`)")
    else:
        lines.append("- (none)")
    lines += [
        "",
        "| doc_id | status | found | CL date | CL court | CL docket | CL citation | supra in graph | method |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['doc_id']} | {r['validity_status']} | {'yes' if r['cl_found'] else 'no'} | {r['cl_date']} | "
            f"{r['cl_court']} | {r['cl_docket']} | {r['cl_citations']} | {r.get('superseding_in_citing_graph','')} | "
            f"{r['method']} |"
        )
    lines.append("")
    lines.append("## Closed authorities: citing graph\n")
    lines.append("| doc_id | case | CL cluster | citing opinions fetched | superseding decision | in citing graph |")
    lines.append("|---|---|---|---:|---|---|")
    for r in rows:
        if r["validity_status"] == "closed":
            lines.append(
                f"| {r['doc_id']} | {r['case_name']} | {r['cl_cluster_id']} | {r['citing_fetched']} | "
                f"{r['superseding_label']} | {r.get('superseding_in_citing_graph','')} |"
            )
    lines.append("")
    lines.append("## Authorities not resolved by CourtListener\n")
    for r in rows:
        if not r["cl_found"]:
            lines.append(f"- {r['doc_id']} — {r['case_name']} ({r['court']}, {r['decision_date']})")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", type=Path, default=Path("data/authorities_2020_2025.csv"))
    ap.add_argument("--out-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cache", type=Path, default=None,
                    help="JSON cache (default <out-dir>/courtlistener_cache.json)")
    args = ap.parse_args()
    token = os.environ.get("COURTLISTENER_TOKEN")
    if not token:
        raise SystemExit("COURTLISTENER_TOKEN is not set")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = args.cache or (args.out_dir / "courtlistener_cache.json")
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}

    with args.registry.open(newline="") as f:
        registry = list(csv.DictReader(f))
    rows = []
    for i, row in enumerate(registry, 1):
        rows.append(audit_row(token, row, cache))
        cache_path.write_text(json.dumps(cache, indent=1))
        print(f"[{i}/{len(registry)}] {row['doc_id']}: {'found' if rows[-1]['cl_found'] else 'not found'}", flush=True)

    out_csv = args.out_dir / "courtlistener_audit.csv"
    fields = [k for k in rows[0].keys() if k != "opinion_ids"]
    with out_csv.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    md = render_md(rows)
    (args.out_dir / "courtlistener_audit.md").write_text(md)
    (args.out_dir / "courtlistener_audit.json").write_text(json.dumps(rows, indent=1))
    print(md)


if __name__ == "__main__":
    main()
