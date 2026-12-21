#!/usr/bin/env python3
"""Five-seed open-weight analysis of the 100-pair controlled re-run (offline).

Reads the predictions that ``run_openweight_eval.py`` wrote under
``outputs/openweight/<model-slug>/`` (Qwen2.5-7B-Instruct, seeds 0--4, four
core conditions, 100 pairs each = 2,000 calls) and reports, per condition:

  * P/R/F1, stale-citation rates (citation and pair level), and unseen
    citations per seed, with the mean and standard deviation over seeds,
  * the four paired contrasts of the mechanism analysis
    (removal under the matched prompt, the announced gate-only prompt, label
    display on identical passages, prompt only at fixed passages, and
    Full against no gate), per seed and pooled over the five seeds
    (exact McNemar, conditional OR with Clopper-Pearson CI, paired-bootstrap
    CIs, identical-input split),
  * the non-distractor subset (80 pairs), and
  * agreement with the published GPT-4o and Gemini 3.5 Flash-Lite seed-0 runs
    and seed-0 consensus on the 64 pairs shared by the five VIGIL Full models.

No API call is made and no new legal judgement is involved.  The across-seed
spread is decoding variation only (seed argument and exemplar order, with 4-bit
quantization fixed); it is not a confidence interval.  The pooled exact tests
treat the five seed runs of the same 100 pairs as independent replications and
are subject to the same pair-level dependence caveat as the pooled tests of
``analyze_inference.py``.

Usage
  python scripts/analyze_openweight_multiseed.py \
      --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs/openweight/qwen2.5-7b-instruct --seeds 0,1,2,3,4 \
      --out outputs/openweight/qwen2.5-7b-instruct/openweight_summary.md \
      --csv outputs/openweight/qwen2.5-7b-instruct/openweight_summary.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import analyze_inference as ai

CONDITIONS = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")
CONTRASTS = (
    ("removal_matched", "gate_only_matched", "vigil_no_gate",
     "removal, matched prompt (closed dropped; no-gate prompt)"),
    ("gate_prompt", "gate_only", "vigil_no_gate",
     "gate-only prompt (closed dropped; announced removal)"),
    ("matched_vs_gate", "gate_only_matched", "gate_only",
     "prompt only at fixed passages (matched vs gate-only prompt)"),
    ("label_display", "vigil_full", "gate_only",
     "label display (same passages, labels shown vs hidden)"),
    ("full_vs_nogate", "vigil_full", "vigil_no_gate",
     "VIGIL Full vs no gate (labels + removal)"),
)


def load_jsonl(path: Path) -> list[dict]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def closed_ids_by_pair(data: list[dict]) -> dict[str, set[str]]:
    return {
        r["pair_id"]: {str(p.get("doc_id")) for p in r.get("passages", [])
                       if p.get("validity_status") == "closed"}
        for r in data
    }


def mean_std(xs: list[float]) -> tuple[float, float]:
    if not xs:
        return 0.0, 0.0
    m = sum(xs) / len(xs)
    return m, math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def prf(rows: list[dict]) -> tuple[float, float, float]:
    tp = sum(r["gold"] == "YES" and r["pred"] == "YES" for r in rows)
    fp = sum(r["gold"] == "NO" and r["pred"] == "YES" for r in rows)
    fn = sum(r["gold"] == "YES" and r["pred"] == "NO" for r in rows)
    p = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * rec / (p + rec) if p + rec else 0.0
    return p, rec, f1


def stale_stats(rows: list[dict], closed: dict[str, set[str]]) -> tuple[float, float, int, int]:
    cites = 0
    stale = 0
    stale_pairs = 0
    for r in rows:
        ids = [str(d) for d in (r.get("supporting_doc_ids") or [])]
        cl = closed.get(r["pair_id"], set())
        cites += len(ids)
        n_stale = sum(1 for d in ids if d in cl)
        stale += n_stale
        stale_pairs += int(n_stale > 0)
    return (stale / cites if cites else 0.0,
            stale_pairs / len(rows) if rows else 0.0,
            stale, cites)


def unseen_count(rows: list[dict]) -> int:
    return sum(1 for r in rows for d in (r.get("supporting_doc_ids") or [])
               if str(d) not in set(map(str, r.get("shown_doc_ids") or [])))


def load_runs(preds_dir: Path, seeds: list[int], conds: tuple[str, ...]) -> dict[int, dict[str, dict[str, dict]]]:
    runs: dict[int, dict[str, dict[str, dict]]] = {}
    for seed in seeds:
        runs[seed] = {}
        for cond in conds:
            p = preds_dir / f"preds_{cond}_seed{seed}.jsonl"
            if not p.exists():
                raise SystemExit(f"missing prediction file: {p}")
            runs[seed][cond] = {r["pair_id"]: r for r in load_jsonl(p)}
    return runs


def condition_table(runs, seeds, closed, pairs):
    out = {}
    for cond in CONDITIONS:
        per_seed = []
        for seed in seeds:
            rows = list(runs[seed][cond].values())
            for r in rows:
                r["gold"] = pairs[r["pair_id"]]["gold"]
            p, r, f1 = prf(rows)
            sc, sp, stale, cites = stale_stats(rows, closed)
            per_seed.append({
                "seed": seed, "n": len(rows), "P": p, "R": r, "F1": f1,
                "stale_cite": sc, "stale_pair": sp, "stale": stale, "cites": cites,
                "unseen": unseen_count(rows),
                "yes_rate": sum(1 for x in rows if x["pred"] == "YES") / len(rows) if rows else 0.0,
            })
        f1s = [x["F1"] for x in per_seed]
        m, sd = mean_std(f1s)
        out[cond] = {
            "seeds": per_seed,
            "F1_mean": m, "F1_std": sd,
            "P_mean": sum(x["P"] for x in per_seed) / len(per_seed),
            "R_mean": sum(x["R"] for x in per_seed) / len(per_seed),
            "stale_cite_min": min(x["stale_cite"] for x in per_seed),
            "stale_cite_max": max(x["stale_cite"] for x in per_seed),
            "stale_pair_min": min(x["stale_pair"] for x in per_seed),
            "stale_pair_max": max(x["stale_pair"] for x in per_seed),
            "stale_total": sum(x["stale"] for x in per_seed),
            "cites_total": sum(x["cites"] for x in per_seed),
        }
    return out


def contrast_table(runs, seeds, pairs):
    out = {}
    for key, a, b, label in CONTRASTS:
        per_seed = []
        blobs = []
        for seed in seeds:
            ids = sorted(set(runs[seed][a]) & set(runs[seed][b]))
            st = ai.paired_stats(runs[seed][a], runs[seed][b], ids, pairs)
            # identical-input split of the changed decisions
            same_in = same_ch = diff_in = diff_ch = 0
            for pid in ids:
                ra, rb = runs[seed][a][pid], runs[seed][b][pid]
                same = set(map(str, ra.get("shown_doc_ids") or [])) == set(map(str, rb.get("shown_doc_ids") or []))
                changed = ra["pred"] != rb["pred"]
                if same:
                    same_in += 1
                    same_ch += int(changed)
                else:
                    diff_in += 1
                    diff_ch += int(changed)
            st.update({"seed": seed, "same_in": same_in, "same_ch": same_ch,
                       "diff_in": diff_in, "diff_ch": diff_ch})
            per_seed.append(st)
            blobs.append((f"seed{seed}", runs[seed][a], runs[seed][b], ids))
        pooled = ai.pooled_stats(blobs, pairs)
        pooled["same_in"] = sum(x["same_in"] for x in per_seed)
        pooled["same_ch"] = sum(x["same_ch"] for x in per_seed)
        pooled["diff_in"] = sum(x["diff_in"] for x in per_seed)
        pooled["diff_ch"] = sum(x["diff_ch"] for x in per_seed)
        out[key] = {"label": label, "a": a, "b": b, "per_seed": per_seed, "pooled": pooled}
    return out


def nondistractor_table(runs, seeds, data, pairs):
    ids = [r["pair_id"] for r in data
           if not any(p.get("validity_status") == "closed" for p in r["passages"])]
    out = {"n": len(ids), "conditions": {}}
    for cond in CONDITIONS:
        f1s = []
        for seed in seeds:
            rows = []
            for pid in ids:
                r = dict(runs[seed][cond][pid])
                r["gold"] = pairs[pid]["gold"]
                rows.append(r)
            # identical on the 80 pairs between matched and no gate?
            f1s.append(prf(rows)[2])
        m, sd = mean_std(f1s)
        out["conditions"][cond] = {"F1": f1s, "mean": m, "std": sd}
    # matched vs no gate on the 80 non-distractor pairs: changed decisions over all seeds
    same_changes = 0
    for seed in seeds:
        for pid in ids:
            if runs[seed]["gate_only_matched"][pid]["pred"] != runs[seed]["vigil_no_gate"][pid]["pred"]:
                same_changes += 1
    out["matched_vs_nogate_changed"] = same_changes
    out["matched_vs_nogate_total"] = len(ids) * len(seeds)
    return out


def agreement_table(runs, seeds, data, outputs_dir: Path, cross_dir: Path):
    """Seed-0 agreement with the published GPT-4o and Gemini seed-0 runs."""
    out: dict = {"pairs": {}, "consensus": None}
    gpt = {
        "vigil_full": outputs_dir / "preds_vigil_full_seed0.jsonl",
        "gate_only": outputs_dir / "preds_gate_only_seed0.jsonl",
        "vigil_no_gate": outputs_dir / "preds_vigil_no_gate_seed0.jsonl",
        "gate_only_matched": outputs_dir / "matched_gate" / "gpt4o_matched_seed0_full.jsonl",
    }
    gem = {c: cross_dir / f"preds_gemini-3.5-flash-lite_{c}_seed0.jsonl" for c in CONDITIONS}
    for other, paths in (("gpt-4o-2024-08-06", gpt), ("gemini-3.5-flash-lite", gem)):
        for cond in CONDITIONS:
            p = paths.get(cond)
            if not p or not p.exists():
                continue
            a = runs[0][cond]
            b = {r["pair_id"]: r for r in load_jsonl(p)}
            ids = sorted(set(a) & set(b))
            if not ids:
                continue
            x = [a[i]["pred"] for i in ids]
            y = [b[i]["pred"] for i in ids]
            agree = sum(1 for u, v in zip(x, y) if u == v) / len(ids)
            out["pairs"][f"{other}|{cond}"] = {
                "n": len(ids), "agree": agree, "kappa": ai_agreement_kappa(x, y),
            }
    # Seed-0 consensus on the 64 pairs shared by the five VIGIL Full models.
    full_paths = {
        "gpt-4o": outputs_dir / "preds_vigil_full_seed0.jsonl",
        "gemini-3.5-flash-lite": cross_dir / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl",
        "gpt-oss-120b": cross_dir / "preds_gpt-oss-120b_vigil_full_seed0.jsonl",
        "qwen3.8-27b": cross_dir / "preds_qwen3.8-27b_vigil_full_seed0.jsonl",
    }
    models = {}
    for name, p in full_paths.items():
        if p.exists():
            models[name] = {r["pair_id"]: r for r in load_jsonl(p)}
    models["qwen2.5-7b-instruct"] = runs[0]["vigil_full"]
    if len(models) >= 2:
        ids = sorted(set.intersection(*[set(r) for r in models.values()]))
        gold = {r["pair_id"]: r["gold"] for r in data}
        unanimous = correct = 0
        disagree = disagree_err = maj_correct = 0
        for pid in ids:
            preds = [models[m][pid]["pred"] for m in models]
            if len(set(preds)) == 1:
                unanimous += 1
                correct += int(preds[0] == gold[pid])
            else:
                disagree += 1
                disagree_err += int(any(x != gold[pid] for x in preds))
            yes = preds.count("YES")
            maj = "YES" if yes * 2 > len(preds) else "NO"
            maj_correct += int(maj == gold[pid])
        out["consensus"] = {
            "models": sorted(models), "n": len(ids), "unanimous": unanimous,
            "unanimous_correct": correct, "disagree": disagree,
            "disagree_with_error": disagree_err, "majority_correct": maj_correct,
        }
    return out


def ai_agreement_kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    if n == 0:
        return 0.0
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pa = sum(1 for x in a if x == "YES") / n
    pb = sum(1 for y in b if y == "YES") / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else 0.0


def render_md(cond_res, contrast_res, nondist, agree, seeds, preds_dir) -> str:
    L: list[str] = []
    _model_label = "open-weight model"
    _first = sorted(preds_dir.glob("preds_*.jsonl"))
    if _first:
        try:
            _rec = json.loads(_first[0].read_text(encoding="utf-8").splitlines()[0])
            _model_label = str(_rec.get("model") or _model_label)
        except Exception:
            pass
    L.append(f"# Five-seed open-weight check: {_model_label} ({preds_dir})\n")
    L.append(
        f"Predictions: {len(CONDITIONS)} conditions x {len(seeds)} seeds {seeds} x 100 pairs "
        f"= {len(CONDITIONS) * len(seeds) * 100} single calls, same confirmed 100-pair file, "
        "temperature 0.2, 4-bit NF4 on a Tesla T4 GPU. Spread over seeds is decoding "
        "variation only; it is not a confidence interval. Pooled exact tests treat the "
        "seed runs as independent replications (same pair-level dependence caveat as "
        "`inference_summary.md`).\n"
    )
    L.append("## 1. Condition scores\n")
    L.append("| condition | " + " | ".join(f"F1 s{s}" for s in seeds) + " | F1 mean | std | mean P | mean R | stale cite % | stale pair % |")
    L.append("|---|" + "---:|" * (len(seeds) + 6))
    for cond in CONDITIONS:
        c = cond_res[cond]
        cells = " | ".join(f"{x['F1']:.3f}" for x in c["seeds"])
        L.append(f"| {cond} | {cells} | {c['F1_mean']:.3f} | {c['F1_std']:.3f} | "
                 f"{c['P_mean']:.3f} | {c['R_mean']:.3f} | "
                 f"{c['stale_cite_min']:.3f}-{c['stale_cite_max']:.3f} | "
                 f"{c['stale_pair_min']:.3f}-{c['stale_pair_max']:.3f} |")
    L.append("")
    L.append("Stale citations are 0 by construction where closed passages are not shown; the "
             f"ungated condition makes {cond_res['vigil_no_gate']['stale_total']} stale citations "
             f"of {cond_res['vigil_no_gate']['cites_total']} in total.\n")
    L.append("## 2. Paired contrasts (per seed and pooled)\n")
    L.append("| contrast | per-seed fix/brk | pooled fix/brk | pooled b/c | McNemar p (pooled) | dF1 [95% CI] | dYES [95% CI] | same-in changed | diff-in changed |")
    L.append("|---|---|---:|---:|---:|---|---|---:|---:|")
    for key, _a, _b, _label in CONTRASTS:
        r = contrast_res[key]
        per = " ".join(f"{x['fixed']}/{x['broken']}" for x in r["per_seed"])
        p = r["pooled"]
        L.append(f"| {r['label']} | {per} | {p['fixed']}/{p['broken']} | {p['b']}/{p['c']} | "
                 f"{p['p']:.4g} | {p['d_f1']:+.3f} [{p['d_f1_ci'][0]:+.3f}, {p['d_f1_ci'][1]:+.3f}] | "
                 f"{p['d_yes']:+.3f} [{p['d_yes_ci'][0]:+.3f}, {p['d_yes_ci'][1]:+.3f}] | "
                 f"{p['same_ch']}/{p['same_in']} | {p['diff_ch']}/{p['diff_in']} |")
    L.append("")
    L.append("## 3. Non-distractor subset (80 pairs)\n")
    L.append(f"| condition | " + " | ".join(f"F1 s{s}" for s in seeds) + " | mean |")
    L.append("|---|" + "---:|" * (len(seeds) + 1))
    for cond in CONDITIONS:
        c = nondist["conditions"][cond]
        cells = " | ".join(f"{x:.3f}" for x in c["F1"])
        L.append(f"| {cond} | {cells} | {c['mean']:.3f} |")
    L.append("")
    L.append(f"Matched vs. no gate on these 80 pairs: {nondist['matched_vs_nogate_changed']} changed "
             f"decisions of {nondist['matched_vs_nogate_total']} pair-seed observations.\n")
    if agree["pairs"]:
        L.append("## 4. Agreement with published seed-0 runs\n")
        L.append("| condition | other model | n | agreement | Cohen's kappa |")
        L.append("|---|---|---:|---:|---:|")
        for k in sorted(agree["pairs"]):
            other, cond = k.split("|")
            a = agree["pairs"][k]
            L.append(f"| {cond} | {other} | {a['n']} | {a['agree']:.3f} | {a['kappa']:.3f} |")
        L.append("")
    if agree.get("consensus"):
        c = agree["consensus"]
        L.append(f"Seed-0 VIGIL Full consensus over {len(c['models'])} models on {c['n']} shared pairs "
                 f"({', '.join(c['models'])}): unanimous {c['unanimous']} (all correct {c['unanimous_correct']}), "
                 f"majority correct {c['majority_correct']}/{c['n']}, disagreements {c['disagree']} "
                 f"(containing an error {c['disagree_with_error']}).\n")
    return "\n".join(L)


def write_csv(path: Path, cond_res, contrast_res, nondist, agree, seeds) -> None:
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section", "key", "seed", "metric", "value", "ci_low", "ci_high"])
        for cond in CONDITIONS:
            c = cond_res[cond]
            for x in c["seeds"]:
                for k in ("n", "P", "R", "F1", "stale_cite", "stale_pair", "stale", "cites", "unseen", "yes_rate"):
                    w.writerow(["condition", cond, x["seed"], k, x[k], "", ""])
            for k in ("F1_mean", "F1_std", "P_mean", "R_mean"):
                w.writerow(["condition", cond, "", k, c[k], "", ""])
        for key, _a, _b, _label in CONTRASTS:
            r = contrast_res[key]
            for x in r["per_seed"]:
                for k in ("n", "fixed", "broken", "b", "c", "p", "d_f1", "d_yes", "same_ch", "same_in", "diff_ch", "diff_in"):
                    w.writerow(["contrast_seed", key, x["seed"], k, x[k], "", ""])
                lo, hi = x["d_f1_ci"]
                w.writerow(["contrast_seed", key, x["seed"], "d_f1_ci_low", lo, "", ""])
                w.writerow(["contrast_seed", key, x["seed"], "d_f1_ci_high", hi, "", ""])
            p = r["pooled"]
            for k in ("n", "fixed", "broken", "b", "c", "p", "d_f1", "d_yes", "same_ch", "same_in", "diff_ch", "diff_in"):
                w.writerow(["contrast_pooled", key, "", k, p[k], "", ""])
            w.writerow(["contrast_pooled", key, "", "d_f1_ci_low", p["d_f1_ci"][0], "", ""])
            w.writerow(["contrast_pooled", key, "", "d_f1_ci_high", p["d_f1_ci"][1], "", ""])
        for cond in CONDITIONS:
            for seed, v in zip(seeds, nondist["conditions"][cond]["F1"]):
                w.writerow(["nondistractor", cond, seed, "F1", v, "", ""])
            w.writerow(["nondistractor", cond, "", "F1_mean", nondist["conditions"][cond]["mean"], "", ""])
        for k, a in agree["pairs"].items():
            other, cond = k.split("|")
            w.writerow(["agreement", f"{other}|{cond}", "", "n", a["n"], "", ""])
            w.writerow(["agreement", f"{other}|{cond}", "", "agree", a["agree"], "", ""])
            w.writerow(["agreement", f"{other}|{cond}", "", "kappa", a["kappa"], "", ""])
        if agree.get("consensus"):
            for k, v in agree["consensus"].items():
                if isinstance(v, (int, float)):
                    w.writerow(["consensus", "five_seed0_vigil_full", "", k, v, "", ""])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs/openweight/qwen2.5-7b-instruct"))
    ap.add_argument("--seeds", default="0,1,2,3,4")
    ap.add_argument("--outputs-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=Path("outputs/crossmodel"))
    ap.add_argument("--out", type=Path, default=Path("outputs/openweight/qwen2.5-7b-instruct/openweight_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/openweight/qwen2.5-7b-instruct/openweight_summary.csv"))
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    data = load_jsonl(args.data)
    pairs = {r["pair_id"]: r for r in data}
    closed = closed_ids_by_pair(data)
    runs = load_runs(args.preds_dir, seeds, CONDITIONS)
    cond_res = condition_table(runs, seeds, closed, pairs)
    contrast_res = contrast_table(runs, seeds, pairs)
    nondist = nondistractor_table(runs, seeds, data, pairs)
    agree = agreement_table(runs, seeds, data, args.outputs_dir, args.cross_dir)
    md = render_md(cond_res, contrast_res, nondist, agree, seeds, args.preds_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(md)
    print(md)
    write_csv(args.csv, cond_res, contrast_res, nondist, agree, seeds)


if __name__ == "__main__":
    main()
