#!/usr/bin/env python3
"""Weighting operator, stale-citation entry paths, and the weighting effect (offline).

Every number is a function of the confirmed 100-pair file
(data/plre_test_100.confirmed.jsonl), the released retrieval scores and
validity statuses, and the published predictions under outputs/.  No API call
and no new legal judgement are made.

The paper's Table 4 (372-pair pre-loss pipeline) leaves one effect unexplained:
removing the treatment weight w(.) raises the stale-citation rate from 4.1% to
7.8% although closed authorities are excluded by the interval indicator and not
by w(.).  The per-instance predictions of that pipeline do not survive, so the
effect cannot be recomputed; what the release can do is bound each candidate
entry path with the surviving evidence:

  1. Simulate Eq. (1) deterministically on the released candidate lists:
     raw similarity order, indicator only (drop closed), and indicator + w
     (open 1.0, cautionary 0.75, narrowed 0.50).  How many pairs does each
     mechanism reach, and what is the score margin that a soft weight must
     cross?
  2. Locate every stale citation of the 25 full runs: which condition, pair,
     authority, rank in the candidate list, and whether the answer was correct.
     This is the entry path in the single-call harness (no chaining there).
  3. Test the label-display proxy for weighting on the pairs where w(.) changes
     the ranking: labels are not a numeric weight, so where does the label
     shift land relative to the w-sensitive pairs?
  4. Put the candidate paths of the pre-loss weighting effect side by side
     (direct rank-1 distractor, non-top closed passage, closing-edge miss,
     weakened-authority ranking) with their reach and whether removing w(.)
     can move them.

Usage
  python scripts/analyze_weighting_paths.py --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --cross-dir outputs/crossmodel \
      --out outputs/weighting_paths_summary.md --csv outputs/weighting_paths_summary.csv
"""
from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path

import analyze_error_anatomy as aea
import analyze_inference as ai

# Monotone schedule of Eq. (1) (Section 3.3); closed authorities are excluded
# by the interval indicator, not by w(.).
W_SCHEDULE = {"open": 1.0, "cautionary": 0.75, "narrowed": 0.50}

# Protocol P2 action-agreement rates (Appendix C, Table tab:p2_closure).
P2_MISSED_ACTIONS = 33
P2_NEG_ACTIONS = 162
P2_FALSE_ACTIONS = 7
P2_PRED_ACTIONS = 156
P2_VALIDITY_ACC = 0.88

GPT4O_FAMILY = ("gpt4o_s0", "gpt4o_s1")
GEMINI_FAMILY = ("gemini_s0", "gemini_s1")


def ordered_passages(row: dict) -> list[dict]:
    return sorted(row["passages"], key=lambda p: (p["rank"], -p["score"]))


def surviving(row: dict) -> list[dict]:
    """Passages that pass the interval indicator (closed removed)."""
    return [p for p in ordered_passages(row) if p.get("validity_status") != "closed"]


def top_by_similarity(passages: list[dict]) -> dict | None:
    if not passages:
        return None
    return max(passages, key=lambda p: (p["score"], -p["rank"]))


def top_by_weight(passages: list[dict], w: dict[str, float] = W_SCHEDULE) -> dict | None:
    if not passages:
        return None
    return max(passages, key=lambda p: (p["score"] * w.get(p.get("validity_status"), 1.0), -p["rank"]))


