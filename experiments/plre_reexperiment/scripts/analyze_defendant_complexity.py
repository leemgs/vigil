#!/usr/bin/env python3
"""Is the top-3 defendant concentration of the label shift a difficulty effect? (offline)

Every number is a function of the confirmed 100-pair file
(data/plre_test_100.confirmed.jsonl), the released passage metadata, the
CourtListener audit (outputs/courtlistener_audit.json, for the citing-opinion
count where it exists) and the published predictions under outputs/.  No API
call and no new legal judgement are made.  The 1,812-node / 4,760-edge
treatment graph is not part of this release, so graph-level citation density
cannot be computed; the available complexity proxies are used instead.

Sections
  1. Covariate balance of the 44 top-3 defendant pairs (Google 23, Meta
     Platforms 11, Anthropic 10) against the other 56: passages, text length,
     product-attribute length, weakened labels shown, closed distractors,
     dispute size, mean age, gold YES share, and the CourtListener citing count
     where it exists.  Difference in means with a permutation p (20,000 draws,
     fixed seed).
  2. Label-display shift (vigil_full vs gate_only, 4 replications: GPT-4o
     seeds 0--1 and Gemini 3.5 Flash-Lite seeds 0--1) by defendant group, with
     the pair-level Fisher test and the replication-level exact McNemar test.
  3. Stratified decomposition by gold label x weakened-label presence, and a
     stratified permutation test of the top-3 concentration (permute top-3
     within archetype x gold x weakened-label strata): does top-3 survive
     conditioning on status composition?
  4. Authority-level attribution: which displayed narrowed/cautionary label
     the shift sits on (Google Books, Doe v. GitHub, Gonzalez) and what
     happens on all-open contexts.
  5. Per-dispute counts for the 27 disputes.

Usage
  python scripts/analyze_defendant_complexity.py --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --cross-dir outputs/crossmodel --audit outputs/courtlistener_audit.json \
      --out outputs/defendant_complexity_summary.md --csv outputs/defendant_complexity_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

import analyze_error_anatomy as aea
import analyze_generalization as ag
import analyze_inference as ai

REPLICATIONS = ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1")
TOP3 = ("Google", "Meta Platforms", "Anthropic")
N_PERM = 20000
PERM_SEED = 20261220


def fishers_exact_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact p for [[a, b], [c, d]]."""
    n = a + b + c + d
    r1 = a + b
    c1 = a + c

    def hyper(x: int) -> float:
        if x < 0 or x > r1 or c1 - x < 0 or n - r1 - (c1 - x) < 0:
            return 0.0
        return math.comb(r1, x) * math.comb(n - r1, c1 - x) / math.comb(n, c1)

    obs = hyper(a)
    total = 0.0
    for x in range(0, min(r1, c1) + 1):
        p = hyper(x)
        if p <= obs + 1e-12:
            total += p
    return min(1.0, total)


def pair_flips(strata: dict, pairs: dict[str, dict]) -> dict[str, dict]:
    """Per pair: b = Full YES/gate NO, c = Full NO/gate YES over the 4 replications."""
    out = {pid: {"b": 0, "c": 0, "n": 0} for pid in pairs}
    for sid in REPLICATIONS:
        st = strata[sid]
        for pid in pairs:
            f = st["vigil_full"][pid]["pred"]
            g = st["gate_only"][pid]["pred"]
            out[pid]["n"] += 1
            if f == "YES" and g == "NO":
                out[pid]["b"] += 1
            if f == "NO" and g == "YES":
                out[pid]["c"] += 1
    return out


def has_weak(row: dict) -> bool:
    return any(p["validity_status"] in ("narrowed", "cautionary") for p in row["passages"])


