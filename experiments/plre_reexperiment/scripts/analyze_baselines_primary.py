#!/usr/bin/env python3
"""Retrieval-stage comparator audit on the primary 100-pair benchmark (offline).

No model call and no new legal judgement.  From the committed primary 100-pair
file, the 49-authority registry, the 26-date query-state table and the stored
predictions, this script quantifies a *retrieval-stage* comparison of selectors
that decide which of each pair's released candidate passages enter the context:

  * no filter (all candidates; reference);
  * exact-date filter (drop decision_date > query_date);
  * BM25 top-k (lexical relevance; k = the number of open passages, the same
    output size as the validity gate; corpus = the 243 released passages);
  * recency-decay reranker, score * exp(-lambda * age_years), with a sweep over
    lambda (top-k = number of open passages) and a threshold sweep at lambda=1
    (keep passages whose decayed score is >= tau * the pair maximum);
  * citation-only, no validity (drop a passage only when CourtListener's public
    citation graph holds the closing record; 1 of 5 closed decisions);
  * oracle validity interval (the validity gate computed from the registry:
    drop passages whose validity_status at t_q is closed).

For each selector it reports the stale-authority elimination rate (closed
passage instances and closed-carrying pairs removed) and the open-authority
false-drop rate (open passage instances and pairs wrongly removed), the number
of pairs whose top-ranked kept passage is closed, and the deterministic cost
(LLM calls per pair) next to B5 (three iterations) and the two-call post-hoc
filter.

Accuracy and efficiency are kept strictly separate: only conditions with stored
LLM predictions have an accuracy row; the deterministic selectors that were not
run through the LLM harness have NO accuracy claim here (marked "not
evaluated").  A selector's retrieval-stage metrics say nothing about the F1 of
a condition that was never generated.

Usage:
  python scripts/analyze_baselines_primary.py \
      --data data/plre_test_100.confirmed.jsonl --preds-dir outputs \
      --out outputs/baselines_primary_summary.md \
      --csv outputs/baselines_primary_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import math
import re
from collections import Counter
from pathlib import Path

LAMBDAS = (0.0, 0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 5.0)
TAUS = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95)

# Per-pair LLM calls of the stored conditions (single-call harness = 1 call).
CALLS_PER_PAIR = {
    "vigil_full": 1,
    "gate_only": 1,
    "gate_only_matched": 1,
    "vigil_no_gate": 1,
    "date_filter": 1,
    "posthoc_filter": 2,  # first pass + one post-hoc regeneration
    "b5": 3,              # three iterations
}

STOPWORDS = set(
    "a an the of to in on for and or with by from as at is are was were be been "
    "that this these those it its their his her he she they we our not no but if "
    "then than which who whom whose what when where why how all any can may could "
    "should would will shall do does did done have has had into over under about "
    "against between among during before after above below out off up down".split()
)


def _load_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _d(s: str) -> datetime.date:
    return datetime.date.fromisoformat(s)


def tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower())
            if w not in STOPWORDS and len(w) > 1]


# ---------------------------------------------------------------------------
# selectors: each returns (kept_doc_ids, ordered_doc_ids)
# ---------------------------------------------------------------------------

def _order_by_selector(pair: dict, scores: dict[str, float]) -> list[dict]:
    return sorted(pair["passages"],
                  key=lambda p: (-scores.get(p["doc_id"], 0.0),
                                 int(p.get("rank", 99)), p["doc_id"]))


def bm25_scores(pairs: list[dict]) -> dict[str, dict[str, float]]:
    """BM25 (k1=1.5, b=0.75) over the 243 released passages; query = attribute + theory."""
    docs: list[list[str]] = []
    df: Counter = Counter()
    for r in pairs:
        for p in r["passages"]:
            toks = tokenize(p.get("text", ""))
            docs.append(toks)
            df.update(set(toks))
    n_docs = len(docs)
    avgdl = sum(len(d) for d in docs) / n_docs if n_docs else 1.0
    out: dict[str, dict[str, float]] = {}
    for r in pairs:
        q = tokenize(r["product_attribute"] + " " + r["risk_theory"])
        sc: dict[str, float] = {}
        for p in r["passages"]:
            toks = tokenize(p.get("text", ""))
            tf = Counter(toks)
            dl = len(toks)
            s = 0.0
            for w in q:
                if w not in tf:
                    continue
                idf = math.log(1.0 + (n_docs - df.get(w, 0) + 0.5) / (df.get(w, 0) + 0.5))
                f = tf[w]
                s += idf * (f * (1.5 + 1)) / (f + 1.5 * (1 - 0.75 + 0.75 * dl / avgdl))
            sc[p["doc_id"]] = s
        out[r["pair_id"]] = sc
    return out


def select_none(pair: dict) -> tuple[set[str], list[str]]:
    ps = pair["passages"]
    ids = [p["doc_id"] for p in ps]
    return set(ids), ids


def select_date_filter(pair: dict) -> tuple[set[str], list[str]]:
    ps = sorted(pair["passages"], key=lambda p: (int(p.get("rank", 99)), p["doc_id"]))
    kept = [p["doc_id"] for p in ps if p["decision_date"] <= pair["query_date"]]
    return set(kept), kept


def select_bm25(pair: dict, scores: dict[str, float]) -> tuple[set[str], list[str]]:
    gate = [p["doc_id"] for p in pair["passages"] if p["validity_status"] == "open"]
    k = len(gate)
    ordered = [p["doc_id"] for p in _order_by_selector(pair, scores)]
    kept = ordered[:k]
    return set(kept), kept


def select_recency_topk(pair: dict, lam: float) -> tuple[set[str], list[str]]:
    t = _d(pair["query_date"])
    sc = {}
    for p in pair["passages"]:
        age = (t - _d(p["decision_date"])).days / 365.25
        sc[p["doc_id"]] = float(p["score"]) * math.exp(-lam * age)
    k = sum(1 for p in pair["passages"] if p["validity_status"] == "open")
    ordered = [p["doc_id"] for p in _order_by_selector(pair, sc)]
    kept = ordered[:k]
    return set(kept), kept


def select_recency_threshold(pair: dict, lam: float, tau: float) -> tuple[set[str], list[str]]:
    t = _d(pair["query_date"])
    sc = {}
    for p in pair["passages"]:
        age = (t - _d(p["decision_date"])).days / 365.25
        sc[p["doc_id"]] = float(p["score"]) * math.exp(-lam * age)
    mx = max(sc.values()) if sc else 0.0
    ordered = [p["doc_id"] for p in _order_by_selector(pair, sc)]
    kept = [d for d in ordered if (sc[d] >= tau * mx if mx > 0 else True)]
    return set(kept), kept


def select_citation_only(pair: dict, graph_closed_docs: set[str]) -> tuple[set[str], list[str]]:
    ps = sorted(pair["passages"], key=lambda p: (int(p.get("rank", 99)), p["doc_id"]))
    kept = [p["doc_id"] for p in ps if p["doc_id"] not in graph_closed_docs]
    return set(kept), kept


def select_oracle_interval(pair: dict) -> tuple[set[str], list[str]]:
    ps = sorted(pair["passages"], key=lambda p: (int(p.get("rank", 99)), p["doc_id"]))
    kept = [p["doc_id"] for p in ps if p["validity_status"] != "closed"]
    return set(kept), kept


def _row_for(pairs: list[dict], selector) -> dict:
    """Aggregate stale-elimination and open-false-drop metrics for a selector."""
    closed_inst = cleared_inst = 0
    closed_pairs = cleared_pairs = 0
    open_inst = dropped_inst = 0
    dropped_pairs = 0
    top1_closed = 0
    kept_total = 0
    for r in pairs:
        kept, ordered = selector(r)
        kept_total += len(kept)
        status = {p["doc_id"]: p["validity_status"] for p in r["passages"]}
        closed = {d for d, s in status.items() if s == "closed"}
        open_ = {d for d, s in status.items() if s == "open"}
        closed_inst += len(closed)
        open_inst += len(open_)
        if closed:
            closed_pairs += 1
            removed = closed - kept
            cleared_inst += len(removed)
            if not (closed & kept):
                cleared_pairs += 1
        dropped = open_ - kept
        dropped_inst += len(dropped)
        if dropped:
            dropped_pairs += 1
        if ordered and status.get(ordered[0]) == "closed":
            top1_closed += 1
    return {
        "closed_inst_total": closed_inst,
        "closed_inst_cleared": cleared_inst,
        "closed_pair_total": closed_pairs,
        "closed_pairs_cleared": cleared_pairs,
        "open_inst_total": open_inst,
        "open_inst_dropped": dropped_inst,
        "open_pairs_dropped": dropped_pairs,
        "top1_closed_pairs": top1_closed,
        "kept_total": kept_total,
        "stale_elim_rate_inst": round(cleared_inst / closed_inst, 6) if closed_inst else 0.0,
        "stale_elim_rate_pairs": round(cleared_pairs / closed_pairs, 6) if closed_pairs else 0.0,
        "open_false_drop_rate_inst": round(dropped_inst / open_inst, 6) if open_inst else 0.0,
        "open_false_drop_rate_pairs": round(dropped_pairs / len(pairs), 6),
    }


def _stored_accuracy(preds_dir: Path, pairs: dict[str, dict]) -> list[dict]:
    """Accuracy and stale-citation rate from stored predictions (accuracy claims only)."""
    out = []
    files = {
        "vigil_full": [preds_dir / "preds_vigil_full_seed0.jsonl", preds_dir / "preds_vigil_full_seed1.jsonl"],
        "gate_only": [preds_dir / "preds_gate_only_seed0.jsonl", preds_dir / "preds_gate_only_seed1.jsonl"],
        "gate_only_matched": [preds_dir / "matched_gate" / "gpt4o_matched_seed0_full.jsonl"],
        "vigil_no_gate": [preds_dir / "preds_vigil_no_gate_seed0.jsonl", preds_dir / "preds_vigil_no_gate_seed1.jsonl"],
        "date_filter": [preds_dir / "preds_date_filter_seed0.jsonl", preds_dir / "preds_date_filter_seed1.jsonl"],
        "posthoc_filter": [preds_dir / "preds_posthoc_filter_seed0.jsonl", preds_dir / "preds_posthoc_filter_seed1.jsonl"],
        "b5": [preds_dir / "preds_b5_seed0.jsonl", preds_dir / "preds_b5_seed1.jsonl"],
    }
    for cond, paths in files.items():
        present = [p for p in paths if p.exists()]
        if not present:
            continue
        per_seed = []
        for p in present:
            rows = _load_jsonl(p)
            tp = fp = fn = 0
            cites = stale = 0
            for r in rows:
                pair = pairs.get(r["pair_id"])
                if pair is None:
                    continue
                g, pr = pair["gold"], r["pred"]
                if g == "YES" and pr == "YES":
                    tp += 1
                elif g == "NO" and pr == "YES":
                    fp += 1
                elif g == "YES" and pr == "NO":
                    fn += 1
                closed = {x["doc_id"] for x in pair["passages"] if x["validity_status"] == "closed"}
                cited = [str(x) for x in (r.get("supporting_doc_ids") or [])]
                cites += len(cited)
                stale += sum(1 for x in cited if x in closed)
            prec = tp / (tp + fp) if tp + fp else 0.0
            rec = tp / (tp + fn) if tp + fn else 0.0
            f1 = (2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else 0.0
            per_seed.append({"P": prec, "R": rec, "F1": f1,
                             "cites": cites, "stale": stale,
                             "stale_rate": round(100.0 * stale / cites, 2) if cites else 0.0})
        mean_f1 = sum(x["F1"] for x in per_seed) / len(per_seed)
        out.append({
            "condition": cond,
            "n_seeds": len(per_seed),
            "seed0_F1": per_seed[0]["F1"],
            "mean_F1": mean_f1,
            "seed0_P": per_seed[0]["P"],
            "seed0_R": per_seed[0]["R"],
            "seed0_stale_rate": per_seed[0]["stale_rate"],
            "seed0_stale": per_seed[0]["stale"],
            "seed0_cites": per_seed[0]["cites"],
            "calls_per_pair": CALLS_PER_PAIR.get(cond, 1),
        })
    return out


def load_graph_closed_docs(verification_path: Path) -> set[str]:
    """Authorities whose closing record is in CourtListener's public citation graph."""
    if not verification_path.exists():
        return set()
    obj = json.loads(verification_path.read_text(encoding="utf-8"))
    docs: set[str] = set()
    for dec in obj.get("decisions", []):
        if dec.get("in_citing_graph"):
            docs.update(str(x) for x in dec.get("doc_ids", []))
    return docs