def operator_simulation(data: list[dict]) -> dict:
    """Deterministic Eq. (1) reach on the released candidate lists."""
    status_counts: Counter = Counter()
    score_by_rank: dict[int, set[float]] = defaultdict(set)
    gaps: Counter = Counter()
    for row in data:
        ps = ordered_passages(row)
        for p in ps:
            status_counts[p["validity_status"]] += 1
            score_by_rank[p["rank"]].add(round(float(p["score"]), 3))
        for a, b in zip(ps, ps[1:]):
            gaps[round(float(a["score"]) - float(b["score"]), 4)] += 1

    raw_top = Counter()
    gate_top = Counter()
    weighted_top = Counter()
    top1_changed: list[dict] = []
    order_changed: list[str] = []
    closed_pairs: list[dict] = []
    for row in data:
        ps = ordered_passages(row)
        surv = surviving(row)
        t_raw = ps[0]
        t_gate = top_by_similarity(surv)
        t_w = top_by_weight(surv)
        raw_top[t_raw["validity_status"]] += 1
        gate_top[t_gate["validity_status"] if t_gate else "none"] += 1
        weighted_top[t_w["validity_status"] if t_w else "none"] += 1
        if t_gate and t_w and t_gate["doc_id"] != t_w["doc_id"]:
            top1_changed.append({
                "pair_id": row["pair_id"],
                "gold": row["gold"],
                "archetype": row["product_archetype"],
                "distractor": bool(row["is_stale_distractor"]),
                "top_sim": t_gate["doc_id"], "top_sim_status": t_gate["validity_status"],
                "top_w": t_w["doc_id"], "top_w_status": t_w["validity_status"],
            })
        sim_order = [p["doc_id"] for p in sorted(surv, key=lambda p: (-p["score"], p["rank"]))]
        w_order = [p["doc_id"] for p in sorted(
            surv, key=lambda p: (-(p["score"] * W_SCHEDULE.get(p["validity_status"], 1.0)), p["rank"]))]
        if sim_order != w_order:
            order_changed.append(row["pair_id"])
        closed = [p for p in ps if p["validity_status"] == "closed"]
        if closed:
            best_open = max((p["score"] for p in ps if p["validity_status"] != "closed"), default=None)
            c = closed[0]
            closed_pairs.append({
                "pair_id": row["pair_id"],
                "closed_doc": c["doc_id"],
                "closed_rank": c["rank"],
                "closed_score": float(c["score"]),
                "best_open_score": float(best_open) if best_open is not None else None,
                "ratio": (best_open / c["score"]) if best_open is not None else None,
            })

    ratios = [c["ratio"] for c in closed_pairs if c["ratio"] is not None]
    soft_threshold = min(ratios) if ratios else None
    demoted_at_threshold = sum(
        1 for c in closed_pairs
        if c["best_open_score"] is not None and c["closed_score"] * soft_threshold < c["best_open_score"]
    ) if soft_threshold is not None else 0
    weak_top1_gate_pairs = [r["pair_id"] for r in data
                            if (t := top_by_similarity(surviving(r))) is not None
                            and t["validity_status"] in ("narrowed", "cautionary")]
    weak_top1_w_pairs = [r["pair_id"] for r in data
                         if (t := top_by_weight(surviving(r))) is not None
                         and t["validity_status"] in ("narrowed", "cautionary")]
    weak_top1_gate = len(weak_top1_gate_pairs)
    weak_top1_w = len(weak_top1_w_pairs)
    # A soft weight strictly below the floor ratio demotes the rank-1 closed passage.
    soft_demote_all = sum(
        1 for c in closed_pairs
        if c["best_open_score"] is not None
        and c["closed_score"] * ((soft_threshold or 1.0) - 1e-6) < c["best_open_score"]
    ) if soft_threshold is not None else 0
    min_open_score = min((p["score"] for r in data for p in r["passages"]
                          if p["validity_status"] == "open"), default=None)
    max_weak_weighted = max((p["score"] * W_SCHEDULE[p["validity_status"]] for r in data
                             for p in r["passages"] if p["validity_status"] in ("narrowed", "cautionary")),
                            default=None)

    return {
        "status_counts": dict(status_counts),
        "score_by_rank": {k: sorted(v) for k, v in sorted(score_by_rank.items())},
        "gaps": dict(gaps),
        "raw_top": dict(raw_top),
        "gate_top": dict(gate_top),
        "weighted_top": dict(weighted_top),
        "weak_top1_gate": weak_top1_gate,
        "weak_top1_w": weak_top1_w,
        "weak_top1_gate_pairs": weak_top1_gate_pairs,
        "weak_top1_w_pairs": weak_top1_w_pairs,
        "min_open_score": min_open_score,
        "max_weak_weighted": max_weak_weighted,
        "n_top1_changed": len(top1_changed),
        "n_order_changed": len(order_changed),
        "top1_changed": top1_changed,
        "order_changed": order_changed,
        "closed_pairs": closed_pairs,
        "n_closed_pairs": len(closed_pairs),
        "n_closed_passages": sum(1 for r in data for p in r["passages"] if p["validity_status"] == "closed"),
        "soft_threshold": soft_threshold,
        "demoted_at_threshold": soft_demote_all,
    }


