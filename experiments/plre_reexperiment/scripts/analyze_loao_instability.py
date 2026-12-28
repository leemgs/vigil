#!/usr/bin/env python3
"""Decompose the leave-one-archetype-out (LOAO) condition-selection instability (offline).

Every number is a function of the confirmed 100-pair file
(data/plre_test_100.confirmed.jsonl) and the published predictions under
outputs/.  No API call and no new legal judgement are made.

Appendix K.8 reports that the LOAO transfer of condition selection drops on
Gemini 3.5 Flash-Lite seed 1 (macro-F1 0.771 against 0.810 in-sample) and on
GPT-OSS-20B (0.636 against 0.658).  This file pinpoints the failure mode:

  1. For every replication and every held-out archetype: the micro-F1 of each
     condition on the other four archetypes, the margin over the runner-up
     (in pairs), which condition is chosen, and the held-out F1 of the chosen
     condition, the all-data choice and the per-archetype oracle.
  2. For the unstable replication (Gemini seed 1): the per-archetype confusion
     of vigil_full against gate_only (same passages, labels shown vs hidden),
     the pair-level flips that separate them, and the direction of each flip.
  3. The same decomposition for the GPT-OSS-20B subset (39 pairs, four
     archetypes) and the stable GPT-4o replications for contrast.

Usage
  python scripts/analyze_loao_instability.py --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --cross-dir outputs/crossmodel \
      --out outputs/loao_instability_summary.md --csv outputs/loao_instability_summary.csv
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import analyze_error_anatomy as aea
import analyze_generalization as ag
import analyze_inference as ai

LABELS = {
    "gpt4o_s0": "GPT-4o (s0)",
    "gpt4o_s1": "GPT-4o (s1)",
    "gemini_s0": "Gemini 3.5 FL (s0)",
    "gemini_s1": "Gemini 3.5 FL (s1)",
    "gpt_oss_20b_s0": "GPT-OSS-20B (s0)",
}
FOCUS = "gemini_s1"
CONTRAST = ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0")


def selection_margins(st: dict, data: list[dict], pairs: dict[str, dict]) -> dict:
    """Global choice and per-fold selection margins for one replication."""
    conds, ids = ag.selection_conditions(st)
    arch_of = {i: pairs[i]["product_archetype"] for i in ids}
    held_archs = sorted({arch_of[i] for i in ids})
    global_scores = {c: ag._micro_f1(st[c], ids, pairs) for c in conds}
    global_rank = sorted(conds, key=lambda c: (-global_scores[c], ag.CONDITION_ORDER.index(c)))
    global_best = global_rank[0]
    global_margin = global_scores[global_rank[0]] - (global_scores[global_rank[1]] if len(global_rank) > 1 else 0.0)
    folds = []
    for held in held_archs:
        train = [i for i in ids if arch_of[i] != held]
        test = [i for i in ids if arch_of[i] == held]
        train_scores = {c: ag._micro_f1(st[c], train, pairs) for c in conds}
        rank = sorted(conds, key=lambda c: (-train_scores[c], ag.CONDITION_ORDER.index(c)))
        chosen = rank[0]
        runner = rank[1] if len(rank) > 1 else None
        margin = train_scores[chosen] - (train_scores[runner] if runner else 0.0)
        test_scores = {c: ag._micro_f1(st[c], test, pairs) for c in conds}
        oracle = sorted(conds, key=lambda c: (-test_scores[c], ag.CONDITION_ORDER.index(c)))[0]
        folds.append({
            "stratum": None, "held_out": held, "n": len(test),
            "chosen": chosen, "runner_up": runner,
            "train_f1_chosen": train_scores[chosen],
            "train_f1_runner": train_scores[runner] if runner else None,
            "train_margin": margin,
            "train_margin_pairs": margin * len(train),
            "f1_transferred": test_scores[chosen],
            "f1_global_choice": test_scores[global_best],
            "global_choice": global_best,
            "oracle": oracle, "f1_oracle": test_scores[oracle],
            "f1_full": test_scores.get("vigil_full"),
            "f1_gate": test_scores.get("gate_only"),
            "switched": chosen != global_best,
            "loss_vs_global": test_scores[global_best] - test_scores[chosen],
        })
    macro_transferred = sum(f["f1_transferred"] for f in folds) / len(folds)
    macro_global = sum(f["f1_global_choice"] for f in folds) / len(folds)
    macro_oracle = sum(f["f1_oracle"] for f in folds) / len(folds)
    return {
        "stratum": None, "n": len(ids), "conditions": conds,
        "global_choice": global_best, "global_f1": global_scores[global_best],
        "global_runner_up": global_rank[1] if len(global_rank) > 1 else None,
        "global_margin": global_margin, "global_margin_pairs": global_margin * len(ids),
        "macro_transferred": macro_transferred, "macro_global_choice": macro_global,
        "macro_oracle": macro_oracle,
        "gap": macro_global - macro_transferred,
        "n_switched_folds": sum(f["switched"] for f in folds),
        "folds": folds,
    }


def per_archetype_confusion(st: dict, data: list[dict], pairs: dict[str, dict],
                            conds: tuple[str, str] = ("vigil_full", "gate_only")) -> list[dict]:
    out = []
    for arch in sorted({r["product_archetype"] for r in data}):
        ids = [r["pair_id"] for r in data if r["product_archetype"] == arch]
        if not ids or conds[0] not in st or conds[1] not in st:
            continue
        a = ai._confusion(st[conds[0]], ids, pairs)
        b = ai._confusion(st[conds[1]], ids, pairs)
        flips = []
        full_better = gate_better = 0
        for pid in ids:
            fa = st[conds[0]][pid]["pred"]
            fb = st[conds[1]][pid]["pred"]
            if fa == fb:
                continue
            gold = pairs[pid]["gold"]
            if fa == gold and fb != gold:
                full_better += 1
            elif fb == gold and fa != gold:
                gate_better += 1
            flips.append({
                "pair_id": pid, "gold": gold, "full": fa, "gate": fb,
                "better": "full" if fa == gold and fb != gold else ("gate" if fb == gold and fa != gold else "neither"),
            })
        out.append({
            "archetype": arch, "n": len(ids),
            "full": a, "gate": b,
            "f1_diff": a["F1"] - b["F1"],
            "full_better_pairs": full_better, "gate_better_pairs": gate_better,
            "net_full_better": full_better - gate_better,
            "flips": flips,
        })
    return out


def compute_all(data: list[dict], strata: dict, pairs: dict[str, dict]) -> dict:
    by_stratum = {}
    for sid in CONTRAST:
        st = strata.get(sid)
        if not st:
            continue
        res = selection_margins(st, data, pairs)
        res["stratum"] = sid
        for f in res["folds"]:
            f["stratum"] = sid
        by_stratum[sid] = res
    conf = {sid: per_archetype_confusion(strata[sid], data, pairs)
            for sid in CONTRAST if sid in strata}
    return {"by_stratum": by_stratum, "conf": conf}


def render_md(res: dict) -> str:
    by = res["by_stratum"]
    conf = res["conf"]
    L: list[str] = []
    add = L.append
    add("# Decomposing the LOAO condition-selection instability")
    add("")
    add("Offline computation from `data/plre_test_100.confirmed.jsonl` and the published predictions under `outputs/`. No API call and no new legal judgement. For each replication the condition with the highest micro-F1 on four archetypes is deployed on the fifth; `margin` is the micro-F1 lead over the runner-up on the 80 training pairs, `pairs` = margin x 80. `loss` = held-out F1 of the all-data choice minus that of the transferred choice. All numbers are 100 pairs (five archetypes of 20) except GPT-OSS-20B (39 pairs, four archetypes: 3 / 3 / 13 / 20).")
    add("")
    for sid in CONTRAST:
        if sid not in by:
            continue
        r = by[sid]
        add(f"## {LABELS[sid]}")
        add("")
        add(f"- All-data choice: **{r['global_choice']}** (micro-F1 {r['global_f1']:.4f}; margin over {r['global_runner_up']} {r['global_margin']:.4f} = {r['global_margin_pairs']:.1f} pair(s) of {r['n']}).")
        add(f"- Macro-F1: transferred {r['macro_transferred']:.4f}, in-sample (all-data choice) {r['macro_global_choice']:.4f}, oracle {r['macro_oracle']:.4f}; gap {r['gap']:+.4f}; folds that switch condition: {r['n_switched_folds']} of {len(r['folds'])}.")
        add("")
        add("| held-out archetype | n | chosen on other four (train F1 vs runner-up) | margin (pairs) | held-out F1 chosen | held-out F1 all-data choice | held-out F1 vigil_full | held-out F1 gate only | oracle | loss |")
        add("|---|---:|---|---:|---:|---:|---:|---:|---|---:|")
        for f in r["folds"]:
            run = f["runner_up"] or "-"
            run_v = f"{f['train_f1_runner']:.4f}" if f["train_f1_runner"] is not None else "--"
            full_v = f"{f['f1_full']:.4f}" if f["f1_full"] is not None else "--"
            gate_v = f"{f['f1_gate']:.4f}" if f["f1_gate"] is not None else "--"
            add(f"| {f['held_out']} | {f['n']} | {f['chosen']} ({f['train_f1_chosen']:.4f} vs {run} {run_v}) | {f['train_margin_pairs']:.1f} | {f['f1_transferred']:.4f} | {f['f1_global_choice']:.4f} | {full_v} | {gate_v} | {f['oracle']} | {f['loss_vs_global']:+.4f} |")
        add("")
    return "\n".join(L) + "\n"


def render_detail(res: dict) -> str:
    """Sections 2-3: per-archetype confusion and flips of the unstable replication."""
    conf = res["conf"]
    r = res["by_stratum"][FOCUS]
    L: list[str] = []
    add = L.append
    add(f"## Per-archetype error decomposition: {LABELS[FOCUS]} (vigil_full vs gate_only)")
    add("")
    add("`vigil_full` and `gate_only` receive the same passages and differ only in the `validity=` field and the sentence that explains it. Flips are pairs where the two decisions differ; `full`/`gate` say which decision matches the gold label.")
    add("")
    add("| archetype | Full TP/FP/FN/TN | Gate TP/FP/FN/TN | F1 Full | F1 gate | diff | pairs Full better | pairs gate better | net |")
    add("|---|---|---|---:|---:|---:|---:|---:|---:|")
    for row in conf[FOCUS]:
        a, b = row["full"], row["gate"]
        add(f"| {row['archetype']} | {a['tp']}/{a['fp']}/{a['fn']}/{a['tn']} | {b['tp']}/{b['fp']}/{b['fn']}/{b['tn']} | {a['F1']:.3f} | {b['F1']:.3f} | {row['f1_diff']:+.3f} | {row['full_better_pairs']} | {row['gate_better_pairs']} | {row['net_full_better']:+d} |")
    add("")
    add("Pair-level flips between vigil_full and gate_only:")
    add("")
    add("| pair | archetype | gold | full | gate | better decision |")
    add("|---|---|---|---|---|---|")
    for row in conf[FOCUS]:
        for f in row["flips"]:
            add(f"| {f['pair_id']} | {row['archetype']} | {f['gold']} | {f['full']} | {f['gate']} | {f['better']} |")
    add("")
    add("### The same decomposition for the other stable replications (per-archetype F1 difference, vigil_full minus gate_only)")
    add("")
    add("| archetype | " + " | ".join(LABELS[s] for s in CONTRAST if s in conf) + " |")
    add("|---|" + "---|" * len([s for s in CONTRAST if s in conf]))
    archs = [row["archetype"] for row in conf[FOCUS]]
    for arch in archs:
        cells = []
        for sid in CONTRAST:
            if sid not in conf:
                continue
            hit = next((x for x in conf[sid] if x["archetype"] == arch), None)
            cells.append("--" if hit is None else f"{hit['f1_diff']:+.3f}")
        add(f"| {arch} | " + " | ".join(cells) + " |")
    add("")
    # fold switching summary for all
    add("### Fold-level selection summary (all replications)")
    add("")
    add("| replication | held-out archetype | chosen on other four | margin (pairs) | loss vs all-data choice |")
    add("|---|---|---|---:|---:|")
    for sid in CONTRAST:
        if sid not in res["by_stratum"]:
            continue
        for f in res["by_stratum"][sid]["folds"]:
            add(f"| {LABELS[sid]} | {f['held_out']} | {f['chosen']} | {f['train_margin_pairs']:.1f} | {f['loss_vs_global']:+.4f} |")
    add("")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "stratum", "held_out", "n", "chosen", "runner_up", "train_f1_chosen",
                    "train_f1_runner", "train_margin_pairs", "f1_transferred", "f1_global_choice",
                    "f1_full", "f1_gate", "oracle", "loss_vs_global"])
        for sid, r in res["by_stratum"].items():
            for fo in r["folds"]:
                w.writerow(["fold", sid, fo["held_out"], fo["n"], fo["chosen"], fo["runner_up"],
                            fo["train_f1_chosen"], fo["train_f1_runner"], fo["train_margin_pairs"],
                            fo["f1_transferred"], fo["f1_global_choice"], fo["f1_full"], fo["f1_gate"],
                            fo["oracle"], fo["loss_vs_global"]])
        w.writerow([])
        w.writerow(["stratum", "n", "global_choice", "global_f1", "global_margin_pairs", "macro_transferred",
                    "macro_global_choice", "macro_oracle", "gap", "n_switched_folds"])
        for sid, r in res["by_stratum"].items():
            w.writerow([sid, r["n"], r["global_choice"], r["global_f1"], r["global_margin_pairs"],
                        r["macro_transferred"], r["macro_global_choice"], r["macro_oracle"], r["gap"],
                        r["n_switched_folds"]])
        w.writerow([])
        w.writerow(["section", "stratum", "archetype", "n", "full_TP_FP_FN_TN", "gate_TP_FP_FN_TN", "f1_full",
                    "f1_gate", "f1_diff", "full_better_pairs", "gate_better_pairs"])
        for sid, rows in res["conf"].items():
            for row in rows:
                a, b = row["full"], row["gate"]
                w.writerow(["arch", sid, row["archetype"], row["n"],
                            f"{a['tp']}/{a['fp']}/{a['fn']}/{a['tn']}",
                            f"{b['tp']}/{b['fp']}/{b['fn']}/{b['tn']}",
                            a["F1"], b["F1"], row["f1_diff"], row["full_better_pairs"], row["gate_better_pairs"]])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--cross-dir", type=Path, default=Path("outputs/crossmodel"))
    ap.add_argument("--out", type=Path, default=Path("outputs/loao_instability_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/loao_instability_summary.csv"))
    args = ap.parse_args()

    data = aea.load_jsonl(args.data)
    pairs = {r["pair_id"]: r for r in data}
    strata = ai.load_strata(args.preds_dir, args.cross_dir)
    res = compute_all(data, strata, pairs)
    md = render_md(res) + "\n" + render_detail(res)
    args.out.write_text(md, encoding="utf-8")
    write_csv(args.csv, res)
    print(md)


if __name__ == "__main__":
    main()
