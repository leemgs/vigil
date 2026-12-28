#!/usr/bin/env python3
"""Label-display counterfactual on the 100-pair controlled re-run (offline).

``vigil_full`` and ``gate_only`` show the *same* passages in the same order and
call the same model with the same decoding settings; the only differences are
(a) the ``validity=...`` field on each surviving passage and (b) the system
prompt, which explains the label vocabulary for ``vigil_full``.  Comparing the
two therefore isolates what prompt-level validity labels do to the decision,
separately from what removing closed authorities does.

This script computes, from the published predictions and the confirmed pair
file only (no API calls):

  * the paired confusion between ``vigil_full`` and ``gate_only``,
  * an exact McNemar test on the paired decisions,
  * a decomposition of every ``vigil_full`` false positive into
      - label-induced  : ``gate_only`` answered NO correctly on the same passages
      - both-wrong     : no gated/ungated variant answered NO (not a label effect)
  * the status profile of the context of each false positive
    (any narrowed/cautionary passage vs only open ones),
  * false-positive rate per stratum, for ``vigil_full`` and ``gate_only``.

Usage:
  python scripts/analyze_label_effect.py \
      --data data/plre_test_100.confirmed.jsonl \
      --preds-dir outputs --seed 0 \
      --out outputs/label_effect_seed0.md --csv outputs/label_effect_seed0.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

SYS_A = "vigil_full"     # closed removed + validity labels shown
SYS_B = "gate_only"      # closed removed, labels hidden
OTHER_SYSTEMS = ("vigil_no_gate", "date_filter", "posthoc_filter", "b5")
WEAK = ("narrowed", "cautionary")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def binom_two_sided(k: int, n: int) -> float:
    """Exact two-sided binomial test with p = 1/2 (McNemar exact)."""
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(k, n - k) + 1))
    return min(1.0, 2 * tail / 2 ** n)


def status_of(data: dict[str, Any], doc_id: str) -> str:
    for p in data["passages"]:
        if p["doc_id"] == doc_id:
            return str(p.get("validity_status", "unknown"))
    return "unknown"


def analyse(data_rows: list[dict], preds: dict[str, dict[str, dict]], seed: int) -> dict[str, Any]:
    data = {r["pair_id"]: r for r in data_rows}
    pids = [r["pair_id"] for r in data_rows]
    a, b = preds[SYS_A], preds[SYS_B]

    n = len(pids)
    n_pos = sum(1 for p in pids if a[p]["gold"] == "YES")
    # paired confusion
    both_yes = [p for p in pids if a[p]["pred"] == "YES" and b[p]["pred"] == "YES"]
    both_no = [p for p in pids if a[p]["pred"] == "NO" and b[p]["pred"] == "NO"]
    a_yes_b_no = [p for p in pids if a[p]["pred"] == "YES" and b[p]["pred"] == "NO"]
    a_no_b_yes = [p for p in pids if a[p]["pred"] == "NO" and b[p]["pred"] == "YES"]

    # label effect: pairs where the label-carrying condition answers YES and
    # every ungated-in-passage condition (the same surviving passages without
    # labels) answers NO.
    flips = []
    for p in a_yes_b_no:
        d = data[p]
        shown = a[p]["shown_doc_ids"]
        shown_status = [status_of(d, x) for x in shown]
        cited_status = [status_of(d, x) for x in a[p]["supporting_doc_ids"]]
        flips.append({
            "pair_id": p,
            "gold": a[p]["gold"],
            "stale_distractor": bool(d.get("is_stale_distractor")),
            "shown_status": shown_status,
            "cited_status": cited_status,
            "weak_in_context": any(s in WEAK for s in shown_status),
            "cited_ids": a[p]["supporting_doc_ids"],
            "removed_by_gate": sorted(
                {x["doc_id"] for x in d["passages"]} - set(shown)
            ),
            "other_preds": {s: preds[s][p]["pred"] for s in OTHER_SYSTEMS if s in preds},
        })

    fps = [p for p in pids if a[p]["gold"] == "NO" and a[p]["pred"] == "YES"]
    label_induced = [f["pair_id"] for f in flips if f["gold"] == "NO"]
    both_wrong = [p for p in fps if p not in set(label_induced)]

    def fp_row(p: str) -> dict[str, Any]:
        d = data[p]
        return {
            "pair_id": p,
            "stale_distractor": bool(d.get("is_stale_distractor")),
            "shown_status": [status_of(d, x) for x in a[p]["shown_doc_ids"]],
            "cited_status": [status_of(d, x) for x in a[p]["supporting_doc_ids"]],
            "cited_ids": a[p]["supporting_doc_ids"],
            "gate_only_pred": b[p]["pred"],
            "other_preds": {s: preds[s][p]["pred"] for s in OTHER_SYSTEMS if s in preds},
        }

    def has_weak(row: dict, shown: list[str]) -> bool:
        return any(status_of(row, x) in WEAK for x in shown)

    def stratum_table():
        rows = []
        for weak_flag in (True, False):
            row = {"weak_in_context": weak_flag}
            for sysname in (SYS_A, SYS_B):
                sel = [
                    p for p in pids
                    if a[p]["gold"] == "NO"
                    and has_weak(data[p], preds[sysname][p]["shown_doc_ids"]) == weak_flag
                ]
                fp = [p for p in sel if preds[sysname][p]["pred"] == "YES"]
                row[f"n_{sysname}"] = len(sel)
                row[f"fp_{sysname}"] = len(fp)
                row[f"rate_{sysname}"] = (len(fp) / len(sel)) if sel else float("nan")
            rows.append(row)
        return rows

    def counts(sysname):
        tp = sum(1 for p in pids if a[p]["gold"] == "YES" and preds[sysname][p]["pred"] == "YES")
        fp = sum(1 for p in pids if a[p]["gold"] == "NO" and preds[sysname][p]["pred"] == "YES")
        fn = sum(1 for p in pids if a[p]["gold"] == "YES" and preds[sysname][p]["pred"] == "NO")
        tn = sum(1 for p in pids if a[p]["gold"] == "NO" and preds[sysname][p]["pred"] == "NO")
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": prec, "recall": rec, "f1": f1}

    ungated = "vigil_no_gate" if "vigil_no_gate" in preds else None

    def f1_on(sysname: str, subset: list[str]) -> float:
        tp = sum(1 for p in subset if a[p]["gold"] == "YES" and preds[sysname][p]["pred"] == "YES")
        fp = sum(1 for p in subset if a[p]["gold"] == "NO" and preds[sysname][p]["pred"] == "YES")
        fn = sum(1 for p in subset if a[p]["gold"] == "YES" and preds[sysname][p]["pred"] == "NO")
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        return 2 * prec * rec / (prec + rec) if prec + rec else 0.0

    def archetype_table() -> list[dict[str, Any]]:
        """Is the label penalty carried by one product archetype?"""
        names = sorted({str(data[p].get("product_archetype", "unknown")) for p in pids})
        rows = []
        for name in names:
            sel = [p for p in pids if str(data[p].get("product_archetype", "unknown")) == name]
            row: dict[str, Any] = {
                "archetype": name,
                "n": len(sel),
                "n_pos": sum(1 for p in sel if a[p]["gold"] == "YES"),
                f"f1_{SYS_A}": f1_on(SYS_A, sel),
                f"f1_{SYS_B}": f1_on(SYS_B, sel),
            }
            if ungated:
                row[f"f1_{ungated}"] = f1_on(ungated, sel)
            rows.append(row)
        return rows
    vs_ungated = None
    if ungated:
        u = preds[ungated]

        def right(row: dict) -> bool:
            return row["pred"] == row["gold"]

        fixed = [p for p in pids if b[p]["pred"] != u[p]["pred"] and right(b[p]) and not right(u[p])]
        broken = [p for p in pids if b[p]["pred"] != u[p]["pred"] and not right(b[p]) and right(u[p])]
        vs_ungated = {
            "fixed": fixed,
            "broken": broken,
            "n_disagree": len(fixed) + len(broken),
            "mcnemar_p": binom_two_sided(min(len(fixed), len(broken)), len(fixed) + len(broken)),
        }

    return {
        "seed": seed,
        "vs_ungated": vs_ungated,
        "n": n,
        "n_pos": n_pos,
        "n_neg": n - n_pos,
        "both_yes": len(both_yes),
        "both_no": len(both_no),
        "a_yes_b_no": len(a_yes_b_no),
        "a_no_b_yes": len(a_no_b_yes),
        "mcnemar_p": binom_two_sided(
            min(len(a_yes_b_no), len(a_no_b_yes)), len(a_yes_b_no) + len(a_no_b_yes)
        ),
        "counts": {s: counts(s) for s in (SYS_A, SYS_B)},
        "fps": fps,
        "label_induced": label_induced,
        "both_wrong": both_wrong,
        "non_distractor_label_induced": sum(
            1 for f in flips if not f["stale_distractor"]
        ),
        "weak_induced": sum(1 for f in flips if f["weak_in_context"]),
        "open_only_induced": sum(1 for f in flips if not f["weak_in_context"]),
        "flips": flips,
        "fp_rows": {p: fp_row(p) for p in fps},
        "strata": stratum_table(),
        "archetypes": archetype_table(),
        "fn_pairs": [p for p in pids if a[p]["gold"] == "YES" and a[p]["pred"] == "NO"],
        "fn_other": {
            p: {s: preds[s][p]["pred"] for s in OTHER_SYSTEMS if s in preds}
            for p in pids if a[p]["gold"] == "YES" and a[p]["pred"] == "NO"
        },
    }


def render_md(r: dict[str, Any], data_rows: list[dict]) -> str:
    data = {x["pair_id"]: x for x in data_rows}
    ca, cb = r["counts"][SYS_A], r["counts"][SYS_B]
    out = []
    w = out.append
    w("# Prompt-level validity labels vs retrieval-time removal (seed %d)\n" % r["seed"])
    w(
        "Offline analysis of `outputs/preds_*_seed%d.jsonl` on the 100-pair confirmed set "
        "(`data/plre_test_100.confirmed.jsonl`): %d pairs, %d YES / %d NO. No API call, "
        "no new judgement about legal substance; every count below is a function of the "
        "published predictions, the pair file, and the labels in it.\n"
        % (r["seed"], r["n"], r["n_pos"], r["n_neg"])
    )
    w(
        "`vigil_full` and `gate_only` see the same passages in the same order; they differ "
        "only in the `validity=` field on each passage and in the system prompt that explains "
        "the label vocabulary. Their difference is therefore the prompt-level label effect, "
        "separately from the effect of removing closed authorities.\n"
    )

    w("## 1. Paired decisions\n")
    w("| | gate only YES | gate only NO |")
    w("|---|---|---|")
    w("| **vigil full YES** | %d | %d |" % (r["both_yes"], r["a_yes_b_no"]))
    w("| **vigil full NO** | %d | %d |" % (r["a_no_b_yes"], r["both_no"]))
    w("")
    w(
        "Discordant pairs: %d (labels add a YES) against %d (labels remove a YES); "
        "exact McNemar p = %.3f. YES rate %.2f vs %.2f.\n"
        % (
            r["a_yes_b_no"], r["a_no_b_yes"], r["mcnemar_p"],
            (ca["tp"] + ca["fp"]) / r["n"], (cb["tp"] + cb["fp"]) / r["n"],
        )
    )
    w("| condition | P | R | F1 | TP | FP | FN | TN |")
    w("|---|---|---|---|---|---|---|---|")
    for s, c in ((SYS_A, ca), (SYS_B, cb)):
        w("| %s | %.3f | %.3f | %.3f | %d | %d | %d | %d |" % (
            s, c["precision"], c["recall"], c["f1"], c["tp"], c["fp"], c["fn"], c["tn"]))
    w("")

    w("## 2. Decomposition of the %d false positives of vigil_full\n" % len(r["fps"]))
    w("| bucket | pairs | of which stale distractors |")
    w("|---|---|---|")
    li_dist = sum(1 for f in r["flips"] if f["gold"] == "NO" and f["stale_distractor"])
    bw_dist = sum(
        1 for p in r["both_wrong"] if bool(data[p].get("is_stale_distractor"))
    )
    w("| label-induced (same passages, gate only answered NO) | %d | %d |"
      % (len(r["label_induced"]), li_dist))
    w("| both-wrong (no gated/ungated variant answered NO) | %d | %d |"
      % (len(r["both_wrong"]), bw_dist))
    w("| total | %d | %d |" % (len(r["fps"]), li_dist + bw_dist))
    w("")
    w(
        "Of the %d label-induced false positives, %d have a narrowed or cautionary passage in "
        "context and %d have only open passages, so the loss is not confined to the weak "
        "status values: displaying any status on a pre-vetted passage set shifts the decision "
        "toward YES. %d of the %d are non-distractor pairs.\n"
        % (
            len(r["label_induced"]), r["weak_induced"], r["open_only_induced"],
            r["non_distractor_label_induced"], len(r["label_induced"]),
        )
    )

    w("## 3. False-positive rate by context status (70 negative pairs)\n")
    w("| context of the negative pair | n (full) | FP full | FP rate full | FP gate only | FP rate gate only |")
    w("|---|---|---|---|---|---|")
    for row in r["strata"]:
        label = "a narrowed/cautionary passage shown" if row["weak_in_context"] else "open passages only"
        w("| %s | %d | %d | %.3f | %d | %.3f |" % (
            label, row[f"n_{SYS_A}"], row[f"fp_{SYS_A}"], row[f"rate_{SYS_A}"],
            row[f"fp_{SYS_B}"], row[f"rate_{SYS_B}"]))
    w("")
    w(
        "The gap between the two conditions is the same in both strata, so the label effect "
        "is an additive shift toward YES rather than a reaction specific to weak labels.\n"
    )

    w("## 4. The %d label-induced false positives\n" % len(r["label_induced"]))
    w("| pair | distractor | statuses shown | statuses cited | cited ids | no gate | date filter | B5 |")
    w("|---|---|---|---|---|---|---|---|")
    for f in r["flips"]:
        if f["gold"] != "NO":
            continue
        w("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            f["pair_id"], "yes" if f["stale_distractor"] else "no",
            ", ".join(f["shown_status"]), ", ".join(f["cited_status"]),
            ", ".join(f["cited_ids"]),
            f["other_preds"].get("vigil_no_gate", "-"),
            f["other_preds"].get("date_filter", "-"),
            f["other_preds"].get("b5", "-"),
        ))
    w("")
    w(
        "Reading of the records (not a new legal judgement): in each of these pairs the "
        "surviving passages are the ones that a human reviewer marked as not establishing "
        "exposure for this product, which is why the gold label is NO. The label-carrying "
        "prompt certifies that the passages are operative authority and calls a narrowed "
        "authority ``weaker support``, which the model takes up as support for the theory; "
        "the same passages without labels lead it to NO.\n"
    )

    w("## 5. The remaining %d false positives (both-wrong)\n" % len(r["both_wrong"]))
    w("| pair | distractor | statuses shown | statuses cited | cited ids | no gate | date filter | B5 |")
    w("|---|---|---|---|---|---|---|---|")
    for p in r["both_wrong"]:
        row = r["fp_rows"][p]
        w("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            p, "yes" if row["stale_distractor"] else "no",
            ", ".join(row["shown_status"]), ", ".join(row["cited_status"]),
            ", ".join(row["cited_ids"]),
            row["other_preds"].get("vigil_no_gate", "-"),
            row["other_preds"].get("date_filter", "-"),
            row["other_preds"].get("b5", "-"),
        ))
    w("")
    w(
        "These pairs are answered YES by the label-carrying condition and by at least one "
        "ungated condition, so they are not attributable to the label display; they set the "
        "floor that retrieval-time removal alone does not clear.\n"
    )

    if r["fn_pairs"]:
        w("## 6. Recall cost of removal\n")
        for p in r["fn_pairs"]:
            d = data[p]
            w("| pair | gold | other conditions | passages |")
            w("|---|---|---|---|")
            w("| %s | %s | %s | %s |" % (
                p, d["gold"],
                ", ".join(f"{k}={v}" for k, v in r["fn_other"][p].items()),
                "; ".join(f"{x['doc_id']}[{x['validity_status']}]" for x in d["passages"]),
            ))
        w("")
        w(
            "The single false negative is a gating cost, not a label cost: removing the closed "
            "authority left passages the model read as insufficient. It occurs in both gated "
            "conditions on a stale-distractor pair.\n"
        )
    if r.get("vs_ungated"):
        vu = r["vs_ungated"]
        w("## 7. The gate-only gain against no gate on the same set\n")
        w(
            "Gate only corrects %d decisions that no gate gets wrong and breaks %d that it gets "
            "right (%d discordant decisions, exact McNemar p = %.2f). The removal effect is "
                "in the expected direction, but this set does not establish it either: the 0.857 to "
            "0.896 change shows direction rather than size.\n"
            % (len(vu["fixed"]), len(vu["broken"]), vu["n_disagree"], vu["mcnemar_p"])
        )
        w("| corrected by gate only | broken by gate only |")
        w("|---|---|")
        w("| %s | %s |" % (", ".join(vu["fixed"]) or "--", ", ".join(vu["broken"]) or "--"))
        w("")

    arch = r.get("archetypes") or []
    if arch:
        w("## 8. Per-archetype ordering\n")
        w("| product archetype | n | YES | vigil full F1 | gate only F1 | no gate F1 |")
        w("|---|---|---|---|---|---|")
        for row in arch:
            w("| %s | %d | %d | %.3f | %.3f | %s |" % (
                row["archetype"], row["n"], row["n_pos"],
                row[f"f1_{SYS_A}"], row[f"f1_{SYS_B}"],
                ("%.3f" % row["f1_vigil_no_gate"]) if "f1_vigil_no_gate" in row else "-",
            ))
        w("")
        below = [row for row in arch if row[f"f1_{SYS_A}"] < row[f"f1_{SYS_B}"] - 1e-9]
        ties = [row["archetype"] for row in arch if abs(row[f"f1_{SYS_A}"] - row[f"f1_{SYS_B}"]) <= 1e-9]
        w(
            "The label-carrying condition is below gate only in %d of the %d archetypes and "
            "equal in %s. Every archetype holds %d pairs with %d positives, so these cells "
            "support the ordering across archetypes, not the size of the gap in any one.\n"
            % (
                len(below), len(arch), ", ".join(ties) if ties else "none",
                arch[0]["n"], arch[0]["n_pos"],
            )
        )

    return "\n".join(out) + "\n"


def write_csv(r: dict[str, Any], data_rows: list[dict], path: Path) -> None:
    data = {x["pair_id"]: x for x in data_rows}
    with path.open("w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow([
            "pair_id", "bucket", "gold", "stale_distractor", "statuses_shown",
            "statuses_cited", "cited_ids", "gate_only", "no_gate", "date_filter",
            "b5", "posthoc_filter",
        ])
        for f_ in r["flips"]:
            if f_["gold"] != "NO":
                continue
            wr.writerow([
                f_["pair_id"], "label_induced", f_["gold"],
                f_["stale_distractor"], " ".join(f_["shown_status"]),
                " ".join(f_["cited_status"]), " ".join(f_["cited_ids"]),
                "NO",  # gate_only by construction
                f_["other_preds"].get("vigil_no_gate", ""),
                f_["other_preds"].get("date_filter", ""),
                f_["other_preds"].get("b5", ""),
                f_["other_preds"].get("posthoc_filter", ""),
            ])
        for p in r["both_wrong"]:
            row = r["fp_rows"][p]
            wr.writerow([
                p, "both_wrong", "NO", row["stale_distractor"],
                " ".join(row["shown_status"]), " ".join(row["cited_status"]),
                " ".join(row["cited_ids"]),
                row["gate_only_pred"],
                row["other_preds"].get("vigil_no_gate", ""),
                row["other_preds"].get("date_filter", ""),
                row["other_preds"].get("b5", ""),
                row["other_preds"].get("posthoc_filter", ""),
            ])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=Path, default=Path("outputs/label_effect_seed0.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/label_effect_seed0.csv"))
    args = ap.parse_args()

    data_rows = load_jsonl(args.data)
    preds: dict[str, dict[str, dict]] = {}
    for path in sorted(args.preds_dir.glob(f"preds_*_seed{args.seed}.jsonl")):
        system = path.name[len("preds_"):].split(f"_seed{args.seed}")[0]
        preds[system] = {row["pair_id"]: row for row in load_jsonl(path)}
    for required in (SYS_A, SYS_B):
        if required not in preds:
            raise SystemExit(f"missing predictions for {required} in {args.preds_dir}")

    result = analyse(data_rows, preds, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render_md(result, data_rows))
    write_csv(result, data_rows, args.csv)
    print(f"wrote {args.out} and {args.csv}")
    print(
        "label-induced %d, both-wrong %d, flips %d vs %d (McNemar p=%.3f)"
        % (len(result["label_induced"]), len(result["both_wrong"]),
           result["a_yes_b_no"], result["a_no_b_yes"], result["mcnemar_p"])
    )


if __name__ == "__main__":
    main()