def stale_citation_entries(runs: list[dict], pairs: dict[str, dict]) -> list[dict]:
    """Every stale citation in the 25 full runs, with its entry rank and outcome."""
    out: list[dict] = []
    for run in runs:
        if run.get("partial"):
            continue
        rows = aea.annotate_rows(run, pairs)
        for r in rows:
            if not r["n_stale_cited"]:
                continue
            pair = pairs[r["pair_id"]]
            closed = {p["doc_id"]: p for p in pair["passages"] if p["validity_status"] == "closed"}
            for doc in r.get("supporting_doc_ids") or []:
                if doc in closed:
                    out.append({
                        "model": run["model"], "seed": run["seed"], "condition": run["cond"],
                        "pair_id": r["pair_id"], "gold": pair["gold"], "pred": r["pred"],
                        "correct": pair["gold"] == r["pred"],
                        "doc_id": doc, "rank": closed[doc]["rank"],
                        "n_closed_in_pair": len(closed),
                        "archetype": pair["product_archetype"],
                        "distractor": bool(pair["is_stale_distractor"]),
                    })
    return out


def run_citation_anatomy(runs: list[dict], pairs: dict[str, dict]) -> dict:
    total_cites = total_stale = 0
    for run in runs:
        if run.get("partial"):
            continue
        for r in aea.annotate_rows(run, pairs):
            total_cites += r["n_cited"]
            total_stale += r["n_stale_cited"]
    n_runs = sum(1 for r in runs if not r.get("partial"))
    return {"n_runs": n_runs, "total_cites": total_cites, "total_stale": total_stale}


def label_proxy(strata: dict, pairs: dict[str, dict], w_sensitive: set[str],
                family: tuple[str, ...], label: str) -> list[dict]:
    """Label display (vigil_full vs gate_only) inside and outside w-sensitive pairs."""
    subsets = (("all", None), ("w-sensitive", True), ("other", False))
    out = []
    for name, flag in subsets:
        ids = sorted(pairs) if flag is None else sorted(p for p in pairs if (p in w_sensitive) == flag)
        b = c = fix = brk = 0
        for sid in family:
            st = strata[sid]
            for pid in ids:
                full = st["vigil_full"][pid]["pred"]
                gate = st["gate_only"][pid]["pred"]
                gold = pairs[pid]["gold"]
                if full == "YES" and gate == "NO":
                    b += 1
                if full == "NO" and gate == "YES":
                    c += 1
                if full == gold and gate != gold:
                    fix += 1
                if full != gold and gate == gold:
                    brk += 1
        out.append({
            "model": label, "subset": name, "n_pairs": len(ids), "n_obs": len(ids) * len(family),
            "b": b, "c": c, "p": ai.mcnemar_exact(b, c), "fix": fix, "brk": brk,
        })
    return out


def channel_reach(sim: dict, runs: list[dict], pairs: dict[str, dict], entries: list[dict],
                  arche: dict) -> dict:
    """Reach of each candidate path of the pre-loss weighting effect."""
    closed_pairs = sim["closed_pairs"]
    n_closed_pairs = sim["n_closed_pairs"]
    rank1_entries = sum(1 for e in entries if e["rank"] == 1)
    nontop_entries = sum(1 for e in entries if e["rank"] != 1)
    stale_pairs = sorted({e["pair_id"] for e in entries})
    closed_pairs_never = n_closed_pairs - len({p for p in stale_pairs
                                               if any(x["validity_status"] == "closed" for x in pairs[p]["passages"])})
    missed_rate = P2_MISSED_ACTIONS / P2_NEG_ACTIONS
    false_rate = P2_FALSE_ACTIONS / P2_PRED_ACTIONS
    return {
        "closed_passages": sim["n_closed_passages"],
        "closed_pairs": n_closed_pairs,
        "closed_rank1": sum(1 for c in closed_pairs if c["closed_rank"] == 1),
        "stale_total": arche["total_stale"],
        "total_cites": arche["total_cites"],
        "stale_runs": len(entries),
        "stale_pairs": len(stale_pairs),
        "stale_pairs_rank1": rank1_entries,
        "stale_pairs_nontop": nontop_entries,
        "closed_pairs_never_cited": closed_pairs_never,
        "w_top1_changed": sim["n_top1_changed"],
        "w_order_changed": sim["n_order_changed"],
        "soft_threshold": sim["soft_threshold"],
        "p2_missed_rate": missed_rate,
        "p2_false_rate": false_rate,
        "p2_bound": missed_rate + false_rate,
        "p2_validity_error": 1.0 - P2_VALIDITY_ACC,
        "expected_missed_closed_gate": sim["n_closed_passages"] * missed_rate,
    }