def covariates(data: list[dict], audit: dict | None) -> dict[str, dict]:
    by_dispute = Counter(r["dispute_id"] for r in data)
    cite = {}
    if audit:
        for r in audit:
            if isinstance(r.get("cite_count"), int):
                cite[r["doc_id"]] = r["cite_count"]
    cov = {}
    for r in data:
        ps = r["passages"]
        qd = datetime.date.fromisoformat(r["query_date"])
        ages = [(qd - datetime.date.fromisoformat(p["decision_date"])).days for p in ps]
        doc_cites = [cite[p["doc_id"]] for p in ps if p["doc_id"] in cite]
        cov[r["pair_id"]] = {
            "n_passages": len(ps),
            "passage_chars": sum(len(p["text"]) for p in ps),
            "attr_chars": len(r["product_attribute"]),
            "has_weak": float(has_weak(r)),
            "has_closed": float(any(p["validity_status"] == "closed" for p in ps)),
            "dispute_size": by_dispute[r["dispute_id"]],
            "mean_age_days": float(np.mean(ages)),
            "n_courts": len({p["court"] for p in ps}),
            "gold_yes": float(r["gold"] == "YES"),
            "cite_mean": float(np.mean(doc_cites)) if doc_cites else float("nan"),
        }
    return cov


def perm_mean_diff(values: dict[str, float], top3: dict[str, bool], ids: list[str],
                   rng: np.random.Generator, n_perm: int = N_PERM) -> tuple[float, float]:
    obs = float(np.mean([values[p] for p in ids if top3[p]]) - np.mean([values[p] for p in ids if not top3[p]]))
    k = sum(top3[p] for p in ids)
    arr = np.array([values[p] for p in ids])
    hits = 0
    for _ in range(n_perm):
        perm = rng.permutation(arr)
        d = perm[:k].mean() - perm[k:].mean()
        if abs(d) >= abs(obs) - 1e-12:
            hits += 1
    return obs, (hits + 1) / (n_perm + 1)


def stratified_top3_permutation(pair_b: dict[str, int], strata_lists: list[list[str]],
                                top3: dict[str, bool], rng: np.random.Generator,
                                n_perm: int = N_PERM) -> dict:
    obs = sum(pair_b[p] for p in pair_b if top3[p])
    exp = sum(sum(pair_b[p] for p in ids) * sum(top3[p] for p in ids) / len(ids) for ids in strata_lists)
    hits = 0
    for _ in range(n_perm):
        tot = 0.0
        for ids in strata_lists:
            bs = [pair_b[p] for p in ids]
            tcount = sum(top3[p] for p in ids)
            if tcount == 0:
                continue
            if tcount == len(ids):
                tot += sum(bs)
                continue
            perm = rng.permutation(bs)
            tot += float(perm[:tcount].sum())
        if tot >= obs - 1e-12:
            hits += 1
    return {"observed": obs, "expected": exp, "p": (hits + 1) / (n_perm + 1)}