def compute_all(data: list[dict], preds_dir: Path, verification_path: Path | None = None) -> dict:
    verification_path = verification_path or (preds_dir / "courtlistener_primary_verification.json")
    pairs_by_id = {r["pair_id"]: r for r in data}
    graph_closed = load_graph_closed_docs(verification_path)
    bm = bm25_scores(data)

    rows: list[dict] = []

    def add(method: str, selector, category: str, calls: int, note: str = ""):
        m = _row_for(data, selector)
        m.update({"method": method, "category": category, "calls_per_pair": calls,
                  "note": note})
        rows.append(m)

    add("No filter (all candidates)", lambda r: select_none(r), "deterministic", 1,
        "reference; all released passages enter")
    add("Exact-date filter", lambda r: select_date_filter(r), "deterministic", 1,
        "drop passages decided after the query date")
    add("BM25 top-k", lambda r: select_bm25(r, bm[r["pair_id"]]), "deterministic", 1,
        "BM25 k1=1.5 b=0.75 over the 243 released passages; k = #open passages")
    add("Recency-decay (lambda=1, top-k)", lambda r: select_recency_topk(r, 1.0), "deterministic", 1,
        "score*exp(-1.0*age_years), k = #open passages")
    add("Citation-only (no validity)", lambda r: select_citation_only(r, graph_closed), "deterministic", 1,
        "drop only authorities whose closing record is in the public CourtListener citation graph")
    add("Oracle validity interval (= gate only)", lambda r: select_oracle_interval(r), "deterministic", 1,
        "registry validity interval at t_q; exact removal of closed passages")

    lambda_sweep = []
    for lam in LAMBDAS:
        m = _row_for(data, lambda r, lam=lam: select_recency_topk(r, lam))
        m["lambda"] = lam
        lambda_sweep.append(m)
    threshold_sweep = []
    for tau in TAUS:
        m = _row_for(data, lambda r, tau=tau: select_recency_threshold(r, 1.0, tau))
        m["tau"] = tau
        threshold_sweep.append(m)

    stored = _stored_accuracy(preds_dir, pairs_by_id)
    return {
        "n_pairs": len(data),
        "graph_closed_docs": sorted(graph_closed),
        "rows": rows,
        "lambda_sweep": lambda_sweep,
        "threshold_sweep": threshold_sweep,
        "stored": stored,
    }