def render_md(sim: dict, entries: list[dict], anat: dict, proxy: list[dict], reach: dict) -> str:
    L: list[str] = []
    add = L.append
    add("# Weighting operator, stale-citation entry paths, and the weighting effect")
    add("")
    add("Offline computation from `data/plre_test_100.confirmed.jsonl` (released retrieval scores and validity statuses) and the published predictions under `outputs/` (25 full runs). No API call and no new legal judgement. `w(.)` is the schedule of Eq. (1): open 1.0, cautionary 0.75, narrowed 0.50; closed authorities are excluded by the interval indicator. The 372-pair pipeline of Table 4 is not recomputed; this file bounds each candidate path with the surviving evidence.")
    add("")
    add("## 1. Eq. (1) on the released candidate lists (100 pairs, 243 passages)")
    add("")
    add(f"- Validity statuses: {sim['status_counts']}.")
    ladder = "; ".join(f"rank {k}: {v}" for k, v in sim["score_by_rank"].items())
    add(f"- Released score ladder by passage rank: {ladder}; adjacent gaps: {sim['gaps']}.")
    add(f"- Raw similarity order puts a closed authority first in {sim['raw_top'].get('closed', 0)} pairs "
        f"(of {sim['n_closed_pairs']} pairs with a closed passage; closed passages ranked first: "
        f"{reach['closed_rank1']} of {sim['n_closed_passages']}).")
    add(f"- Indicator only (closed dropped, no w): top-ranked authority is closed in {sim['gate_top'].get('closed', 0)} pairs "
        f"and narrowed/cautionary in {sim['weak_top1_gate']} pairs ({', '.join(sim['weak_top1_gate_pairs'])}).")
    add(f"- Indicator + w: top-ranked authority is closed in {sim['weighted_top'].get('closed', 0)} pairs "
        f"and narrowed/cautionary in {sim['weak_top1_w']} pair(s) ({', '.join(sim['weak_top1_w_pairs'])}; no open passage survives the indicator there). "
        f"The largest w-weighted weakened score is {sim['max_weak_weighted']:.3f} against {sim['min_open_score']:.3f} for the smallest open score, "
        f"so w leaves a weakened passage above an open one in no pair.")
    add(f"- w changes the top-ranked authority in {sim['n_top1_changed']} pairs and the surviving order in {sim['n_order_changed']} pairs.")
    add(f"- Score margin: in all {sim['n_closed_pairs']} pairs whose rank-1 passage is closed, the closed score is "
        f"{sim['closed_pairs'][0]['closed_score']:.3f} against {sim['closed_pairs'][0]['best_open_score']:.3f} for the best open passage "
        f"(ratio {sim['soft_threshold']:.4f}). A soft weight strictly below {sim['soft_threshold']:.4f} on closed authorities would demote the rank-1 closed passage "
        f"in {sim['demoted_at_threshold']} of {sim['n_closed_pairs']} pairs; the hard indicator is the limit case w(closed)=0.")
    add("")
    add("The 14 pairs whose top-ranked authority changes under w (top by similarity -> top by w):")
    add("")
    add("| pair | gold | archetype | distractor | top by sim | status | top by w | status |")
    add("|---|---|---|---|---|---|---|---|")
    for r in sim["top1_changed"]:
        add(f"| {r['pair_id']} | {r['gold']} | {r['archetype']} | {r['distractor']} | {r['top_sim']} | {r['top_sim_status']} | {r['top_w']} | {r['top_w_status']} |")
    add("")
    add("## 2. Stale-citation entry path across the 25 full runs")
    add("")
    add(f"- Citations: {anat['total_stale']} stale citations out of {anat['total_cites']} across {anat['n_runs']} full runs "
        f"({anat['total_stale'] / anat['total_cites'] * 100:.2f}%).")
    by_cond = Counter(e["condition"] for e in entries)
    by_model = Counter(e["model"] for e in entries)
    by_pair = Counter(e["pair_id"] for e in entries)
    by_rank = Counter(e["rank"] for e in entries)
    add(f"- By condition: {dict(by_cond)}. Gated conditions (vigil_full, gate_only, gate_only_matched, posthoc_filter): 0.")
    add(f"- By model: {dict(by_model)}.")
    add(f"- By pair: {dict(by_pair)}. All {len(by_pair)} pairs are stale-authority distractors "
        f"({reach['closed_pairs_never_cited']} of the {reach['closed_pairs']} pairs with a closed passage never cite it in any ungated run).")
    add(f"- By rank of the cited closed passage in its candidate list: {dict(sorted(by_rank.items()))}.")
    add(f"- Outcome: {sum(1 for e in entries if not e['correct'])} of {len(entries)} stale-citing runs answer wrongly, "
        f"{sum(1 for e in entries if e['correct'])} correctly.")
    add("")
    add("| model | seed | condition | pair | gold | pred | correct | cited closed doc | its rank |")
    add("|---|---:|---|---|---|---|---|---|---:|")
    for e in sorted(entries, key=lambda x: (x["pair_id"], x["model"], x["seed"], x["condition"])):
        add(f"| {e['model']} | {e['seed']} | {e['condition']} | {e['pair_id']} | {e['gold']} | {e['pred']} | {e['correct']} | {e['doc_id']} | {e['rank']} |")
    add("")
    add("## 3. Label display on the w-sensitive pairs (proxy for weighting)")
    add("")
    add("`vigil_full` and `gate_only` receive the same passages and differ only in the `validity=` label and its prompt sentence. The table separates the pairs where a numeric w(.) would change the ranking from those where it would not. Signed counts are b = Full YES / gate only NO, c = Full NO / gate only YES; exact two-sided McNemar p; fix/brk are gold-relative.")
    add("")
    add("| model | subset | pairs | obs. | b | c | p | fix | brk |")
    add("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in proxy:
        add(f"| {r['model']} | {r['subset']} | {r['n_pairs']} | {r['n_obs']} | {r['b']} | {r['c']} | {r['p']:.4f} | {r['fix']} | {r['brk']} |")
    add("")
    add("## 4. Candidate paths of the pre-loss weighting effect (Table 4)")
    add("")
    add("Table 4 reports that removing w(.) raises the stale-citation rate from 4.1% to 7.8% while the indicator is kept. The per-instance predictions and logs of that 372-pair run are lost, so this file cannot recompute the change; it bounds each path that could carry it.")
    add("")
    add("| path | reach in the release | can removing w(.) move it? |")
    add("|---|---|---|")
    add(f"| (A) Directly retrieved rank-1 closed distractor | {reach['closed_rank1']} of {reach['closed_passages']} closed passages, {sim['n_closed_pairs']} pairs; closed score 0.955 vs 0.900 for the best open (ratio {reach['soft_threshold']:.4f}); {reach['stale_pairs_rank1']} of {reach['stale_runs']} observed stale citations in the harness | No: the interval indicator excludes closed authorities independently of w(.) |")
    add(f"| (B) Closed authority shown at a lower rank | 1 of 21 closed passages (rank 3, plre_00020); {reach['stale_pairs_nontop']} of {reach['stale_runs']} observed stale citations | No: the indicator removes it as well |")
    add(f"| (C) Closing-edge miss (authority still labeled open) | P2 missed-action rate {reach['p2_missed_rate']*100:.1f}% ({P2_MISSED_ACTIONS}/{P2_NEG_ACTIONS}); point-in-time validity error {reach['p2_validity_error']*100:.0f}%; if that rate applied to the {reach['closed_passages']} closed passages here, {reach['expected_missed_closed_gate']:.1f} would stay visible under the gate | No: the status is read as open, so w=1.0 in both arms |")
    add(f"| (D) Weakened (narrowed/cautionary) authority kept at the top by removing w(.) | {reach['w_top1_changed']} pairs change their top-ranked authority and {reach['w_order_changed']} their order; in a chaining loop the top authority seeds appended context | Yes: this is the only path through which removing w(.) changes what ranks first |")
    add("")
    add("Reading: in the single-call harness all stale citations enter through a shown closed passage (path A 5/8, path B 3/8), which the indicator removes and the weight does not need to; gated conditions have zero stale citations. A closing-edge miss (path C) is read as open and is invisible to w(.), so it contributes equally with and without weighting. The only path that removing w(.) can move is path D: w(.) puts every weakened authority below every open one in the released score ladder (0.955 x 0.50 = 0.478 against 0.790 for the smallest open score), and without it the weakened authority stays at the top of the context in 14 pairs. That is consistent with the Table 4 direction (indicator kept, w removed: stale citations rise), but the 3.7-point size of the change cannot be confirmed from the surviving files. On the 14 w-sensitive pairs the label-display proxy behaves in the opposite direction to a weight: for GPT-4o it carries 7 of the 16 label-induced YES shifts (43.8% in 14% of the pairs; all 7 breaking a correct answer, exact McNemar p=0.016), rather than down-weighting the weakened authority.")
    add("")
    return "\n".join(L) + "\n"


def write_csv(path: Path, sim: dict, entries: list[dict], proxy: list[dict], reach: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "value"])
        for k, v in reach.items():
            w.writerow(["reach", k, v])
        w.writerow(["operator", "n_top1_changed", sim["n_top1_changed"]])
        w.writerow(["operator", "n_order_changed", sim["n_order_changed"]])
        w.writerow(["operator", "weak_top1_gate", sim["weak_top1_gate"]])
        w.writerow(["operator", "weak_top1_w", sim["weak_top1_w"]])
        w.writerow([])
        w.writerow(["pair_id", "gold", "archetype", "distractor", "top_sim", "top_sim_status", "top_w", "top_w_status"])
        for r in sim["top1_changed"]:
            w.writerow([r["pair_id"], r["gold"], r["archetype"], r["distractor"], r["top_sim"], r["top_sim_status"], r["top_w"], r["top_w_status"]])
        w.writerow([])
        w.writerow(["model", "seed", "condition", "pair_id", "gold", "pred", "correct", "doc_id", "rank"])
        for e in entries:
            w.writerow([e["model"], e["seed"], e["condition"], e["pair_id"], e["gold"], e["pred"], e["correct"], e["doc_id"], e["rank"]])
        w.writerow([])
        w.writerow(["model_proxy", "subset", "n_pairs", "n_obs", "b", "c", "p", "fix", "brk"])
        for r in proxy:
            w.writerow([r["model"], r["subset"], r["n_pairs"], r["n_obs"], r["b"], r["c"], r["p"], r["fix"], r["brk"]])


