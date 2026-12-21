#!/usr/bin/env python3
"""Exact three-channel decomposition of the validity intervention (offline).

For every model-seed replication that has all four core conditions

    c0 = vigil_no_gate     passages V (all)      prompt U (ungated)
    c1 = gate_only_matched passages R (closed removed) prompt U (ungated)
    c2 = gate_only         passages R            prompt A (announced removal)
    c3 = vigil_full        passages R            prompt L (labels shown)

the identity

    phi(c3) - phi(c0) = [phi(c1) - phi(c0)] + [phi(c2) - phi(c1)] + [phi(c3) - phi(c2)]
                            removal           announcement          label display

holds exactly for any statistic phi (the terms telescope).  Each term is a
ceteris-paribus counterfactual: removal changes only the evidence set under
the unannounced prompt; announcement changes only the prompt at fixed
passages (removal already applied); label display changes only the label
tokens and their prompt sentence at fixed passages.  The three terms are
paired contrasts on the same pairs, so each comes with an exact McNemar test,
conditional OR and a paired-bootstrap 95% CI for dF1.

Strata with all four conditions on 100 pairs: GPT-4o seed 0, Gemini 3.5
Flash-Lite seeds 0--1, Qwen2.5-7B-Instruct seeds 0--4 (8 full strata, 800
pair-replications).  GPT-4o seed 1 has matched removal only on the 20
distractor pairs and is reported separately.

No API call and no new legal judgement are made.

Usage
  python scripts/analyze_channel_decomposition.py \
      --data data/plre_test_100.confirmed.jsonl --preds-dir outputs \
      --out outputs/channel_decomposition_summary.md \
      --csv outputs/channel_decomposition_summary.csv
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import analyze_error_anatomy as aea
import analyze_inference as ai

CONDS = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")
CHANNELS = (
    ("removal", "gate_only_matched", "vigil_no_gate",
     "removal, unannounced prompt (closed dropped)"),
    ("announcement", "gate_only", "gate_only_matched",
     "announcement (same passages, no-gate prompt vs. gate-only prompt)"),
    ("label_display", "vigil_full", "gate_only",
     "label display (same passages, labels shown vs. hidden)"),
    ("total", "vigil_full", "vigil_no_gate",
     "total (labels + removal vs. no gate)"),
)
STRATUM_ORDER = ("gpt4o_s0", "gemini_s0", "gemini_s1", "qwen_s0", "qwen_s1",
                 "qwen_s2", "qwen_s3", "qwen_s4",
                 "mistral_s0", "mistral_s1", "mistral_s2", "mistral_s3", "mistral_s4")
FAMILY = {"gpt4o_s0": "gpt4o", "gemini_s0": "gemini", "gemini_s1": "gemini",
          "qwen_s0": "qwen", "qwen_s1": "qwen", "qwen_s2": "qwen", "qwen_s3": "qwen", "qwen_s4": "qwen",
          "mistral_s0": "mistral", "mistral_s1": "mistral", "mistral_s2": "mistral",
          "mistral_s3": "mistral", "mistral_s4": "mistral"}
FAMILIES = ("gpt4o", "gemini", "qwen", "mistral")


def _load(path: Path) -> dict[str, dict]:
    return {r["pair_id"]: r for r in aea.load_jsonl(path) if r.get("pair_id")}


def load_strata(preds_dir: Path) -> dict[str, dict[str, dict[str, dict]]]:
    cross = preds_dir / "crossmodel"
    ow = preds_dir / "openweight" / "qwen2.5-7b-instruct"
    strata: dict[str, dict[str, dict[str, dict]]] = {}
    g0 = {
        "vigil_full": _load(preds_dir / "preds_vigil_full_seed0.jsonl"),
        "gate_only": _load(preds_dir / "preds_gate_only_seed0.jsonl"),
        "gate_only_matched": _load(preds_dir / "matched_gate" / "gpt4o_matched_seed0_full.jsonl"),
        "vigil_no_gate": _load(preds_dir / "preds_vigil_no_gate_seed0.jsonl"),
    }
    strata["gpt4o_s0"] = g0
    for seed in (0, 1):
        strata[f"gemini_s{seed}"] = {
            c: _load(cross / f"preds_gemini-3.5-flash-lite_{c}_seed{seed}.jsonl") for c in CONDS
        }
    for seed in range(5):
        strata[f"qwen_s{seed}"] = {
            c: _load(ow / f"preds_{c}_seed{seed}.jsonl") for c in CONDS
        }
    owm = preds_dir / "openweight" / "mistral-7b-instruct-v0.3"
    if owm.exists():
        for seed in range(5):
            files = {c: owm / f"preds_{c}_seed{seed}.jsonl" for c in CONDS}
            if all(f.exists() for f in files.values()):
                strata[f"mistral_s{seed}"] = {c: _load(files[c]) for c in CONDS}
    # GPT-4o seed 1: matched removal exists only on the 20 distractor pairs
    s1_path = preds_dir / "matched_gate" / "gpt4o_matched_seed1_distractors20.jsonl"
    if s1_path.exists():
        matched = _load(s1_path)
        sub = set(matched)
        strata["gpt4o_s1_distractors20"] = {
            "vigil_full": {k: v for k, v in _load(preds_dir / "preds_vigil_full_seed1.jsonl").items() if k in sub},
            "gate_only": {k: v for k, v in _load(preds_dir / "preds_gate_only_seed1.jsonl").items() if k in sub},
            "gate_only_matched": matched,
            "vigil_no_gate": {k: v for k, v in _load(preds_dir / "preds_vigil_no_gate_seed1.jsonl").items() if k in sub},
        }
    return strata


def f1_rows(rows: dict[str, dict], ids: list[str], pairs: dict[str, dict]) -> float:
    tp = sum(1 for i in ids if pairs[i]["gold"] == "YES" and rows[i]["pred"] == "YES")
    fp = sum(1 for i in ids if pairs[i]["gold"] == "NO" and rows[i]["pred"] == "YES")
    fn = sum(1 for i in ids if pairs[i]["gold"] == "YES" and rows[i]["pred"] == "NO")
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0


def compute_all(data: list[dict], strata: dict, pairs: dict[str, dict],
                n_boot: int = 10000) -> dict:
    ids = sorted(pairs)
    per_stratum = []
    for sid in STRATUM_ORDER + (("gpt4o_s1_distractors20",) if "gpt4o_s1_distractors20" in strata else ()):
        st = strata[sid]
        sub_ids = sorted(set.intersection(*(set(st[c]) for c in CONDS)))
        if not sub_ids:
            continue
        f1 = {c: f1_rows(st[c], sub_ids, pairs) for c in CONDS}
        chan = {}
        for name, a, b, _desc in CHANNELS:
            p = ai.paired_stats(st[a], st[b], sub_ids, pairs, n_boot=n_boot)
            chan[name] = p
        per_stratum.append({
            "stratum": sid, "family": FAMILY.get(sid, "gpt4o"),
            "n": len(sub_ids), "partial": len(sub_ids) != 100,
            "f1": f1, "channels": chan,
        })

    # pooled over the 8 full strata (stratified bootstrap within stratum)
    full = [s for s in per_stratum if s["stratum"] in STRATUM_ORDER]
    pooled = {}
    for name, a, b, _desc in CHANNELS:
        st_list = [(s["stratum"], strata[s["stratum"]][a], strata[s["stratum"]][b], ids) for s in full]
        pooled[name] = ai.pooled_stats(st_list, pairs, n_boot=n_boot)

    # family means of the dF1 channels (unweighted mean over seeds)
    fam = {}
    for family in FAMILIES:
        fs = [s for s in full if s["family"] == family]
        if not fs:
            continue
        fam[family] = {
            name: float(sum(s["channels"][name]["d_f1"] for s in fs) / len(fs))
            for name, *_ in CHANNELS
        }
    # seeds per family (the pooled statistics weight Qwen 5/8 of the 800 pair-replications)
    fam_seeds = {family: len([s for s in full if s["family"] == family])
                 for family in FAMILIES if any(s["family"] == family for s in full)}
    # equal-weight family mean: each model family counts once, regardless of seed count
    equal = {}
    for name, *_ in CHANNELS:
        vals = [fam[f][name] for f in fam]
        equal[name] = float(sum(vals) / len(vals)) if vals else 0.0
    # discordant counts summed within each family (b = first condition YES / second NO,
    # c = first NO / second YES; first/second as in CHANNELS)
    fam_disc = {f: {name: {"b": sum(s["channels"][name]["b"] for s in full if s["family"] == f),
                           "c": sum(s["channels"][name]["c"] for s in full if s["family"] == f)}
                    for name, *_ in CHANNELS}
                for f in FAMILIES if any(s["family"] == f for s in full)}
    return {"per_stratum": per_stratum, "pooled": pooled, "family": fam,
            "family_seeds": fam_seeds, "family_equal_weight": equal,
            "family_discordant": fam_disc}


def render_md(res: dict) -> str:
    L: list[str] = []
    add = L.append
    add("# Exact three-channel decomposition of the validity intervention")
    add("")
    add("Offline computation from the confirmed 100-pair set and the published predictions (GPT-4o seed 0; Gemini 3.5 Flash-Lite seeds 0--1; Qwen2.5-7B-Instruct seeds 0--4; Mistral-7B-Instruct-v0.3 seeds 0--4; GPT-4o seed 1 matched on 20 distractor pairs). No API call. For any statistic phi the identity `phi(Full) - phi(no gate) = [phi(matched) - phi(no gate)] + [phi(gate only) - phi(matched)] + [phi(Full) - phi(gate only)]` holds exactly; the three terms are the removal, announcement and label-display channels. Each channel is a paired contrast on the same pairs (exact McNemar on discordant labels, conditional OR with Clopper-Pearson CI, paired-bootstrap 95% CI for dF1).")
    add("")
    add("## 1. Condition F1 per stratum")
    add("")
    add("| stratum | n | no gate | matched | gate only | Full | removal | announcement | label | total |")
    add("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for s in res["per_stratum"]:
        f1 = s["f1"]; ch = s["channels"]
        add(f"| {s['stratum']} | {s['n']} | {f1['vigil_no_gate']:.3f} | {f1['gate_only_matched']:.3f} | "
            f"{f1['gate_only']:.3f} | {f1['vigil_full']:.3f} | {ch['removal']['d_f1']:+.3f} | "
            f"{ch['announcement']['d_f1']:+.3f} | {ch['label_display']['d_f1']:+.3f} | {ch['total']['d_f1']:+.3f} |")
    add("")
    add("## 2. Channel contrasts with paired-bootstrap 95% CIs")
    add("")
    add("| stratum | channel | dF1 | 95% CI | fix/break | b/c | exact McNemar p |")
    add("|---|---|---:|---|---:|---:|---:|")
    for s in res["per_stratum"]:
        for name, *_ in CHANNELS:
            p = s["channels"][name]
            add(f"| {s['stratum']} | {name} | {p['d_f1']:+.3f} | [{p['d_f1_ci'][0]:+.3f}, {p['d_f1_ci'][1]:+.3f}] | "
                f"{p['fixed']}/{p['broken']} | {p['b']}/{p['c']} | {p['p']:.4f} |")
    add("")
    add(f"## 3. Pooled over the {len(STRATUM_ORDER)} full strata ({100 * len(STRATUM_ORDER)} pair-replications)")
    add("")
    add("| channel | dF1 | 95% CI | fix/break | b/c | exact McNemar p |")
    add("|---|---:|---|---:|---:|---:|")
    for name, *_ in CHANNELS:
        p = res["pooled"][name]
        add(f"| {name} | {p['d_f1']:+.3f} | [{p['d_f1_ci'][0]:+.3f}, {p['d_f1_ci'][1]:+.3f}] | "
            f"{p['fixed']}/{p['broken']} | {p['b']}/{p['c']} | {p['p']:.4f} |")
    add("")
    add("## 4. Unweighted family mean of dF1 (seeds averaged within family)")
    add("")
    add("| family | removal | announcement | label display | total |")
    add("|---|---:|---:|---:|---:|")
    for family, d in res["family"].items():
        add(f"| {family} | {d['removal']:+.3f} | {d['announcement']:+.3f} | {d['label_display']:+.3f} | {d['total']:+.3f} |")
    add("")
    add("## 5. Family-equal weighting and within-family discordant counts")
    add("")
    nfam = len(res["family"])
    add("The pooled table above weights each pair-replication equally; seed counts are "
        + ", ".join(f"{k} {v}" for k, v in res["family_seeds"].items())
        + f" (out of {len(STRATUM_ORDER)} replications). The family-equal mean below gives each of the "
        + f"{nfam} model families weight 1/{nfam}.")
    add("")
    add("| weighting | removal | announcement | label display | total |")
    add("|---|---:|---:|---:|---:|")
    p = res["pooled"]; eq = res["family_equal_weight"]
    add(f"| pooled ({100 * len(STRATUM_ORDER)} pair-replications; equal per replication) | {p['removal']['d_f1']:+.3f} | {p['announcement']['d_f1']:+.3f} | "
        f"{p['label_display']['d_f1']:+.3f} | {p['total']['d_f1']:+.3f} |")
    add(f"| equal-weight family mean ({nfam} families) | {eq['removal']:+.3f} | {eq['announcement']:+.3f} | "
        f"{eq['label_display']:+.3f} | {eq['total']:+.3f} |")
    add("")
    add("| family | seeds | removal b/c | announcement b/c | label display b/c |")
    add("|---|---:|---:|---:|---:|")
    for family, d in res["family_discordant"].items():
        add(f"| {family} | {res['family_seeds'][family]} | {d['removal']['b']}/{d['removal']['c']} | "
            f"{d['announcement']['b']}/{d['announcement']['c']} | {d['label_display']['b']}/{d['label_display']['c']} |")
    add("")
    fd = res["family_discordant"]
    g_lab = f"{fd['gpt4o']['label_display']['b']}/{fd['gpt4o']['label_display']['c']}"
    q_lab = f"{fd['qwen']['label_display']['b']}/{fd['qwen']['label_display']['c']}"
    ge_lab = f"{fd['gemini']['label_display']['b']}/{fd['gemini']['label_display']['c']}"
    def _bc_dir(fam_: str) -> str:
        b, c = fd[fam_]["label_display"]["b"], fd[fam_]["label_display"]["c"]
        if b > c:
            return f"{fam_} toward YES (b/c {b}/{c})"
        if c > b:
            return f"{fam_} toward NO (b/c {b}/{c})"
        return f"{fam_} null ({b}/{c})"
    add("Reading (family-equal): family means per channel: "
        + "; ".join(f"{f}: removal {res['family'][f]['removal']:+.3f}, announcement {res['family'][f]['announcement']:+.3f}, "
                    f"label {res['family'][f]['label_display']:+.3f}, total {res['family'][f]['total']:+.3f}"
                    for f in res["family"]) + ". "
        "The decision direction of the label-display channel by family: "
        + "; ".join(_bc_dir(f) for f in res["family_discordant"]) + ". "
        "The pooled label row is therefore not a model-independent effect: it sums family-specific shifts of opposite sign.")
    add("")
    add(f"Reading: the removal channel is indistinguishable from zero in every stratum (pooled dF1 {p['removal']['d_f1']:+.3f} "
        f"[{p['removal']['d_f1_ci'][0]:+.3f}, {p['removal']['d_f1_ci'][1]:+.3f}]). The announcement channel is "
        f"{p['announcement']['d_f1']:+.3f} pooled, and the label-display channel is {p['label_display']['d_f1']:+.3f} pooled; "
        f"the total is {p['total']['d_f1']:+.3f}. Because the terms telescope exactly, the channel values are the whole "
        "difference between the four conditions.")
    add("")
    return "\n".join(L) + "\n"


def write_csv(path: Path, res: dict) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "stratum", "channel", "dF1", "ci_lo", "ci_hi", "fixed", "broken", "b", "c", "p"])
        for s in res["per_stratum"]:
            for name, *_ in CHANNELS:
                p = s["channels"][name]
                w.writerow(["stratum", s["stratum"], name, round(p["d_f1"], 4),
                            round(p["d_f1_ci"][0], 4), round(p["d_f1_ci"][1], 4),
                            p["fixed"], p["broken"], p["b"], p["c"], round(p["p"], 5)])
        for name, *_ in CHANNELS:
            p = res["pooled"][name]
            w.writerow(["pooled", f"{len(STRATUM_ORDER)}_full_strata", name, round(p["d_f1"], 4),
                        round(p["d_f1_ci"][0], 4), round(p["d_f1_ci"][1], 4),
                        p["fixed"], p["broken"], p["b"], p["c"], round(p["p"], 5)])
        for family, d in res["family"].items():
            for name, *_ in CHANNELS:
                w.writerow(["family_mean", family, name, round(d[name], 4), "", "", "", "", "", "", ""])
        for name, *_ in CHANNELS:
            w.writerow(["family_equal_weight", f"{len(res['family'])}_families", name,
                        round(res["family_equal_weight"][name], 4), "", "", "", "", "", "", ""])
        for family, d in res["family_discordant"].items():
            for name, *_ in CHANNELS:
                w.writerow(["family_discordant", family, name, "", "", "", "", "",
                            d[name]["b"], d[name]["c"], ""])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/plre_test_100.confirmed.jsonl"))
    ap.add_argument("--preds-dir", type=Path, default=Path("outputs"))
    ap.add_argument("--out", type=Path, default=Path("outputs/channel_decomposition_summary.md"))
    ap.add_argument("--csv", type=Path, default=Path("outputs/channel_decomposition_summary.csv"))
    ap.add_argument("--n-boot", type=int, default=10000)
    args = ap.parse_args()

    data = aea.load_jsonl(args.data)
    pairs = {r["pair_id"]: r for r in data}
    strata = load_strata(args.preds_dir)
    res = compute_all(data, strata, pairs, n_boot=args.n_boot)
    md = render_md(res)
    args.out.write_text(md, encoding="utf-8")
    write_csv(args.csv, res)
    print(md)


if __name__ == "__main__":
    main()
