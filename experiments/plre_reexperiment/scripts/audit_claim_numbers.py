#!/usr/bin/env python3
"""Claim-number audit: check that headline numbers in the paper and in the
supplementary docs match the committed audit JSONs and the manifest (offline).

The audit is a deterministic function of the committed files in this snapshot:

  data/closure_readings_audit.json        (R4/R5 committed-data ladder)
  data/gate_exposure_audit.json           (R5 gate-exposure audit)
  data/closure_edge_criticality.json      (R6 edge criticality and envelopes)
  data/committed_statistics_audit.json    (R6 precision / design / multiplicity)
  data/closure_design_space.json          (R7 design space / fault tolerance)
  data/decision_risk_audit.json           (R7 power / label flips / decision risk)
  human_eval_packet_100/returns/human_100_score.json
  MANIFEST_SHA256.csv

It has three check families:

1. data_claim: a string built from a committed audit JSON value must appear in
   the designated text source(s) (abstract, dataset, experiments, appendix, or
   supplementary docs).  The needle is constructed from the JSON value, so a
   stale number in the text makes the check fail.
2. cross_doc: a reported headline value must appear consistently in all the
   paper sections that quote it (abstract / problem / experiments / limitations
   / appendix).
3. doc_consistency: the manifest row counts quoted in SUPPLEMENTARY_CONTENTS.md,
   SUPPLEMENTARY_README_EN.md and ARTIFACT_AVAILABILITY.md must equal the counts
   recomputed from MANIFEST_SHA256.csv (committed + 231 outputs + 9 absent).

When the paper .tex files are absent (the extracted anonymous archive), the
paper checks are skipped and the result records ``environment: supplementary``;
the supplementary-doc and manifest checks still run.  The repository checkout
re-derives the committed JSON data/claim_number_audit.json exactly.

Usage
  python scripts/audit_claim_numbers.py \
      --exp-dir . --out data/claim_number_audit.json
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def locate_sources(exp_dir: Path) -> tuple[Path | None, dict[str, Path]]:
    """Locate paper .tex files (repo checkout only) and supplementary docs."""
    paper_dir = None
    for cand in (exp_dir / "paper", exp_dir.parent / "paper", exp_dir.parent.parent / "paper"):
        if (cand / "110-appendix.tex").exists() and (cand / "005-abstract.tex").exists():
            paper_dir = cand
            break
    files: dict[str, Path] = {}
    if paper_dir is not None:
        for key, name in (
            ("abstract", "005-abstract.tex"),
            ("intro", "010-introduction.tex"),
            ("problem", "020-problem.tex"),
            ("dataset", "040-dataset.tex"),
            ("experiments", "050-experiments.tex"),
            ("limitations", "090-limitations.tex"),
            ("appendix", "110-appendix.tex"),
        ):
            p = paper_dir / name
            if p.exists():
                files[key] = p
        root = paper_dir.parent
        for key, p in (
            ("root_readme", root / "README.md"),
            ("toolkit_readme", exp_dir / "README.md"),
            ("docs_readme", root / "docs" / "README.md"),
        ):
            if p.exists() and p not in files.values():
                files[key] = p
    # supplementary docs: repo layout has them under experiments/, ZIP root has them at exp_dir
    for cand in (exp_dir, exp_dir.parent):
        if "contents" not in files and (cand / "SUPPLEMENTARY_CONTENTS.md").exists():
            files["contents"] = cand / "SUPPLEMENTARY_CONTENTS.md"
        if "readme_en" not in files and (cand / "SUPPLEMENTARY_README_EN.md").exists():
            files["readme_en"] = cand / "SUPPLEMENTARY_README_EN.md"
    if "readme_en" not in files:
        # extracted anonymous archive: the supplementary README is named README.md at root
        for cand in (exp_dir, exp_dir.parent):
            if (cand / "README.md").exists() and (cand / "SUPPLEMENTARY_CONTENTS.md").exists():
                files["readme_en"] = cand / "README.md"
                break
    for cand in (exp_dir, exp_dir.parent):
        if "artifact" not in files and (cand / "ARTIFACT_AVAILABILITY.md").exists():
            files["artifact"] = cand / "ARTIFACT_AVAILABILITY.md"
    return paper_dir, files


def _pct1(x: float) -> str:
    return f"{x * 100:.1f}"


def _ci(entry: dict, labeled: bool) -> str:
    cp = entry["clopper_pearson95"]
    w = entry["wilson95"]
    j = entry["jeffreys95"]
    k, n = entry["k"], entry["n"]
    if labeled:
        return (f"{k}/{n} [{_pct1(cp[0])}, {_pct1(cp[1])}]\\% "
                f"(Wilson [{_pct1(w[0])}, {_pct1(w[1])}]\\%; "
                f"Jeffreys [{_pct1(j[0])}, {_pct1(j[1])}]\\%)")
    return (f"{k}/{n} [{_pct1(cp[0])}, {_pct1(cp[1])}]\\% "
            f"([{_pct1(w[0])}, {_pct1(w[1])}]\\%; [{_pct1(j[0])}, {_pct1(j[1])}]\\%)")


def build_checks(exp_dir: Path, paper_dir: Path | None,
                 sources: dict[str, Path]) -> list[dict]:
    """Return all claim checks (evaluated only where sources exist)."""
    data_dir = exp_dir / "data"
    closure = json.loads((data_dir / "closure_readings_audit.json").read_text(encoding="utf-8"))
    exposure = json.loads((data_dir / "gate_exposure_audit.json").read_text(encoding="utf-8"))
    crit = json.loads((data_dir / "closure_edge_criticality.json").read_text(encoding="utf-8"))
    stats = json.loads((data_dir / "committed_statistics_audit.json").read_text(encoding="utf-8"))
    cds = json.loads((data_dir / "closure_design_space.json").read_text(encoding="utf-8"))
    dr = json.loads((data_dir / "decision_risk_audit.json").read_text(encoding="utf-8"))
    ext = json.loads((data_dir / "external_citation_graph_audit.json").read_text(encoding="utf-8"))
    human = json.loads((exp_dir / "human_eval_packet_100" / "returns" /
                        "human_100_score.json").read_text(encoding="utf-8"))

    rd = exposure["readings"]
    lit, sr, br, csl = rd["literal"], rd["broad"], rd["csl"], rd["csl"]
    sr = crit["readings"]["supersedes_reverses"]
    crd = crit["readings"]
    gb = crit["exposure_gold_balance"]
    env = crit["exposure_envelopes"]["by_reading"]
    prop = stats["proportion_intervals"]
    cd = stats["cluster_design"]
    mult = stats["multiplicity_reported_cluster_tests"]
    res = stats["sign_flip_resolution"]
    lab = stats["label_agreement_precision"]

    checks: list[dict] = []

    def add(cid: str, kind: str, desc: str, needle: str, srcs: list[str]) -> None:
        checks.append({"id": cid, "kind": kind, "description": desc,
                       "needle": needle, "sources": srcs})

    # ---- A. data-derived claims ---------------------------------------------
    lit0, csl0, br0 = rd["literal"], rd["csl"], rd["broad"]
    add("abstract_literal_ratio", "data_claim",
        "abstract literal closing covers 4/21 closed instances",
        f"{lit0['closed_instances']}/{csl0['closed_instances']}", ["abstract"])
    add("abstract_broad_ratio", "data_claim",
        "abstract broad appellate covers 19/21 closed instances",
        f"{br0['closed_instances']}/{csl0['closed_instances']}", ["abstract"])
    qrows = f"{crit['inputs']['query_state_rows']:,}".replace(",", "{,}")
    add("dataset_graph_statistics", "data_claim",
        "dataset paragraph: 49 nodes, 9 closing + 3 weakening edges, 1,274 rows, 26 dates, 27 disputes",
        f"{crit['inputs']['nodes']} nodes, {crit['inputs']['closing_edges']} closing $+$ "
        f"{crit['inputs']['weakening_edges']} weakening edges, {qrows} query-state rows at "
        f"{crit['inputs']['query_dates']} dates, and {exposure['disputes_total']} dispute clusters",
        ["dataset"])
    for key, label in (("literal", "literal"), ("broad", "broad"), ("csl", "CSL")):
        r = rd[key]
        w = r["instance_wilson95"]
        add(f"table2_row_{key}", "data_claim",
            f"Table 2 {label} row: closed/243, Wilson %, pairs (NO/YES), disputes",
            f"{r['closed_instances']}/243 [{_pct1(w[0])}, {_pct1(w[1])}] & "
            f"{r['closed_pairs']} ({r['pairs_gold_no']}/{r['pairs_gold_yes']}) & "
            f"{r['disputes_exposed']}", ["experiments"])

    csl_e = exposure["readings"]["csl"]
    add("appendix_exposure_instance_share", "data_claim",
        "App. exposure: 21/243 = 8.6% with Wilson [5.7, 12.8]%",
        f"{csl_e['closed_instances']}/243 = {_pct1(csl_e['instance_share'])}\\% of instances "
        f"(Wilson 95\\% [{_pct1(csl_e['instance_wilson95'][0])}, "
        f"{_pct1(csl_e['instance_wilson95'][1])}]\\%)", ["appendix"])
    add("appendix_exposure_pair_share", "data_claim",
        "App. exposure: 20/100 = 20.0% with Wilson [13.3, 28.9]%",
        f"{csl_e['closed_pairs']}/100 = {_pct1(csl_e['pair_share'])}\\% of pairs "
        f"([{_pct1(csl_e['pair_wilson95'][0])}, {_pct1(csl_e['pair_wilson95'][1])}]\\%)",
        ["appendix"])
    add("appendix_exposure_cluster_boot", "data_claim",
        "App. exposure: dispute-cluster bootstrap [1.6, 16.0]% and [3.5, 39.8]%",
        f"[{_pct1(csl_e['instance_cluster_boot95'][0])}, "
        f"{_pct1(csl_e['instance_cluster_boot95'][1])}]\\% and "
        f"[{_pct1(csl_e['pair_cluster_boot95'][0])}, "
        f"{_pct1(csl_e['pair_cluster_boot95'][1])}]\\%", ["appendix"])
    add("appendix_exposure_dispute_share", "data_claim",
        "App. exposure: 5/27 = 18.5% [8.2, 36.7]%",
        f"{csl_e['disputes_exposed']}/{exposure['disputes_total']} = "
        f"{_pct1(exposure['dispute_exposure_share'])}\\% of disputes "
        f"(Wilson [{_pct1(exposure['dispute_exposure_wilson95'][0])}, "
        f"{_pct1(exposure['dispute_exposure_wilson95'][1])}]\\%)", ["appendix"])
    add("appendix_exposure_floors", "data_claim",
        "App. exposure sign-flip floors 1.0, 0.125, 0.0625",
        f"{float(lit0['two_sided_exact_sign_flip_floor_at_exposed_clusters'])}, "
        f"{float(rd['broad']['two_sided_exact_sign_flip_floor_at_exposed_clusters'])} and "
        f"{float(csl_e['two_sided_exact_sign_flip_floor_at_exposed_clusters'])} for the literal, "
        f"broad and CSL exposures", ["appendix"])

    # ---- R6 criticality claims ---------------------------------------------
    g = crit["graph"]
    add("r6_no_redundant_closing_support", "data_claim",
        "9 closing edges target 9 nodes; 0 have redundant closing support",
        f"{g['targets_with_multiple_closing_edges']} of {g['closing_target_nodes']} targets "
        f"have redundant closing support", ["appendix"])
    add("r6_closing_sources_open", "data_claim",
        "all 5 closing sources open at all 26 query dates; 0 active reinstatement chains",
        f"all {g['closing_source_nodes']} closing source authorities are open at every one of "
        f"the {crit['inputs']['query_dates']} query dates (0 active reinstatement chains",
        ["appendix"])
    rem = {r["removed_edge_id"]: r for r in crit["single_edge_removal"]}
    per_edge = crit["per_edge"]
    counts = "/".join(str(e["closed_instances"]) for e in per_edge)
    add("r6_edge_instance_counts", "data_claim",
        "single-edge removal reduces the 21 CSL-closed instances by 5/5/1/1/2/1/4/1/1",
        f"reduces the {crd['csl']['closed_instances']} CSL-closed instances by its target count "
        f"({counts} for E01--E09)", ["appendix"])
    add("r6_pair_closing_support", "data_claim",
        "19 of 20 CSL-closed pairs have a single closed passage (plre_00020 has two)",
        f"{g['pairs_with_single_closing_passage']} of the {crd['csl']['closed_pairs']} "
        f"CSL-closed pairs have a single closed passage", ["appendix"])
    add("r6_edge07_reopens", "data_claim",
        "removing E07 reopens 3 pairs; removing E09 reopens 0; E08 un-exposes 1 dispute",
        f"Removing E07 therefore reopens {rem['E07']['pairs_reopened']} pairs", ["appendix"])
    add("r6_edge09_reopens", "data_claim",
        "removing E09 reopens 0 pairs",
        f"removing E09 reopens {rem['E09']['pairs_reopened']} pairs", ["appendix"])
    add("r6_edge08_dispute", "data_claim",
        "removing E08 un-exposes 1 dispute (d_rawstory)",
        f"removing E08 un-exposes {rem['E08']['disputes_unexposed']} dispute "
        f"(\\texttt{{d\\_rawstory}}; {crd['csl']['disputes_exposed']}$\\to$"
        f"{crd['csl']['disputes_exposed'] - rem['E08']['disputes_unexposed']} exposed disputes)",
        ["appendix"])
    # active query-date grouping built from the per-edge table
    from collections import defaultdict
    grp: dict[int, list[str]] = defaultdict(list)
    for e in per_edge:
        grp[e["active_query_dates"]].append(e["edge_id"])
    nd = crit["inputs"]["query_dates"]
    parts = []
    for cnt in sorted(grp, reverse=True):
        ids = grp[cnt]
        id_txt = "/".join(ids)
        parts.append(f"{cnt}/{nd} ({id_txt})")
    active_txt = ", ".join(parts[:-1]) + " and " + parts[-1]
    add("r6_active_query_dates", "data_claim",
        "closing-edge active query dates 26/26, 25/26, 15/26, 8/26",
        active_txt + " query dates", ["appendix"])
    t = crit["temporal"]
    add("r6_temporal_released", "data_claim",
        "released closed instances by query date: 21 over 11 of 26 dates; max 4 at 2024-09-01 and 2024-12-01",
        f"sum to {t['released_sum']} over {t['dates_with_closed_instances_released']} of the "
        f"{t['query_dates']} dates, with a maximum of {t['max_released_closed_instances_at_a_date']} at "
        + " and ".join(t["max_released_dates"]), ["appendix"])
    add("r6_temporal_dated", "data_claim",
        "dated query-state export gives 20 over 11 dates (3 at 2024-12-01)",
        f"gives {t['dated_sum']} over the same {t['dates_with_closed_instances_dated']} dates "
        f"({t['dated_closed_instances_by_query_date']['2024-12-01']} at 2024-12-01", ["appendix"])
    l4, sr4, br4, csl4 = crd["literal"], crd["supersedes_reverses"], crd["broad"], crd["csl"]
    def _rung(r: dict) -> str:
        return (f"{r['closed_instances']}/243, {r['closed_pairs']} pairs "
                f"({r['pairs_gold_no']} NO/{r['pairs_gold_yes']} YES), "
                f"{r['disputes_exposed']} {'dispute' if r['disputes_exposed'] == 1 else 'disputes'}")
    add("r6_four_rung_ladder", "data_claim",
        "four-rung ladder: literal, supersedes+reverses, broad, CSL rung counts",
        f"literal (1 edge) {l4['closed_instances']}/243 instances, {l4['closed_pairs']} pairs "
        f"({l4['pairs_gold_no']} NO/{l4['pairs_gold_yes']} YES), {l4['disputes_exposed']} dispute; "
        f"supersedes$+$reverses (5 edges) {_rung(sr4)}; broad appellate (7 edges) {_rung(br4)}; "
        f"CSL as shipped (9 edges) {_rung(csl4)}", ["appendix"])
    va = crit["contested_step_additions"]["vacates_step_broad_minus_supersedes_reverses"]
    nf = crit["contested_step_additions"]["not_followed_step_csl_minus_broad"]
    add("r6_contested_vacates_step", "data_claim",
        "Vacates step adds 3 instances in 3 new gold-YES pairs",
        f"adds {va['passage_instances']} instances in {va['gold_yes']} new gold-YES pairs",
        ["appendix"])
    add("r6_contested_not_followed_step", "data_claim",
        "Not followed step adds 2 instances: 1 new gold-YES pair + 1 existing gold-NO pair",
        f"adds {nf['all_passage_instances']} instances: {nf['new_pair_instances']} in the new "
        f"gold-YES pair \\texttt{{plre\\_00023}} (\\texttt{{d\\_rawstory}}) and "
        f"{nf['extra_instances_in_existing_pairs']} extra closed passage in the already-exposed "
        f"gold-NO pair \\texttt{{plre\\_00020}}", ["appendix"])
    for key in ("literal", "supersedes_reverses", "broad", "csl"):
        e = env[key]
        add(f"r6_envelope_{key}", "data_claim",
            f"exposure-constrained F1 envelope {key}: [{e['f1_min']:.4f}, {e['f1_max']:.4f}]",
            f"[{e['f1_min']:.4f}, {e['f1_max']:.4f}]", ["appendix"])
    add("r6_cluster_design_icc", "data_claim",
        "ICC 0.343 for gold-YES and 0.799 for CSL exposure",
        f"{cd['gold_yes']['icc']:.3f} for gold-YES (30/100) and "
        f"{cd['csl_exposure']['icc']:.3f} for CSL exposure (20/100)", ["appendix"])
    add("r6_cluster_design_deff", "data_claim",
        "design effects 1.90 and 3.10; effective n 52.6 and 32.3; k0 3.63",
        f"design effects of {cd['gold_yes']['design_effect']:.2f} and "
        f"{cd['csl_exposure']['design_effect']:.2f} and effective sample sizes of "
        f"{cd['gold_yes']['effective_n']:.1f} and {cd['csl_exposure']['effective_n']:.1f}",
        ["appendix"])
    add("r6_cluster_k0", "data_claim",
        "cluster k0 = 3.63, mean 3.70, sizes 1--11",
        f"(sizes 1--11, mean {cd['cluster_size_mean']:.2f}, $k_0={cd['gold_yes']['k0']:.2f}$)",
        ["appendix"])
    add("r6_gold_balance", "data_claim",
        "CSL exposure gold-balanced 6/20 vs 24/80, Fisher p=1.00",
        f"{gb['csl_exposed_gold_yes']}/{gb['csl_exposed_n']} exposed pairs are gold-YES "
        f"({_pct1(gb['csl_exposed_gold_yes_share'])}\\%) versus "
        f"{gb['csl_unexposed_gold_yes']}/{gb['csl_unexposed_n']} unexposed "
        f"({_pct1(gb['csl_unexposed_gold_yes_share'])}\\%; difference {gb['difference']:.1f}; "
        f"exact Fisher $p={gb['fisher_exact_two_sided_p']:.2f}$)", ["appendix"])
    add("r6_ci_csl_instances", "data_claim",
        "exact/Wilson/Jeffreys intervals for 21/243",
        _ci(prop["csl_instances"], labeled=True), ["appendix"])
    add("r6_ci_csl_pairs", "data_claim",
        "exact/Wilson/Jeffreys intervals for 20/100",
        _ci(prop["csl_pairs"], labeled=False), ["appendix"])
    add("r6_ci_disputes", "data_claim",
        "exact/Wilson/Jeffreys intervals for 5/27",
        _ci(prop["csl_disputes"], labeled=False), ["appendix"])
    add("r6_ci_contested", "data_claim",
        "exact/Wilson/Jeffreys intervals for 5/21",
        _ci(prop["contested_share_of_csl"], labeled=False), ["appendix"])
    raw = [x["p"] for x in mult["family"]]
    holm = [x["holm_adjusted_p"] for x in mult["family"]]
    bh_sorted = [q for _, q in sorted(zip(raw, [x["bh_q"] for x in mult["family"]]))]
    add("r6_multiplicity_raw", "data_claim",
        "five reported cluster-level sign-flip p-values (sorted)",
        ", ".join(f"{p:.3f}" for p in sorted(raw)), ["appendix"])
    add("r6_multiplicity_holm", "data_claim",
        "Holm adjusted p-values (0.275, 0.376, 0.831, 0.831, 0.831)",
        ", ".join(f"{p:.3f}" for p in holm), ["appendix"])
    add("r6_multiplicity_bh", "data_claim",
        "Benjamini-Hochberg q values sorted by raw p (0.235, 0.235, 0.462, 0.469, 0.688)",
        ", ".join(f"{q:.3f}" for q in bh_sorted), ["appendix"])
    add("r6_resolution_D6", "data_claim",
        "sign-flip floor reaches alpha=.05 only at D>=6 (0.03125 at D=6; 0.015625 at D=7)",
        f"(0.03125 at $D=6$; {res['by_D']['7']:g} at $D=7$)", ["appendix"])
    add("r6_resolution_D8", "data_claim",
        "Bonferroni threshold 0.01 only at D>=8 (0.007812)",
        f"only at $D\\ge8$ ({res['by_D']['8']:g})", ["appendix"])
    add("r6_label_accuracy_exact", "data_claim",
        "non-author accuracy 71/100 exact [0.6107, 0.7964]",
        f"accuracy is 71/100 (exact [{lab['accuracy_clopper_pearson95'][0]:.4f}, "
        f"{lab['accuracy_clopper_pearson95'][1]:.4f}])", ["appendix"])
    add("r6_label_pabak_exact", "data_claim",
        "PABAK 0.420 exact [0.2214, 0.5928]",
        f"PABAK {lab['pabak']:.3f} (exact interval "
        f"[{lab['pabak_from_accuracy_cp95'][0]:.4f}, {lab['pabak_from_accuracy_cp95'][1]:.4f}])",
        ["appendix"])
    add("r6_label_high_medium", "data_claim",
        "High vs Medium accuracy 23/24 vs 48/76, Fisher p=0.0016",
        f"(23/24 vs.\\ 48/76; exact Fisher $p={lab['high_vs_medium']['fisher_exact_two_sided_p']:.4f}$)",
        ["appendix"])

    # ---- R7 design-space / fault-tolerance / decision-risk claims ----------
    ds = cds["design_space"]
    m = ds["pareto_optimal"]["minimal"]
    mx = ds["pareto_optimal"]["max_instances"]
    add("r7_design_space_cells", "data_claim",
        "512 subsets realize 63 cells; 16 zero-gold-YES; 384 non-trivial caps",
        f"The subsets realize {len(ds['achievable_cells'])} distinct $(y, n)$ cells", ["appendix"])
    add("r7_design_space_caps", "data_claim",
        "16 subsets expose no gold-YES; 384 of 512 have a non-trivial cap",
        f"{ds['counts']['subsets_with_zero_gold_yes']} subsets expose no gold-YES pair and "
        f"{ds['counts']['subsets_with_non_trivial_upper_bound']} of {ds['subsets_enumerated']} "
        f"have a non-trivial F1 upper cap ($n<10$)", ["appendix"])
    add("r7_pareto_set", "data_claim",
        "Pareto set: 14 instances in 14 pairs, 0 gold-YES, 14 gold-NO, 2 dispute clusters",
        f"({m['closed_instances']} closed instances in {m['closed_pairs']} pairs: {m['gold_yes']} gold-YES, "
        f"{m['gold_no']} gold-NO, {m['disputes_exposed']} dispute clusters", ["appendix"])
    add("r7_pareto_maxinst", "data_claim",
        "with E09 added: 15 instances, same 14 pairs",
        f"equivalently with E09 added ({mx['closed_instances']} instances, the same {mx['closed_pairs']} pairs)",
        ["appendix"])
    add("r7_pareto_envelope", "data_claim",
        "Pareto envelope [0.7143, 1.0000], headroom +0.1429",
        f"$[{m['envelope_conditional_seed0']['f1_min']:.4f}, "
        f"{m['envelope_conditional_seed0']['f1_max']:.4f}]$ with a headroom of "
        f"$+{m['envelope_conditional_seed0']['best_delta_vs_base']:.4f}$", ["appendix"])
    gye = ds["pareto_optimal"]["gold_yes_exposure_edges"]
    add("r7_gold_yes_edges", "data_claim",
        "gold-YES-exposing edges E03/E04/E05/E06/E08 (1,1,2,1,1); gold-NO-only E01/E02/E07/E09",
        "E03/E04/E05/E06/E08, exposing "
        + ", ".join(str(gye[e]) for e in ("E03", "E04", "E05", "E06"))
        + f" and {gye['E08']} gold-YES pairs; the gold-NO-only edges are E01/E02/E07/E09", ["appendix"])
    ft = cds["fault_tolerance"]
    dist = ft["pair_min_cut_distribution_csl"]
    add("r7_min_cut", "data_claim",
        "19 of 20 CSL-closed pairs min-cut 1; plre_00020 min-cut 2; 80 never closed",
        f"{dist['1']} of the 20 CSL-closed pairs have closure min-cut 1 (removing their single closing edge "
        f"reopens them) and only \\texttt{{plre\\_00020}} has min-cut "
        f"{max(int(k) for k in dist if k != '0' and dist[k] > 0)} (E07 and E09); "
        f"{dist['0']} pairs are never closed", ["appendix"])
    dc = {r["dispute_id"]: r for r in ft["dispute_min_cuts_csl"]}
    add("r7_dispute_cuts", "data_claim",
        "dispute unexpose-all min-cut: four disputes 2, d_rawstory 1; reduce 5 disputes",
        f"and one for \\texttt{{d\\_rawstory}} (E08); one removal always suffices to reduce exposure "
        f"({sum(1 for r in dc.values() if r['min_removals_to_reduce'] == 1)} disputes)", ["appendix"])
    ra = ft["redundancy_augmentation"]
    add("r7_augment_additions", "data_claim",
        "9/8/3 additions for all targets / all CSL pairs / Pareto pairs",
        f"making all nine targets min-cut 2 takes {ra['min_additions_all_9_targets_min_cut_2']} additions, "
        f"making all 20 CSL-closed pairs min-cut 2 takes {ra['min_additions_all_csl_pairs_min_cut_2']} "
        f"(E09's only pair already has two supports), and making the 14 Pareto pairs min-cut 2 takes "
        f"{ra['min_additions_pareto_pairs_min_cut_2']} (E01, E02, E07)", ["appendix"])
    add("r7_augment_budget", "data_claim",
        "exact budget optimum equals greedy (1,6,11,...,20)",
        "protected pairs (min-cut $\\ge2$) are "
        + ", ".join(str(b["exact_max_pairs_min_cut_ge_2"]) for b in ra["optimum_by_budget"][:-1])
        + f", {ra['optimum_by_budget'][-1]['exact_max_pairs_min_cut_ge_2']} for $B = 0..9$", ["appendix"])
    ef = {str(r["failure_p"]): r for r in ft["expected_failure_curve"]}
    add("r7_failure_curve", "data_claim",
        "p=0.10: gold-NO 12.69 for CSL/Pareto; gold-YES 5.40 vs 0; +3 aug 13.86",
        f"at $p=0.10$ the expected exposed gold-NO pairs are {ef['0.1']['csl_expected_exposed_gold_no']} for both CSL "
        f"and the Pareto set (the same 14 gold-NO pairs), the expected exposed gold-YES pairs are "
        f"{ef['0.1']['csl_expected_exposed_gold_yes']:.2f} for CSL and 0 for the Pareto set, and the three "
        f"augmentation edges raise the Pareto set's expected gold-NO exposure to "
        f"{ef['0.1']['pareto_plus_3_aug_expected_gold_no']} with still 0 gold-YES pairs", ["appendix"])
    tm = ft["temporal_margin"]
    add("r7_temporal_margin", "data_claim",
        "20/21 positive margins (min 20, median 1,077, max 2,620; 1<=30d, 5<=180d); one -81",
        f"(min {tm['min_positive_days']} days, median {tm['median_positive_days']:,.0f} days, max "
        f"{tm['max_positive_days']:,} days; {tm['within_30_days']} instance within 30 days, "
        f"{tm['within_180_days']} within 180 days) and negative for the single premature closure "
        f"(${tm['negative_instances'][0]['margin_days']}$ days, E09 at 2024-12-01)", ["appendix"])
    agg = cds["aggregation_rules"]
    add("r7_quorum", "data_claim",
        "quorum k=1 closes 21 instances in 20 pairs; k>=2 closes 0",
        f"A $k$-of-$m$ quorum closure closes {agg['quorum_k_of_m']['k_1']['closed_instances']} instances in "
        f"{agg['quorum_k_of_m']['k_1']['closed_pairs']} pairs at $k=1$ and exactly "
        f"{agg['quorum_k_of_m']['k_ge_2']['closed_instances']} at $k\\ge2$", ["appendix"])
    add("r7_status_counts", "data_claim",
        "statuses 179 open, 36 narrowed, 7 cautionary, 21 closed",
        f"released statuses are {agg['treatment_status_counts']['open']} open, "
        f"{agg['treatment_status_counts']['narrowed']} narrowed, "
        f"{agg['treatment_status_counts']['cautionary']} cautionary and "
        f"{agg['treatment_status_counts']['closed']} closed", ["appendix"])
    ss = agg["strict_vs_soft_on_exposed_pairs"]
    add("r7_strict_soft", "data_claim",
        "strict vs soft mean normalized weight 0.8313 vs 0.5479, gap 0.2833",
        f"the mean normalized passage weight falls from {ss['hard_gate_mean_normalized_weight']:.4f} to "
        f"{ss['soft_weight_mean_normalized_weight']:.4f}, a gap of {ss['mean_normalized_weight_gap']:.4f}",
        ["appendix"])
    be = dr["decision_risk_envelopes"]["break_even_tau_star"]
    add("r7_tau_star", "data_claim",
        "tau* = 1.00 sup+rev, 0.40 broad, 0.3333 CSL; unbounded for y=0",
        f"the break-even ratio is $\\tau^*={be['supersedes_reverses']['break_even_tau_star']:.2f}$ for "
        f"supersedes$+$reverses, {be['broad']['break_even_tau_star']:.2f} for broad and "
        f"{be['csl']['break_even_tau_star']:.4f} for CSL, and unbounded ($\\infty$) for a closure set with $y=0$",
        ["appendix"])
    sb = dr["exact_sign_flip"]
    ks = ",".join(str(sb["critical_k_by_D"][str(d)]) for d in (6, 8, 10, 14, 20, 27, 54, 108))
    add("r7_signflip_crit", "data_claim",
        "critical concordant K*(D) at D=6..108: 6,8,9,12,15,20,35,65",
        f"$K^*(D)={ks}$ at $D=6,8,10,14,20,27,54,108$", ["appendix"])
    curve = {r["delta"]: r for r in sb["power_curve"]}
    add("r7_signflip_power", "data_claim",
        "80% power D=199,90,49,30,20,12 for delta .2,.3,.4,.5,.6,.8",
        f"at $D={curve[0.2]['D_for_80pct_power']}$ clusters for $\\delta=0.2$, "
        f"{curve[0.3]['D_for_80pct_power']} for 0.3, {curve[0.4]['D_for_80pct_power']} for 0.4, "
        f"{curve[0.5]['D_for_80pct_power']} for 0.5, {curve[0.6]['D_for_80pct_power']} for 0.6 and "
        f"{curve[0.8]['D_for_80pct_power']} for 0.8", ["appendix"])
    mde = {r["D"]: r["delta_mde_80pct"] for r in sb["mde_80pct_by_D"]}
    add("r7_signflip_mde", "data_claim",
        "MDE delta 0.575 at D=27; 0.273 at D=108 (~400 pairs)",
        f"the 80\\%-power minimum detectable $\\delta$ is {mde[27]:.3f}; reducing it to {mde[108]:.3f} takes "
        f"108 disputes (about 400 pairs)", ["appendix"])
    le = dr["label_flip_envelopes"]
    cc = le["conditions"]
    add("r7_label_flip_no_gate", "data_claim",
        "no-gate: k1 [0.8406, 0.8732]; min k below .80=4, .75=7, .70=9",
        f"one flip moves F1 to $[{cc['no_gate']['bounds_by_k']['1'][0]:.4f}, "
        f"{cc['no_gate']['bounds_by_k']['1'][1]:.4f}]$, "
        f"{cc['no_gate']['min_k_for_f1_min_below']['0.80']} flips take the worst case below 0.80, "
        f"{cc['no_gate']['min_k_for_f1_min_below']['0.75']} below 0.75 and "
        f"{cc['no_gate']['min_k_for_f1_min_below']['0.70']} below 0.70", ["appendix"])
    add("r7_label_flip_others", "data_claim",
        "matched 6 flips below .75; gate-only 8; Full 1",
        f"for the matched gate: {cc['matched']['min_k_for_f1_min_below']['0.75']} flips below 0.75; "
        f"for the gate-only condition: {cc['gate_only']['min_k_for_f1_min_below']['0.75']}; "
        f"for \\sysname{{}} Full: {cc['full']['min_k_for_f1_min_below']['0.80']}", ["appendix"])
    mv, gv = le["matched_vs_no_gate"], le["gate_only_vs_no_gate"]
    add("r7_joint_delta", "data_claim",
        "matched dF1 -0.0042; k1 [-0.0327, +0.0251]",
        f"the exact point difference is ${mv['delta_at_k0']:.4f}$, one flip already allows "
        f"$[{mv['bounds_by_k']['1'][0]:.4f}, +{mv['bounds_by_k']['1'][1]:.4f}]$", ["appendix"])
    add("r7_joint_delta_gate", "data_claim",
        "gate-only +0.0384 turns negative after two flips (-0.0193)",
        f"The announced gate-only contrast ($+{gv['delta_at_k0']:.4f}$) turns negative after two flips "
        f"(${gv['bounds_by_k']['2'][0]:.4f}$)", ["appendix"])
    ce = dr["cluster_correlated_label_error"]
    ac = ce["agreement_cluster_design"]
    ec = ce["exposure_conditional_agreement"]
    add("r7_agreement_icc", "data_claim",
        "agreement ICC 0.1529, deff 1.40, n_eff 71.3",
        f"has ICC {ac['icc']:.4f}, design effect {ac['design_effect']:.2f} and effective $n$ "
        f"{ac['effective_n']:.1f}", ["appendix"])
    add("r7_exposure_agreement", "data_claim",
        "exposed 13/20=65.0% vs unexposed 58/80=72.5%, Fisher p=0.584",
        f"Agreement on the 20 CSL-exposed pairs is {ec['exposed_agree']}/{ec['exposed_pairs']} = "
        f"{ec['exposed_accuracy'] * 100:.1f}\\% versus {ec['unexposed_agree']}/{ec['unexposed_pairs']} = "
        f"{ec['unexposed_accuracy'] * 100:.1f}\\% on unexposed pairs", ["appendix"])
    add("r7_exposure_fisher", "data_claim",
        "exposure agreement Fisher p=0.584",
        f"exact Fisher $p={ec['fisher_exact_two_sided_p']:.3f}$", ["appendix"])
    mc = ce["minimal_cluster_set_for_csl_zero_gold_yes"]
    add("r7_cluster_flip", "data_claim",
        "3 clusters (7 labels) -> CSL 0/20, envelope [0.6667, 1.0000]; vs six single flips",
        f"(\\texttt{{d\\_fox}}, \\texttt{{d\\_gonzalez}}, \\texttt{{d\\_rawstory}}; "
        f"{mc['labels_flipped']} pair labels) moves CSL to {mc['csl_split_after_flip']['gold_yes']}/"
        f"{mc['csl_split_after_flip']['gold_no']} gold-YES/NO with envelope "
        f"$[{mc['envelope_after_flip_conditional_seed0']['f1_min']:.4f}, "
        f"{mc['envelope_after_flip_conditional_seed0']['f1_max']:.4f}]$, versus "
        f"{ {1:'one',2:'two',3:'three',4:'four',5:'five',6:'six',7:'seven',8:'eight',9:'nine',10:'ten'}.get(mc['compare_single_label_flips_needed'], mc['compare_single_label_flips_needed']) } single-label flips", ["appendix"])
    rl = cds["rater_label_sensitivity"]
    rp = rl["rater_pareto"]
    add("r7_rater_pareto", "data_claim",
        "rater gold-safe set E03/E04/E06/E09 (4 pairs, 0 rater-YES); CSL 6/14 -> 7/13",
        f"$\\{{\\texttt{{E03}}, \\texttt{{E04}}, \\texttt{{E06}}, \\texttt{{E09}}\\}}$ "
        f"({rp['closed_pairs']} pairs, {rp['rater_yes_exposed']} rater-YES; disjoint from the author Pareto set) "
        f"and the CSL exposure split moves from {rl['csl_exposure_split_author']['yes']}/"
        f"{rl['csl_exposure_split_author']['no']} to {rl['csl_exposure_split_rater']['yes']}/"
        f"{rl['csl_exposure_split_rater']['no']} rater-YES/NO", ["appendix"])

    # ---- A2. R8 external CourtListener SCOTUS citation-graph audit ----------
    gr, ca, cc = ext["graph"], ext["closure_audit"], ext["closure_cut"]
    bl, au = ext["blast_radius"], ext["augmentation"]

    def _th(n: int) -> str:
        return f"{n:,}".replace(",", "{,}")

    ideg = gr["indegree_distribution"]
    add("r8_graph_scale", "data_claim",
        "external SCOTUS graph: 45,952 cases / 309,710 cluster citation edges",
        f"{_th(gr['n_edges'])} cluster-level case-citation edges over {_th(gr['n_nodes'])} Supreme Court cases",
        ["appendix"])
    add("r8_max_indegree", "data_claim",
        "max in-degree 1,190 (Gregg v. Georgia)",
        f"maximum \\textbf{{{_th(ideg['indegree']['max'])}}} (Gregg v.\\ Georgia)", ["appendix"])
    add("r8_indegree_spof", "data_claim",
        "8,937 / 32,157 cited cases have a single citer (27.79%)",
        f"{_th(ideg['indegree_1'])} (\\textbf{{{ideg['indegree_1_share'] * 100:.2f}\\%}}) are supported by a single citing decision",
        ["appendix"])
    tm_ext = gr["temporal"]
    add("r8_temporal_residuals", "data_claim",
        "306,521 forward (98.97%), 2,353 same-day, 836 backward (0.27%)",
        f"{_th(tm_ext['forward'])} edges ({tm_ext['forward_share'] * 100:.2f}\\%) with strictly later citing date, but "
        f"{_th(tm_ext['same_day'])} edges ({tm_ext['same_day'] / tm_ext['edges_with_dates'] * 100:.2f}\\%) are same-day and "
        f"\\textbf{{{tm_ext['backward']} ({tm_ext['backward'] / tm_ext['edges_with_dates'] * 100:.2f}\\%) point to a later-dated case}}",
        ["appendix"])
    lg = tm_ext["lag_days"]
    med_lag = _th(int(lg["median"]))
    add("r8_temporal_lag", "data_claim",
        "median lag 5,234 days (14.3 y), max 86,816 days (237.8 y), 60.04% >10y",
        f"median \\textbf{{{med_lag} days}} (14.3 years), "
        f"90th percentile {_th(lg['p90'])} days, maximum {_th(lg['max'])} days (237.8 years)", ["appendix"])
    add("r8_temporal_over10y", "data_claim",
        "184,046 edges (60.04%) exceed ten years",
        f"{_th(lg['over_3650_days'])} ({lg['share_over_3650_days'] * 100:.2f}\\%) exceed ten years", ["appendix"])
    dp = gr["depth_longest_chain"]
    add("r8_chain_depth", "data_claim",
        "longest citation chain 257 hops; median 48; 64.06% >=10",
        f"longest citation chain reaches \\textbf{{{dp['max_depth']} hops}} (Calvary Chapel Dayton Valley", ["appendix"])
    cov = gr["parenthetical_coverage"]
    add("r8_parenthetical_coverage", "data_claim",
        "37,443 parenthetical rows cover 33,102 opinion pairs = 6.64% of 498,532 edges",
        f"has {_th(cov['parenthetical_rows'])} rows covering {_th(cov['unique_opinion_pairs'])} distinct opinion pairs, only "
        f"\\textbf{{{cov['opinion_edge_coverage_share'] * 100:.2f}\\%}} of the {_th(cov['opinion_edges'])} opinion edges",
        ["appendix"])
    add("r8_closure_edges", "data_claim",
        "72 closing edges over 134 cases (71 targets, 64 sources), 67 direct",
        f"\\textbf{{{ca['n_edges']} unique cluster-level closing edges over {ca['n_nodes']} cases}} "
        f"({ca['n_targets']} targets, {ca['n_sources']} sources, one case both)", ["appendix"])
    add("r8_closure_lag_landmarks", "data_claim",
        "closing lag median 7,659 days (21.0 y); 10/10 landmarks present",
        f"median \\textbf{{{_th(int(ca['lag_days']['median']))} days}} (21.0 years) and maximum {_th(ca['lag_days']['max'])} days. "
        f"{ca['backed_by_direct_citation_edge']} of the {ca['n_edges']} edges are backed by a direct citation edge",
        ["appendix"])
    add("r8_closure_cut_spof", "data_claim",
        "70/71 active closed; 1 reinstated (Wirtz); 69/70 cut 1 (98.57%); Kesler cut 2",
        f"leaves \\textbf{{{cc['active_closed_targets']} of {ca['n_targets']} targets actively closed}}; one target, Maryland v.\\ Wirtz",
        ["appendix"])
    add("r8_closure_cut1", "data_claim",
        "69 of 70 active targets cut 1 (98.57%)",
        f"1 for \\textbf{{{cc['cut_distribution_active_targets']['1']} of {cc['active_closed_targets']}}} active targets "
        f"(\\textbf{{{cc['cut1_share_of_active'] * 100:.2f}\\%}})", ["appendix"])
    one = bl["direct_citers_1hop"]
    add("r8_blast_1hop", "data_claim",
        "1-hop blast median 28, max 151 (Monroe v. Pape), total 2,821",
        f"median \\textbf{{{one['median']}}} (minimum {one['min']}, 90th percentile {one['p90']}, maximum {one['max']} "
        f"for Monroe v.\\ Pape, mean {one['mean']:.1f}, total {_th(one['sum'])} citation links)", ["appendix"])
    r_inst = bl["reinstatement"]
    add("r8_reinstatement_blast", "data_claim",
        "61 unique-support sources, 69 reopened targets, union citers 2,081 (4.53%); Monell 2 targets/234",
        f"Monell ({r_inst['top_sources'][0]['targets_reopened']} targets, {r_inst['top_sources'][0]['direct_citers_sum']} citers)",
        ["appendix"])
    add("r8_reinstatement_union", "data_claim",
        "union of direct citers of the 69 cut-1 targets = 2,081 cases (4.53%)",
        f"is {_th(r_inst['union_direct_citers_of_cut1_targets'])} cases ({r_inst['union_share_of_nodes'] * 100:.2f}\\% of the graph)",
        ["appendix"])
    add("r8_augmentation", "data_claim",
        "69 vulnerable cut-1 targets; greedy set cover 62 actions; B=1..3 greedy=exact 234/372/503",
        f"greedy set cover protects all {cc['active_closed_targets']} with \\textbf{{{au['greedy_set_cover_actions']} actions}}",
        ["appendix"])
    br3 = au["budget_rows"][2]
    add("r8_augmentation_scalability", "data_claim",
        "exact 383,306 evaluations at B=3 vs greedy 399 (factor 960.7); B=4 12,457,445",
        f"\\textbf{{{_th(br3['exact_evaluations'])}}} at $B=1,2,3$, and {_th(au['next_exact_budget_B4_combinations'])} at $B=4$), "
        f"while greedy needs $133B$ evaluations (133, 266 and \\textbf{{{br3['greedy_evaluations']}}}); at $B=3$ that is a factor "
        f"{br3['evaluation_ratio']:.1f} fewer evaluations", ["appendix"])

    # ---- B. cross-document reported-number consistency ----------------------
    for needle in ("0.853", "0.857", "0.870", "9--18", "0.0943", "0.346"):
        add(f"crossdoc_{needle}", "cross_doc",
            f"headline value {needle} consistent across paper sections",
            needle, ["abstract", "experiments"])
    for needle in ("4/21", "19/21"):
        add(f"crossdoc_paper_{needle}", "cross_doc",
            f"headline value {needle} consistent across abstract/problem/limitations",
            needle, ["abstract", "problem", "limitations"])
    for needle in ("0.303", "0.050"):
        add(f"crossdoc_paper_{needle}", "cross_doc",
            f"headline value {needle} consistent across abstract/dataset/limitations",
            needle, ["abstract", "dataset", "limitations"])

    # ---- C. manifest / doc consistency --------------------------------------
    manifest_path = exp_dir / "MANIFEST_SHA256.csv"
    rows = list(csv.DictReader(manifest_path.open(encoding="utf-8")))
    committed = sum(1 for r in rows if r["category"].startswith("repo"))
    outputs = sum(1 for r in rows if "outputs/" in r["path"] or r["category"].startswith("supplement-only"))
    absent = len(rows) - committed - outputs
    hashed = committed + outputs
    add("manifest_outputs_rows_231", "doc_consistency",
        "MANIFEST_SHA256.csv has 231 outputs reference rows",
        f"{outputs}", [])  # value check, no text needle; handled below
    checks[-1]["expected_value"] = 231
    checks[-1]["actual_value"] = outputs
    add("manifest_absent_rows_9", "doc_consistency",
        "MANIFEST_SHA256.csv has 9 absent/withheld rows",
        f"{absent}", [])
    checks[-1]["expected_value"] = 9
    checks[-1]["actual_value"] = absent
    add("doc_manifest_contents", "doc_consistency",
        "SUPPLEMENTARY_CONTENTS quotes the manifest row counts",
        f"{len(rows)} rows: {committed} committed rows", ["contents"])
    add("doc_manifest_readme", "doc_consistency",
        "supplementary README quotes total/hashed/committed/outputs rows",
        f"{len(rows)} rows, of which {hashed} are hashed rows ({committed} committed in the git "
        f"repository and {outputs} stored under", ["readme_en"])
    add("doc_manifest_artifact", "doc_consistency",
        "ARTIFACT_AVAILABILITY quotes hashed/committed/outputs rows",
        f"Files hashed in this manifest: {hashed} ({committed} committed in git, {outputs} stored under",
        ["artifact"])

    # attach per-check metadata (resolved later against actual source text)
    for ch in checks:
        if ch["kind"] == "doc_consistency" and not ch["sources"]:
            ch["ok"] = ch["actual_value"] == ch["expected_value"]
            ch["evaluated"] = True
            ch["found_in"] = []
            ch["missing_in"] = []
        else:
            pass
    return checks


def compute(exp_dir: Path) -> dict:
    exp_dir = Path(exp_dir)
    paper_dir, files = locate_sources(exp_dir)
    texts = {k: _norm(p.read_text(encoding="utf-8", errors="replace")) for k, p in files.items()}
    checks = build_checks(exp_dir, paper_dir, files)
    skipped: list[str] = []
    for ch in checks:
        if ch["kind"] == "doc_consistency" and not ch["sources"]:
            continue
        srcs = [s for s in ch["sources"] if s in texts]
        if not srcs:
            ch["ok"] = True
            ch["evaluated"] = False
            ch["skipped"] = True
            ch["found_in"] = []
            ch["missing_in"] = []
            skipped.append(ch["id"])
            continue
        ch["evaluated"] = True
        ch["skipped"] = False
        found = [s for s in srcs if ch["needle"] in texts[s]]
        missing = [s for s in srcs if s not in found]
        if ch["kind"] == "cross_doc":
            ok = len(found) == len(srcs)
        else:
            ok = len(found) > 0
        ch["found_in"] = found
        ch["missing_in"] = missing
        ch["ok"] = ok
    evaluated = [c for c in checks if c.get("evaluated")]
    failed = [c for c in evaluated if not c.get("ok")]
    return {
        "analysis": "claim_number_audit",
        "note": ("Committed-data/text consistency audit only; offline, no model call, no new "
                 "annotation, no stored prediction file is read. Needles are built from the committed "
                 "audit JSONs and the manifest, so a stale number in the checked text fails the audit."),
        "environment": "repository" if paper_dir is not None else "supplementary",
        "sources_available": sorted(texts.keys()),
        "checks_total": len(evaluated),
        "checks_passed": len(evaluated) - len(failed),
        "checks_failed": len(failed),
        "checks_skipped_no_paper": skipped,
        "failed_ids": [c["id"] for c in failed],
        "checks": checks,
    }


def check_doc_check_counts(exp_dir: Path, bare_total: int) -> tuple[bool, str, int]:
    """Verify that current docs quote the actual check counts.

    ``bare_total`` is the planned final number of ``--mode bare`` checks
    (including this consistency check itself).  ``--mode full`` has 506
    output-backed checks plus the committed-data checks (bare_total - 88), i.e.
    418 + bare_total.  Only files present in the current checkout/ZIP are checked.
    """
    exp_dir = Path(exp_dir)
    paper_dir, files = locate_sources(exp_dir)
    committed = bare_total - 88
    full_total = 506 + committed
    expected: list[tuple[str, str, str]] = [
        ("contents", f"== {bare_total}/{bare_total} checks passed ==", "bare count in SUPPLEMENTARY_CONTENTS"),
        ("contents", f"({full_total} checks:", "full count in SUPPLEMENTARY_CONTENTS"),
        ("contents", f"506 output-backed + {committed} committed-data", "committed count in SUPPLEMENTARY_CONTENTS"),
        ("readme_en", f"({bare_total}/{bare_total} checks pass", "bare count in supplementary README"),
        ("readme_en", f"({full_total} checks: 506 output-backed + {committed} committed-data)",
         "full count in supplementary README"),
    ]
    if paper_dir is not None:
        expected += [
            ("dataset", f"checks the committed files ({bare_total}/{bare_total})", "bare count in 040-dataset.tex"),
            ("appendix", f"bare}}, {bare_total}/{bare_total})", "bare count in 110-appendix.tex"),
            ("appendix", f"{full_total} checks: 506 output-backed + {committed} committed-data",
             "full count in 110-appendix.tex"),
            ("toolkit_readme", f"({bare_total}/{bare_total})", "bare count in plre_reexperiment/README.md"),
            ("toolkit_readme", f"({full_total} checks = 506 output-backed + {committed} committed-data)",
             "full count in plre_reexperiment/README.md"),
            ("docs_readme", f"{bare_total}/{bare_total}", "bare count in docs/README.md"),
        ]
    texts = {k: _norm(p.read_text(encoding="utf-8", errors="replace")) for k, p in files.items()}
    missing = []
    for src, needle, desc in expected:
        if src not in texts:
            continue
        if _norm(needle) not in texts[src]:
            missing.append(f"{desc} ({src})")
    return (not missing), (f"full_total={full_total}, committed={committed}; missing: {missing}" if missing
                          else f"bare={bare_total}, full={full_total}, committed={committed}"), full_total


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--exp-dir", type=Path, default=HERE)
    ap.add_argument("--out", type=Path, default=HERE / "data" / "claim_number_audit.json")
    args = ap.parse_args()
    res = compute(args.exp_dir)
    args.out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("environment", "checks_total", "checks_passed",
                                          "checks_failed", "failed_ids")}, indent=1))
    return 0 if res["checks_failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