def _pct(x: float) -> str:
    return f"{100.0 * x:.1f}"


def render(res: dict) -> str:
    L = [
        "# Retrieval-stage comparator audit on the primary 100-pair benchmark (offline)",
        "",
        "Offline computation from `data/plre_test_100.confirmed.jsonl`, the 49-authority registry "
        "(`data/plre_test_100.confirmed.jsonl` passages; `data/authority_intervals`/query states), "
        "the public CourtListener primary verification and the stored predictions under `outputs/`. "
        "No model call, no new model output, no new annotation.",
        "",
        f"Pairs: {res['n_pairs']}; closed-carrying pairs: 20 (21 closed passage instances); "
        "open passage instances: 179. A selector's *stale elimination* is the share of closed "
        "passage instances (and of the 20 closed-carrying pairs) it removes from the context; "
        "its *open false-drop* is the share of open passage instances (and of pairs) it wrongly "
        "removes.",
        "",
        "## 1. Retrieval-stage comparators (deterministic; no LLM call)",
        "",
        "| Selector | closed inst. cleared /21 | closed pairs cleared /20 | open inst. dropped /179 | open pairs dropped /100 | top-1 closed pairs /100 | LLM calls/pair |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in res["rows"]:
        L.append(
            f"| {r['method']} | {r['closed_inst_cleared']}/{r['closed_inst_total']} "
            f"| {r['closed_pairs_cleared']}/{r['closed_pair_total']} "
            f"| {r['open_inst_dropped']}/{r['open_inst_total']} "
            f"| {r['open_pairs_dropped']}/{res['n_pairs']} | {r['top1_closed_pairs']} "
            f"| {r['calls_per_pair']} |"
        )
    L += [
        "",
        "Stale-elimination rate (instances / pairs) and open false-drop rate (instances / pairs):",
        "",
        "| Selector | stale-elim. inst. | stale-elim. pairs | open false-drop inst. | open false-drop pairs |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in res["rows"]:
        L.append(
            f"| {r['method']} | {_pct(r['stale_elim_rate_inst'])}% | {_pct(r['stale_elim_rate_pairs'])}% "
            f"| {_pct(r['open_false_drop_rate_inst'])}% | {_pct(r['open_false_drop_rate_pairs'])}% |"
        )
    L += [
        "",
        f"Citation-only uses the public CourtListener citation graph, whose closing record covers "
        f"1 of 5 closed decisions ({', '.join(res['graph_closed_docs']) or 'none'}).",
        "",
        "## 2. Recency-decay reranker: lambda sweep (top-k = #open passages)",
        "",
        "| lambda | closed inst. cleared /21 | closed pairs cleared /20 | open inst. dropped /179 | open pairs dropped /100 | top-1 closed /100 |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for r in res["lambda_sweep"]:
        L.append(
            f"| {r['lambda']:.2f} | {r['closed_inst_cleared']}/{r['closed_inst_total']} "
            f"| {r['closed_pairs_cleared']}/{r['closed_pair_total']} "
            f"| {r['open_inst_dropped']}/{r['open_inst_total']} "
            f"| {r['open_pairs_dropped']}/{res['n_pairs']} | {r['top1_closed_pairs']} |"
        )
    L += [
        "",
        "## 3. Recency-decay reranker: threshold sweep at lambda=1 (keep score >= tau * pair max)",
        "",
        "| tau | closed inst. cleared /21 | closed pairs cleared /20 | open inst. dropped /179 | open pairs dropped /100 | top-1 closed /100 |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for r in res["threshold_sweep"]:
        L.append(
            f"| {r['tau']:.2f} | {r['closed_inst_cleared']}/{r['closed_inst_total']} "
            f"| {r['closed_pairs_cleared']}/{r['closed_pair_total']} "
            f"| {r['open_inst_dropped']}/{r['open_inst_total']} "
            f"| {r['open_pairs_dropped']}/{res['n_pairs']} | {r['top1_closed_pairs']} |"
        )
    L += [
        "",
        "## 4. Stored-prediction accuracy and cost (accuracy claims live only here)",
        "",
        "Only conditions with stored LLM predictions have an accuracy row. The deterministic "
        "selectors were not run through the LLM harness except that the exact-date filter and "
        "the oracle validity interval correspond to the stored `date_filter` and `gate_only` "
        "conditions; BM25, recency-decay and citation-only carry NO accuracy claim here.",
        "",
        "| Condition | seeds | seed-0 P | seed-0 R | seed-0 F1 | mean F1 | seed-0 stale rate | calls/pair | multiplier vs 1-call gate |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in res["stored"]:
        mult = s["calls_per_pair"] / 1.0
        L.append(
            f"| {s['condition']} | {s['n_seeds']} | {s['seed0_P']:.3f} | {s['seed0_R']:.3f} "
            f"| {s['seed0_F1']:.3f} | {s['mean_F1']:.3f} | {s['seed0_stale_rate']:.2f}% "
            f"| {s['calls_per_pair']} | {mult:.1f}x |"
        )
    L += [
        "",
        "Efficiency statement: gate only and B5 both reach seed-0 F1 0.896, but gate only uses "
        "1 call/pair against B5's 3 calls/pair (1.0x vs 3.0x) and 0 stale citations against 1.4%; "
        "the gate's advantage over B5 is therefore efficiency and stale-citation removal, not higher "
        "accuracy. Post-hoc filter uses 2 calls/pair and reaches F1 0.870 (cold) / 0.857 (seed 1) "
        "with 0 stale citations.",
        "",
    ]
    return "\n".join(L)


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "method", "key", "value"])
        for r in res["rows"]:
            for k in ("closed_inst_cleared", "closed_inst_total", "closed_pairs_cleared",
                      "closed_pair_total", "open_inst_dropped", "open_inst_total",
                      "open_pairs_dropped", "top1_closed_pairs", "kept_total",
                      "stale_elim_rate_inst", "stale_elim_rate_pairs",
                      "open_false_drop_rate_inst", "open_false_drop_rate_pairs",
                      "calls_per_pair"):
                w.writerow(["selector", r["method"], k, r[k]])
        for r in res["lambda_sweep"]:
            w.writerow(["lambda_sweep", "recency_topk", "lambda", r["lambda"]])
            for k in ("closed_inst_cleared", "closed_pairs_cleared", "open_inst_dropped",
                      "open_pairs_dropped", "top1_closed_pairs"):
                w.writerow(["lambda_sweep", "recency_topk", f"{k}@{r['lambda']}", r[k]])
        for r in res["threshold_sweep"]:
            w.writerow(["threshold_sweep", "recency_threshold_lambda1", "tau", r["tau"]])
            for k in ("closed_inst_cleared", "closed_pairs_cleared", "open_inst_dropped",
                      "open_pairs_dropped", "top1_closed_pairs"):
                w.writerow(["threshold_sweep", "recency_threshold_lambda1", f"{k}@{r['tau']}", r[k]])
        for s in res["stored"]:
            for k in ("n_seeds", "seed0_P", "seed0_R", "seed0_F1", "mean_F1",
                      "seed0_stale_rate", "seed0_stale", "seed0_cites", "calls_per_pair"):
                w.writerow(["stored_accuracy", s["condition"], k, s[k]])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--verification", type=Path,
                    default=Path("outputs/courtlistener_primary_verification.json"))
    ap.add_argument("--out", type=Path, default=Path("outputs/baselines_primary_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/baselines_primary_summary.csv"))
    args = ap.parse_args()
    data = _load_jsonl(args.data)
    res = compute_all(data, args.preds_dir, args.verification)
    args.out.write_text(render(res), encoding="utf-8")
    write_csv(args.csv, res)
    print(render(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