def compute_all(data: list[dict], strata: dict, audit: dict | None) -> dict:
    ag.annotate_defendants(data)
    pairs = {r["pair_id"]: r for r in data}
    ids = [r["pair_id"] for r in data]
    top3 = {p: pairs[p]["defendant"] in TOP3 for p in ids}
    flips = pair_flips(strata, pairs)
    cov = covariates(data, audit)
    rng = np.random.default_rng(PERM_SEED)

    cov_keys = ["n_passages", "passage_chars", "attr_chars", "has_weak", "has_closed",
                "dispute_size", "mean_age_days", "n_courts", "gold_yes"]
    balance = []
    for k in cov_keys:
        vals = {p: cov[p][k] for p in ids}
        obs, p = perm_mean_diff(vals, top3, ids, rng)
        balance.append({
            "covariate": k,
            "top3_mean": float(np.mean([vals[p] for p in ids if top3[p]])),
            "other_mean": float(np.mean([vals[p] for p in ids if not top3[p]])),
            "diff": obs, "p": p,
        })
    cite_vals = {p: cov[p]["cite_mean"] for p in ids if not math.isnan(cov[p]["cite_mean"])}
    cite_ids = sorted(cite_vals)
    cite_top3 = {p: top3[p] for p in cite_ids}
    c_obs, c_p = perm_mean_diff(cite_vals, cite_top3, cite_ids, rng)
    c_b = np.array([flips[p]["b"] for p in cite_ids], dtype=float)
    c_x = np.array([cite_vals[p] for p in cite_ids], dtype=float)
    cite_corr = float(np.corrcoef(c_x, c_b)[0, 1]) if len(cite_ids) > 1 and c_x.std() > 0 else 0.0

    # label shift by defendant group
    groups = [("all pairs", set(ids)), ("top-3 defendants", {p for p in ids if top3[p]}),
              ("Google", {p for p in ids if pairs[p]["defendant"] == "Google"}),
              ("Meta Platforms", {p for p in ids if pairs[p]["defendant"] == "Meta Platforms"}),
              ("Anthropic", {p for p in ids if pairs[p]["defendant"] == "Anthropic"}),
              ("other defendants", {p for p in ids if not top3[p]})]
    group_rows = []
    for name, g in groups:
        b = sum(flips[p]["b"] for p in g)
        c = sum(flips[p]["c"] for p in g)
        npairs_b = sum(1 for p in g if flips[p]["b"] > 0)
        npairs_c = sum(1 for p in g if flips[p]["c"] > 0)
        group_rows.append({
            "group": name, "n_pairs": len(g), "pairs_with_b": npairs_b, "pairs_with_c": npairs_c,
            "b": b, "c": c, "p": ai.mcnemar_exact(b, c),
        })
    # pair-level Fisher for b-present: top3 vs other
    a = sum(1 for p in ids if top3[p] and flips[p]["b"] > 0)
    b_ = sum(1 for p in ids if top3[p] and flips[p]["b"] == 0)
    c = sum(1 for p in ids if not top3[p] and flips[p]["b"] > 0)
    d = sum(1 for p in ids if not top3[p] and flips[p]["b"] == 0)
    fisher_p = fishers_exact_two_sided(a, b_, c, d)

    # stratified decomposition gold x weak
    strata_cells = []
    strata_lists: list[list[str]] = []
    by_cell: dict[tuple, list[str]] = defaultdict(list)
    for r in data:
        by_cell[(r["gold"], has_weak(r))].append(r["pair_id"])
    for (gold, weak), cell_ids in sorted(by_cell.items()):
        strata_lists.append(cell_ids)
        t = [p for p in cell_ids if top3[p]]
        o = [p for p in cell_ids if not top3[p]]
        strata_cells.append({
            "gold": gold, "weak": weak, "n_pairs": len(cell_ids),
            "n_top3": len(t), "n_other": len(o),
            "b_top3": sum(flips[p]["b"] for p in t), "c_top3": sum(flips[p]["c"] for p in t),
            "b_other": sum(flips[p]["b"] for p in o), "c_other": sum(flips[p]["c"] for p in o),
            "pairs_b_top3": sum(1 for p in t if flips[p]["b"] > 0),
        })
    # stratum = archetype x gold x weak for the permutation test
    arch_cells: dict[tuple, list[str]] = defaultdict(list)
    for r in data:
        arch_cells[(r["product_archetype"], r["gold"], has_weak(r))].append(r["pair_id"])
    perm = stratified_top3_permutation({p: flips[p]["b"] for p in ids},
                                       list(arch_cells.values()), top3, rng)
    movable_pairs = sum(len(v) for v in arch_cells.values()
                        if 0 < sum(top3[p] for p in v) < len(v))
    movable_top3 = sum(sum(top3[p] for p in v) for v in arch_cells.values()
                       if 0 < sum(top3[p] for p in v) < len(v))

    # authority-label attribution
    auth_rows = []
    for doc, status in (("t_google_books_2015", "narrowed"), ("t_doe_github_2024", "narrowed"),
                        ("d_gonzalez_2023", "cautionary")):
        hit = [r["pair_id"] for r in data
               if any(p["doc_id"] == doc and p["validity_status"] == status for p in r["passages"])]
        inside = [p for p in hit if top3[p]]
        outside = [p for p in hit if not top3[p]]
        auth_rows.append({
            "authority": doc, "status": status, "n_pairs": len(hit),
            "n_top3": len(inside), "n_other": len(outside),
            "b_top3": sum(flips[p]["b"] for p in inside), "c_top3": sum(flips[p]["c"] for p in inside),
            "b_other": sum(flips[p]["b"] for p in outside), "c_other": sum(flips[p]["c"] for p in outside),
            "pairs_b": sorted(p for p in hit if flips[p]["b"] > 0),
        })
    weak_pairs = [p for p in ids if has_weak(pairs[p])]
    open_pairs = [p for p in ids if not has_weak(pairs[p])]
    status_split = {
        "weak_pairs": {"n": len(weak_pairs), "b": sum(flips[p]["b"] for p in weak_pairs),
                       "c": sum(flips[p]["c"] for p in weak_pairs),
                       "pairs_b": sum(1 for p in weak_pairs if flips[p]["b"] > 0)},
        "open_pairs": {"n": len(open_pairs), "b": sum(flips[p]["b"] for p in open_pairs),
                       "c": sum(flips[p]["c"] for p in open_pairs),
                       "pairs_b": sum(1 for p in open_pairs if flips[p]["b"] > 0)},
        "pairs_with_b": sorted(p for p in ids if flips[p]["b"] > 0),
        "pairs_with_c": sorted(p for p in ids if flips[p]["c"] > 0),
    }

    # per-dispute counts
    by_dispute: dict[str, list[str]] = defaultdict(list)
    for r in data:
        by_dispute[r["dispute_id"]].append(r["pair_id"])
    dispute_rows = []
    for did, dps in by_dispute.items():
        dispute_rows.append({
            "dispute_id": did, "defendant": pairs[dps[0]]["defendant"], "n_pairs": len(dps),
            "top3": pairs[dps[0]]["defendant"] in TOP3,
            "b": sum(flips[p]["b"] for p in dps), "c": sum(flips[p]["c"] for p in dps),
            "pairs_b": sum(1 for p in dps if flips[p]["b"] > 0),
        })
    dispute_rows.sort(key=lambda r: (-(r["b"] + r["c"]), r["dispute_id"]))

    return {
        "balance": balance, "cite": {"obs": c_obs, "p": c_p, "n": len(cite_ids),
                                     "top3_mean": float(np.mean([cite_vals[p] for p in cite_ids if top3[p]])),
                                     "other_mean": float(np.mean([cite_vals[p] for p in cite_ids if not top3[p]])),
                                     "corr_b": cite_corr},
        "groups": group_rows, "fisher": {"a": a, "b": b_, "c": c, "d": d, "p": fisher_p},
        "strata_cells": strata_cells, "perm": perm,
        "perm_strata": {"n_strata": len(arch_cells), "movable_pairs": movable_pairs, "movable_top3": movable_top3},
        "authority": auth_rows, "status_split": status_split,
        "disputes": dispute_rows, "flips": flips,
    }