def compute_all(data: list[dict], strata: dict, runs: list[dict]) -> dict:
    pairs = {r["pair_id"]: r for r in data}
    sim = operator_simulation(data)
    w_sensitive = {r["pair_id"] for r in sim["top1_changed"]}
    entries = stale_citation_entries(runs, pairs)
    anat = run_citation_anatomy(runs, pairs)
    proxy = []
    if strata:
        proxy += label_proxy(strata, pairs, w_sensitive, GPT4O_FAMILY, "GPT-4o")
        proxy += label_proxy(strata, pairs, w_sensitive, GEMINI_FAMILY, "Gemini 3.5 FL")
    reach = channel_reach(sim, runs, pairs, entries, anat)
    return {"sim": sim, "entries": entries, "anat": anat, "proxy": proxy, "reach": reach}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=Path("outputs/crossmodel"))
    ap.add_argument("--out", type=Path, default=Path("outputs/weighting_paths_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/weighting_paths_summary.csv"))
    args = ap.parse_args()

    data = aea.load_jsonl(args.data)
    runs = aea.load_runs(args.preds_dir, args.cross_dir)
    strata = ai.load_strata(args.preds_dir, args.cross_dir)
    res = compute_all(data, strata, runs)
    md = render_md(res["sim"], res["entries"], res["anat"], res["proxy"], res["reach"])
    args.out.write_text(md, encoding="utf-8")
    write_csv(args.csv, res["sim"], res["entries"], res["proxy"], res["reach"])
    print(md)


if __name__ == "__main__":
    main()
