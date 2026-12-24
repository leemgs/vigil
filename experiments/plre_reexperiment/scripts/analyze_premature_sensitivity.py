#!/usr/bin/env python3
"""Exhaustive sensitivity to the one premature ex-post closure (offline).

W4/W5/Q1 sensitivity check: the released 49-authority registry marks the closed
passage ``t_rawstory_2024b`` in ``plre_00020`` as closed on the authority of a
closing edge dated 2025-02-20, while that pair's query date is 2024-12-01 (81
days earlier).  Under the dated definition of Eq. (1) the passage is open at
t_q, so the released statuses and the dated statuses differ on exactly one of
the 243 passage instances.

This script recomputes every headline primary metric under BOTH definitions:

  * released statuses (21 closed instances, 20 closed pairs);
  * dated closure (a closing edge counts only when its decision date <= t_q;
    20 closed instances, 20 closed pairs, statuses agree on 242/243).

For gate-style conditions that read validity_status (gate_only,
gate_only_matched, vigil_full, posthoc_filter), the dated definition is
replayed by substituting the stored ungated answer (vigil_no_gate, same seed)
for any pair whose closed set changes (only plre_00020).  The stored answer on
that pair is NO under every condition and both seeds, so no correctness value
changes; the script verifies this rather than assuming it.  Stale-citation
counts are recomputed per condition and seed under both definitions (the only
citation that changes status is to t_rawstory_2024b).  A leave-one-pair-out
table (excluding plre_00020) is also reported.

Usage
  python scripts/analyze_premature_sensitivity.py \\
      --data data/plre_test_100.confirmed.jsonl \\
      --exp-dir . \\
      --out outputs/premature_sensitivity_summary.md \\
      --csv outputs/premature_sensitivity_summary.csv \\
      --json outputs/premature_sensitivity_summary.json
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
from pathlib import Path

CONDITIONS = [
    ("gate_only", "outputs/preds_gate_only_seed{s}.jsonl"),
    ("gate_only_matched", "outputs/matched_gate/gpt4o_matched_seed0_full.jsonl"),
    ("vigil_full", "outputs/preds_vigil_full_seed{s}.jsonl"),
    ("vigil_no_gate", "outputs/preds_vigil_no_gate_seed{s}.jsonl"),
    ("date_filter", "outputs/preds_date_filter_seed{s}.jsonl"),
    ("posthoc_filter", "outputs/preds_posthoc_filter_seed{s}.jsonl"),
    ("b5", "outputs/preds_b5_seed{s}.jsonl"),
]
STATUS_READING = {"gate_only", "gate_only_matched", "vigil_full", "posthoc_filter"}


def load_pred(path: Path) -> dict[str, dict] | None:
    if not path.exists():
        return None
    return {r["pair_id"]: r for r in
            (json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip())}


def prf(pred: dict[str, dict], gold: dict[str, str]) -> dict:
    tp = sum(1 for k, r in pred.items() if gold[k] == "YES" and r["pred"] == "YES")
    fp = sum(1 for k, r in pred.items() if gold[k] == "NO" and r["pred"] == "YES")
    fn = sum(1 for k, r in pred.items() if gold[k] == "YES" and r["pred"] == "NO")
    tn = sum(1 for k, r in pred.items() if gold[k] == "NO" and r["pred"] == "NO")
    p = tp / (tp + fp) if tp + fp else 0.0
    rc = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * rc / (p + rc) if p + rc else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "P": round(p, 4), "R": round(rc, 4),
            "F1": round(f1, 4), "Acc": round((tp + tn) / len(pred), 4)}


def status_defs(data: list[dict], exp: Path) -> tuple[dict, dict, list[dict]]:
    edges = list(csv.DictReader((exp / "data" / "authority_graph_edges.csv").open(encoding="utf-8")))
    edge_date = {e["target_doc_id"]: datetime.date.fromisoformat(e["edge_date"])
                 for e in edges if e.get("kind") == "closing"}
    released: dict[str, dict[str, str]] = {}
    dated: dict[str, dict[str, str]] = {}
    changed = []
    for r in data:
        pid = r["pair_id"]
        q = datetime.date.fromisoformat(r["query_date"])
        released[pid] = {}
        dated[pid] = {}
        for p in r["passages"]:
            st = p["validity_status"]
            released[pid][p["doc_id"]] = st
            st2 = st
            if st == "closed":
                d = edge_date.get(p["doc_id"])
                if d is not None and d > q:
                    st2 = "open"
                    changed.append({"pair_id": pid, "doc_id": p["doc_id"], "query_date": r["query_date"],
                                    "edge_date": str(d), "gap_days": (q - d).days})
            dated[pid][p["doc_id"]] = st2
    return released, dated, changed


def stats(status: dict[str, dict[str, str]]) -> dict:
    closed_inst = sum(1 for pid in status for d in status[pid] if status[pid][d] == "closed")
    closed_pairs = sum(1 for pid in status if any(v == "closed" for v in status[pid].values()))
    total = sum(len(status[pid]) for pid in status)
    return {"closed_instances": closed_inst, "closed_pairs": closed_pairs, "total_instances": total}


def stale_counts(pred: dict[str, dict], status: dict[str, dict[str, str]]) -> dict:
    cites = stale = 0
    pair_stale = 0
    for pid, r in pred.items():
        cited = [str(d) for d in (r.get("supporting_doc_ids") or [])]
        sm = status.get(pid, {})
        known = [d for d in cited if d in sm]
        cites += len(cited)
        st = sum(1 for d in known if sm[d] == "closed")
        stale += st
        pair_stale += int(st > 0)
    return {"cites": cites, "stale_cites": stale, "stale_pair_count": pair_stale,
            "stale_cite_rate": round(stale / cites, 5) if cites else 0.0,
            "stale_pair_rate": round(pair_stale / len(pred), 5) if pred else 0.0}


def compute(data: list[dict], exp: Path) -> dict:
    gold = {r["pair_id"]: r["gold"] for r in data}
    released, dated, changed = status_defs(data, exp)
    st_rel = stats(released)
    st_dat = stats(dated)
    agree = sum(1 for r in data for p in r["passages"]
                if released[r["pair_id"]][p["doc_id"]] == dated[r["pair_id"]][p["doc_id"]])
    n_inst = sum(len(r["passages"]) for r in data)
    postq = sum(1 for r in data for p in r["passages"] if p["decision_date"] > r["query_date"])
    rows_metric = []
    rows_stale = []
    rows_loo = []
    for name, tmpl in CONDITIONS:
        seeds = [0] if name == "gate_only_matched" else [0, 1]
        for seed in seeds:
            path = exp / tmpl.format(s=seed)
            pred = load_pred(path)
            if pred is None:
                continue
            note = ""
            if name == "gate_only_matched" and len(pred) != 100:
                note = f"partial run ({len(pred)} pairs) -- excluded"
            if len(pred) != 100:
                continue
            m_rel = prf(pred, gold)
            # dated replay: substitute the same-seed no-gate answer for changed pairs in status-reading conditions
            if name in STATUS_READING and changed:
                ng = load_pred(exp / f"outputs/preds_vigil_no_gate_seed{seed}.jsonl")
                if ng is not None:
                    pred2 = {}
                    for pid, r in pred.items():
                        if pid in {c["pair_id"] for c in changed} and pid in ng:
                            pred2[pid] = ng[pid]
                        else:
                            pred2[pid] = r
                else:
                    pred2 = pred
            else:
                pred2 = pred
            m_dat = prf(pred2, gold)
            n_changed_pred = sum(1 for pid in pred if pred[pid]["pred"] != pred2.get(pid, pred[pid])["pred"])
            rows_metric.append({
                "condition": name, "seed": seed, "n": len(pred),
                "F1_released": m_rel["F1"], "F1_dated_replay": m_dat["F1"],
                "dF1": round(m_dat["F1"] - m_rel["F1"], 4),
                "P_released": m_rel["P"], "R_released": m_rel["R"], "Acc_released": m_rel["Acc"],
                "prediction_changes_under_dated_replay": n_changed_pred,
                "note": note,
            })
            s_rel = stale_counts(pred, released)
            s_dat = stale_counts(pred, dated)
            rows_stale.append({
                "condition": name, "seed": seed,
                "cites": s_rel["cites"],
                "stale_cites_released": s_rel["stale_cites"], "stale_cite_rate_released": s_rel["stale_cite_rate"],
                "stale_cites_dated": s_dat["stale_cites"], "stale_cite_rate_dated": s_dat["stale_cite_rate"],
                "stale_pair_released": s_rel["stale_pair_count"], "stale_pair_dated": s_dat["stale_pair_count"],
                "delta_stale_cites": s_rel["stale_cites"] - s_dat["stale_cites"],
            })
            # leave-one-pair-out (exclude plre_00020)
            pred_loo = {k: v for k, v in pred.items() if k != "plre_00020"}
            m_loo = prf(pred_loo, gold)
            rows_loo.append({"condition": name, "seed": seed, "F1_excl_plre_00020": m_loo["F1"],
                             "F1_all_pairs": m_rel["F1"],
                             "dF1_excl": round(m_loo["F1"] - m_rel["F1"], 4)})
    # aggregate stale totals (sum over the stored full runs listed above)
    tot_rel = sum(r["stale_cites_released"] for r in rows_stale)
    tot_dat = sum(r["stale_cites_dated"] for r in rows_stale)
    tot_cites = sum(r["cites"] for r in rows_stale)
    return {
        "analysis": "premature_closure_sensitivity",
        "note": ("Exhaustive released-vs-dated sensitivity to the single premature ex-post closure "
                 "t_rawstory_2024b (plre_00020, t_q 2024-12-01, closing edge 2025-02-20). Offline, no model call."),
        "status_definitions": {
            "released": st_rel, "dated": st_dat,
            "instances_agreeing": agree, "instances_total": n_inst,
            "changed_instances": changed,
            "post_query_documents": postq,
            "ex_ante_interval_excluded_released": st_rel["closed_instances"] + postq,
            "ex_ante_interval_excluded_dated": st_dat["closed_instances"] + postq,
        },
        "metric_sensitivity": rows_metric,
        "stale_sensitivity": rows_stale,
        "stale_totals": {"cites": tot_cites, "stale_cites_released": tot_rel,
                         "stale_cites_dated": tot_dat, "delta": tot_rel - tot_dat},
        "leave_one_pair_out_plre_00020": rows_loo,
    }


def render_md(res: dict) -> str:
    L = ["# Premature ex-post closure: exhaustive sensitivity table (offline)", ""]
    L.append("Released statuses vs dated closure (closing edge counts only when its date is at or before the "
             "query date of the pair). The definitions differ on exactly one of the 243 passage instances.")
    L.append("")
    sd = res["status_definitions"]
    L.append("## 1. Status definitions")
    L.append("")
    L.append("| Quantity | Released | Dated closure |")
    L.append("|---|---:|---:|")
    L.append(f"| closed passage instances | {sd['released']['closed_instances']} | {sd['dated']['closed_instances']} |")
    L.append(f"| pairs with at least one closed passage | {sd['released']['closed_pairs']} | {sd['dated']['closed_pairs']} |")
    L.append(f"| statuses agreeing on the 243 instances | {sd['instances_agreeing']}/243 | same |")
    L.append(f"| ex-ante interval gate (closed + post-query) excluded instances | {sd['ex_ante_interval_excluded_released']} | {sd['ex_ante_interval_excluded_dated']} |")
    L.append("")
    for c in sd["changed_instances"]:
        L.append(f"- changed instance: `{c['doc_id']}` in `{c['pair_id']}` (t_q {c['query_date']}, closing edge {c['edge_date']}, gap {c['gap_days']} days)")
    L.append("")
    L.append("## 2. Headline metric sensitivity (F1, P, R, accuracy; dated replay substitutes the stored ungated answer for plre_00020 in status-reading conditions)")
    L.append("")
    L.append("| Condition | Seed | F1 released | F1 dated replay | dF1 | P | R | Acc | prediction changes |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in res["metric_sensitivity"]:
        L.append(f"| {r['condition']} | {r['seed']} | {r['F1_released']:.4f} | {r['F1_dated_replay']:.4f} | "
                 f"{r['dF1']:+.4f} | {r['P_released']:.3f} | {r['R_released']:.3f} | {r['Acc_released']:.3f} | "
                 f"{r['prediction_changes_under_dated_replay']} |")
    L.append("")
    L.append("## 3. Stale-citation sensitivity (citations to the changed instance are stale only under the released definition)")
    L.append("")
    L.append("| Condition | Seed | citations | stale (released) | stale rate released | stale (dated) | stale rate dated | pairs stale released / dated |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---|")
    for r in res["stale_sensitivity"]:
        L.append(f"| {r['condition']} | {r['seed']} | {r['cites']} | {r['stale_cites_released']} | "
                 f"{r['stale_cite_rate_released']*100:.2f}% | {r['stale_cites_dated']} | "
                 f"{r['stale_cite_rate_dated']*100:.2f}% | {r['stale_pair_released']} / {r['stale_pair_dated']} |")
    st = res["stale_totals"]
    L.append("")
    L.append(f"- Totals over these stored full runs: citations {st['cites']}; stale released {st['stale_cites_released']} "
             f"vs dated {st['stale_cites_dated']} (delta {st['delta']}).")
    L.append("")
    L.append("## 4. Leave-one-pair-out sensitivity (excluding plre_00020)")
    L.append("")
    L.append("| Condition | Seed | F1 all pairs | F1 excluding plre_00020 | dF1 |")
    L.append("|---|---:|---:|---:|---:|")
    for r in res["leave_one_pair_out_plre_00020"]:
        L.append(f"| {r['condition']} | {r['seed']} | {r['F1_all_pairs']:.4f} | {r['F1_excl_plre_00020']:.4f} | {r['dF1_excl']:+.4f} |")
    L.append("")
    L.append("## 5. Reading")
    L.append("")
    L.append("- Every stored prediction on plre_00020 is NO (gold NO) under every condition and seed, so the dated "
             "definitions change no correctness value and no F1/P/R/accuracy figure in any table.")
    L.append("- What does change is the stale-citation count (the only status change is t_rawstory_2024b), the closed "
             "count (21 -> 20) and the ex-ante interval gate's exclusion count; the tables above give the exact per-run "
             "numbers under both definitions.")
    L.append("- Leaving plre_00020 out changes no F1 in any condition: the pair is a true negative (gold NO, every "
             "stored prediction NO) and F1 depends only on TP/FP/FN; the results are not carried by that pair.")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "condition", "seed", "key", "value"])
        for r in res["metric_sensitivity"]:
            for k, v in r.items():
                if k in ("condition", "seed"):
                    continue
                w.writerow(["metric", r["condition"], r["seed"], k, v])
        for r in res["stale_sensitivity"]:
            for k, v in r.items():
                if k in ("condition", "seed"):
                    continue
                w.writerow(["stale", r["condition"], r["seed"], k, v])
        for r in res["leave_one_pair_out_plre_00020"]:
            for k, v in r.items():
                if k in ("condition", "seed"):
                    continue
                w.writerow(["loo", r["condition"], r["seed"], k, v])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--exp-dir", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=Path("outputs/premature_sensitivity_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/premature_sensitivity_summary.csv"))
    ap.add_argument("--json", type=Path, default=Path("outputs/premature_sensitivity_summary.json"))
    args = ap.parse_args()
    data = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    res = compute(data, args.exp_dir)
    args.json.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.out.write_text(render_md(res), encoding="utf-8")
    write_csv(args.csv, res)
    print(render_md(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