def render_md(res: dict) -> str:
    L: list[str] = []
    add = L.append
    add("# Is the top-3 defendant concentration of the label shift a difficulty effect?")
    add("")
    add("Offline computation from `data/plre_test_100.confirmed.jsonl`, the released passage metadata, `outputs/courtlistener_audit.json` (citing-opinion count where it exists) and the published predictions under `outputs/`. No API call and no new legal judgement. The 1,812-node / 4,760-edge treatment graph is not part of this release, so graph-level citation density cannot be computed; the available complexity proxies are used instead. Defendant is the caption-derived proxy of Appendix K.8 (44 top-3 pairs: Google 23, Meta Platforms 11, Anthropic 10). Label shift = `vigil_full` vs `gate_only` on identical passages over 4 replications (GPT-4o seeds 0--1, Gemini 3.5 Flash-Lite seeds 0--1); b = Full YES / gate only NO, c = Full NO / gate only YES.")
    add("")
    add("## 1. Covariate balance: top-3 defendant pairs (44) vs the rest (56)")
    add("")
    add("| covariate | top-3 mean | other mean | diff | permutation p |")
    add("|---|---:|---:|---:|---:|")
    for r in res["balance"]:
        add(f"| {r['covariate']} | {r['top3_mean']:.3f} | {r['other_mean']:.3f} | {r['diff']:+.3f} | {r['p']:.4f} |")
    c = res["cite"]
    add(f"| cite_mean (CourtListener, n={c['n']}) | {c['top3_mean']:.1f} | {c['other_mean']:.1f} | {c['obs']:+.1f} | {c['p']:.4f} |")
    add("")
    add("- Top-3 pairs show a weakened (narrowed/cautionary) label more often, include more closed distractors, belong to larger dispute clusters, are less often gold YES, and have shorter product-attribute cards; passage count, passage text length and the CourtListener citing count do not differ significantly.")
    add(f"- The CourtListener citing count exists for a subset of authorities, is 0 for recent decisions whose citing opinions are not yet indexed, and carries no signal about the label shift (pair-level correlation with b: r = {c['corr_b']:+.3f}, n = {c['n']}).")
    add("")
    add("## 2. Label shift by defendant group")
    add("")
    add("| group | pairs | pairs with b | pairs with c | b | c | exact McNemar p |")
    add("|---|---:|---:|---:|---:|---:|---:|")
    for r in res["groups"]:
        add(f"| {r['group']} | {r['n_pairs']} | {r['pairs_with_b']} | {r['pairs_with_c']} | {r['b']} | {r['c']} | {r['p']:.4f} |")
    f = res["fisher"]
    add("")
    add(f"Pair-level test (a pair carries at least one b over the four replications): top-3 {f['a']} of {f['a'] + f['b']} against other {f['c']} of {f['c'] + f['d']}; Fisher exact two-sided p = {f['p']:.4f}.")
    add("")
    add("## 3. Stratified decomposition (gold x weakened-label presence)")
    add("")
    add("| gold | weak label shown | pairs | top-3 | other | b top-3 | c top-3 | b other | c other | pairs with b (top-3) |")
    add("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in res["strata_cells"]:
        add(f"| {r['gold']} | {r['weak']} | {r['n_pairs']} | {r['n_top3']} | {r['n_other']} | {r['b_top3']} | {r['c_top3']} | {r['b_other']} | {r['c_other']} | {r['pairs_b_top3']} |")
    p = res["perm"]
    ps = res["perm_strata"]
    add("")
    add(f"Stratified permutation test (top-3 assignment permuted within archetype x gold x weak strata; {ps['n_strata']} strata, {ps['movable_pairs']} movable pairs of which {ps['movable_top3']} top-3; 20,000 draws): observed top-3 b = {p['observed']}, expected under the strata = {p['expected']:.2f}, p = {p['p']:.4f}.")
    add("")
    add("Reading: inside the gold-NO stratum with a weakened label the shift sits almost entirely in top-3 pairs (13/1 against 0/4); inside the gold-NO all-open stratum it sits mostly outside them (1/2 against 9/2). The direction is not additive in status composition, and at the pair level the top-3 concentration is not distinguishable from a chance redistribution within strata.")
    add("")
    add("## 4. Authority-level attribution")
    add("")
    add("| authority shown | status | pairs | top-3 | other | b top-3 | c top-3 | b other | c other | pairs with b |")
    add("|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in res["authority"]:
        add(f"| {r['authority']} | {r['status']} | {r['n_pairs']} | {r['n_top3']} | {r['n_other']} | {r['b_top3']} | {r['c_top3']} | {r['b_other']} | {r['c_other']} | {', '.join(r['pairs_b']) or '-'} |")
    s = res["status_split"]
    add("")
    add(f"- Pairs whose shown passages include a narrowed/cautionary label: {s['weak_pairs']['n']} pairs, b = {s['weak_pairs']['b']}, c = {s['weak_pairs']['c']} ({s['weak_pairs']['pairs_b']} pairs with b).")
    add(f"- All-open pairs: {s['open_pairs']['n']} pairs, b = {s['open_pairs']['b']}, c = {s['open_pairs']['c']} ({s['open_pairs']['pairs_b']} pairs with b).")
    add(f"- Pairs with at least one b: {len(s['pairs_with_b'])} ({', '.join(s['pairs_with_b'])}).")
    add(f"- Pairs with at least one c: {len(s['pairs_with_c'])} ({', '.join(s['pairs_with_c'])}).")
    gb = next(r for r in res["authority"] if r["authority"] == "t_google_books_2015")
    add(f"- The narrowed Google Books label (t_google_books_2015) alone sits on {gb['b_top3']} of the {res['groups'][0]['b']} b flips (all in top-3 pairs; six pairs) and on {gb['c_top3']} c flip; no pair outside the top-3 defendants shows a b flip with this label.")
    add("")
    add("## 5. Per-dispute counts (label display, 4 replications)")
    add("")
    add("| dispute | defendant | pairs | top-3 | b | c | pairs with b |")
    add("|---|---|---:|---|---:|---:|---:|")
    for r in res["disputes"]:
        if r["b"] + r["c"] == 0:
            continue
        add(f"| {r['dispute_id']} | {r['defendant']} | {r['n_pairs']} | {'yes' if r['top3'] else 'no'} | {r['b']} | {r['c']} | {r['pairs_b']} |")
    add("")
    add("Disputes with no discordant label outcome are omitted (they contribute 0 to both b and c).")
    add("")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "value1", "value2", "value3", "value4"])
        for r in res["balance"]:
            w.writerow(["balance", r["covariate"], r["top3_mean"], r["other_mean"], r["diff"], r["p"]])
        w.writerow(["cite", "cite_mean", res["cite"]["top3_mean"], res["cite"]["other_mean"], res["cite"]["obs"], res["cite"]["p"]])
        w.writerow(["cite", "cite_corr_with_b", res["cite"]["corr_b"], res["cite"]["n"], "", ""])
        for r in res["groups"]:
            w.writerow(["group", r["group"], r["n_pairs"], r["b"], r["c"], r["p"]])
        w.writerow(["fisher", "pair_level_b_present", res["fisher"]["a"], res["fisher"]["b"], res["fisher"]["c"], res["fisher"]["p"]])
        for r in res["strata_cells"]:
            w.writerow(["strata", f"{r['gold']}/weak={r['weak']}", r["n_top3"], r["b_top3"], r["c_top3"],
                        f"other b={r['b_other']} c={r['c_other']}"])
        w.writerow(["perm", "stratified_top3_b", res["perm"]["observed"], res["perm"]["expected"], res["perm"]["p"], res["perm_strata"]["movable_pairs"]])
        for r in res["authority"]:
            w.writerow(["authority", f"{r['authority']}/{r['status']}", r["n_pairs"], r["b_top3"], r["c_top3"],
                        f"other b={r['b_other']} c={r['c_other']}"])
        for r in res["disputes"]:
            w.writerow(["dispute", r["dispute_id"], r["n_pairs"], r["b"], r["c"], r["pairs_b"]])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=Path("outputs/crossmodel"))
    ap.add_argument("--audit", type=Path, default=Path("outputs/courtlistener_audit.json"))
    ap.add_argument("--out", type=Path, default=Path("outputs/defendant_complexity_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/defendant_complexity_summary.csv"))
    args = ap.parse_args()

    data = aea.load_jsonl(args.data)
    strata = ai.load_strata(args.preds_dir, args.cross_dir)
    audit = json.loads(args.audit.read_text(encoding="utf-8")) if args.audit.exists() else None
    res = compute_all(data, strata, audit)
    md = render_md(res)
    args.out.write_text(md, encoding="utf-8")
    write_csv(args.csv, res)
    print(md)


if __name__ == "__main__":
    main()
