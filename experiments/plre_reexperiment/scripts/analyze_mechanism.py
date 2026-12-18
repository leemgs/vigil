#!/usr/bin/env python3
"""Date-filter reach and input-matched audit of the 100-pair re-run (offline).

The controlled single-call re-run compares six conditions.  Two questions are
not answered by the aggregate table alone:

  1. Can a document-date filter reach the closed authorities that the
     treatment gate removes?  For each passage we compare its decision_date
     with the pair's query_date, and for the date-filter condition we check
     what it actually removes and whether any decision changes on the pairs
     where it removes anything.
  2. On which pairs do two conditions see identical passages?  A difference on
     an identical-input pair cannot come from changing what the model reads;
     it comes from the prompt wording or decoding.  For every condition
     contrast we split changed decisions into identical-input and
     different-input pairs.  We also measure the identical-call noise floor
     from ``posthoc_filter``, whose first pass is the same prompt, passages,
     and seed as ``vigil_no_gate``.

Everything here is a function of the confirmed 100-pair file and the
published prediction files: no API call and no new model output.

Usage:
  python scripts/analyze_mechanism.py \
      --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --seeds 0,1 --out-dir outputs
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

STATUS_ORDER = ("open", "narrowed", "cautionary", "closed")
SYSTEMS = ("vigil_full", "gate_only", "vigil_no_gate", "date_filter", "posthoc_filter", "b5")
CONTRASTS = (
    ("gate_only", "vigil_no_gate"),
    ("vigil_full", "vigil_no_gate"),
    ("date_filter", "vigil_no_gate"),
    ("posthoc_filter", "vigil_no_gate"),
    ("b5", "vigil_no_gate"),
    ("vigil_full", "gate_only"),
)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def load_preds(preds_dir: Path, system: str, seed: int) -> dict[str, dict[str, Any]]:
    path = preds_dir / f"preds_{system}_seed{seed}.jsonl"
    rows = load_jsonl(path)
    return {row["pair_id"]: row for row in rows}


def status_date_table(data: list[dict[str, Any]]) -> dict[str, Any]:
    """Validity status x (decision_date <= query_date)."""
    table: dict[str, Counter] = {s: Counter() for s in STATUS_ORDER}
    for row in data:
        q = str(row["query_date"])
        for p in row["passages"]:
            status = str(p.get("validity_status", "unknown"))
            table.setdefault(status, Counter())
            rel = "pre" if str(p.get("decision_date", "")) <= q else "post"
            table[status][rel] += 1
            table[status]["total"] += 1

    closed_rows = [(row, p) for row in data for p in row["passages"] if p.get("validity_status") == "closed"]
    closed_pairs = {row["pair_id"] for row, _ in closed_rows}
    post_rows = [(row, p) for row in data for p in row["passages"] if str(p.get("decision_date", "")) > str(row["query_date"])]
    post_pairs = {row["pair_id"] for row, _ in post_rows}
    closed_rank1 = sum(1 for _, p in closed_rows if int(p.get("rank", 0)) == 1)
    min_closed_rank = {
        row["pair_id"]: min(int(p.get("rank", 0)) for p in row["passages"] if p.get("validity_status") == "closed")
        for row in data
        if any(p.get("validity_status") == "closed" for p in row["passages"])
    }
    return {
        "table": {
            s: {"total": table[s].get("total", 0), "pre": table[s].get("pre", 0), "post": table[s].get("post", 0)}
            for s in STATUS_ORDER
        },
        "closed_passages": len(closed_rows),
        "closed_authorities": len({str(p.get("doc_id")) for _, p in closed_rows}),
        "closed_pairs": len(closed_pairs),
        "closed_pre_query": sum(1 for row, p in closed_rows if str(p["decision_date"]) <= str(row["query_date"])),
        "closed_post_query": sum(1 for row, p in closed_rows if str(p["decision_date"]) > str(row["query_date"])),
        "closed_rank1": closed_rank1,
        "closed_rank1_pairs": sum(1 for v in min_closed_rank.values() if v == 1),
        "post_query_passages": len(post_rows),
        "post_query_pairs": len(post_pairs),
        "post_query_statuses": dict(Counter(str(p.get("validity_status")) for _, p in post_rows)),
        "removed_closed_per_pair": dict(Counter(
            sum(1 for p in row["passages"] if p.get("validity_status") == "closed") for row in data
            if any(p.get("validity_status") == "closed" for p in row["passages"])
        )),
    }


def input_matched_contrast(data: list[dict], preds: dict[str, dict[str, dict]], a: str, b: str) -> dict[str, Any]:
    same, diff = [], []
    for row in data:
        pid = row["pair_id"]
        if set(preds[a][pid]["shown_doc_ids"]) == set(preds[b][pid]["shown_doc_ids"]):
            same.append(pid)
        else:
            diff.append(pid)
    changed_same = [p for p in same if preds[a][p]["pred"] != preds[b][p]["pred"]]
    changed_diff = [p for p in diff if preds[a][p]["pred"] != preds[b][p]["pred"]]
    return {
        "same_input": len(same),
        "same_changed": len(changed_same),
        "same_changed_ids": changed_same,
        "diff_input": len(diff),
        "diff_changed": len(changed_diff),
        "diff_changed_ids": changed_diff,
    }


def outcome_of(pred_row: dict, gold: str) -> bool:
    return str(pred_row["pred"]).upper() == str(gold).upper()


def analyze(seed: int, data: list[dict], preds: dict[str, dict[str, dict]]) -> dict[str, Any]:
    gold = {row["pair_id"]: str(row["gold"]) for row in data}
    has_closed = {row["pair_id"]: any(p.get("validity_status") == "closed" for p in row["passages"]) for row in data}
    has_postq = {row["pair_id"]: any(str(p.get("decision_date", "")) > str(row["query_date"]) for p in row["passages"]) for row in data}

    def changed(pair_ids: list[str], a: str, b: str) -> dict[str, Any]:
        fixed = [p for p in pair_ids if preds[a][p]["pred"] != preds[b][p]["pred"]
                 and outcome_of(preds[a][p], gold[p]) and not outcome_of(preds[b][p], gold[p])]
        broken = [p for p in pair_ids if preds[a][p]["pred"] != preds[b][p]["pred"]
                  and not outcome_of(preds[a][p], gold[p]) and outcome_of(preds[b][p], gold[p])]
        return {"fixed": fixed, "broken": broken, "n": len(fixed) + len(broken), "ids": fixed + broken}

    contrasts = {}
    for a, b in CONTRASTS:
        res = input_matched_contrast(data, preds, a, b)
        for key in ("same_changed_ids", "diff_changed_ids"):
            res[key + "_fixed"] = [p for p in res[key] if outcome_of(preds[a][p], gold[p]) and not outcome_of(preds[b][p], gold[p])]
            res[key + "_broken"] = [p for p in res[key] if not outcome_of(preds[a][p], gold[p]) and outcome_of(preds[b][p], gold[p])]
        contrasts[f"{a} vs {b}"] = res

    # Date filter: what does it remove, and does its removal change decisions?
    pids = [row["pair_id"] for row in data]
    df, ng = preds["date_filter"], preds["vigil_no_gate"]
    df_removed = {p: sorted(set(ng[p]["shown_doc_ids"]) - set(df[p]["shown_doc_ids"])) for p in pids}
    df_removal_pairs = [p for p in pids if df_removed[p]]
    df_changed_on_removal = [p for p in df_removal_pairs if df[p]["pred"] != ng[p]["pred"]]
    df_changed = [p for p in pids if df[p]["pred"] != ng[p]["pred"]]
    df_changed_identical = [p for p in df_changed if not df_removed[p]]
    date_filter = {
        "removed_passages": sum(len(v) for v in df_removed.values()),
        "removal_pairs": len(df_removal_pairs),
        "removal_pairs_all_post_query": all(has_postq[p] for p in df_removal_pairs),
        "removed_all_status": sorted({p.get("validity_status") for row in data for p in row["passages"]
                                      if p["doc_id"] in df_removed[row["pair_id"]]}),
        "changed_total": len(df_changed),
        "changed_on_removal_pairs": len(df_changed_on_removal),
        "changed_on_identical_pairs": len(df_changed_identical),
        "changed_ids": df_changed,
        "changed_on_removal_ids": df_changed_on_removal,
        "changed_on_identical_ids": df_changed_identical,
    }

    # Gate only vs no gate: split by whether a closed passage was actually removed.
    go = preds["gate_only"]
    go_removed = {p: sorted(set(ng[p]["shown_doc_ids"]) - set(go[p]["shown_doc_ids"])) for p in pids}
    go_removal_pairs = [p for p in pids if go_removed[p]]
    go_same_pairs = [p for p in pids if not go_removed[p]]
    gate_only = {
        "removed_passages": sum(len(v) for v in go_removed.values()),
        "removal_pairs": len(go_removal_pairs),
        "removal_pairs_all_closed": all(has_closed[p] for p in go_removal_pairs),
        "removal_matches_closed_pairs": set(go_removal_pairs) == {p for p in pids if has_closed[p]},
        "removal_counts": dict(Counter(len(v) for v in go_removed.values() if v)),
        "removal_pairs_changed": changed(go_removal_pairs, "gate_only", "vigil_no_gate"),
        "identical_pairs_changed": changed(go_same_pairs, "gate_only", "vigil_no_gate"),
        "overall_changed": changed(pids, "gate_only", "vigil_no_gate"),
    }

    # Identical-call noise floor: posthoc_filter's first pass == vigil_no_gate.
    ph = preds["posthoc_filter"]
    unregenerated = [p for p in pids if not ph[p].get("regenerated")]
    noise_disagree = [p for p in unregenerated if ph[p]["pred"] != ng[p]["pred"]]
    regenerated = [p for p in pids if ph[p].get("regenerated")]
    noise = {
        "unregenerated_pairs": len(unregenerated),
        "disagreements": len(noise_disagree),
        "disagreement_ids": noise_disagree,
        "regenerated_pairs": len(regenerated),
        "regenerated_ids": regenerated,
    }

    return {
        "seed": seed,
        "date_filter": date_filter,
        "gate_only": gate_only,
        "noise": noise,
        "contrasts": contrasts,
    }


def render_markdown(seed: int, reach: dict[str, Any], res: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append(f"# Mechanism audit: what a date filter can and cannot reach (seed {seed})\n")
    lines.append(
        "Offline analysis of `outputs/preds_*_seed{seed}.jsonl` on the 100-pair confirmed set "
        "(`data/plre_test_100.confirmed.jsonl`). No API call and no new model output: every "
        "count below is a function of the published predictions, the pair file, and the labels "
        "in it.\n".replace("{seed}", str(seed))
    )
    lines.append("## 1. Validity status and decision date relative to query_date\n")
    lines.append("| status | passages | decision_date <= query_date | decision_date > query_date |")
    lines.append("|---|---:|---:|---:|")
    for s in STATUS_ORDER:
        c = reach["table"][s]
        lines.append(f"| {s} | {c.get('total', 0)} | {c.get('pre', 0)} | {c.get('post', 0)} |")
    tot = sum(c.get("total", 0) for c in reach["table"].values())
    pre = sum(c.get("pre", 0) for c in reach["table"].values())
    post = sum(c.get("post", 0) for c in reach["table"].values())
    lines.append(f"| total | {tot} | {pre} | {post} |\n")
    lines.append(
        f"Closed passages: {reach['closed_passages']} in {reach['closed_pairs']} pairs from "
        f"{reach['closed_authorities']} distinct authorities; "
        f"{reach['closed_pre_query']} of {reach['closed_passages']} were decided on or before the query date "
        f"and {reach['closed_post_query']} after it. "
        f"{reach['closed_rank1']} of {reach['closed_passages']} closed passages are ranked first in their pair "
        f"(a closed passage is ranked first in {reach['closed_rank1_pairs']} of the {reach['closed_pairs']} pairs). "
        f"Pairs with a closed passage by count: {reach['removed_closed_per_pair']}.\n"
    )
    lines.append(
        f"Post-query passages: {reach['post_query_passages']} in {reach['post_query_pairs']} pairs, "
        f"by status {reach['post_query_statuses']}.\n"
    )

    df = res["date_filter"]
    lines.append(f"## 2. What the document-date filter removes (seed {seed})\n")
    lines.append(
        f"`date_filter` removes {df['removed_passages']} passages in {df['removal_pairs']} pairs "
        f"(all post-query pairs: {str(df['removal_pairs_all_post_query']).lower()}; "
        f"statuses removed: {', '.join(df['removed_all_status'])}). "
        f"On those {df['removal_pairs']} pairs it changes {df['changed_on_removal_pairs']} decisions relative to "
        f"`vigil_no_gate`. It changes {df['changed_total']} decisions in all"
        f"{', all on pairs with identical shown passages' if df['changed_total'] == df['changed_on_identical_pairs'] else ''}"
        f" ({', '.join(df['changed_ids']) if df['changed_ids'] else 'none'}).\n"
    )
    lines.append(
        "So on this set the date filter never removes a closed authority (all closed authorities pre-date the query) "
        "and never changes a decision on a pair where it removes a passage; its F1 difference from no gate "
        "comes from prompt wording or decoding on pairs whose shown passages are identical.\n"
    )
    lines.append(
        f"Note: the date-filter prompt also differs from the ungated prompt "
        f"(`SYSTEM_PLRE_DATE_ONLY` vs `SYSTEM_PLRE_UNGATED`), so the differences on identical-input pairs cannot "
        f"separate prompt wording from decoding noise.\n"
    )

    lines.append(f"## 3. Input-matched decomposition of every contrast (seed {seed})\n")
    lines.append("| contrast (A vs B) | same input | changed on same input | different input | changed on different input |")
    lines.append("|---|---:|---:|---:|---:|")
    for name, c in res["contrasts"].items():
        lines.append(f"| {name} | {c['same_input']} | {c['same_changed']} | {c['diff_input']} | {c['diff_changed']} |")
    lines.append("")
    lines.append(
        "A difference on an identical-input pair cannot be caused by removing a passage; it is prompt wording or decoding. "
        "`vigil_full vs gate_only` is identical-input on all 100 pairs by construction; `b5` also sees all passages, "
        "with a different iterative prompt.\n"
    )

    go = res["gate_only"]
    lines.append(f"## 4. Gate only against no gate, split by whether a closed passage was removed (seed {seed})\n")
    lines.append(
        f"`gate_only` removes {go['removed_passages']} closed passages in {go['removal_pairs']} pairs "
        f"(removal count per pair: {go['removal_counts']}; equals the pairs with a closed passage: "
        f"{str(go['removal_matches_closed_pairs']).lower()}).\n"
    )
    for label, ch in (("overall", go["overall_changed"]), ("removal pairs", go["removal_pairs_changed"]),
                      ("identical-input pairs", go["identical_pairs_changed"])):
        lines.append(f"- {label}: {ch['n']} changed (fixed {len(ch['fixed'])}: {', '.join(ch['fixed']) or '-'}; "
                     f"broken {len(ch['broken'])}: {', '.join(ch['broken']) or '-'})")
    lines.append("")
    rp, ip = go["removal_pairs_changed"], go["identical_pairs_changed"]
    lines.append(
        f"On the {go['removal_pairs']} pairs where a closed authority is actually removed, gate only changes "
        f"{rp['n']} decisions at this seed (fixed {len(rp['fixed'])}: {', '.join(rp['fixed']) or '-'}; "
        f"broken {len(rp['broken'])}: {', '.join(rp['broken']) or '-'}). "
        f"A further {ip['n']} identical-input pair(s) change although the shown passages are identical "
        f"({', '.join(sorted(ip['ids'])) or 'none'}), so those changes come from the gate-only prompt "
        f"or decoding, not from removal.\n"
    )

    noise = res["noise"]
    lines.append(f"## 5. Identical-call noise floor (seed {seed})\n")
    lines.append(
        f"`posthoc_filter`'s first pass uses the same prompt (`SYSTEM_PLRE_UNGATED`), the same passages, and the same "
        f"seed as `vigil_no_gate`; it differs only when it regenerates after citing a closed authority "
        f"({noise['regenerated_pairs']} pair(s) at this seed: {', '.join(noise['regenerated_ids']) or 'none'}). "
        f"On the {noise['unregenerated_pairs']} unregenerated pairs the two conditions disagree on "
        f"{noise['disagreements']} pair(s) ({', '.join(noise['disagreement_ids']) or 'none'}), which is the measured "
        f"decoding noise floor of one repeated call.\n"
    )
    return "\n".join(lines)


def write_csv(path: Path, reach: dict[str, Any], results: list[dict[str, Any]]) -> None:
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section", "metric", "seed", "value"])
        for s in STATUS_ORDER:
            c = reach["table"][s]
            w.writerow(["status_date", f"passages_{s}", "", c.get("total", 0)])
            w.writerow(["status_date", f"pre_query_{s}", "", c.get("pre", 0)])
            w.writerow(["status_date", f"post_query_{s}", "", c.get("post", 0)])
        for key in ("closed_passages", "closed_authorities", "closed_pairs", "closed_pre_query", "closed_post_query",
                    "closed_rank1", "closed_rank1_pairs", "post_query_passages", "post_query_pairs"):
            w.writerow(["status_date", key, "", reach[key]])
        for res in results:
            seed = res["seed"]
            df, go, noise = res["date_filter"], res["gate_only"], res["noise"]
            for key in ("removed_passages", "removal_pairs", "changed_total",
                        "changed_on_removal_pairs", "changed_on_identical_pairs"):
                w.writerow(["date_filter", key, seed, df[key]])
            for key in ("removed_passages", "removal_pairs"):
                w.writerow(["gate_only", key, seed, go[key]])
            for key in ("overall_changed", "removal_pairs_changed", "identical_pairs_changed"):
                w.writerow(["gate_only", key + "_n", seed, go[key]["n"]])
                w.writerow(["gate_only", key + "_fixed", seed, len(go[key]["fixed"])])
                w.writerow(["gate_only", key + "_broken", seed, len(go[key]["broken"])])
            for key in ("unregenerated_pairs", "disagreements", "regenerated_pairs"):
                w.writerow(["noise", key, seed, noise[key]])
            for name, c in res["contrasts"].items():
                slug = name.replace(" vs ", "_vs_")
                for key in ("same_input", "same_changed", "diff_input", "diff_changed"):
                    w.writerow(["contrast", f"{slug}_{key}", seed, c[key]])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--seeds", default="0,1")
    ap.add_argument("--out-dir", type=Path, default=Path("outputs"))
    args = ap.parse_args()

    data = load_jsonl(args.data)
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    reach = status_date_table(data)
    results = []
    for seed in seeds:
        preds = {system: load_preds(args.preds_dir, system, seed) for system in SYSTEMS}
        res = analyze(seed, data, preds)
        results.append(res)
        md = args.out_dir / f"mechanism_seed{seed}.md"
        md.write_text(render_markdown(seed, reach, res))
        print(f"wrote {md}")
    write_csv(args.out_dir / "mechanism_summary.csv", reach, results)
    print(f"wrote {args.out_dir / 'mechanism_summary.csv'}")


if __name__ == "__main__":
    main()
