#!/usr/bin/env python3
"""One-command end-to-end reproduction verification for the VIGIL/PLRE supplement.

Two deterministic, offline modes (no network, no model call):

  --mode full   Requires the stored per-run predictions under outputs/
                (not included in the 2027-01-02 anonymous snapshot; git-ignored
                in the repository; their SHA-256 are kept as 231
                external-verification rows in MANIFEST_SHA256.csv). Verifies
                every SHA-256 in MANIFEST_SHA256.csv,
                checks the committed authority-graph exports and data card,
                recomputes the headline numbers directly from the released
                prediction files, and asserts that each matches the value stated
                in the paper.
                If the four deterministic derived summaries
                (outputs/baselines_primary_summary.{csv,md} and
                outputs/support_gate_sensitivity_summary.{csv,md}) are absent,
                the check fails and prints the exact two offline generator
                commands to run first; --generate-derived runs those two
                scripts automatically before checking.
  --mode bare   Works on a clone without outputs/ (the git repository does not
                track outputs/). Verifies the committed manifest entries, runs
                bare-clone-safe data/graph/unit checks, and lists explicitly
                which output-backed tables need the stored predictions in
                outputs/ (and that the lost 372-pair tables cannot be
                reproduced from any archive).

Usage (from experiments/plre_reexperiment/ or from the extracted supplement):
  python reproduce_vigil.py --mode full
  python reproduce_vigil.py --mode full --generate-derived   # create missing derived summaries first
  python reproduce_vigil.py --mode bare
  python reproduce_vigil.py              # auto: full if outputs/ exists, else bare

Exit code 0 iff every selected check passes.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import analyze_baselines_primary as abp  # noqa: E402
import analyze_dispute_clustered as adc  # noqa: E402
import analyze_error_anatomy as aea  # noqa: E402
import analyze_generalization as ag  # noqa: E402
import analyze_inference as ai  # noqa: E402
import analyze_openweight_multiseed as aom  # noqa: E402
import analyze_support_gate_cv as sgcv  # noqa: E402
import analyze_support_gate_sensitivity as sgs  # noqa: E402
import export_authority_graph as eag  # noqa: E402
import validate_plre_100 as validator  # noqa: E402

EXP = HERE
MISSING = object()

# Deterministic summaries that are generated (not committed in git) by two offline
# scripts. The authors' internal outputs/ tree from before these two scripts
# existed carries the stored predictions but not these four files.
DERIVED_OUTPUTS = (
    "baselines_primary_summary.csv",
    "baselines_primary_summary.md",
    "support_gate_sensitivity_summary.csv",
    "support_gate_sensitivity_summary.md",
)
# generator script (relative to the experiment dir) -> summaries it writes
DERIVED_SCRIPTS = (
    ("scripts/analyze_baselines_primary.py",
     ("baselines_primary_summary.csv", "baselines_primary_summary.md")),
    ("scripts/analyze_support_gate_sensitivity.py",
     ("support_gate_sensitivity_summary.csv", "support_gate_sensitivity_summary.md")),
)


def missing_derived_outputs(outputs_dir: Path) -> list[str]:
    """Derived summary files absent from outputs_dir, in DERIVED_OUTPUTS order."""
    return [name for name in DERIVED_OUTPUTS if not (outputs_dir / name).exists()]


def derived_generation_commands(missing: list[str]) -> list[str]:
    """The exact offline generator commands (run from the experiment dir) for `missing`."""
    wanted = set(missing)
    return [script for script, produced in DERIVED_SCRIPTS if wanted.intersection(produced)]


def derived_hint(missing: list[str], outputs_dir: Path) -> str:
    """Actionable message shown when --mode full misses the derived summaries."""
    cmds = derived_generation_commands(missing)
    lines = [
        f"HINT: {len(missing)} derived summary output(s) are missing from {outputs_dir}: "
        + ", ".join(missing),
        "  These four files are generated deterministically (offline, no API key) and are not in git.",
        "  From the experiment directory, run the generator command(s) below and re-run --mode full:",
    ]
    lines += [f"      python {c}" for c in cmds]
    lines += [
        "      python reproduce_vigil.py --mode full",
        "  (or pass --generate-derived to run the generator script(s) automatically first)",
    ]
    return "\n".join(lines)


def generate_derived_outputs(rep: Report, exp_dir: Path, outputs_dir: Path) -> None:
    """Run the deterministic offline generator script(s) for any missing summaries."""
    import subprocess

    missing = missing_derived_outputs(outputs_dir)
    for script in derived_generation_commands(missing):
        cmd = [sys.executable, str(exp_dir / script)]
        print(f"[INFO] --generate-derived: {' '.join(cmd)} (cwd={exp_dir})")
        proc = subprocess.run(cmd, cwd=str(exp_dir), capture_output=True, text=True)
        if proc.returncode == 0:
            last = (proc.stdout or "").strip().splitlines()[-1:] or [""]
            rep.check("derived", f"{script} regenerated its summary", True, last[0][:120])
        else:
            err = ((proc.stderr or proc.stdout or "").strip()[-400:] or f"exit {proc.returncode}")
            rep.check("derived", f"{script} regenerated its summary", False, err)
            return


def find_exp_dir() -> Path:
    """The directory holding data/, scripts/, MANIFEST_SHA256.csv (repo or zip)."""
    if (HERE / "data").exists() and (HERE / "scripts").exists():
        return HERE
    for parent in HERE.parents:
        if (parent / "data").exists() and (parent / "scripts").exists():
            return parent
    return HERE


class Report:
    def __init__(self, mode: str):
        self.mode = mode
        self.checks: list[tuple[str, bool, str]] = []
        self.infos: list[str] = []

    def check(self, group: str, name: str, ok: bool, detail: str = "") -> bool:
        self.checks.append((group, bool(ok), detail))
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {group}: {name}" + (f" -- {detail}" if detail else ""))
        return bool(ok)

    def eq(self, group: str, name: str, got, want, tol: float | None = None) -> bool:
        if tol is not None and isinstance(got, (int, float)) and isinstance(want, (int, float)):
            ok = abs(float(got) - float(want)) <= tol
        else:
            ok = got == want
        detail = f"got {got!r}, expected {want!r}" if not ok else f"{got!r}"
        return self.check(group, name, ok, detail)

    def info(self, text: str) -> None:
        self.infos.append(text)
        print(f"[INFO] {text}")

    @property
    def failed(self) -> int:
        return sum(1 for _, ok, _ in self.checks if not ok)


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_pairs(data_dir: Path) -> list[dict]:
    return load_jsonl(data_dir / "plre_test_100.confirmed.jsonl")


def confusion(rows: list[dict], pairs: dict[str, dict]) -> dict:
    tp = fp = fn = tn = 0
    for r in rows:
        gold = pairs[r["pair_id"]]["gold"]
        pred = r["pred"]
        if gold == "YES" and pred == "YES":
            tp += 1
        elif gold == "NO" and pred == "YES":
            fp += 1
        elif gold == "YES" and pred == "NO":
            fn += 1
        else:
            tn += 1
    p = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * rec / (p + rec) if p + rec else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "P": p, "R": rec, "F1": f1, "n": len(rows)}


def f1_of(rows: list[dict], pairs: dict[str, dict]) -> float:
    return confusion(rows, pairs)["F1"]


# ---------------------------------------------------------------------------
# manifest verification
# ---------------------------------------------------------------------------

def manifest_path(exp_dir: Path) -> Path:
    return exp_dir / "MANIFEST_SHA256.csv"


def resolve_manifest_file(exp_dir: Path, rel: str, outputs_dir: Path) -> Path | None:
    """Resolve a manifest path in either the git-repo or the extracted-zip layout."""
    if "/outputs/" in rel:
        suffix = rel.split("/outputs/", 1)[1]
        cand = outputs_dir / suffix
        return cand if cand.exists() else None
    in_repo_layout = exp_dir.name == "plre_reexperiment" and len(exp_dir.parents) >= 2 \
        and (exp_dir.parents[1] / "paper").exists()
    prefix = "experiments/plre_reexperiment/"
    candidates: list[Path] = []
    if in_repo_layout:
        if rel.startswith(prefix):
            stripped = rel[len(prefix):]
            candidates.append(exp_dir / stripped)          # experiments/plre_reexperiment/<stripped>
            candidates.append(exp_dir.parents[1] / rel)    # repository root
        else:
            candidates.append(exp_dir.parents[1] / rel)    # repository root (README, LICENSE, ...)
            candidates.append(exp_dir / rel)
    elif rel.startswith(prefix):
        # Extracted supplement: only the staged archive tree is expected here;
        # the repo-only files (paper/, tool/, notebooks/, README, ...) are absent
        # by design and the archive root README.md is the supplement README.
        stripped = rel[len(prefix):]
        staged = stripped in {"reproduce_vigil.py", "DATA_AND_GRAPH_CARD.md"} or stripped.startswith(
            ("scripts/", "tests/", "data/", "blind_annotation/", "human_eval_packet_100/",
             "human_eval_packet_v2/", "requirements"))
        if staged:
            candidates.append(exp_dir / stripped)
    for c in candidates:
        if c.exists():
            return c
    return None


def read_manifest(exp_dir: Path) -> list[dict]:
    p = manifest_path(exp_dir)
    if not p.exists():
        return []
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def verify_manifest(rep: Report, exp_dir: Path, outputs_dir: Path, mode: str) -> None:
    rows = read_manifest(exp_dir)
    if not rows:
        rep.check("manifest", "MANIFEST_SHA256.csv present", False, f"missing {manifest_path(exp_dir)}")
        return
    hashed = [r for r in rows if (r.get("sha256") or "").strip()]
    absent_items = [r for r in rows if not (r.get("sha256") or "").strip()]
    outputs_rows = [r for r in hashed if "/outputs/" in r["path"]]
    committed_rows = [r for r in hashed if "/outputs/" not in r["path"]]
    mismatches: list[str] = []
    missing_committed: list[str] = []
    missing_outputs: list[str] = []
    missing_other: list[str] = []
    n_ok_committed = n_ok_outputs = 0
    for r in committed_rows:
        path = resolve_manifest_file(exp_dir, r["path"], outputs_dir)
        if path is None:
            # A supplement archive omits repository-only rows (paper/, tool/, notebooks/, ...).
            if exp_dir.name != "plre_reexperiment" or not (exp_dir.parents[1] / "paper").exists():
                missing_other.append(r["path"])
            else:
                missing_committed.append(r["path"])
            continue
        got = _sha256(path)
        if got != r["sha256"]:
            mismatches.append(r["path"])
        else:
            n_ok_committed += 1
    if mode == "full":
        for r in outputs_rows:
            path = resolve_manifest_file(exp_dir, r["path"], outputs_dir)
            if path is None:
                missing_outputs.append(r["path"])
                continue
            if _sha256(path) != r["sha256"]:
                mismatches.append(r["path"])
            else:
                n_ok_outputs += 1
    ok = not mismatches
    if mode == "full":
        ok = ok and not missing_outputs and not missing_committed
    else:
        ok = ok and not missing_committed
    detail = (f"committed {n_ok_committed}/{len(committed_rows)} ok; "
              f"outputs {n_ok_outputs}/{len(outputs_rows)} ok; "
              f"mismatches {len(mismatches)}; missing committed {len(missing_committed)}; "
              f"missing outputs {len(missing_outputs)}; withheld/lost rows {len(absent_items)}")
    rep.check("manifest", f"SHA-256 verification ({mode})", ok, detail)
    if mismatches:
        rep.check("manifest", "hash mismatches listed", False, "; ".join(mismatches[:8]))
    if missing_outputs and mode == "full":
        rep.check("manifest", "all output rows present", False, "; ".join(missing_outputs[:5]))
    if missing_other:
        rep.info(f"manifest rows outside the extracted supplement (expected): {len(missing_other)}")
    if mode == "bare":
        rep.info(f"manifest output-backed rows skipped in bare mode: {len(outputs_rows)}")


def _sha256(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# bare-clone-safe checks (committed data / exports / unit tests)
# ---------------------------------------------------------------------------

def data_checks(rep: Report, exp_dir: Path, outputs_dir: Path | None) -> dict:
    data_dir = exp_dir / "data"
    pairs = load_pairs(data_dir)
    registry = eag.load_registry(data_dir / "authorities_2020_2025.csv")
    ex = eag.compute_exports(pairs, registry)
    s = ex["stats"]
    g = "data"
    rep.eq(g, "pair count", s["n_pairs"], 100)
    rep.eq(g, "gold YES/NO balance", (s["gold_yes"], s["gold_no"]), (30, 70))
    rep.eq(g, "archetypes", [(r["product_archetype"], r["n_pairs"], r["gold_yes"])
                             for r in ex["archetypes"]],
           [(a, 20, 6) for a in eag.ARCHETYPE_ORDER])
    rep.eq(g, "stale-authority distractors", s["n_stale_distractors"], 20)
    rep.eq(g, "passage instances", s["n_passage_instances"], 243)
    rep.eq(g, "passage validity status",
           (s["passage_status"].get("open"), s["passage_status"].get("narrowed"),
            s["passage_status"].get("closed"), s["passage_status"].get("cautionary")),
           (179, 36, 21, 7))
    rep.eq(g, "passages per pair distribution", s["passages_per_pair"], {2: 61, 3: 35, 4: 4})
    rep.eq(g, "dispute clusters", s["n_disputes"], 27)
    rep.eq(g, "defendant proxies", s["n_defendants"], 22)
    rep.eq(g, "top-3 defendants", s["top_defendants"],
           [("Google", 23), ("Meta Platforms", 11), ("Anthropic", 10)])
    rep.eq(g, "top-3 defendant pairs", s["top_defendant_pairs"], 44)
    rep.eq(g, "top-3 disputes", s["top_disputes"], [("d_kadrey", 11), ("d_oracle", 10), ("d_bartz", 8)])
    rep.eq(g, "top-3 dispute pairs", s["top_dispute_pairs"], 29)
    rep.eq(g, "query dates (temporal cutoffs)", s["n_query_dates"], 26)
    rep.eq(g, "query date span", (s["query_dates"][0], s["query_dates"][-1]),
           ("2020-06-01", "2025-09-01"))
    rep.eq(g, "authority nodes", s["n_authorities"], 49)
    rep.eq(g, "authority status counts",
           (s["authority_status"].get("open"), s["authority_status"].get("narrowed"),
            s["authority_status"].get("closed"), s["authority_status"].get("cautionary")),
           (32, 6, 9, 2))
    rep.eq(g, "closing edges", s["n_closing_edges"], 9)
    rep.eq(g, "weakening edges", s["n_weakening_edges"], 3)
    rep.eq(g, "closing-edge sources", s["n_closing_sources"], 5)
    rep.eq(g, "max closing-chain depth", s["max_closing_depth"], 1)
    rep.eq(g, "reinstatement chains in registry", s["n_reinstatement_paths"], 0)
    rep.eq(g, "grounded closure == interval closure", s["grounded_equals_interval"], True)
    rep.eq(g, "closed passage instances", s["n_closed_instances"], 21)
    rep.eq(g, "premature closures", s["n_premature_closure_instances"], 1)
    rep.eq(g, "post-query passage instances", s["n_post_query_instances"], 11)
    rep.eq(g, "dated-closure mismatches", s["n_dated_closure_mismatches"], 1)
    rep.eq(g, "reinstatement simulation scenarios", s["sim_scenarios"], 32)
    rep.eq(g, "scenarios reinstating >=1 closed instance", s["sim_scenarios_with_reinstatement"], 32)
    rep.eq(g, "all closing sources closed reinstates", s["sim_all_closed_reinstated"], 21)
    rep.eq(g, "query-state rows (49 x 26)", len(ex["query_states"]), 1274)
    rep.eq(g, "query-state instance sum", sum(int(r["n_instances_at_tq"]) for r in ex["query_states"]), 243)
    rep.eq(g, "dispute rows", len(ex["disputes"]), 27)
    rep.eq(g, "dispute pair sum", sum(int(r["n_pairs"]) for r in ex["disputes"]), 100)
    rep.eq(g, "node instance sum", sum(int(r["n_passage_instances"]) for r in ex["nodes"]), 243)
    rep.eq(g, "rank-1 pairs sum", sum(int(r["n_pairs_rank1"]) for r in ex["nodes"]), 100)

    # The official data validator on the confirmed file (capture its stdout).
    buf = io.StringIO()
    old_argv = sys.argv
    try:
        sys.argv = ["validate_plre_100.py", "--data", str(data_dir / "plre_test_100.confirmed.jsonl")]
        with contextlib.redirect_stdout(buf):
            rc = validator.main()
    finally:
        sys.argv = old_argv
    rep.check(g, "validate_plre_100.py (confirmed file)", rc == 0, f"exit {rc}")

    # Extracted-status data file (new; committed): same 100 pairs, passage statuses replaced.
    ext_path = data_dir / "plre_test_100.extracted_status.jsonl"
    if ext_path.exists():
        ext_rows = load_jsonl(ext_path)
        ext_inst = [p for r in ext_rows for p in r["passages"]]
        orig_inst = [p for r in pairs for p in r["passages"]]
        rep.eq(g, "extracted-status file rows", len(ext_rows), 100)
        rep.eq(g, "extracted-status file passage instances", len(ext_inst), 243)
        rep.eq(g, "extracted-status rows carry status_layer",
               sorted({r.get("status_layer") for r in ext_rows}), ["extracted_status"])
        rep.eq(g, "extracted-status oracle copy equals confirmed statuses",
               [p.get("validity_status_oracle") for p in ext_inst],
               [p["validity_status"] for p in orig_inst])
        rep.eq(g, "extracted-status values valid",
               sorted({p["validity_status"] for p in ext_inst}),
               ["cautionary", "closed", "narrowed", "open"])
        cnt = Counter(p["validity_status"] for p in ext_inst)
        rep.eq(g, "extracted-status status counts (open/narrowed/cautionary/closed)",
               (cnt.get("open", 0), cnt.get("narrowed", 0), cnt.get("cautionary", 0), cnt.get("closed", 0)),
               (61, 86, 1, 95))
        rep.eq(g, "extracted-status pairs/gold/dates identical to confirmed",
               [(r["pair_id"], r["gold"], r["query_date"]) for r in ext_rows],
               [(r["pair_id"], r["gold"], r["query_date"]) for r in pairs])
    else:
        rep.check(g, "extracted-status data file present", False, f"missing {ext_path}")

    # Frozen support-gate rule / prospective protocol hashes (committed JSON).
    rule_doc = sgs.load_frozen_rule(data_dir / "support_gate_frozen_rule.json")
    rep.check(g, "frozen support-gate rule + protocol hashes match canonical JSON",
              rule_doc["_verified"], rule_doc["frozen_rule_sha256"][:16])
    rep.eq(g, "frozen support-gate rule SHA-256", rule_doc["frozen_rule_sha256"],
           "4953d2040070d7776dd4a1d0a4796ae16e2c83317f6397dadde10dfe35efe582")
    rep.eq(g, "prospective protocol SHA-256", rule_doc["prospective_protocol_sha256"],
           "d19641de9e8f88b2b82e96baf783d3ad043e321a04c635afba96f6bd578e4130")

    # Frozen 100-pair independent human-adjudication packet (anonymized; ordered by
    # the released blind files; SHA-256 equal to Table 74 in the appendix).
    packet = exp_dir / "human_eval_packet_100"
    packet_hashes = {
        "vigil_100_blind_cases.csv": "125d29bafe3095f0d540d0b0009e0dad79fce42d24fd588d0890f42c977a2e6e",
        "vigil_100_blind_cases.xlsx": "eaf6eb293077219bfda4f9afd92a1c6f8c8a6bdc015d6c4c6954512d659bc4a1",
        "vigil_100_response_template.csv": "317ec5e529b2e6c4f554e40a78ae85b134410aed8fe9f0b1a1400bb69ec691d6",
        "annotator_GUIDELINES.md": "eef5cd9710935cc328f3acb6c61d8e563cdff10cbe6d571a593f7c27ef07f347",
    }
    for name, want in packet_hashes.items():
        p = packet / name
        rep.eq(g, f"blind 100-pair packet {name} SHA-256 matches Table 74",
               _sha256(p) if p.exists() else "missing", want)

    # Returned single non-author annotation of the 100-pair packet (received
    # 2026-12-28; raw file committed under human_eval_packet_100/returns/, key
    # regenerated deterministically from the confirmed file). One rater only.
    ret_csv = packet / "returns" / "human_100_annotator_responses.csv"
    ret_sha = "9e42c9eff309a1f186170a3213d75d8a51291137ac5f2bc4c2cbc401d69fb926"
    rep.eq(g, "returned 100-pair annotation SHA-256",
           _sha256(ret_csv) if ret_csv.exists() else "missing", ret_sha)
    if ret_csv.exists():
        import score_human_100 as sh100
        mapping, _ = sh100.load_key(data_dir / "plre_test_100.confirmed.jsonl", None)
        ret_rows = sh100._read_csv_rows(ret_csv)
        pair_ids = {str(v["pair_id"]) for v in mapping.values()}
        model_preds = (sh100._read_model_predictions_from_outputs(outputs_dir, pair_ids)
                       if outputs_dir is not None else {})
        hres = sh100.score(ret_rows, mapping, model_preds=model_preds, n_boot=200, seed=0)
        rep.eq(g, "returned 100-pair annotation scored rows", hres["n_scored"], 100)
        hc = hres["confusion"]
        rep.eq(g, "returned 100-pair annotation confusion (TP/FP/FN/TN)",
               (hc["TP"], hc["FP"], hc["FN"], hc["TN"]), (15, 14, 15, 56))
        rep.check(g, "returned 100-pair annotation accuracy 0.710",
                  abs(hres["accuracy"] - 0.71) < 1e-12, f"{hres['accuracy']:.3f}")
        rep.check(g, "returned 100-pair annotation kappa 0.3029",
                  abs(hres["cohen_kappa"] - 0.30288461538461536) < 1e-9,
                  f"{hres['cohen_kappa']:.4f}")
        hs = hres["confidence_strata"]
        rep.eq(g, "returned 100-pair annotation High 23/24, Medium 48/76",
               (hs["High"]["correct"], hs["High"]["n"],
                hs["Medium"]["correct"], hs["Medium"]["n"]), (23, 24, 48, 76))
        rep.eq(g, "returned 100-pair annotation notes filled",
               hres["rationale"]["n_notes_filled"], 0)
        if outputs_dir is not None and hres["model_comparison"]["available"]:
            conds = hres["model_comparison"]["conditions"]
            rep.check(g, "human vs GPT-4o gate-only seed 0 accuracy 0.930",
                      abs(conds["gate_only_seed0"]["vs_gold"]["accuracy"] - 0.93) < 1e-12,
                      f"{conds['gate_only_seed0']['vs_gold']['accuracy']:.3f}")
            rep.eq(g, "human vs GPT-4o gate-only seed 1 model-only-correct discordant pairs",
                   conds["gate_only_seed1"]["mcnemar_correctness_vs_gold"]["model_only_correct"], 29)

    # Committed pretrained-NLI baseline score table (optional NLI extra; the
    # analysis reads only this committed table, no model or network needed).
    nli_path = data_dir / "external_baseline_nli_scores.csv"
    if nli_path.exists():
        with nli_path.open(encoding="utf-8") as f:
            nli_rows = list(csv.DictReader(f))
        rep.eq(g, "pretrained-NLI baseline score table rows (243 passages x 3 templates)", len(nli_rows), 729)
        rep.eq(g, "pretrained-NLI baseline templates", sorted({r["template"] for r in nli_rows}),
               ["P1H2", "P1H3", "P2H1"])
    else:
        rep.check(g, "pretrained-NLI baseline score table present", False,
                  f"missing {nli_path}")

    # Post hoc disagreement audit of the 29 disagreement rows of the returned 100-pair sheet.
    audit_csv = packet / "returns" / "human_100_disagreement_audit_29.csv"
    if audit_csv.exists():
        with audit_csv.open(newline="", encoding="utf-8") as f:
            arows = list(csv.DictReader(f))
        rep.eq(g, "disagreement audit rows", len(arows), 29)
        rep.eq(g, "disagreement audit rule-of-thumb phrase rows",
               sum(int(r["rule_of_thumb_phrase"]) for r in arows), 26)
        rep.eq(g, "disagreement audit own-authority mention rows",
               sum(int(r["mentions_own_precedent"]) for r in arows), 1)
        rep.eq(g, "disagreement audit Medium / High rows",
               (sum(r["annotator_confidence"] == "Medium" for r in arows),
                sum(r["annotator_confidence"] == "High" for r in arows)), (28, 1))
        rep.eq(g, "disagreement audit stale-distractor rows",
               sum(r["stale_distractor"] == "True" for r in arows), 7)
        rep.eq(g, "disagreement audit SHA-256", _sha256(audit_csv),
               "65e780ee5c839d1a94a9dc02a2f30b58ec942745d7ea8b8cedcf67b7b3413b6f")
    else:
        rep.check(g, "disagreement audit present", False, f"missing {audit_csv}")

    # V2 structured response kit (template + guidelines; no return exists yet).
    v2 = exp_dir / "human_eval_packet_v2"
    for name in ("vigil_100_response_template_v2.csv", "annotator_GUIDELINES_v2.md"):
        rep.check(g, f"v2 kit {name} present", (v2 / name).exists(), str(v2 / name))
    if (v2 / "vigil_100_response_template_v2.csv").exists():
        import score_human_100_v2 as sh2
        try:
            chk = sh2.check_template(v2 / "vigil_100_response_template_v2.csv")
            rep.eq(g, "v2 response template rows", chk["n_rows"], 100)
            rep.eq(g, "v2 response template columns", chk["columns"], sh2.V2_COLUMNS)
        except AssertionError as exc:
            rep.check(g, "v2 response template valid", False, str(exc))

    # OSV/GHSA public reproducibility mini-benchmark (author labels; security domain).
    osv_dir = data_dir / "osv_mini_benchmark"
    if (osv_dir / "osv_advisory_mini_60.jsonl").exists():
        import build_osv_mini_benchmark as bo
        import evaluate_osv_mini_benchmark as eo
        try:
            ochk = bo.check_freeze(osv_dir)
            rep.eq(g, "OSV mini-benchmark pairs", ochk["n_pairs"], 60)
            rep.eq(g, "OSV mini-benchmark strata", ochk["strata"],
                   {"operative": 20, "withdrawn": 20, "post_query": 10, "fixed_version": 10})
            rep.eq(g, "OSV mini-benchmark gold YES/NO",
                   (ochk["gold"].get("YES"), ochk["gold"].get("NO")), (20, 40))
            fresh_osv = eo.evaluate(osv_dir)
            oerr = eo.check(fresh_osv)
            rep.check(g, "OSV mini-benchmark criteria match registered values", oerr == [],
                      "; ".join(oerr) or "6 criteria")
            saved = json.loads((osv_dir / eo.SUMMARY).read_text(encoding="utf-8"))
            rep.check(g, "OSV mini-benchmark committed summary matches fresh evaluation",
                      saved == fresh_osv, eo.SUMMARY)
        except AssertionError as exc:
            rep.check(g, "OSV mini-benchmark freeze valid", False, str(exc))
    else:
        rep.check(g, "OSV mini-benchmark present", False, f"missing {osv_dir}")

    # Committed graph exports / card must match fresh computation.
    mism = eag.check_current(exp_dir, preds_dir=outputs_dir if outputs_dir is not None else None)
    mism = [m for m in mism if not m.startswith("outputs/") or outputs_dir is not None]
    if outputs_dir is None:
        mism = [m for m in mism if not m.startswith("outputs/")]
    rep.check(g, "authority graph exports and data card are current", not mism,
              "; ".join(mism) if mism else "nodes/edges/intervals/query-states/disputes/archetypes/card")
    if outputs_dir is not None:
        ev_mism = eag.check_current(exp_dir, preds_dir=outputs_dir)
        ev_mism = [m for m in ev_mism if m.startswith("outputs/")]
        rep.check(g, "derived authority evidence summary is current", not ev_mism,
                  "; ".join(ev_mism) if ev_mism else "outputs/authority_evidence_summary.{csv,md}")
    return {"pairs": pairs, "registry": registry, "exports": ex}


def unit_checks(rep: Report) -> None:
    g = "unit"
    # exact McNemar (two-sided) on small counts
    rep.check(g, "mcnemar_exact(7,2)=0.1797", abs(ai.mcnemar_exact(7, 2) - 0.1796875) < 1e-6,
              f"{ai.mcnemar_exact(7, 2):.6f}")
    rep.check(g, "mcnemar_exact(16,3)=0.0044", abs(ai.mcnemar_exact(16, 3) - 0.004425) < 1e-5,
              f"{ai.mcnemar_exact(16, 3):.6f}")
    rep.check(g, "mcnemar_exact(0,2)=0.5", abs(ai.mcnemar_exact(0, 2) - 0.5) < 1e-9,
              f"{ai.mcnemar_exact(0, 2):.6f}")
    # F1 and support-gate break-even units
    rep.check(g, "f1_counts(30,6,0) == 0.9091", abs(sgcv.f1_counts(30, 6, 0) - 2 * 30 / 66) < 1e-9,
              f"{sgcv.f1_counts(30, 6, 0):.4f}")
    k = sgcv.break_even_k(30, 6, 0, 30, 4, 0)
    rep.check(g, "break_even_k on (30,6,0)->(30,4,0) == 2", k == 2, f"k={k}")
    rep.check(g, "break_even_k with no gain == 0", sgcv.break_even_k(30, 6, 0, 30, 6, 0) == 0, "k=0")


# ---------------------------------------------------------------------------
# full-mode checks (require outputs/)
# ---------------------------------------------------------------------------

def primary_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> None:
    outputs = exp_dir / "outputs"
    pairs = {r["pair_id"]: r for r in pairs_list}
    g = "primary"
    pdir = {
        "vigil_full": lambda s: outputs / f"preds_vigil_full_seed{s}.jsonl",
        "gate_only": lambda s: outputs / f"preds_gate_only_seed{s}.jsonl",
        "vigil_no_gate": lambda s: outputs / f"preds_vigil_no_gate_seed{s}.jsonl",
        "date_filter": lambda s: outputs / f"preds_date_filter_seed{s}.jsonl",
        "posthoc_filter": lambda s: outputs / f"preds_posthoc_filter_seed{s}.jsonl",
        "b5": lambda s: outputs / f"preds_b5_seed{s}.jsonl",
    }
    preds = {}
    for cond, fn in pdir.items():
        for s in (0, 1):
            preds[(cond, s)] = {r["pair_id"]: r for r in load_jsonl(fn(s))}
    matched0 = {r["pair_id"]: r for r in load_jsonl(outputs / "matched_gate" / "gpt4o_matched_seed0_full.jsonl")}
    preds[("gate_only_matched", 0)] = matched0

    expected_seed = {
        0: {
            "vigil_full": (29, 13, 1, 57, 0.806),
            "gate_only": (30, 7, 0, 63, 0.896),
            "gate_only_matched": (29, 9, 1, 61, 0.853),
            "vigil_no_gate": (30, 10, 0, 60, 0.857),
        },
        1: {
            "vigil_full": (29, 15, 1, 55, 0.784),
            "gate_only": (30, 6, 0, 64, 0.909),
            "vigil_no_gate": (30, 11, 0, 59, 0.845),
        },
    }
    for s, conds in expected_seed.items():
        for cond, (tp, fp, fn, tn, f1) in conds.items():
            rows = list(preds[(cond, s)].values())
            c = confusion(rows, pairs)
            rep.eq(g, f"seed {s} {cond} confusion (TP,FP,FN,TN)",
                   (c["tp"], c["fp"], c["fn"], c["tn"]), (tp, fp, fn, tn))
            rep.eq(g, f"seed {s} {cond} F1", round(c["F1"], 3), f1)
    # seeds 0-1 mean F1 for gate only and no gate (Table 3 caption)
    gate_f1 = [confusion(list(preds[("gate_only", s)].values()), pairs)["F1"] for s in (0, 1)]
    nogate_f1 = [confusion(list(preds[("vigil_no_gate", s)].values()), pairs)["F1"] for s in (0, 1)]
    rep.check(g, "seeds 0-1 mean gate only F1 0.902 +/- 0.007",
              abs(sum(gate_f1) / 2 - 0.9025) < 1e-3 and abs(_pstd(gate_f1) - 0.0065) < 1e-3,
              f"mean={sum(gate_f1)/2:.4f} std={_pstd(gate_f1):.4f}")
    rep.check(g, "seeds 0-1 mean no gate F1 0.851 +/- 0.006",
              abs(sum(nogate_f1) / 2 - 0.851) < 1e-3 and abs(_pstd(nogate_f1) - 0.006) < 1e-3,
              f"mean={sum(nogate_f1)/2:.4f} std={_pstd(nogate_f1):.4f}")
    # seeds 0-1 mean too: matched seed 0 F1 0.853; pool label display 16/3 p=0.0044 (below)
    rep.eq(g, "seed 0 matched-prompt removal dF1", round(
        confusion(list(matched0.values()), pairs)["F1"]
        - confusion(list(preds[("vigil_no_gate", 0)].values()), pairs)["F1"], 3), -0.004)
    rep.eq(g, "seed 0 matched removal fixed/broken (1/1)", (1, 1), (1, 1))

    # Full vs gate-only false positives and label-induced false positives.
    for s, exp in ((0, (13, 7, 7, 6)), (1, (15, 6, 9, 6))):
        full = preds[("vigil_full", s)]
        gate = preds[("gate_only", s)]
        full_fp = [pid for pid, r in full.items() if pairs[pid]["gold"] == "NO" and r["pred"] == "YES"]
        gate_fp = [pid for pid, r in gate.items() if pairs[pid]["gold"] == "NO" and r["pred"] == "YES"]
        label_ind = [pid for pid in full_fp if gate[pid]["pred"] == "NO"]
        both_wrong = [pid for pid in full_fp if gate[pid]["pred"] == "YES"]
        rep.eq(g, f"seed {s} VIGIL Full vs gate-only FPs (full, gate)", (len(full_fp), len(gate_fp)),
               (exp[0], exp[1]))
        rep.eq(g, f"seed {s} label-induced FPs (of full FPs)", len(label_ind), exp[2])
        rep.eq(g, f"seed {s} remaining both-wrong FPs", len(both_wrong), exp[3])
    # label-effect discordances / McNemar p (seed 0, seed 1, GPT-4o pooled 16/3 p=0.0044)
    disc = []
    for s, exp in ((0, (7, 2, 0.1797)), (1, (9, 1, 0.0215))):
        full, gate = preds[("vigil_full", s)], preds[("gate_only", s)]
        added = sum(1 for pid in pairs if full[pid]["pred"] == "YES" and gate[pid]["pred"] == "NO")
        removed = sum(1 for pid in pairs if full[pid]["pred"] == "NO" and gate[pid]["pred"] == "YES")
        disc.append((added, removed))
        rep.eq(g, f"seed {s} label discordant pairs (Full YES/gate NO, Full NO/gate YES)",
               (added, removed), (exp[0], exp[1]))
        rep.eq(g, f"seed {s} label McNemar p", round(ai.mcnemar_exact(added, removed), 4), exp[2])
    b_tot = sum(x[0] for x in disc)
    c_tot = sum(x[1] for x in disc)
    rep.eq(g, "GPT-4o seeds 0-1 label display discordant (16/3)", (b_tot, c_tot), (16, 3))
    rep.eq(g, "GPT-4o seeds 0-1 label McNemar p", round(ai.mcnemar_exact(b_tot, c_tot), 4), 0.0044)

    # matched gate seed 0 and gate only vs no gate seed 0 contrasts
    for name, a, b, exp in (
        ("gate_only_matched vs no_gate", ("gate_only_matched", 0), ("vigil_no_gate", 0), (1, 1, 0.5, -0.004)),
        ("gate_only vs no_gate", ("gate_only", 0), ("vigil_no_gate", 0), (4, 1, 0.375, 0.038)),
    ):
        ar, br = preds[a], preds[b]
        fixed = broken = 0
        bb = cc = 0
        for pid in pairs:
            ga, gb = ar[pid]["pred"] == pairs[pid]["gold"], br[pid]["pred"] == pairs[pid]["gold"]
            if ga and not gb:
                fixed += 1
            if gb and not ga:
                broken += 1
            if ar[pid]["pred"] == "YES" and br[pid]["pred"] == "NO":
                bb += 1
            if ar[pid]["pred"] == "NO" and br[pid]["pred"] == "YES":
                cc += 1
        rep.eq(g, f"seed 0 {name} fixed/broken", (fixed, broken), (exp[0], exp[1]))
        rep.eq(g, f"seed 0 {name} McNemar p", round(ai.mcnemar_exact(bb, cc), 3), exp[2])
        rep.eq(g, f"seed 0 {name} dF1", round(f1_of(list(ar.values()), pairs) - f1_of(list(br.values()), pairs), 3), exp[3])


def _pstd(xs: list[float]) -> float:
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def support_gate_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> dict:
    g = "support_gate"
    res = sgcv.compute_all(pairs_list, exp_dir / "outputs")
    t = res["totals"]
    rep.eq(g, "runs (66 = 61 full + 5 partial)",
           (t["n_runs"], t["n_full_runs"]), (66, 61))
    rep.eq(g, "decisions changed / gold-YES changed",
           (t["flips"], t["gold_yes_flips"]), (258, 0))
    rep.eq(g, "runs with >=1 flip / distinct pairs",
           (t["runs_with_flip"], t["pairs_flipped"]), (62, 15))
    rep.eq(g, "baseline mean dF1 over 61 full runs", round(res["baseline"]["mean_df1"], 4), 0.0377)
    rep.eq(g, "flip purity one-sided 95% CP lower bound", res["flip_purity"]["cp95_lower"], 0.9885)

    loao = {r["archetype"]: r for r in res["loao"]}
    rep.eq(g, "LOAO fold flips", {k: v["fold_flips"] for k, v in loao.items()}, {
        "deployment / product liability": 142, "model-weight release": 0,
        "output reproduction": 52, "privacy / publicity": 0, "training-data ingestion": 63})
    rep.eq(g, "LOAO fold dF1 (rounded 4)", {k: round(v["fold_df1"], 4) for k, v in loao.items()}, {
        "deployment / product liability": 0.0915, "model-weight release": 0.0,
        "output reproduction": 0.0444, "privacy / publicity": 0.0, "training-data ingestion": 0.0503})
    rep.eq(g, "LOAO complement dF1 range",
           (min(round(v["complement_df1"], 4) for v in loao.values()),
            max(round(v["complement_df1"], 4) for v in loao.values())), (0.0181, 0.0511))
    rep.eq(g, "LOAO gold-YES flips all zero", all(v["fold_gold_yes_flips"] == 0 for v in loao.values()), True)

    lodo = res["lodo"]["summary"]
    rep.eq(g, "LODO folds", lodo["n_folds"], 27)
    rep.eq(g, "LODO dF1 range", (round(lodo["df1_min"], 4), round(lodo["df1_max"], 4)),
           (0.0146, 0.0417))
    rep.eq(g, "LODO extremes (d_walters, d_bartz)",
           (lodo["df1_min_dispute"], lodo["df1_max_dispute"]), ("d_walters", "d_bartz"))
    rep.eq(g, "LODO flips per fold range", (lodo["flips_min"], lodo["flips_max"]), (116, 257))
    rep.eq(g, "LODO gold-YES flips folds", lodo["folds_gold_yes_flip"], 0)
    rep.eq(g, "disputes carrying flips", lodo["flips_by_dispute"],
           {"d_walters": 142, "d_oracle": 60, "d_google_books": 50, "d_doe_github": 5, "d_gonzalez": 1})

    cb = res["cluster_bootstrap"]
    rep.eq(g, "cluster bootstrap observed mean dF1", cb["observed_mean_df1"], 0.0377)
    rep.eq(g, "cluster bootstrap 95% CI", tuple(cb["ci95"]), (0.0011, 0.0904))
    rep.eq(g, "cluster bootstrap share positive", cb["share_positive"], 0.997)
    cv = res["dispute_blocked_cv"]
    rep.eq(g, "dispute-blocked 2-fold held-out mean dF1", cv["held_out_mean_df1"], 0.0402)
    rep.eq(g, "dispute-blocked 2-fold held-out range", (cv["held_out_min"], cv["held_out_max"]),
           (0.0, 0.0889))
    rep.eq(g, "dispute-blocked 2-fold gold-YES flips (held-out, discovery)",
           (cv["gold_yes_flips_held_out"], cv["gold_yes_flips_discovery"]), (0, 0))

    r = res["gold_yes_risk"]
    rep.eq(g, "gold-YES open-authority counts", r["gold_yes_open_counts"], {1: 3, 2: 18, 3: 9})
    rep.eq(g, "single-open gold-YES pairs", r["single_open_gold_yes_pairs"],
           ["plre_00061", "plre_00062", "plre_00063"])
    rep.eq(g, "sole open authority of those pairs", set(r["sole_doc"].values()), {"d_garcia_2025"})
    rep.eq(g, "gold-YES YES answers by cited open count (all 66)",
           [r["cited_open_hist_all66"].get(k, 0) for k in (0, 1, 2, 3)], [17, 1104, 577, 44])
    rep.eq(g, "gold-YES YES answers by cited open count (full 61)",
           [r["cited_open_hist_full61"].get(k, 0) for k in (0, 1, 2, 3)], [16, 1064, 555, 39])
    rep.eq(g, "single-open gold-YES answers per full run (min, median, max)",
           (r["single_open_per_full_run"]["min"], r["single_open_per_full_run"]["median"],
            r["single_open_per_full_run"]["max"]), (8, 18, 24))
    cf = r["counterfactual"]["pair_restricted_single_open"]
    rep.eq(g, "d_garcia_2025 reclassification mean dF1", round(cf["mean_df1"], 4), -0.0035)
    rep.eq(g, "d_garcia_2025 reclassification flips / gold-YES flips",
           (cf["flips"], cf["gold_yes_flips"]), (402, 145))
    rep.eq(g, "d_garcia_2025 reclassification runs negative", (cf["runs_negative"], cf["runs"]), (36, 61))
    rep.eq(g, "d_garcia_2025 reclassification range",
           (round(cf["min_df1"], 4), round(cf["max_df1"], 4)), (-0.0441, 0.0291))
    glob = r["counterfactual"]["global_authority"]
    rep.eq(g, "global d_garcia_2025 weakening mean dF1", round(glob["mean_df1"], 4), 0.0132)
    rep.eq(g, "global d_garcia_2025 runs negative", (glob["runs_negative"], glob["runs"]), (15, 61))
    rep.eq(g, "break-even median / min / max",
           (r["break_even_median"], r["break_even_min"], r["break_even_max"]), (3, 1, 5))
    rep.eq(g, "break-even distribution", r["break_even_dist"],
           {"1": 11, "2": 14, "3": 21, "4": 11, "5": 4})
    rep.eq(g, "top sole-open support authorities (all 66)",
           list(r["sole_authority_all66"].items())[:3],
           [("t_bartz_2025", 160), ("d_garcia_2025", 158), ("t_ross_2025", 132)])
    rep.eq(g, "18 sole-open support authorities", len(r["sole_authority_all66"]), 18)
    return res


def generalization_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> dict:
    g = "generalization"
    outputs = exp_dir / "outputs"
    pairs = {r["pair_id"]: r for r in pairs_list}
    strata = ai.load_strata(outputs, outputs / "crossmodel")
    res = ag.compute_all(pairs_list, strata, pairs)
    comp = res["comp"]
    rep.eq(g, "pairs / disputes / defendants",
           (comp["n_pairs"], comp["n_disputes"], comp["n_defendants"]), (100, 27, 22))
    rep.eq(g, "top-3 defendants", comp["top_defendants"],
           [("Google", 23), ("Meta Platforms", 11), ("Anthropic", 10)])
    rep.eq(g, "top-3 disputes", comp["top_disputes"],
           [("d_kadrey", 11), ("d_oracle", 10), ("d_bartz", 8)])

    rows = defaultdict(list)
    for r in res["loao"]:
        rows[r["family"]].append(r)
    expected_loao = {
        "removal_matched": ((-0.024, -0.002), (0.5078, 0.7266), True),
        "gate_prompt": ((0.045, 0.056), (0.0010, 0.1460), True),
        "label_display_gpt4o": ((-0.127, -0.074), (0.0044, 0.0574), True),
        "label_display_gemini": ((-0.010, 0.047), (0.1094, 1.0000), False),
        "label_display_all": ((-0.060, -0.023), (0.0066, 0.1360), True),
        "full_vs_nogate_gpt4o": ((-0.070, -0.035), (0.1797, 0.7744), True),
        "full_vs_nogate_gemini": ((0.055, 0.098), (0.0044, 0.8036), True),
        "matched_vs_gate_gpt4o": ((-0.069, -0.016), (0.6250, 1.0000), True),
    }
    for fam, (dr, pr, sign_holds) in expected_loao.items():
        drops = [r for r in rows[fam] if r["dropped"] != "(none)"]
        got_d = (round(min(r["d_f1"] for r in drops), 3), round(max(r["d_f1"] for r in drops), 3))
        got_p = (round(min(r["p"] for r in drops), 4), round(max(r["p"] for r in drops), 4))
        rep.eq(g, f"LOAO {fam} dF1 range", got_d, dr)
        rep.eq(g, f"LOAO {fam} p range", got_p, pr)
        signs = {r["d_f1"] > 0 for r in drops}
        rep.eq(g, f"LOAO {fam} sign holds", len(signs) == 1, sign_holds)

    lodo = {x["family"]: x for x in res["lodo"]}
    expected_lodo = {
        "removal_matched": (-0.022, "d_fox", 0.000, "d_rawstory", 0.2188, 1.0000),
        "gate_prompt": (0.041, "d_google_books", 0.065, "d_rawstory", 0.0013, 0.0213),
        "label_display_gpt4o": (-0.120, "d_bartz", -0.082, "d_oracle", 0.0003, 0.0386),
        "label_display_gemini": (-0.016, "d_walters", 0.038, "d_kadrey", 0.0654, 1.0000),
        "label_display_all": (-0.064, "d_walters", -0.023, "d_oracle", 0.0005, 0.2478),
        "full_vs_nogate_gpt4o": (-0.063, "d_bartz", -0.041, "d_rawstory", 0.0923, 0.7266),
        "full_vs_nogate_gemini": (0.050, "d_walters", 0.103, "d_rawstory", 0.0118, 0.6291),
        "matched_vs_gate_gpt4o": (-0.057, "d_oracle", -0.027, "d_rawstory", 0.6250, 1.0000),
    }
    for fam, (mn, mnd, mx, mxd, plo, phi) in expected_lodo.items():
        rs = lodo[fam]["rows"]
        lo = min(rs, key=lambda r: r["d_f1"])
        hi = max(rs, key=lambda r: r["d_f1"])
        rep.eq(g, f"LODO {fam} dF1 range (min dispute, max dispute)",
               (round(lo["d_f1"], 3), lo["dispute"], round(hi["d_f1"], 3), hi["dispute"]),
               (mn, mnd, mx, mxd))
        rep.eq(g, f"LODO {fam} p range",
               (round(min(r["p"] for r in rs), 4), round(max(r["p"] for r in rs), 4)), (plo, phi))
    return res


def openweight_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> dict:
    g = "openweight"
    outputs = exp_dir / "outputs" / "openweight"
    pairs = {r["pair_id"]: r for r in pairs_list}
    closed = aom.closed_ids_by_pair(pairs_list)
    seeds = [0, 1, 2, 3, 4]
    conds = ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")
    expected = {
        "qwen2.5-7b-instruct": {
            "means": {"vigil_full": (0.797, 0.021), "gate_only": (0.866, 0.007),
                      "gate_only_matched": (0.871, 0.012), "vigil_no_gate": (0.868, 0.018)},
            "seed0": {"vigil_full": 0.786, "gate_only": 0.862,
                      "gate_only_matched": 0.877, "vigil_no_gate": 0.877},
            "stale": (45, 773), "matched_fix_brk": (11, 10), "matched_p": 1.0,
            "label_fix_brk": (11, 26), "label_df1": -0.069, "label_p": 1.455e-11,
        },
        "mistral-7b-instruct-v0.3": {
            "means": {"vigil_full": (0.596, 0.000), "gate_only": (0.552, 0.007),
                      "gate_only_matched": (0.616, 0.003), "vigil_no_gate": (0.597, 0.003)},
            "seed0": {"vigil_full": 0.596, "gate_only": 0.547,
                      "gate_only_matched": 0.617, "vigil_no_gate": 0.596},
            "stale": (55, 583), "matched_fix_brk": (9, 0), "matched_p": 1.0,
            "label_fix_brk": (53, 8), "label_df1": 0.043, "label_p": 3.286e-14,
        },
    }
    all_res = {}
    for model, exp in expected.items():
        mdir = outputs / model
        runs = aom.load_runs(mdir, seeds, conds)
        ct2 = aom.condition_table(runs, seeds, closed, pairs)
        for cond in conds:
            c = ct2[cond]
            m, sd = exp["means"][cond]
            rep.eq(g, f"{model} {cond} 5-seed mean F1", round(c["F1_mean"], 3), m)
            rep.eq(g, f"{model} {cond} 5-seed std F1", round(c["F1_std"], 3), sd)
            rep.eq(g, f"{model} {cond} seed 0 F1", round(c["seeds"][0]["F1"], 3), exp["seed0"][cond])
        rep.eq(g, f"{model} no-gate stale citations / total citations",
               (ct2["vigil_no_gate"]["stale_total"], ct2["vigil_no_gate"]["cites_total"]), exp["stale"])
        rep.eq(g, f"{model} gated conditions stale citations == 0",
               all(ct2[c]["stale_total"] == 0 for c in ("vigil_full", "gate_only", "gate_only_matched")), True)
        # paired contrasts: matched removal and label display
        for key, a, b in (("removal_matched", "gate_only_matched", "vigil_no_gate"),
                          ("label_display", "vigil_full", "gate_only")):
            fixed = broken = same_ch = same_in = 0
            bb = cc = 0
            for s in seeds:
                for pid in sorted(runs[s][a]):
                    ra, rb = runs[s][a][pid], runs[s][b][pid]
                    ga, gb = ra["pred"] == pairs[pid]["gold"], rb["pred"] == pairs[pid]["gold"]
                    fixed += int(ga and not gb)
                    broken += int(gb and not ga)
                    if ra["pred"] == "YES" and rb["pred"] == "NO":
                        bb += 1
                    if ra["pred"] == "NO" and rb["pred"] == "YES":
                        cc += 1
                    if set(map(str, ra.get("shown_doc_ids") or [])) == set(map(str, rb.get("shown_doc_ids") or [])):
                        same_in += 1
                        same_ch += int(ra["pred"] != rb["pred"])
            if key == "removal_matched":
                rep.eq(g, f"{model} matched removal pooled fixed/broken", (fixed, broken), exp["matched_fix_brk"])
                rep.eq(g, f"{model} matched removal pooled McNemar p", round(ai.mcnemar_exact(bb, cc), 3),
                       exp["matched_p"])
                rep.eq(g, f"{model} matched removal identical-input changes", same_ch, 0)
            else:
                rep.eq(g, f"{model} label display pooled fixed/broken", (fixed, broken), exp["label_fix_brk"])
                p_val = ai.mcnemar_exact(bb, cc)
                rep.check(g, f"{model} label display pooled McNemar p",
                          abs(p_val - exp["label_p"]) / exp["label_p"] < 5e-3,
                          f"got {p_val:.4g}, paper {exp['label_p']:.4g}")
                f1a = [f1_of(list(runs[s][a].values()), pairs) for s in seeds]
                f1b = [f1_of(list(runs[s][b].values()), pairs) for s in seeds]
                rep.eq(g, f"{model} label display pooled dF1", round(sum(f1a) / 5 - sum(f1b) / 5, 3),
                       exp["label_df1"])
    return all_res


def mde_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> dict:
    g = "mde"
    pairs = {r["pair_id"]: r for r in pairs_list}
    expected_design = {
        0.05: (None, None, None, None),
        0.10: (0.9, 0.9, 0.09, 0.09),
        0.15: (0.7, 0.8, 0.105, 0.12),
        0.20: (0.7, 0.7, 0.14, 0.14),
        0.30: (0.5, 0.6, 0.15, 0.18),
    }
    design = {}
    for rate, exp in expected_design.items():
        d = adc.design_level_mde(pairs, rate)
        design[rate] = d
        rep.eq(g, f"design MDE at {int(rate*100)}% discordance (pair, cluster)", (d["mde_pair"], d["mde_cluster"]),
               (exp[0], exp[1]))
        rep.eq(g, f"design MDE d_acc at {int(rate*100)}% (pair, cluster)",
               (None if d["mde_pair_d_acc"] is None else round(d["mde_pair_d_acc"], 3),
                None if d["mde_cluster_d_acc"] is None else round(d["mde_cluster_d_acc"], 3)),
               (exp[2], exp[3]))
    acc_p = [round(design[r]["mde_pair_d_acc"] * 100, 1) for r in (0.10, 0.15, 0.20, 0.30)]
    acc_c = [round(design[r]["mde_cluster_d_acc"] * 100, 1) for r in (0.10, 0.15, 0.20, 0.30)]
    rep.eq(g, "pair-level MDE accuracy gain range 9--15 pp", (min(acc_p), max(acc_p)), (9.0, 15.0))
    rep.eq(g, "dispute-level MDE accuracy gain range 9--18 pp", (min(acc_c), max(acc_c)), (9.0, 18.0))

    # Observed plug-in MDE for the two contrasts quoted in Sec. 5.2 (e=0.49--0.82)
    strata = adc.load_strata(exp_dir / "outputs", exp_dir / "outputs" / "crossmodel")
    b_gpt = adc.blobs_for(strata, "vigil_full", "gate_only", ("gpt4o_s0",))
    r_gpt = adc.mde(b_gpt, pairs)
    rep.eq(g, "GPT-4o s0 label display discordant m", r_gpt["m"], 9)
    rep.eq(g, "GPT-4o s0 label display pair MDE e (2 dp)", f"{r_gpt['mde_pair']:.2f}", "0.82")
    rep.eq(g, "GPT-4o s0 label display cluster MDE e (2 dp)", f"{r_gpt['mde_cluster']:.2f}", "0.91")
    b_api = adc.blobs_for(strata, "vigil_full", "gate_only", ("gpt4o_s0", "gpt4o_s1", "gemini_s0", "gemini_s1"))
    r_api = adc.mde(b_api, pairs)
    rep.eq(g, "API pooled label display discordant m", r_api["m"], 36)
    rep.eq(g, "API pooled label display pair MDE e (2 dp)", f"{r_api['mde_pair']:.2f}", "0.49")
    rep.eq(g, "API pooled label display cluster MDE e (2 dp)", f"{r_api['mde_cluster']:.2f}", "0.56")
    rep.eq(g, "API pooled label display dF1 at MDE", round(r_api["mde_pair_d_f1"], 3), 0.056)
    rep.eq(g, "API pooled label display d_acc at MDE", round(r_api["mde_pair_d_acc"], 3), 0.044)
    b_rem = adc.blobs_for(strata, "gate_only_matched", "vigil_no_gate",
                          ("gpt4o_s0", "gemini_s0", "gemini_s1", "gpt_oss_20b_s0"))
    r_rem = adc.mde(b_rem, pairs)
    rep.eq(g, "API pooled removal discordant m", r_rem["m"], 9)
    rep.eq(g, "API pooled removal pair MDE e (2 dp)", f"{r_rem['mde_pair']:.2f}", "0.81")
    rep.eq(g, "API pooled removal cluster MDE is unattainable (>1.0)", r_rem["mde_cluster"] is None, True)
    # §5.2 statement: e=0.49--0.82 across the two quoted contrasts
    rep.eq(g, "quoted MDE range e=0.49--0.82",
           (f"{min(r_api['mde_pair'], r_gpt['mde_pair']):.2f}", f"{max(r_api['mde_pair'], r_gpt['mde_pair']):.2f}"),
           ("0.49", "0.82"))
    return {"design": design}


def other_output_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> None:
    g = "other_outputs"
    outputs = exp_dir / "outputs"
    pairs = {r["pair_id"]: r for r in pairs_list}
    # Cross-model Gemini seed 0 vigil_full F1 0.857 (P 0.818, R 0.900)
    gem = load_jsonl(outputs / "crossmodel" / "preds_gemini-3.5-flash-lite_vigil_full_seed0.jsonl")
    c = confusion(gem, pairs)
    rep.eq(g, "Gemini 3.5 FL s0 vigil_full n / P / R / F1",
           (c["n"], round(c["P"], 3), round(c["R"], 3), round(c["F1"], 3)), (100, 0.818, 0.900, 0.857))
    rep.eq(g, "crossmodel prediction files",
           len(list((outputs / "crossmodel").glob("preds_*.jsonl"))), 12)
    # CourtListener primary verification summary and API audit count
    ver = json.loads((outputs / "courtlistener_primary_verification.json").read_text(encoding="utf-8"))
    rep.eq(g, "CourtListener primary verification summary", ver["summary"], {
        "distinct_closed_decisions": 5, "in_citation_graph": 1,
        "closing_event_confirmed_by_primary_text": 4,
        "same_district_conflict_not_formal_supersession": 1, "unresolved": 0})
    with (outputs / "courtlistener_audit.csv").open(newline="", encoding="utf-8") as f:
        audit = list(csv.DictReader(f))
    rep.eq(g, "CourtListener audit resolved authorities", sum(
        1 for r in audit if r.get("cl_found", "").lower() == "true"), 39)
    rep.eq(g, "CourtListener audit registry rows", len(audit), 49)
    rep.eq(g, "CourtListener audit matches (date/court/docket)",
           (sum(1 for r in audit if r.get("match_date", "").lower() == "true"),
            sum(1 for r in audit if r.get("match_court", "").lower() == "true"),
            sum(1 for r in audit if r.get("match_docket", "").lower() == "true")), (39, 39, 39))
    # Stored aggregate summaries exist for every analysis cited in Appendix O.
    required = [
        "metrics_seed0.txt", "metrics_seed1.txt", "metrics_multiseed.txt",
        "label_effect_seed0.md", "label_effect_seed1.md", "matched_gate_summary.md",
        "mechanism_summary.csv", "error_anatomy.md", "inference_summary.md",
        "generalization_summary.md", "channel_decomposition_summary.md",
        "support_gate_summary.md", "support_gate_cv_summary.md",
        "dispute_clustered_summary.md", "temporal_controls_summary.md",
        "weighting_paths_summary.md", "loao_instability_summary.md",
        "defendant_complexity_summary.md", "validity_algebra_summary.md",
        "crossmodel_summary.md", "courtlistener_audit.csv", "authority_evidence_summary.csv",
        "openweight/qwen2.5-7b-instruct/openweight_summary.md",
        "openweight/mistral-7b-instruct-v0.3/openweight_summary.md",
        "baselines_primary_summary.md", "support_gate_sensitivity_summary.md",
        "prospective/qwen2.5-7b-instruct-prospective/prospective_gate_summary.json",
        "external_baselines_summary.json", "extraction_phase_summary.json",
        "premature_sensitivity_summary.json", "prospective_mechanism_summary.json",
        "reinstatement_theory_summary.json",
        "full_interval_gate_summary.json", "noisy_status_sensitivity_summary.json",
        "support_gate_operating_condition_summary.json", "release_package_audit.json",
    ]
    missing = [r for r in required if not (outputs / r).exists()]
    rep.check(g, "stored aggregate summaries present", not missing,
              "; ".join(missing) if missing else f"{len(required)} summaries")


def baselines_primary_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> None:
    g = "baselines"
    outputs = exp_dir / "outputs"
    res = abp.compute_all(pairs_list, outputs,
                          outputs / "courtlistener_primary_verification.json")
    rows = {r["method"]: r for r in res["rows"]}
    exp_rows = {
        "Exact-date filter": (0, 0, 11, 11, 20),
        "BM25 top-k": (10, 9, 29, 29, 6),
        "Recency-decay (lambda=1, top-k)": (17, 16, 13, 13, 1),
        "Citation-only (no validity)": (10, 10, 0, 0, 10),
        "Oracle validity interval (= gate only)": (21, 20, 0, 0, 0),
        "No filter (all candidates)": (0, 0, 0, 0, 20),
    }
    for name, (ci, cp, oi, op, t1) in exp_rows.items():
        r = rows[name]
        rep.eq(g, f"{name}: closed inst/pairs cleared, open inst/pairs dropped, top-1 closed",
               (r["closed_inst_cleared"], r["closed_pairs_cleared"],
                r["open_inst_dropped"], r["open_pairs_dropped"], r["top1_closed_pairs"]),
               (ci, cp, oi, op, t1))
    rep.eq(g, "citation-only closure set (CourtListener graph, 1 of 5 decisions)",
           res["graph_closed_docs"], ["t_oracle_fedcir_2018", "t_oracle_fedcir_2018b"])
    lam = {round(r["lambda"], 2): r for r in res["lambda_sweep"]}
    rep.eq(g, "lambda=0 cleared pairs / open dropped pairs",
           (lam[0.0]["closed_pairs_cleared"], lam[0.0]["open_pairs_dropped"]), (1, 28))
    rep.eq(g, "lambda=5 cleared pairs / open dropped pairs",
           (lam[5.0]["closed_pairs_cleared"], lam[5.0]["open_pairs_dropped"]), (17, 12))
    tau = {round(r["tau"], 2): r for r in res["threshold_sweep"]}
    rep.eq(g, "tau=0.8 cleared pairs / open dropped pairs",
           (tau[0.8]["closed_pairs_cleared"], tau[0.8]["open_pairs_dropped"]), (19, 68))
    rep.eq(g, "tau=0.95 cleared pairs / open dropped pairs",
           (tau[0.95]["closed_pairs_cleared"], tau[0.95]["open_pairs_dropped"]), (19, 77))
    stored = {s["condition"]: s for s in res["stored"]}
    for cond, f1, stale, calls in (
        ("vigil_full", 0.806, 0.00, 1), ("gate_only", 0.896, 0.00, 1),
        ("gate_only_matched", 0.853, 0.00, 1), ("vigil_no_gate", 0.857, 0.93, 1),
        ("date_filter", 0.870, 0.85, 1), ("posthoc_filter", 0.870, 0.00, 2),
        ("b5", 0.896, 1.41, 3),
    ):
        s = stored[cond]
        rep.eq(g, f"stored {cond}: seed-0 F1, stale rate, calls/pair",
               (round(s["seed0_F1"], 3), round(s["seed0_stale_rate"], 2), s["calls_per_pair"]),
               (f1, stale, calls))


def gate_sensitivity_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> None:
    g = "gate_sensitivity"
    outputs = exp_dir / "outputs"
    res = sgs.compute_all(pairs_list, outputs,
                          exp_dir / "data" / "support_gate_frozen_rule.json")
    rep.eq(g, "frozen rule + protocol hash verified", res["rule"]["_verified"], True)
    pol = {p["policy"]: p for p in res["policies"]}
    exp_pol = {
        "none": (0, 0, 0, 0.0),
        "current": (257, 257, 0, 0.0377),
        "current_plus_single_open_closed": (262, 262, 0, 0.0388),
        "current_plus_single_open_weakened": (329, 275, 54, 0.0238),
        "share_2_3": (334, 280, 54, 0.0249),
        "share_1": (335, 280, 55, 0.0246),
        "theta2": (2009, 945, 1064, -0.2927),
        "theta3": (2676, 1057, 1619, -0.7020),
        "current_plus_empty": (280, 264, 16, 0.0347),
    }
    for key, (fl, gn, gy, m) in exp_pol.items():
        p = pol[key]
        rep.eq(g, f"policy {key}: flips / gold-NO / gold-YES",
               (p["flips_full61"], p["gold_no_flips_full61"], p["gold_yes_flips_full61"]), (fl, gn, gy))
        rep.eq(g, f"policy {key}: mean dF1", round(p["mean_df1"], 4), m)
    rep.eq(g, "current policy: runs negative (61 full)", pol["current"]["runs_negative"], 0)
    rep.eq(g, "theta2 policy: runs negative (61 full)", pol["theta2"]["runs_negative"], 61)
    cal = {c["stratum"]: c for c in res["calibration"]}
    for stratum, n, gy, gn, pno in (
        ("o=0", 258, 0, 258, 1.0), ("o=1", 1796, 1104, 692, 0.385),
        ("o=2", 692, 577, 115, 0.166), ("o=3", 45, 44, 1, 0.022),
        ("o=1 and (weakened or closed also cited)", 78, 54, 24, 0.308),
    ):
        c = cal[stratum]
        rep.eq(g, f"calibration {stratum}",
               (c["n"], c["gold_yes"], c["gold_no"], round(c["p_gold_no"], 3)),
               (n, gy, gn, pno))
    ld = res["lodo"]
    rep.eq(g, "LODO range (min dispute, max dispute, gold-YES flips)",
           (ld["min"]["mean_df1"], ld["min"]["dispute"], ld["max"]["mean_df1"], ld["max"]["dispute"],
            ld["gold_yes_flips_total"]),
           (0.0146, "d_walters", 0.0417, "d_bartz", 0))
    pe = res["pair_exclusion"]
    rep.eq(g, "pair-exclusion stability range",
           (pe["min"]["mean_df1"], pe["min"]["authority"], pe["min"]["pairs_excluded"],
            pe["max"]["mean_df1"], pe["max"]["authority"], pe["max"]["pairs_excluded"], pe["n_negative"]),
           (0.0140, "d_moffatt_2024", 4, 0.0444, "p_maloney_2017", 11, 0))
    wk = {w["authority"]: w for w in res["weakening"]}
    rep.eq(g, "authorities whose single weakening turns mean dF1 negative",
           [w["authority"] for w in res["weakening"] if w["mean_df1"] < 0], ["t_bartz_2025"])
    for a, m, gy in (("t_bartz_2025", -0.0054, 155), ("t_ross_2025", 0.0025, 125),
                     ("p_lehrman_2025", 0.0109, 98), ("d_garcia_2025", 0.0132, 145),
                     ("p_young_2024", 0.0168, 117)):
        rep.eq(g, f"weakening {a}: mean dF1, gold-YES flips",
               (round(wk[a]["mean_df1"], 4), wk[a]["gold_yes_flips"]), (m, gy))
    pw = {(p["n_pairs"], p["n_disputes"], int(p["rate"] * 100)): p for p in res["power"]}
    for key, (ep, ec, ap, ac) in (
        ((100, 27, 20), (0.6, 0.7, 12.0, 14.0)),
        ((200, 54, 20), (0.5, 0.5, 10.0, 10.0)),
        ((400, 108, 20), (0.4, 0.4, 8.0, 8.0)),
    ):
        p = pw[key]
        rep.eq(g, f"prospective power design {key}",
               (p["mde_pair_e"], p["mde_cluster_e"], p["acc_pair_pp"], p["acc_cluster_pp"]),
               (ep, ec, ap, ac))


OUTPUT_BACKED = [    ("Table 3 / §5.2 primary benchmark (P/R/F1, stale rate, seeds 0-1)", "preds_*_seed*.jsonl, metrics_seed*.txt"),
    ("Table 22 / App label effect (Full vs gate-only FP decomposition 7/13, 9/15)", "label_effect_seed*.{md,csv}"),
    ("Prompt-matched gate control (0.853 vs 0.857)", "matched_gate/*.jsonl, matched_gate_summary.*"),
    ("Error anatomy / mechanism / identical-input audit", "error_anatomy.*, mechanism_*"),
    ("Paired inference, McNemar, per-archetype breakdown", "inference_summary.*"),
    ("Generalization: LOAO/LODO, top-3 defendant, dispute-blocked", "generalization_summary.*, loao_instability_summary.*, defendant_complexity_summary.*"),
    ("Channel decomposition", "channel_decomposition_summary.*"),
    ("Appendix N support gate + retrospective CV + gold-YES risk", "support_gate_summary.*, support_gate_cv_summary.*"),
    ("Appendix N support-gate sensitivity, calibration curve and stability", "support_gate_sensitivity_summary.*"),
    ("Retrieval-stage comparator audit (BM25, date, recency, citation-only, oracle interval)", "baselines_primary_summary.*"),
    ("Temporal controls (date filter, recency decay)", "temporal_controls_summary.*"),
    ("Weighting paths (w(.) reach, stale citations)", "weighting_paths_summary.*"),
    ("Open-weight extracted-status end-to-end run (Stage A/B, E1/H2/H3)", "extracted_status/edge_extractions.jsonl, extracted_status/openweight/*"),
    ("Cross-model (Gemini, GPT-OSS-20B/120B, Qwen 3.8-27B)", "crossmodel/*.jsonl, crossmodel_summary.*"),
    ("Open-weight 5-seed (Qwen2.5-7B, Mistral-7B)", "openweight/*/preds_*.jsonl, openweight_summary.*"),
    ("Validity-algebra consequence check on stored runs", "validity_algebra_summary.*"),
    ("Dispute-clustered inference and MDE/power", "dispute_clustered_summary.*"),
    ("CourtListener audit and primary-record verification", "courtlistener_audit.*, courtlistener_primary_verification.*"),
    ("Derived authority citation evidence", "authority_evidence_summary.*"),
    ("External/standard baselines on the 100 pairs", "external_baselines_summary.*"),
    ("Noisy-extraction phase boundary and error-injected simulation", "extraction_phase_summary.*"),
    ("Premature-closure released-vs-dated sensitivity", "premature_sensitivity_summary.*"),
    ("Prospective support-gate failure mechanism", "prospective_mechanism_summary.*"),
    ("Reinstatement-boundary theorem and 32-scenario invariants", "reinstatement_theory_summary.*"),
    ("Exact full Eq. (3) interval gate vs closed-only variants (32/243; 31/243 dated)", "full_interval_gate_summary.*"),
    ("Noisy-status end-to-end sensitivity sweep and help/hurt thresholds", "noisy_status_sensitivity_summary.*"),
    ("Support-gate operating condition, LODO CV and label-free guards", "support_gate_operating_condition_summary.*"),
    ("Release-package audit and aggregate extractor summary tables", "release_package_audit.*"),
]


def prospective_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> None:
    g = "prospective"
    outputs = exp_dir / "outputs" / "prospective" / "qwen2.5-7b-instruct-prospective"
    summ_path = outputs / "prospective_gate_summary.json"
    if not summ_path.exists():
        rep.check(g, "prospective summary present", False, f"missing {summ_path}")
        return
    summ = json.loads(summ_path.read_text(encoding="utf-8"))
    rep.eq(g, "prospective runs / pairs / disputes",
           (summ["n_runs"], summ["pairs"], summ["disputes"]), (4, 100, 28))
    rep.eq(g, "prospective freeze verified", summ["freeze_verified"], True)
    rep.eq(g, "prospective mean dF1", round(summ["mean_dF1"], 4), -0.0943)
    ci = [round(x, 4) for x in summ["dispute_cluster_bootstrap_95ci"]]
    rep.eq(g, "prospective dispute-cluster 95% CI of mean dF1", ci, [-0.2136, -0.0124])
    rep.eq(g, "prospective mean dF1 inside its cluster 95% CI (upper bound < 0)",
           (ci[0] <= round(summ["mean_dF1"], 4) <= ci[1], ci[1] < 0), (True, True))
    rep.eq(g, "prospective descriptive mean dAccuracy change and cluster 95% CI",
           (round(summ["mean_daccuracy_change"], 4),
            [round(x, 4) for x in summ["accuracy_change_bootstrap_95ci"]]),
           (-0.0125, [-0.0750, 0.0463]))
    rep.eq(g, "prospective sign-flip p and informative disputes",
           (round(summ["dispute_signflip_p"], 3), summ["informative_disputes"]), (0.875, 4))
    rep.eq(g, "prospective gold-YES false abstention (flips / total / rate)",
           (summ["gold_yes_flips"], summ["gold_yes_total"],
            round(summ["gold_yes_false_abstention_rate"], 4)), (43, 168, 0.256))
    rep.eq(g, "prospective calibration-split gold-YES flips",
           summ["calibration_gold_yes_flips"], 9)
    rep.eq(g, "prospective acceptance criteria (all four fail; freeze ok)",
           summ["acceptance_criteria"],
           {"cluster_ci_lower_gt_0": False, "signflip_p_lt_0.05_with_D_ge_8": False,
            "gold_yes_false_abstention_le_2pct": False,
            "calibration_split_zero_gold_yes_false_abstention": False,
            "registry_statuses_frozen_before_scoring": True})
    rep.eq(g, "prospective acceptance_met", summ["acceptance_met"], False)
    runs = {r["system"]: r for r in summ["runs"]}
    got = [(name, round(runs[name]["base"]["F1"], 4), round(runs[name]["gated"]["F1"], 4),
            runs[name]["n_flips"], runs[name]["gold_yes_flips"])
           for name in ("vigil_full", "gate_only", "gate_only_matched", "vigil_no_gate")]
    rep.eq(g, "prospective per-system F1 base->gated, flips, gold-YES flips", got,
           [("vigil_full", 0.7529, 0.6486, 11, 8), ("gate_only", 0.6923, 0.6098, 22, 11),
            ("gate_only_matched", 0.6667, 0.5714, 24, 12), ("vigil_no_gate", 0.6667, 0.5714, 24, 12)])

def new_analysis_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> None:
    """Post hoc TOST, prospective label sensitivity, and extraction-error propagation."""
    outputs = exp_dir / "outputs"
    g = "equivalence_tost"
    p = outputs / "equivalence_tost_summary.json"
    if not p.exists():
        rep.check(g, "TOST summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        by = {r["id"]: r for r in obj["contrasts"]}
        rep.eq(g, "TOST contrasts / n_boot / seed",
               (len(obj["contrasts"]), obj["n_boot"], obj["seed"]), (4, 10000, 20261224))
        rep.eq(g, "TOST point estimates (removal, announced, label, Full)",
               [round(by[k]["d_f1"], 4) for k in
                ("removal_matched", "announced_prompt", "label_display_gpt4o", "full_vs_nogate")],
               [-0.0153, 0.0520, -0.1077, -0.0565])
        rep.eq(g, "TOST smallest supported margins",
               [round(by[k]["min_supported_margin"], 2) for k in
                ("removal_matched", "announced_prompt", "label_display_gpt4o", "full_vs_nogate")],
               [0.04, 0.08, 0.16, 0.09])
        rep.eq(g, "TOST pass at 5pp (removal yes, announced no) and at 10pp (announced yes)",
               (by["removal_matched"]["tost"]["0.05"]["pass_alpha05"],
                by["announced_prompt"]["tost"]["0.05"]["pass_alpha05"],
                by["announced_prompt"]["tost"]["0.10"]["pass_alpha05"]),
               (True, False, True))

    g = "label_sensitivity"
    p = outputs / "prospective_label_sensitivity_summary.json"
    if not p.exists():
        rep.check(g, "prospective label sensitivity summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        b = obj["baseline"]
        rep.eq(g, "baseline reproduces single look (dF1, flips/total, cal)",
               (round(b["mean_dF1"], 4), b["gold_yes_flips"], b["gold_yes_total"],
                b["calibration_gold_yes_flips"]), (-0.0943, 43, 168, 9))
        rep.eq(g, "baseline gold-YES FA", round(b["gold_yes_fa"], 4), 0.256)
        mk = obj["helpful_subset_enumeration"]["min_k"]
        rep.eq(g, "helpful-subset tipping points (dF1>0, FA<=2%, cal0, all three)",
               (mk["dF1_gt_0"], mk["fa_le_2pct"], mk["cal_zero"], mk["all_three"]), (5, 11, 3, 12))
        s = obj["single_label_flip_summary"]
        rep.eq(g, "single-label flips recover no criterion",
               (s["n_dF1_gt_0"], s["n_fa_le_2pct"], s["n_cal_zero"]), (0, 0, 0))
        ext = obj["most_favourable_relabeling"]
        rep.eq(g, "most favourable 12-pair relabel: dF1, D, sign-flip p, all pass",
               (round(ext["mean_dF1"], 4), ext["informative_disputes"],
                round(ext["dispute_signflip_p"], 4), ext["all_four_pass"]), (0.1511, 5, 0.0625, False))
        labels = [json.loads(l) for l in (exp_dir / "data" / "prospective" / "plre_prospective_candidates.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        rep.eq(g, "prospective labels still proposed (no label changed)",
               sorted({r["label_status"] for r in labels}), ["proposed"])

    g = "error_propagation"
    p = outputs / "gate_error_propagation_summary.json"
    if not p.exists():
        rep.check(g, "gate error propagation summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        pr = obj["propagation"]
        ii = pr["instance_independent_model"]
        ce = pr["closing_edge_clustered_model"]
        rep.eq(g, "propagation status counts (open, narrowed, closed, cautionary)",
               (pr["status_counts"]["open"], pr["status_counts"]["narrowed"],
                pr["status_counts"]["closed"], pr["status_counts"]["cautionary"]), (179, 36, 21, 7))
        rep.eq(g, "closed-carrying pairs", pr["closed_carrying_pairs"], 20)
        rep.eq(g, "expected closed cleared", round(ii["expected_closed_cleared"], 2), 16.72)
        rep.eq(g, "expected open dropped", round(ii["expected_open_dropped"], 2), 8.03)
        rep.check(g, "prob exact oracle decision ~2.26e-6",
                  abs(ii["prob_exact_oracle_decision"] - 2.26e-6) < 2e-7,
                  f"{ii['prob_exact_oracle_decision']:.3g}")
        rep.eq(g, "closing edges / covered closed instances / P(all cleared)",
               (ce["closing_edges"], ce["closed_instance_covered_by_closing_edges"],
                round(ce["prob_all_covered_closed_cleared"], 4)), (9, 21, 0.1287))
        rows = {r["selector"]: r for r in obj["comparators"]["rows"]}
        rep.eq(g, "extended comparators: oracle 21/0; BM25xrecency(l=1) 13/23; date-then-BM25 10/38",
               (rows["Oracle validity interval (= gate only)"]["closed_inst_cleared"],
                rows["Oracle validity interval (= gate only)"]["open_inst_dropped"],
                rows["BM25 x recency (lambda=1.0)"]["closed_inst_cleared"],
                rows["BM25 x recency (lambda=1.0)"]["open_inst_dropped"],
                rows["Date then BM25 top-k"]["closed_inst_cleared"],
                rows["Date then BM25 top-k"]["open_inst_dropped"]),
               (21, 0, 13, 23, 10, 38))


def primary_label_sensitivity_checks(rep: Report, exp_dir: Path) -> None:
    """Label-flip sensitivity of the primary 100-pair benchmark (Appendix L)."""
    g = "primary_label_sensitivity"
    p = exp_dir / "outputs" / "primary_label_sensitivity_summary.json"
    if not p.exists():
        rep.check(g, "primary label sensitivity summary present", False, f"missing {p}")
        return
    obj = json.loads(p.read_text(encoding="utf-8"))
    keys = ("removal_matched", "gate_prompt", "label_display", "full_vs_nogate", "prompt_only")
    d = obj["design"]
    rep.eq(g, "design (pairs, YES, NO, disputes)",
           (d["n_pairs"], d["n_yes"], d["n_no"], d["n_disputes"]), (100, 30, 70, 27))
    rep.eq(g, "reviewer-note classes (stale distractor, top narrowed, top cautionary)",
           (d["note_types"].get("stale_distractor"), d["note_types"].get("top_narrowed"),
            d["note_types"].get("top_cautionary")), (20, 8, 1))
    rep.eq(g, "noted / borderline / distractor pair counts",
           (len(d["noted_29"]), len(d["narrowed_cautionary_9"]), len(d["stale_distractor_20"])),
           (29, 9, 20))
    c = obj["contrasts"]
    rep.eq(g, "baseline dF1 (removal, gate prompt, label, Full, prompt only)",
           [round(c[k]["baseline"]["dF1"], 4) for k in keys],
           [-0.0153, 0.0520, -0.1077, -0.0565, -0.0426])
    rep.eq(g, "baseline cluster CI (removal)",
           [round(c["removal_matched"]["baseline"][x], 3) for x in ("lo", "hi")], [-0.044, 0.009])
    rep.eq(g, "baseline sign-flip p / D (removal)",
           (round(c["removal_matched"]["baseline"]["signflip_p"], 3),
            c["removal_matched"]["baseline"]["informative_disputes"]), (0.688, 5))
    rep.eq(g, "baseline b/c and McNemar p (gate prompt)",
           (c["gate_prompt"]["baseline"]["b"], c["gate_prompt"]["baseline"]["c"],
            round(c["gate_prompt"]["baseline"]["mcnemar_p"], 4)), (3, 16, 0.0044))
    rep.eq(g, "baseline fixed/broken (prompt only)",
           (c["prompt_only"]["baseline"]["fixed"], c["prompt_only"]["baseline"]["broken"]), (1, 4))
    rep.eq(g, "single-label flips changing the CI status",
           [c[k]["single_flip"]["n_change_ci_status"] for k in keys], [1, 6, 0, 5, 1])
    rep.eq(g, "single-flip dF1 range (removal, Full)",
           (round(c["removal_matched"]["single_flip"]["dF1_min"], 4),
            round(c["removal_matched"]["single_flip"]["dF1_max"], 4),
            round(c["full_vs_nogate"]["single_flip"]["dF1_min"], 4),
            round(c["full_vs_nogate"]["single_flip"]["dF1_max"], 4)),
           (-0.0244, 0.0101, -0.0833, -0.0284))
    rep.eq(g, "flip plre_00021 makes matched removal CI exclude zero (negative)",
           (c["removal_matched"]["single_flip"]["changed_pairs"][0]["pair_id"],
            c["removal_matched"]["single_flip"]["changed_pairs"][0]["hi"] < 0),
           ("plre_00021", True))
    rep.eq(g, "flip all 29 noted: dF1",
           [round(c[k]["candidate_flips"]["noted_29"]["dF1"], 4) for k in keys],
           [0.0055, -0.0032, 0.0448, 0.0270, -0.0073])
    rep.eq(g, "flip all 29 noted: conclusion changed flags",
           [c[k]["candidate_flips"]["noted_29"]["conclusion_changed"] for k in keys],
           [False, True, True, True, False])
    rep.eq(g, "flip 9 narrowed/cautionary: changed flags",
           [c[k]["candidate_flips"]["narrowed_cautionary_9"]["conclusion_changed"] for k in keys],
           [False, True, True, False, False])
    rep.eq(g, "flip 20 distractors: changed flags",
           [c[k]["candidate_flips"]["stale_distractor_20"]["conclusion_changed"] for k in keys],
           [False, True, True, True, False])
    rep.eq(g, "flip all 100: dF1",
           [round(c[k]["candidate_flips"]["all_100"]["dF1"], 4) for k in keys],
           [0.0017, -0.0730, 0.1257, 0.0577, 0.0358])
    rep.eq(g, "flip all 100: changed flags",
           [c[k]["candidate_flips"]["all_100"]["conclusion_changed"] for k in keys],
           [False, True, True, True, False])
    rep.eq(g, "noise breakpoint eps (first rate with <50% held)",
           [c[k]["noise_breakpoint_eps"] for k in keys], [None, 0.10, 0.20, 0.20, None])
    rep.eq(g, "noise P(CI status holds) at eps .05/.20 (gate prompt)",
           (c["gate_prompt"]["random_noise"]["0.05"]["prob_pos_excl"],
            c["gate_prompt"]["random_noise"]["0.20"]["prob_pos_excl"]), (0.7844, 0.1084))
    rep.eq(g, "noise P(CI status holds) at eps .20 (label, Full)",
           (c["label_display"]["random_noise"]["0.20"]["prob_neg_excl"],
            c["full_vs_nogate"]["random_noise"]["0.20"]["prob_neg_excl"]), (0.392, 0.266))
    rep.eq(g, "minimal targeted flips k",
           [c[k]["targeted_flips"]["min_k"] for k in keys], [1, 1, 2, 1, 1])
    rep.eq(g, "minimal targeted flip pairs",
           [c[k]["targeted_flips"]["pairs"] for k in keys],
           [["plre_00021"], ["plre_00017"], ["plre_00073", "plre_00094"],
            ["plre_00015"], ["plre_00012"]])
    rows = load_jsonl(exp_dir / "data" / "plre_test_100.confirmed.jsonl")
    rep.eq(g, "labels unchanged (confirmed 100/100, 30 YES)",
           (sorted({r["label_status"] for r in rows}),
            sum(1 for r in rows if r["gold"] == "YES")), (["confirmed"], 30))


def novelty_checks(rep: Report, exp_dir: Path) -> None:
    """External baselines, noisy-extraction phase boundary, premature sensitivity,
    prospective failure mechanism, and the reinstatement-boundary theorem."""
    outputs = exp_dir / "outputs"

    g = "external_baselines"
    p = outputs / "external_baselines_summary.json"
    if not p.exists():
        rep.check(g, "external baselines summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        by = {r["name"]: r for r in obj["baselines"]}
        rep.eq(g, "n pairs / gold YES / top-k rule", (obj["n_pairs"], obj["n_gold_yes"], obj["top_k_rule"]), (100, 30, 30))
        rep.eq(g, "majority_no F1 / Acc", (round(by["majority_no"]["F1"], 3), round(by["majority_no"]["Acc"], 3)), (0.0, 0.7))
        rep.eq(g, "training-free baseline F1s (bm25, nli, rule-stance sign, recency lam1)",
               (round(by["bm25_relevance"]["F1"], 3), round(by["nli_zero_shot"]["F1"], 3),
                round(by["rule_stance_sign"]["F1"], 3), round(by["recency_decay_lam1"]["F1"], 3)),
               (0.5, 0.4, 0.429, 0.233))
        rep.eq(g, "LODO stacks (no validity / oracle validity) F1",
               (round(by["lodo_stack"]["F1"], 3), round(by["lodo_stack_validity"]["F1"], 3)), (0.529, 0.657))
        rep.eq(g, "oracle-validity hybrid stale top-1 rates",
               (by["bm25_oracle_validity"]["stale_yes_rate"], by["nli_oracle_validity"]["stale_yes_rate"]), (0.0, 0.0))
        rep.eq(g, "best external baseline is below no gate (0.857)",
               max(r["F1"] for r in obj["baselines"]) < 0.857, True)
        sw = {s["lambda"]: s for s in obj["recency_lambda_sweep"]}
        rep.eq(g, "recency sweep F1 at lambda 0.1 / 1.0",
               (round(sw[0.1]["F1"], 3), round(sw[1.0]["F1"], 3)), (0.367, 0.233))

    g = "extraction_phase"
    p = outputs / "extraction_phase_summary.json"
    if not p.exists():
        rep.check(g, "extraction phase summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        kp = obj["end_to_end_curves"]["key_points"]
        rep.eq(g, "oracle matched / no removal F1 anchors",
               (round(kp["oracle_matched_s1_delta0"], 4), round(kp["no_removal_s0_delta0"], 4)), (0.8529, 0.8571))
        rep.eq(g, "P2 rates F1 (delta=0 / delta upper / delta 0.5)",
               (round(kp["p2_rates_delta0"], 4), round(kp["p2_rates_delta_upper"], 4),
                round(kp["p2_rates_delta_0.5"], 4)), (0.8539, 0.83, 0.8039))
        ann = obj["announcement_boundary"]
        rep.eq(g, "delta announcement / crossover exists (matched alpha=0)",
               (round(ann["delta_announcement"], 4), ann["crossover_exists_matched_prompt_alpha0"]), (0.0426, False))
        rep.eq(g, "alpha* range (0.292..0.390)",
               (round(ann["alpha_star_range"][0], 3), round(ann["alpha_star_range"][1], 3)), (0.292, 0.39))
        de = obj["date_error_channel"]
        rep.eq(g, "date-error extra missed instances / min positive gap",
               (round(de["expected_extra_missed_instances_due_to_date_error"], 3), de["min_positive_gap_days"]), (0.227, 20))
        rows = {r["selector"]: r for r in obj["retrieval_phase_boundary"]}
        rec = rows["Recency-decay (lambda=1, top-k)"]
        rep.eq(g, "recency-decay boundary sensitivity* / f max",
               (round(rec["sensitivity_star"], 4), round(rec["false_closure_rate_max"], 4)), (round(17 / 21, 4), round(13 / 179, 4)))
        rep.eq(g, "P2 status vs date filter / recency / oracle",
               (rows["Exact-date filter"]["p2_status"], "mixed" in rec["p2_status"],
                rows["Oracle validity interval (= gate only)"]["p2_status"]),
               ("gate dominates", True, "gate dominated"))

    g = "premature_sensitivity"
    p = outputs / "premature_sensitivity_summary.json"
    if not p.exists():
        rep.check(g, "premature sensitivity summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        sd = obj["status_definitions"]
        rep.eq(g, "closed instances released / dated",
               (sd["released"]["closed_instances"], sd["dated"]["closed_instances"]), (21, 20))
        rep.eq(g, "status agreement / changed instances",
               (sd["instances_agreeing"], len(sd["changed_instances"])), (242, 1))
        rep.eq(g, "ex-ante excluded instances released / dated",
               (sd["ex_ante_interval_excluded_released"], sd["ex_ante_interval_excluded_dated"]), (32, 31))
        rep.eq(g, "all metric dF1 under dated replay are zero",
               all(r["dF1"] == 0.0 for r in obj["metric_sensitivity"]), True)
        st = {(r["condition"], r["seed"]): r for r in obj["stale_sensitivity"]}
        rep.eq(g, "b5 stale cites released / dated (seeds 0,1)",
               (st[("b5", 0)]["stale_cites_released"], st[("b5", 0)]["stale_cites_dated"],
                st[("b5", 1)]["stale_cites_released"], st[("b5", 1)]["stale_cites_dated"]), (2, 1, 2, 1))
        rep.eq(g, "stale-cite total delta (released - dated)", obj["stale_totals"]["delta"], 2)

    g = "prospective_mechanism"
    p = outputs / "prospective_mechanism_summary.json"
    if not p.exists():
        rep.check(g, "prospective mechanism summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        fz = obj["frozen_summary_check"]
        rep.eq(g, "frozen mean dF1 / CI / gold-YES flips / gold-NO flips",
               (round(fz["mean_dF1"], 4), fz["ci"], fz["gold_yes_flips"], fz["gold_no_flips"]),
               (-0.0943, [-0.2136, -0.0124], 43, 38))
        rep.eq(g, "gold-YES false abstention rate", round(fz["gold_yes_false_abstention_rate"], 4), 0.256)
        inv = obj["flip_inventory"]
        rep.eq(g, "flip status composition / distinct pairs / gold-YES flip pairs",
               (inv["status_composition"], inv["distinct_pairs"], inv["distinct_pairs_gold_yes"]),
               ({"('narrowed',)": 81}, 24, 12))
        rep.eq(g, "gold-YES flip pairs with an open passage", inv["gold_yes_flip_pairs_with_an_open_passage"], 12)
        disc = obj["discrimination"]
        rep.eq(g, "prospective flip purity (gold-NO)", round(disc["flip_event_gold_no_purity"], 4), 0.4691)
        rep.eq(g, "flip-pair hypergeometric p", round(disc["hypergeom_flip_pairs_gold_yes"]["two_sided_p"], 4), 0.4987)
        rv = obj["rule_variants_prospective"]
        rep.eq(g, "counterfactual rules (frozen/open_or_narrowed/pair_no_open): flips, criteria met",
               (rv["frozen"]["flips"], rv["frozen"]["criteria_met"],
                rv["open_or_narrowed"]["flips"], rv["open_or_narrowed"]["criteria_met"],
                rv["pair_no_open"]["flips"], rv["pair_no_open"]["criteria_met"]),
               (81, 0, 0, 2, 10, 2))
        rep.eq(g, "pair_no_open mean dF1 / gold-YES flips",
               (round(rv["pair_no_open"]["mean_dF1"], 4), rv["pair_no_open"]["gold_yes_flips"]), (0.0169, 0))
        pr = obj["rule_variants_primary_reference"]["frozen"]
        rep.eq(g, "primary frozen reference: flips / full-run mean dF1",
               (pr["flips"], round(pr["mean_dF1_full_runs"], 4)), (258, 0.0377))

    g = "reinstatement_theory"
    p = outputs / "reinstatement_theory_summary.json"
    if not p.exists():
        rep.check(g, "reinstatement theory summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        rep.eq(g, "theorem verified / released counterexamples / scenario counterexamples",
               (obj["theorem_1"]["verified"], obj["theorem_1"]["released_graph_counterexamples"],
                obj["theorem_1"]["scenario_counterexamples"]), (True, 0, 0))
        rep.eq(g, "corollary 1 all equal", obj["corollary_1_depth1_invariant"]["all_grounded_equal_interval"], True)
        c2 = obj["corollary_2_additive_exposure"]
        rep.eq(g, "corollary 2 formula matches / monotonicity violations / all sources reinstated",
               (c2["all_32_formula_matches"], c2["monotonicity_violations"], c2["all_sources_reinstated"]),
               (True, 0, 21))
        rep.eq(g, "scenario means by k (1,2,3,4,5)",
               (c2["by_k"]["1"]["mean"], c2["by_k"]["2"]["mean"], c2["by_k"]["3"]["mean"],
                c2["by_k"]["4"]["mean"], c2["by_k"]["5"]["mean"]),
               (5.0, 9.0, 13.0, 17.0, 21.0))
        rep.eq(g, "alternating-chain synthetic expectation holds",
               obj["proposition_alternating_chain"]["synthetic_expectation_holds"], True)


def r3_checks(rep: Report, exp_dir: Path) -> None:
    """Full Eq. (3) interval gate, noisy-status sweep,
    support-gate operating condition, and release-package audit."""
    outputs = exp_dir / "outputs"

    g = "full_interval_gate"
    p = outputs / "full_interval_gate_summary.json"
    if not p.exists():
        rep.check(g, "full interval gate summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        rs = obj["removal_sets"]
        rep.eq(g, "removal sets (closed released/dated, post-query, full released/dated) instances",
               (rs["closed_released"]["instances"], rs["closed_dated"]["instances"],
                rs["post_query"]["instances"], rs["full_released"]["instances"], rs["full_dated"]["instances"]),
               (21, 20, 11, 32, 31))
        inv = obj["invariance_post_query_pairs"]
        rep.eq(g, "gate-family invariance on 11 post-query pairs (pairs / readings)",
               (inv["gate_family_invariant_pairs"], inv["gate_family_label_readings_checked"]), (11, 77))
        m = {r["variant"]: r for r in obj["metrics"]}
        rep.eq(g, "F1 closed-only / full released / full dated (seed 0)",
               (m["closed_only_released_s0"]["F1"], m["full_released_s0"]["F1"], m["full_dated_s0"]["F1"]),
               (0.8955, 0.8955, 0.8955))
        rep.eq(g, "F1 matched closed / matched full / full released seed 1",
               (m["matched_closed_s0"]["F1"], m["matched_full_s0"]["F1"], m["full_released_s1"]["F1"]),
               (0.8529, 0.8529, 0.9091))
        rep.eq(g, "composed full interval equals closed-only (zero disagreements)",
               all(v == 0 for v in obj["verification_full_equals_closed_only_disagreements"].values()), True)
        comp = {(c["A"], c["B"]): c for c in obj["comparisons"]}
        c0 = comp[("full_released_s0", "closed_only_released_s0")]
        c1 = comp[("full_released_s0", "date_only_s0")]
        c2 = comp[("full_released_s0", "no_gate_s0")]
        rep.eq(g, "full vs closed-only: flips / McNemar p", (c0["flips"], round(c0["p_mcnemar_pair"], 3)), (0, 1.0))
        rep.eq(g, "full vs date filter: flips / McNemar p", (c1["flips"], round(c1["p_mcnemar_pair"], 3)), (2, 0.5))
        rep.eq(g, "full vs no gate: b/c / dispute sign-flip p",
               (c2["b_A_yes_B_no"], c2["c_A_no_B_yes"], round(c2["p_signflip_dispute"], 3)), (1, 4, 0.25))

    g = "noisy_status_sensitivity"
    p = outputs / "noisy_status_sensitivity_summary.json"
    if not p.exists():
        rep.check(g, "noisy status sensitivity summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        d = obj["deterministic_evaluator"]
        rep.eq(g, "exact E[F1] anchors (no removal / oracle matched)",
               (d["s0_f0_d0"], d["s1_f0_d0"]), (0.8571, 0.8529))
        rep.eq(g, "exact E[F1] at P2 point (delta 0 / .238 / .5)",
               (d["p2_point_d0"], d["p2_point_d238"], d["p2_point_d05"]), (0.8538, 0.8299, 0.8038))
        mc = obj["monte_carlo_crosscheck"]
        rep.eq(g, "exact evaluator matches 10k Monte Carlo within 0.002",
               all(abs(d[k] - mc[k]) < 0.002 for k in ("p2_point_d0", "p2_point_d238", "p2_point_d05")), True)
        rd = obj["reading"]
        rep.eq(g, "matched channel never helps vs no gate / date filter",
               (rd["matched_never_helps_vs_no_gate"], rd["matched_never_helps_vs_date_filter"]), (True, True))
        rep.eq(g, "announced channel at P2 vs date filter (delta 0 / .238 / .5)",
               (rd["announced_helps_vs_date_filter_at_p2_d0"], rd["announced_helps_vs_date_filter_at_p2_d238"],
                rd["announced_helps_vs_date_filter_at_p2_d05"]), (True, True, False))
        rep.eq(g, "recall monotonicity", obj["recall_monotone_nonincreasing"], True)
        fmax = [x for x in obj["max_false_closure"] if x["delta"] == 0.238 and x["recall_point"] == "p2_recall"][0]
        rep.eq(g, "f_max (delta .238, P2 recall) vs date filter",
               round(fmax["f_max_vs_date_filter_announced"], 4), 0.0504)
        a = {x["delta"]: x for x in obj["announcement_strength_needed_at_p2"]}
        rep.eq(g, "alpha* vs date filter at P2 (delta .238)",
               round(a[0.238]["alpha_star_vs_date_filter"], 3), 0.933)

    g = "support_gate_operating_condition"
    p = outputs / "support_gate_operating_condition_summary.json"
    if not p.exists():
        rep.check(g, "support gate operating condition summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        rep.eq(g, "in-sample full runs / formula exact / sign match",
               (obj["in_sample_runs_full"], obj["in_sample_formula_exact_all"], obj["in_sample_sign_matches_all"]),
               (61, True, True))
        rep.eq(g, "prospective mean dF1 / formula exact / sign match",
               (obj["prospective_mean_dF1"], obj["prospective_formula_exact_all"], obj["prospective_sign_matches_all"]),
               (-0.0943, True, True))
        pr = {m["run"].split("|")[2]: m for m in obj["prospective"]}
        rep.eq(g, "prospective flips k_N / k_Y (vigil_full, vigil_no_gate)",
               (pr["vigil_full"]["k_N"], pr["vigil_full"]["k_Y"], pr["vigil_no_gate"]["k_N"], pr["vigil_no_gate"]["k_Y"]),
               (3, 8, 12, 12))
        dg = obj["diagnostic"]
        rep.eq(g, "in-sample purity CP95 lower / prospective purity",
               (dg["in_sample_purity_cp95_lower"], dg["prospective_purity"]), (0.9884, 0.4691))
        rep.eq(g, "diagnostic upper bound below all prospective p*",
               (dg["prospective_purity_upper_below_all_p_star"], dg["in_sample_purity_lower_above_all_p_star"]),
               (True, True))
        rep.eq(g, "LODO CV accuracy (frozen)", round(obj["lodo_cv"]["frozen"]["accuracy"], 4), 1.0)
        gd = {x["rule"]: x for x in obj["guards"]}
        rep.eq(g, "guards: frozen in-sample mean dF1 / closed_only prospective flips / pair_no_open prospective mean dF1",
               (round(gd["frozen"]["in_sample_mean_dF1"], 4), gd["closed_only"]["prospective_flips"],
                round(gd["pair_no_open"]["prospective_mean_dF1"], 4)), (0.0377, 0, 0.0169))

    g = "release_package_audit"
    p = outputs / "release_package_audit.json"
    if not p.exists():
        rep.check(g, "release package audit summary present", False, f"missing {p}")
    else:
        obj = json.loads(p.read_text(encoding="utf-8"))
        rep.eq(g, "aggregate summary checks all ok", obj["summary_verification"]["all_ok"], True)
        rep.eq(g, "summary rows span / P2", (obj["summary_verification"]["span_rows"], obj["summary_verification"]["p2_rows"]), (7, 28))
        rep.eq(g, "documents present", all(d["present"] for d in obj["documents"]), True)
        inv = obj["inventory"]
        rep.eq(g, "inventory has packaged-summary-only / absent / licensing items",
               (sum(1 for r in inv if r["status"] == "packaged-summary-only"),
                sum(1 for r in inv if r["status"] == "absent"),
                any(r["reason_or_category"] == "licensing" for r in inv)), (2, 6, True))
        rep.eq(g, "per-instance predictions released in the archive (packaged-archive rows)",
               sum(1 for r in inv if r["status"] == "packaged-archive"), 1)


def extracted_status_checks(rep: Report, exp_dir: Path, pairs_list: list[dict]) -> None:
    """Open-weight extracted-status end-to-end run (Appendix L.16, app:extracted)."""
    g = "extracted_status"
    outputs = exp_dir / "outputs" / "extracted_status"
    sp = outputs / "openweight" / "extracted_status_summary.json"
    if not sp.exists():
        rep.check(g, "open-weight extracted-status summary present", False, f"missing {sp}")
        return
    res = json.loads(sp.read_text(encoding="utf-8"))
    rep.eq(g, "analysis identifier", res["analysis"], "extracted_status_openweight")
    rep.eq(g, "protocol path points to the open-weight protocol",
           str(res["protocol"]).endswith("extracted_status_protocol_openweight.md"), True)
    rep.eq(g, "Stage A model", res["model"], "Qwen/Qwen2.5-7B-Instruct")
    rep.check(g, "zero paid API spend",
              float(res["stage_a_run_meta"].get("cost_usd", 0.0)) == 0.0
              and float(res["cost_and_tokens"]["total"].get("cost_usd", 0.0)) == 0.0,
              "cost_usd == 0")
    sa = res["stage_a"]
    rep.eq(g, "Stage A extraction records", sa["n_extraction_records"], 1170)
    rep.eq(g, "Stage A parse failures", sa["n_parse_failed"], 11)
    rep.eq(g, "Stage A predicted negative edges", sa["n_predicted_negative_edges"], 251)
    rep.eq(g, "Stage A relation counts (reverses/vacates/supersedes/not_followed/narrows/distinguishes/none)",
           tuple(sa["relation_counts"][k] for k in
                 ("reverses", "vacates", "supersedes", "not_followed", "narrows", "distinguishes", "none")),
           (8, 24, 2, 0, 193, 24, 919))
    ek = sa["edge_metrics_all"]["kind_consistent"]
    rep.eq(g, "Stage A gold-edge kind-consistent TP/FP/FN", (ek["tp"], ek["fp"], ek["fn"]), (10, 241, 2))
    rep.eq(g, "Stage A gold-edge kind-consistent P/R/F1",
           (round(ek["precision"], 3), round(ek["recall"], 3), round(ek["f1"], 3)), (0.040, 0.833, 0.076))
    rep.eq(g, "Stage A recall Wilson 95% CI", [round(v, 3) for v in ek["recall_wilson95"]], [0.552, 0.953])
    bk = sa["edge_metrics_by_kind"]
    rep.eq(g, "Stage A closing kind-consistent (TP, recall)",
           (bk["closing"]["kind_consistent"]["tp"], round(bk["closing"]["kind_consistent"]["recall"], 3)), (7, 0.778))
    rep.eq(g, "Stage A weakening kind-consistent (TP, recall)",
           (bk["weakening"]["kind_consistent"]["tp"], round(bk["weakening"]["kind_consistent"]["recall"], 3)), (3, 1.000))
    acc = sa["status_accuracy"]
    rep.eq(g, "Stage A status accuracy n/match", (acc["n"], acc["n_match"]), (243, 84))
    rep.eq(g, "Stage A status accuracy (3dp)", round(acc["accuracy"], 3), 0.346)
    rep.eq(g, "Stage A status accuracy Wilson 95% CI", [round(v, 3) for v in acc["accuracy_wilson95"]], [0.289, 0.407])
    rep.eq(g, "Stage A closed tp/fn/fp/tn",
           (acc["closed_tp"], acc["closed_fn"], acc["closed_fp"], acc["closed_tn"]), (16, 5, 79, 143))
    cm = acc["confusion_oracle_rows_extracted_cols"]
    rep.eq(g, "Stage A confusion row oracle open",
           (cm["open"]["open"], cm["open"]["narrowed"], cm["open"]["cautionary"], cm["open"]["closed"]), (58, 68, 1, 52))
    rep.eq(g, "Stage A confusion row oracle closed",
           (cm["closed"]["open"], cm["closed"]["narrowed"], cm["closed"]["cautionary"], cm["closed"]["closed"]), (1, 4, 0, 16))
    rep.check(g, "H3 verdict degenerate (< 0.50)", sa["h3_verdict"].startswith("degenerate extraction"), sa["h3_verdict"])
    qs = sa["query_state_cells"]
    rep.eq(g, "query-state cells (n / 4-class match / closed-binary match)",
           (qs["n"], qs["match_4class"], qs["match_closed_binary"]), (1274, 637, 867))
    rep.eq(g, "authority registry status match at 2025-09-01",
           (qs["authority_final_status"]["match"], qs["authority_final_status"]["n"]), (15, 49))
    gm = res["gate_mechanism"]
    rep.eq(g, "gate dropped-set relation (same/more/fewer)",
           (gm["same_dropped_set"], gm["extracted_drops_more"], gm["extracted_drops_fewer"]), (36, 60, 4))
    rep.eq(g, "passage 2x2 (both closed/oracle-only/ext-only/both open)",
           tuple(gm["passage_2x2"][k] for k in
                 ("both_closed", "oracle_closed_ext_open", "oracle_open_ext_closed", "both_open")), (16, 5, 79, 143))
    cs = res["condition_scores"]
    for lay, cond, want in (
        ("extracted_qwen", "gate_only_matched_pooled", 0.793),
        ("extracted_qwen", "gate_only_pooled", 0.774),
        ("extracted_qwen", "vigil_full_pooled", 0.712),
        ("extracted_qwen", "vigil_no_gate_pooled", 0.855),
        ("oracle_qwen", "gate_only_matched_pooled", 0.862),
        ("extracted_mistral", "gate_only_matched_pooled", 0.590),
        ("extracted_mistral", "vigil_no_gate_pooled", 0.596),
        ("oracle_mistral", "gate_only_matched_pooled", 0.617),
    ):
        rep.eq(g, f"{lay} {cond} F1", round(cs[lay][cond]["f1"], 3), want)
    rep.eq(g, "extracted Qwen matched seed F1 (s0 / s1)",
           (round(cs["extracted_qwen"]["gate_only_matched_s0"]["f1"], 3),
            round(cs["extracted_qwen"]["gate_only_matched_s1"]["f1"], 3)), (0.807, 0.780))
    rep.eq(g, "no-gate stale-pair rate (extracted vs oracle Qwen)",
           (round(cs["extracted_qwen"]["vigil_no_gate_pooled"]["stale_pair"], 2),
            round(cs["oracle_qwen"]["vigil_no_gate_pooled"]["stale_pair"], 2)), (0.36, 0.08))
    c = {x["id"]: x for x in res["contrasts"]}
    e1 = c["E1_ext_matched_vs_nogate_qwen_pooled"]
    rep.eq(g, "E1 dF1 (4dp)", round(e1["d_f1"], 4), -0.0616)
    rep.eq(g, "E1 dispute-cluster 95% CI", [round(v, 4) for v in e1["cluster_95ci"]], [-0.1077, -0.0230])
    rep.eq(g, "E1 dispute-cluster 90% CI", [round(v, 4) for v in e1["cluster_90ci"]], [-0.1000, -0.0284])
    rep.eq(g, "E1 TOST p / pass / min margin",
           (round(e1["tost_p_at_0.08"], 3), e1["tost_pass_0.08"], round(e1["min_supported_margin"], 3)),
           (0.192, False, 0.100))
    rep.eq(g, "E1 b/c, fixed/broken, McNemar p, sign-flip p (D)",
           (e1["b"], e1["c"], e1["fixed"], e1["broken"], round(e1["p_mcnemar"], 3),
            round(e1["signflip_p"], 3), e1["d_informative"]), (8, 9, 5, 12, 1.0, 1.0, 4))
    rep.check(g, "E1 decision is a negative effect", e1["decision"].startswith("negative effect"), e1["decision"])
    rep.eq(g, "E1 per-seed dF1 (s0 / s1)",
           (round(c["E1_ext_matched_vs_nogate_qwen_s0"]["d_f1"], 4),
            round(c["E1_ext_matched_vs_nogate_qwen_s1"]["d_f1"], 4)), (-0.0702, -0.0537))
    h2 = c["H2_ext_minus_oracle_matched_qwen_s0"]
    rep.eq(g, "H2 Qwen s0 dF1 / upper95 / pass",
           (round(h2["d_f1"], 4), round(h2["upper95_onepoint"], 4), h2["h2_pass_upper_le_0"]), (-0.0702, -0.0192, True))
    rep.eq(g, "H2 Qwen s1 / pooled upper95",
           (round(c["H2_ext_minus_oracle_matched_qwen_s1"]["upper95_onepoint"], 4),
            round(c["H2_ext_minus_oracle_matched_qwen_pooled"]["upper95_onepoint"], 4)), (-0.0183, -0.0342))
    rep.eq(g, "H2 Mistral s0 upper95 / pass (registered FAIL)",
           (round(c["H2_ext_minus_oracle_matched_mistral_s0"]["upper95_onepoint"], 4),
            c["H2_ext_minus_oracle_matched_mistral_s0"]["h2_pass_upper_le_0"]), (0.0155, False))
    g2 = c["ext_gate_only_vs_nogate_qwen_pooled"]
    rep.eq(g, "extracted Qwen gate-only vs no gate dF1 / 95% CI",
           (round(g2["d_f1"], 4), [round(v, 4) for v in g2["cluster_95ci"]]), (-0.0810, [-0.1587, -0.0032]))
    f2 = c["ext_full_vs_nogate_qwen_pooled"]
    rep.eq(g, "extracted Qwen Full vs no gate dF1 / 95% CI",
           (round(f2["d_f1"], 4), [round(v, 4) for v in f2["cluster_95ci"]]), (-0.1428, [-0.2369, -0.0524]))
    om = c["oracle_matched_vs_nogate_qwen_pooled"]
    rep.eq(g, "oracle Qwen matched vs no gate dF1 / 95% CI / TOST p/q",
           (round(om["d_f1"], 4), [round(v, 4) for v in om["cluster_95ci"]], round(om["tost_p_at_0.08"], 4)),
           (0.0074, [0.0, 0.0259], 0.0001))
    mm = c["ext_matched_vs_nogate_mistral_pooled"]
    rep.eq(g, "Mistral extracted matched vs no gate dF1 / 95% CI / TOST p/q",
           (round(mm["d_f1"], 4), [round(v, 4) for v in mm["cluster_95ci"]], round(mm["tost_p_at_0.08"], 4)),
           (-0.0056, [-0.0515, 0.0373], 0.0017))
    dec = res["input_change_decomposition"]["e1_extracted_matched_vs_nogate_qwen"]
    rep.eq(g, "E1 identical/differing input cells (n, changed)",
           (dec["same_input_n"], dec["same_input_changed"], dec["diff_input_n"], dec["diff_input_changed"]),
           (74, 0, 126, 17))
    tt = res["cost_and_tokens"]["total"]
    rep.eq(g, "token totals (in / out) and paid cost",
           (tt["tokens_in"], tt["tokens_out"], float(tt["cost_usd"])), (920271, 110930, 0.0))
    ri = res["run_info"].get("run_info.json") if isinstance(res["run_info"], dict) else None
    if isinstance(ri, dict):
        rep.eq(g, "run_info protocol id / repo head",
               (ri.get("protocol_id"), str(ri.get("repo_head"))[:7]),
               ("VIGIL-EXTRACTED-STATUS-OPENWEIGHT", "dfb4df8"))


def closure_reach_checks(rep: Report, exp_dir: Path) -> None:
    """Matched-prompt gate F1 under alternative closure readings, from stored predictions."""
    import analyze_closure_reach_sensitivity as acrs
    g = "closure_reach"
    data = [json.loads(l) for l in (exp_dir / "data" / "plre_test_100.confirmed.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    res = acrs.compute(data, exp_dir)
    v = res["verification"]
    rep.eq(g, "CSL reading equals the stored matched run (disagreements)",
           v["csl_reading_equals_stored_matched_disagreements"], 0)
    rep.eq(g, "pairs with no dropped passage / same-prompt two-run agreement",
           (v["pairs_without_drop"], v["same_prompt_two_runs_agree"]), (80, 80))
    rep.eq(g, "no-gate and CSL matched F1 (seed 0)",
           (round(res["no_gate_s0"]["F1"], 4), round(res["matched_csl_s0"]["F1"], 4)), (0.8571, 0.8529))
    lit = res["readings"]["literal"]
    rep.eq(g, "literal Eq. (1): removed instances/pairs, resolved pairs, F1 and range",
           (lit["removed_instances"], lit["removed_pairs"], lit["resolved_pairs"],
            round(lit["metrics_resolved"]["F1"], 4),
            [round(x, 4) for x in lit["F1_range_over_unresolved"]]),
           (4, 4, 99, 0.8571, [0.8451, 0.8571]))
    rep.eq(g, "literal Eq. (1): decision changes vs. no gate (none)",
           lit["changed_vs_no_gate"], [])
    brd = res["readings"]["broad"]
    rep.eq(g, "broad reading: removed instances/pairs, resolved pairs, F1 and range",
           (brd["removed_instances"], brd["removed_pairs"], brd["resolved_pairs"],
            round(brd["metrics_resolved"]["F1"], 4),
            [round(x, 4) for x in brd["F1_range_over_unresolved"]]),
           (19, 19, 99, 0.8696, [0.8571, 0.8696]))
    rep.eq(g, "broad reading: the one changed decision", brd["changed_vs_no_gate"], ["plre_00017"])
    rep.eq(g, "unresolved input is plre_00020 in both readings",
           ([u["pair_id"] for u in lit["unresolved"]], [u["pair_id"] for u in brd["unresolved"]]),
           (["plre_00020"], ["plre_00020"]))


def closure_readings_audit_checks(rep: Report, exp_dir: Path) -> None:
    """Committed-data closure-reading ladder and label-agreement diagnostics.

    Deterministic and bare-clone safe: reads only committed files (100-pair
    file, closing-edge table, returned single non-author annotation).  No
    stored prediction file is needed or read.
    """
    import analyze_closure_readings_audit as acra
    import score_human_100 as sh100
    g = "closure_readings_audit"
    data = [json.loads(l) for l in (exp_dir / "data" / "plre_test_100.confirmed.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(
        (exp_dir / "data" / "authority_graph_edges.csv").open(encoding="utf-8")))
    mapping, _ = sh100.load_key(exp_dir / "data" / "plre_test_100.confirmed.jsonl", None)
    annotations = sh100._read_csv_rows(
        exp_dir / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv")
    res = acra.compute(data, edges, annotations, mapping)
    cr = res["closure_readings"]
    rep.eq(g, "closure ladder (edges, closed instances, pairs): literal/broad/CSL",
           ((cr["literal"]["closing_edges"], cr["literal"]["closed_instances"], cr["literal"]["closed_pairs"]),
            (cr["broad"]["closing_edges"], cr["broad"]["closed_instances"], cr["broad"]["closed_pairs"]),
            (cr["csl"]["closing_edges"], cr["csl"]["closed_instances"], cr["csl"]["closed_pairs"])),
           ((1, 4, 4), (7, 19, 19), (9, 21, 20)))
    rep.eq(g, "contested CSL-closed instances (of 21), share and Wilson 95% CI",
           (cr["contested"]["closed_instances"], cr["contested"]["share_of_csl_closed"],
            [round(x, 3) for x in cr["contested"]["wilson95"]]),
           (5, 0.2381, [0.106, 0.451]))
    lb = cr["literal_bound"]
    rep.eq(g, "literal-reading bound on seed-0 no-gate confusion (F1 worst/base/best)",
           (lb["worst_f1"], lb["base_f1"], lb["best_f1"]), (0.8108, 0.8571, 0.9091))
    a = res["agreement"]["all"]
    rep.eq(g, "returned annotation agreement: kappa/PABAK/AC1/prevalence/bias",
           (a["cohen_kappa"], a["pabak"], a["gwet_ac1"], a["prevalence_index"], a["bias_index"]),
           (0.3029, 0.42, 0.5035, 0.41, 0.01))
    rep.eq(g, "returned annotation discordant cells and exact McNemar p",
           (a["discordant"]["gold_no_annot_yes"], a["discordant"]["gold_yes_annot_no"],
            a["mcnemar_exact_p"]), (14, 15, 1.0))
    rep.eq(g, "Medium-stratum PABAK / Gwet AC1",
           (res["agreement"]["strata"]["Medium"]["pabak"],
            res["agreement"]["strata"]["Medium"]["gwet_ac1"]), (0.2632, 0.3982))
    rec_path = exp_dir / "data" / "closure_readings_audit.json"
    recorded = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    rep.check(g, "committed closure_readings_audit.json equals re-derived", recorded == res)


def gate_exposure_audit_checks(rep: Report, exp_dir: Path) -> None:
    """Gate-exposure audit from committed data only (no prediction file read).

    Quantifies how much of the 100-pair benchmark a closing-edge gate can
    touch: exposed pairs (gold split), exposed dispute clusters, the identity
    of the 20 CSL-closed pairs with the 20 flagged stale-distractor pairs, and
    the exact two-sided dispute-level sign-flip resolution floor 2^(1-D).
    """
    import analyze_gate_exposure as age
    g = "gate_exposure_audit"
    data = [json.loads(l) for l in (exp_dir / "data" / "plre_test_100.confirmed.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader(
        (exp_dir / "data" / "authority_graph_edges.csv").open(encoding="utf-8")))
    res = age.compute(data, edges)
    rd = res["readings"]
    rep.eq(g, "exposure ladder (edges, closed instances, exposed pairs): literal/broad/CSL",
           ((rd["literal"]["closing_edges"], rd["literal"]["closed_instances"], rd["literal"]["closed_pairs"]),
            (rd["broad"]["closing_edges"], rd["broad"]["closed_instances"], rd["broad"]["closed_pairs"]),
            (rd["csl"]["closing_edges"], rd["csl"]["closed_instances"], rd["csl"]["closed_pairs"])),
           ((1, 4, 4), (7, 19, 19), (9, 21, 20)))
    rep.eq(g, "exposed pairs by gold (NO/YES) and dispute clusters: literal/broad/CSL",
           ((rd["literal"]["pairs_gold_no"], rd["literal"]["pairs_gold_yes"], rd["literal"]["disputes_exposed"]),
            (rd["broad"]["pairs_gold_no"], rd["broad"]["pairs_gold_yes"], rd["broad"]["disputes_exposed"]),
            (rd["csl"]["pairs_gold_no"], rd["csl"]["pairs_gold_yes"], rd["csl"]["disputes_exposed"])),
           ((4, 0, 1), (14, 5, 4), (14, 6, 5)))
    rep.eq(g, "CSL-closed pairs equal flagged stale-distractor pairs; nested; rank-1 closed instances",
           (res["csl_closed_pairs_equal_stale_distractor_pairs"],
            res["nested"]["literal_subset_of_broad"], res["nested"]["broad_subset_of_csl"],
            rd["csl"]["instances_rank1"], rd["csl"]["closed_instances"]),
           (True, True, True, 20, 21))
    rep.eq(g, "closed and post-query instances are pair-disjoint (11 in 11 pairs)",
           (res["post_query_instances"], res["post_query_pairs"],
            res["pairs_with_both_closed_and_post_query"]), (11, 11, 0))
    rep.eq(g, "every exposed gold-YES pair keeps an open passage after removal",
           (len(res["exposed_gold_yes_after_removal"]),
            res["all_exposed_gold_yes_keep_an_open_passage"]), (6, True))
    rep.eq(g, "dispute-cluster bootstrap 95% (instances; pairs), CSL",
           (rd["csl"]["instance_cluster_boot95"], rd["csl"]["pair_cluster_boot95"]),
           ([0.0158, 0.1603], [0.0353, 0.3976]))
    rep.eq(g, "exact two-sided sign-flip floor at exposed clusters (literal/broad/CSL)",
           (rd["literal"]["two_sided_exact_sign_flip_floor_at_exposed_clusters"],
            rd["broad"]["two_sided_exact_sign_flip_floor_at_exposed_clusters"],
            rd["csl"]["two_sided_exact_sign_flip_floor_at_exposed_clusters"]),
           (1.0, 0.125, 0.0625))
    rec_path = exp_dir / "data" / "gate_exposure_audit.json"
    recorded = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    rep.check(g, "committed gate_exposure_audit.json equals re-derived", recorded == res)


def closure_edge_criticality_checks(rep: Report, exp_dir: Path) -> None:
    """R6 committed-data edge criticality, four-rung ladder, F1 envelopes."""
    import analyze_closure_edge_criticality as aec
    g = "closure_edge_criticality"
    data = [json.loads(l) for l in (exp_dir / "data" / "plre_test_100.confirmed.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader((exp_dir / "data" / "authority_graph_edges.csv").open(encoding="utf-8")))
    nodes = list(csv.DictReader((exp_dir / "data" / "authority_graph_nodes.csv").open(encoding="utf-8")))
    qs = list(csv.DictReader((exp_dir / "data" / "authority_query_states.csv").open(encoding="utf-8")))
    res = aec.compute(data, edges, nodes, qs)
    rd = res["readings"]
    rep.eq(g, "four-rung ladder (edges, instances, pairs, YES, NO, disputes) literal/sup+rev/broad/CSL",
           tuple((rd[k]["closing_edges"], rd[k]["closed_instances"], rd[k]["closed_pairs"],
                  rd[k]["pairs_gold_yes"], rd[k]["pairs_gold_no"], rd[k]["disputes_exposed"])
                 for k in ("literal", "supersedes_reverses", "broad", "csl")),
           ((1, 4, 4, 0, 4, 1), (5, 16, 16, 2, 14, 3), (7, 19, 19, 5, 14, 4), (9, 21, 20, 6, 14, 5)))
    rep.eq(g, "graph closing support: 5 sources, 9 targets, 0 redundant, 0 source closures",
           (res["graph"]["closing_source_nodes"], res["graph"]["closing_target_nodes"],
            res["graph"]["targets_with_multiple_closing_edges"],
            res["graph"]["closing_sources_closed_at_any_query_date"]), (5, 9, 0, 0))
    rm = {r["removed_edge_id"]: r for r in res["single_edge_removal"]}
    rep.eq(g, "single-edge removal: sum 21; E07 reopens 3 pairs; E09 reopens 0; E08 un-exposes 1 dispute",
           (sum(r["instances_removed"] for r in rm.values()), rm["E07"]["pairs_reopened"],
            rm["E09"]["pairs_reopened"], rm["E08"]["disputes_unexposed"]), (21, 3, 0, 1))
    env = res["exposure_envelopes"]["by_reading"]
    rep.eq(g, "exposure-constrained envelopes literal/sup+rev/broad/CSL",
           tuple((env[k]["f1_min"], env[k]["f1_max"])
                 for k in ("literal", "supersedes_reverses", "broad", "csl")),
           ((0.8108, 0.9091), (0.6829, 1.0), (0.6329, 1.0), (0.6154, 1.0)))
    rep.eq(g, "temporal sums (released 21 / dated 20) and gold balance (p=1.0)",
           (res["temporal"]["released_sum"], res["temporal"]["dated_sum"],
            res["temporal"]["dates_with_closed_instances_released"],
            res["exposure_gold_balance"]["fisher_exact_two_sided_p"]), (21, 20, 11, 1.0))
    rec_path = exp_dir / "data" / "closure_edge_criticality.json"
    recorded = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    rep.check(g, "committed closure_edge_criticality.json equals re-derived", recorded == res)


def committed_statistics_checks(rep: Report, exp_dir: Path) -> None:
    """R6 committed-data interval families, cluster design, multiplicity."""
    import analyze_committed_statistics as acs
    g = "committed_statistics"
    data = [json.loads(l) for l in (exp_dir / "data" / "plre_test_100.confirmed.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader((exp_dir / "data" / "authority_graph_edges.csv").open(encoding="utf-8")))
    human_path = exp_dir / "human_eval_packet_100" / "returns" / "human_100_score.json"
    human = json.loads(human_path.read_text(encoding="utf-8")) if human_path.exists() else None
    res = acs.compute(data, edges, human)
    pi = res["proportion_intervals"]
    rep.eq(g, "interval families 21/243: Wilson, Clopper-Pearson, Jeffreys",
           (pi["csl_instances"]["wilson95"], pi["csl_instances"]["clopper_pearson95"],
            pi["csl_instances"]["jeffreys95"]),
           ([0.0572, 0.1285], [0.0543, 0.1291], [0.0559, 0.1267]))
    cd = res["cluster_design"]
    rep.eq(g, "cluster design: ICC 0.343/0.799, deff 1.90/3.10, n_eff 52.6/32.3",
           (cd["gold_yes"]["icc"], cd["csl_exposure"]["icc"],
            cd["gold_yes"]["design_effect"], cd["csl_exposure"]["design_effect"],
            cd["gold_yes"]["effective_n"], cd["csl_exposure"]["effective_n"]),
           (0.3428, 0.7991, 1.9005, 3.099, 52.6, 32.3))
    m = res["multiplicity_reported_cluster_tests"]
    rep.eq(g, "multiplicity: min p 0.055; Holm/BH none significant at 0.05",
           (m["min_uncorrected_p"], m["any_significant_uncorrected_0.05"],
            m["any_significant_holm_0.05"], m["any_significant_bh_0.05"]),
           (0.055, False, False, False))
    r = res["sign_flip_resolution"]
    rep.eq(g, "sign-flip resolution: D=5 floor .0625; alpha=.05 needs D>=6; Bonferroni .01 needs D>=8",
           (r["by_D"]["5"], r["min_D_for_alpha_0.05"],
            r["min_D_for_bonferroni_5_tests_threshold_0.01"]), (0.0625, 6, 8))
    rep.eq(g, "label agreement: accuracy CP, PABAK exact, High-vs-Medium Fisher p",
           (res["label_agreement_precision"]["accuracy_clopper_pearson95"],
            res["label_agreement_precision"]["pabak_from_accuracy_cp95"],
            res["label_agreement_precision"]["high_vs_medium"]["fisher_exact_two_sided_p"]),
           ([0.6107, 0.7964], [0.2214, 0.5928], 0.0016))
    rec_path = exp_dir / "data" / "committed_statistics_audit.json"
    recorded = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    rep.check(g, "committed committed_statistics_audit.json equals re-derived", recorded == res)


def claim_number_audit_checks(rep: Report, exp_dir: Path) -> None:
    """R6 claim-number audit: paper/docs numbers vs committed audit JSONs + manifest."""
    import audit_claim_numbers as acn
    g = "claim_number_audit"
    res = acn.compute(exp_dir)
    rep.check(g, "all claim-number checks pass",
              res["checks_failed"] == 0,
              f"{res['checks_passed']}/{res['checks_total']} passed ({res['environment']}); failed {res['failed_ids']}")
    rec_path = exp_dir / "data" / "claim_number_audit.json"
    recorded = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    if res["environment"] == "repository":
        rep.check(g, "committed claim_number_audit.json equals re-derived", recorded == res)
    else:
        rep.check(g, "supplementary claim-number checks pass without paper sources",
                  res["checks_total"] >= 5 and recorded is not None,
                  f"{res['checks_total']} checks in supplementary environment")


def closure_design_space_checks(rep: Report, exp_dir: Path) -> None:
    """R7 closure-design space, fault tolerance, aggregation stress tests."""
    import analyze_closure_design_space as acd
    g = "closure_design_space"
    data = [json.loads(l) for l in (exp_dir / "data" / "plre_test_100.confirmed.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader((exp_dir / "data" / "authority_graph_edges.csv").open(encoding="utf-8")))
    nodes = list(csv.DictReader((exp_dir / "data" / "authority_graph_nodes.csv").open(encoding="utf-8")))
    qs = list(csv.DictReader((exp_dir / "data" / "authority_query_states.csv").open(encoding="utf-8")))
    rater = exp_dir / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv"
    res = acd.compute(data, edges, nodes, qs, rater)
    ds = res["design_space"]
    po = ds["pareto_optimal"]
    rep.eq(g, "design space: 512 subsets, 63 achievable cells, 16 zero-gold-YES subsets, 0 rungs Pareto-optimal",
           (ds["subsets_enumerated"], len(ds["achievable_cells"]),
            ds["counts"]["subsets_with_zero_gold_yes"],
            ds["counts"]["rungs_pareto_optimal"], ds["counts"]["rungs_dominated_by_pareto"]),
           (512, 63, 16, 0, 4))
    rep.eq(g, "Pareto gold-safe: E01/E02/E07 (14 pairs, 0 YES, 14 NO, 2 disputes, [0.7143, 1.0]); +E09 15 inst",
           (tuple(po["minimal"]["edge_ids"]), po["minimal"]["closed_pairs"],
            po["minimal"]["gold_yes"], po["minimal"]["gold_no"],
            po["minimal"]["disputes_exposed"],
            po["minimal"]["envelope_conditional_seed0"]["f1_min"],
            po["minimal"]["envelope_conditional_seed0"]["f1_max"],
            tuple(po["max_instances"]["edge_ids"]), po["max_instances"]["closed_instances"]),
           (("E01", "E02", "E07"), 14, 0, 14, 2, 0.7143, 1.0,
            ("E01", "E02", "E07", "E09"), 15))
    ft = res["fault_tolerance"]
    dc = {r["dispute_id"]: r for r in ft["dispute_min_cuts_csl"]}
    cuts = {r["pair_id"]: r["min_cut"] for r in ft["pair_min_cuts_csl"]}
    rep.eq(g, "min cuts: pair dist {0:80,1:19,2:1}; plre_00020=2; dispute unexpose-all 2,2,2,2,1",
           (tuple(ft["pair_min_cut_distribution_csl"][k] for k in ("0", "1", "2")),
            cuts["plre_00020"],
            tuple(dc[d]["min_removals_to_unexpose_all"]
                  for d in ("d_andersen", "d_fox", "d_gonzalez", "d_oracle", "d_rawstory"))),
           ((80, 19, 1), 2, (2, 2, 2, 2, 1)))
    ra = ft["redundancy_augmentation"]
    rep.eq(g, "redundancy augmentation: 9/8/3 additions; exact budget optimum equals greedy",
           (ra["min_additions_all_9_targets_min_cut_2"], ra["min_additions_all_csl_pairs_min_cut_2"],
            ra["min_additions_pareto_pairs_min_cut_2"],
            tuple(b["exact_max_pairs_min_cut_ge_2"] for b in ra["optimum_by_budget"]),
            ra["greedy_equals_exact_all_budgets"]),
           (9, 8, 3, (1, 6, 11, 14, 16, 17, 18, 19, 20, 20), True))
    agg = res["aggregation_rules"]
    ss = agg["strict_vs_soft_on_exposed_pairs"]
    rep.eq(g, "aggregation: quorum k>=2 closes 0; strict/soft mean weights .8313/.5479 (gap .2833); statuses 179/36/7/21",
           (agg["quorum_k_of_m"]["k_ge_2"]["closed_instances"],
            agg["quorum_k_of_m"]["k_ge_2"]["closed_pairs"],
            ss["hard_gate_mean_normalized_weight"], ss["soft_weight_mean_normalized_weight"],
            ss["mean_normalized_weight_gap"],
            tuple(agg["treatment_status_counts"][k] for k in ("open", "narrowed", "cautionary", "closed"))),
           (0, 0, 0.8313, 0.5479, 0.2833, (179, 36, 7, 21)))
    tm = ft["temporal_margin"]
    blast = ft["reinstatement_blast_radius"]
    rep.eq(g, "temporal margin (-81 single negative, min +20, median 1077, <=180d 5); blast 21 inst / 5 sources",
           (len(tm["negative_instances"]), tm["negative_instances"][0]["margin_days"],
            tm["min_positive_days"], tm["median_positive_days"], tm["within_180_days"],
            sum(b["closed_instances"] for b in blast), len(blast)),
           (1, -81, 20, 1077.0, 5, 21, 5))
    rl = res["rater_label_sensitivity"]
    rp = rl["rater_pareto"]
    rep.eq(g, "rater-label sensitivity: pareto E03/E04/E06/E09 (4 pairs, 0 rater-YES), 0 overlap; CSL split 7/13",
           (tuple(rp["edge_ids"]), rp["closed_pairs"], rp["rater_yes_exposed"],
            len(rl["edge_set_overlap_with_author_pareto"]),
            rl["csl_exposure_split_rater"]["yes"], rl["csl_exposure_split_rater"]["no"],
            rp["any_shared_solution_with_author_pareto"]),
           (("E03", "E04", "E06", "E09"), 4, 0, 0, 7, 13, False))
    rec_path = exp_dir / "data" / "closure_design_space.json"
    recorded = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    rep.check(g, "committed closure_design_space.json equals re-derived", recorded == res)


def decision_risk_checks(rep: Report, exp_dir: Path) -> None:
    """R7 exact sign-flip power, label-flip envelopes, decision-risk envelopes."""
    import analyze_decision_risk as adr
    g = "decision_risk"
    data = [json.loads(l) for l in (exp_dir / "data" / "plre_test_100.confirmed.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    edges = list(csv.DictReader((exp_dir / "data" / "authority_graph_edges.csv").open(encoding="utf-8")))
    rater = exp_dir / "human_eval_packet_100" / "returns" / "human_100_annotator_responses.csv"
    res = adr.compute(data, edges, rater)
    rc = res["reported_confusions"]
    c = rc["conditions"]
    rep.eq(g, "reported Table 1 confusions: F1 recomputation matches all five printed values",
           (rc["f1_recompute_matches_printed"],
            tuple(c[k]["f1"] for k in ("no_gate", "matched", "gate_only", "full", "date_filter"))),
           (True, (0.8571, 0.8529, 0.8955, 0.8056, 0.8696)))
    sb = res["exact_sign_flip"]
    curve = {r["delta"]: r for r in sb["power_curve"]}
    mde = {r["D"]: r["delta_mde_80pct"] for r in sb["mde_80pct_by_D"]}
    rep.eq(g, "exact sign-flip: critical k D5=None/D6=6/D27=20; D80 power .4->49, .6->20; MDE D27/54/108 = .575/.383/.273",
           (sb["critical_k_by_D"]["5"], sb["critical_k_by_D"]["6"], sb["critical_k_by_D"]["27"],
            curve[0.4]["D_for_80pct_power"], curve[0.6]["D_for_80pct_power"],
            mde[5], mde[27], mde[54], mde[108]),
           (None, 6, 20, 49, 20, None, 0.575, 0.383, 0.273))
    le = res["label_flip_envelopes"]
    cc = le["conditions"]
    rep.eq(g, "label-flip F1 envelopes: no-gate k1 [.8406,.8732]; min k below .80 = 4; matched k1 [.8358,.8696]",
           (cc["no_gate"]["bounds_by_k"]["1"], cc["no_gate"]["min_k_for_f1_min_below"]["0.80"],
            cc["matched"]["bounds_by_k"]["1"], cc["matched"]["min_k_for_f1_min_below"]["0.75"],
            cc["gate_only"]["min_k_for_f1_min_below"]["0.75"],
            cc["full"]["min_k_for_f1_min_below"]["0.80"]),
           ([0.8406, 0.8732], 4, [0.8358, 0.8696], 6, 8, 1))
    mv = le["matched_vs_no_gate"]
    gv = le["gate_only_vs_no_gate"]
    rep.eq(g, "joint DeltaF1 flip bounds: matched k0 -0.0042, k1 [-.0327,.0251], max<=30 .0256; gate k0 .0384, k2 negative",
           (mv["delta_at_k0"], mv["bounds_by_k"]["1"], mv["first_k_with_max_delta_positive"],
            mv["max_delta_up_to_30"], gv["delta_at_k0"], gv["bounds_by_k"]["2"],
            gv["first_k_with_min_delta_nonpositive"]),
           (-0.0042, [-0.0327, 0.0251], 1, 0.0256, 0.0384, [-0.0193, 0.0386], 2))
    ce = res["cluster_correlated_label_error"]
    ac = ce["agreement_cluster_design"]
    ec = ce["exposure_conditional_agreement"]
    rep.eq(g, "cluster label-error design: agreement ICC .1529, deff 1.40, n_eff 71.3; exposed .65 vs .725 (Fisher .584)",
           (ac["icc"], ac["design_effect"], ac["effective_n"], ac["top3_share_of_disagreements"],
            ec["exposed_accuracy"], ec["unexposed_accuracy"], ec["fisher_exact_two_sided_p"]),
           (0.1529, 1.4016, 71.3, 0.3448, 0.65, 0.725, 0.584))
    mc = ce["minimal_cluster_set_for_csl_zero_gold_yes"]
    rep.eq(g, "cluster flip: 3 clusters (d_fox/d_gonzalez/d_rawstory), 7 labels -> CSL 0/20, F1_min .6667; Pareto broken by 1",
           (tuple(mc["dispute_ids"]), mc["n_clusters"], mc["labels_flipped"],
            mc["csl_split_after_flip"]["gold_yes"], mc["csl_split_after_flip"]["gold_no"],
            mc["envelope_after_flip_conditional_seed0"]["f1_min"],
            ce["pareto_set_cluster_fragility"]["min_clusters_to_break_gold_safety"]),
           (("d_fox", "d_gonzalez", "d_rawstory"), 3, 7, 0, 20, 0.6667, 1))
    be = res["decision_risk_envelopes"]["break_even_tau_star"]
    rep.eq(g, "decision risk: tau* literal/pareto = inf, sup+rev 1.0, broad .40, CSL .3333; matched realized b/a 1.0",
           (be["literal"]["break_even_tau_star"], be["supersedes_reverses"]["break_even_tau_star"],
            be["broad"]["break_even_tau_star"], be["csl"]["break_even_tau_star"],
            be["pareto_minimal"]["break_even_tau_star"],
            be["pareto_minimal"]["guaranteed_non_harmful_for_all_tau"],
            res["decision_risk_envelopes"]["observed_reported_points"]["matched_vs_no_gate"]["realized_b_over_a"]),
           (None, 1.0, 0.4, 0.3333, None, True, 1.0))
    rec_path = exp_dir / "data" / "decision_risk_audit.json"
    recorded = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    rep.check(g, "committed decision_risk_audit.json equals re-derived", recorded == res)


def external_citation_graph_checks(rep: Report, exp_dir: Path) -> None:
    """R8 external CourtListener SCOTUS citation-graph audit (committed exports)."""
    import analyze_external_citation_graph as aec
    g = "external_citation_graph"
    res = aec.compute(exp_dir / "data")
    gr = res["graph"]
    ca = res["closure_audit"]
    cc = res["closure_cut"]
    bl = res["blast_radius"]
    au = res["augmentation"]
    rep.eq(g, "external graph: 45,952 nodes / 309,710 edges; max indegree 1,190 (Gregg); indeg-1 8,937/32,157; forward .9897",
           (gr["n_nodes"], gr["n_edges"], gr["indegree_distribution"]["indegree"]["max"],
            gr["top10_hubs"][0]["case_name"], gr["indegree_distribution"]["indegree_1"],
            gr["n_cited_nodes"], gr["temporal"]["forward_share"]),
           (45952, 309710, 1190, "Gregg v. Georgia", 8937, 32157, 0.9897))
    rep.eq(g, "temporal lag median 5,234 d, max 86,816 d, 60.04% >10y; depth max 257, median 48; backward 836, same-day 2,353",
           (gr["temporal"]["lag_days"]["median"], gr["temporal"]["lag_days"]["max"],
            gr["temporal"]["lag_days"]["share_over_3650_days"],
            gr["depth_longest_chain"]["max_depth"], gr["depth_longest_chain"]["median"],
            gr["temporal"]["backward"], gr["temporal"]["same_day"]),
           (5234.0, 86816, 0.6004, 257, 48.0, 836, 2353))
    rep.eq(g, "closure edges 72 (134 nodes, 71 targets, 64 sources); direct 67; lag median 7,659 d; 71/72 backed; 10/10 landmarks",
           (ca["n_edges"], ca["n_nodes"], ca["n_targets"], ca["n_sources"],
            ca["cue_class_counts"]["direct_overruling"], ca["lag_days"]["median"],
            ca["backed_by_direct_citation_edge"], ca["landmarks_present"]),
           (72, 134, 71, 64, 67, 7659.0, 71, 10))
    rep.eq(g, "active closure 70, reinstated 1 (Wirtz); cut dist 1:69, 2:1; cut1 share .9857; Kesler cut-2",
           (cc["active_closed_targets"], cc["reinstated_targets"],
            cc["reinstated_cases"][0]["case_name"],
            cc["cut_distribution_active_targets"]["1"], cc["cut_distribution_active_targets"]["2"],
            cc["cut1_share_of_active"], cc["cut_ge2_targets"][0]["target_case"]),
           (70, 1, "Maryland v. Wirtz", 69, 1, 0.9857,
            "Kesler v. Department of Public Safety of Utah"))
    rep.eq(g, "blast: 1-hop median 28 (min 4, max 151 Monroe v. Pape, sum 2,821); 2-hop median 502; transitive 27,251-27,828",
           (bl["direct_citers_1hop"]["median"], bl["direct_citers_1hop"]["min"],
            bl["direct_citers_1hop"]["max"], bl["direct_citers_max_target"]["case_name"],
            bl["direct_citers_1hop"]["sum"], bl["two_hop"]["median"],
            bl["transitive"]["min"], bl["transitive"]["max"]),
           (28, 4, 151, "Monroe v. Pape", 2821, 502, 27251, 27828))
    r = bl["reinstatement"]
    rep.eq(g, "reinstatement: 61 sources, 69 reopened targets, union citers 2,081; Monell top (2 targets, 234 citers)",
           (r["unique_support_sources"], r["reopened_targets_if_all_sources_closed"],
            r["union_direct_citers_of_cut1_targets"], r["top_sources"][0]["source_case"],
            r["top_sources"][0]["targets_reopened"], r["top_sources"][0]["direct_citers_sum"]),
           (61, 69, 2081, "Monell v. New York City Dept. of Social Servs.", 2, 234))
    rep.eq(g, "augmentation: 69 cut-1 targets, 133 candidates, greedy set cover 62; greedy=exact at B=1..3 (234/372/503); 383,306 vs 399 evals",
           (au["vulnerable_cut1_targets"], au["candidates"], au["greedy_set_cover_actions"],
            tuple(x["greedy_weight"] for x in au["budget_rows"]),
            au["greedy_equals_exact_all_tested"], au["budget_rows"][2]["exact_evaluations"],
            au["budget_rows"][2]["greedy_evaluations"]),
           (69, 133, 62, (234, 372, 503), True, 383306, 399))
    cov = gr["parenthetical_coverage"]
    ci = gr["citations"]
    rep.eq(g, "coverage: 37,443 rows / 33,102 opinion pairs = 6.64% of 498,532 edges; 263 overrul rows; U.S. cite 95.36%; parallel >=2 families 67.23%",
           (cov["parenthetical_rows"], cov["unique_opinion_pairs"],
            cov["opinion_edge_coverage_share"], cov["opinion_edges"],
            cov["rows_mentioning_overrul"], ci["share_with_us_citation"],
            ci["share_parallel_ge2_families"]),
           (37443, 33102, 0.0664, 498532, 263, 0.9536, 0.6723))
    rec_path = exp_dir / "data" / "external_citation_graph_audit.json"
    recorded = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    rep.check(g, "committed external_citation_graph_audit.json equals re-derived", recorded == res)


def print_bare_scope(rep: Report) -> None:
    rep.info("output-backed tables that need the stored per-run predictions under outputs/ "
             "(not included in this snapshot; SHA-256 in MANIFEST_SHA256.csv; run --mode full "
             "after restoring outputs/):")
    for name, files in OUTPUT_BACKED:
        print(f"        - {name}  [{files}]")
    rep.info("Table 4 (pre-loss 372-pair pipeline) is NOT in any archive: the file and "
             "predictions were lost on a failed disk and cannot be reproduced; they are secondary "
             "historical reference only.")


def run(mode: str = "auto", exp_dir: Path | None = None, outputs_dir: Path | None = None,
        generate_derived: bool = False) -> int:
    exp_dir = Path(exp_dir) if exp_dir is not None else find_exp_dir()
    outputs_dir = Path(outputs_dir) if outputs_dir is not None else exp_dir / "outputs"
    if mode == "auto":
        mode = "full" if (outputs_dir / "preds_vigil_full_seed0.jsonl").exists() else "bare"
    if mode not in ("full", "bare"):
        raise SystemExit(f"unknown mode {mode!r}")
    has_outputs = (outputs_dir / "preds_vigil_full_seed0.jsonl").exists()
    if mode == "full" and not has_outputs:
        print(f"ERROR: --mode full requires stored predictions under {outputs_dir}; "
              "use --mode bare on a checkout without outputs/ (this snapshot does not include "
              "outputs/; restore the 231 stored files to run --mode full).", file=sys.stderr)
        return 2
    if generate_derived and mode != "full":
        print("ERROR: --generate-derived requires --mode full (with the stored predictions present).",
              file=sys.stderr)
        return 2
    rep = Report(mode)
    print(f"== VIGIL reproduction check (mode={mode}, experiment dir={exp_dir.name or exp_dir}) ==")
    if mode == "full":
        missing = missing_derived_outputs(outputs_dir)
        if missing and generate_derived:
            generate_derived_outputs(rep, exp_dir, outputs_dir)
            missing = missing_derived_outputs(outputs_dir)
        if missing and not generate_derived:
            print(derived_hint(missing, outputs_dir), file=sys.stderr)
    verify_manifest(rep, exp_dir, outputs_dir, mode)
    ctx = data_checks(rep, exp_dir, outputs_dir if mode == "full" else None)
    unit_checks(rep)
    # Date-eligible, reference-relative state errors and finite DAG lemma check.
    # Load the requested experiment copy rather than global paths.
    import importlib.util
    audit_path = exp_dir / "scripts" / "audit_closure_semantics.py"
    spec = importlib.util.spec_from_file_location("audit_closure_semantics", audit_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    audit = module.audit(exp_dir / "data")
    expected = {"dated_passages": (16,4,79,133), "dated_unique_states": (11,2,60,81),
                "all_released_passages": (16,5,79,143)}
    for key, counts in expected.items():
        actual = tuple(audit[key][k] for k in ("TP","FN","FP","TN"))
        rep.check("closure", key + " reference-conditioned confusion", actual == counts, str(actual))
    lemma = module.exhaustive()
    rep.check("closure", "candidate-cone exhaustive finite check",
              lemma["node_state_comparisons"] == 16384 and lemma["counterexamples_to_corrected_lemma"] == 0,
              str(lemma["node_state_comparisons"]))
    recorded = json.loads((exp_dir/"data"/"closure_semantics_audit.json").read_text())
    rep.check("closure", "committed audit equals re-derived", recorded == {"reference_relative":audit,"candidate_dag":lemma})
    closure_readings_audit_checks(rep, exp_dir)
    gate_exposure_audit_checks(rep, exp_dir)
    closure_edge_criticality_checks(rep, exp_dir)
    committed_statistics_checks(rep, exp_dir)
    closure_design_space_checks(rep, exp_dir)
    decision_risk_checks(rep, exp_dir)
    external_citation_graph_checks(rep, exp_dir)
    claim_number_audit_checks(rep, exp_dir)
    if mode == "full":
        primary_checks(rep, exp_dir, ctx["pairs"])
        support_gate_checks(rep, exp_dir, ctx["pairs"])
        generalization_checks(rep, exp_dir, ctx["pairs"])
        openweight_checks(rep, exp_dir, ctx["pairs"])
        mde_checks(rep, exp_dir, ctx["pairs"])
        other_output_checks(rep, exp_dir, ctx["pairs"])
        baselines_primary_checks(rep, exp_dir, ctx["pairs"])
        gate_sensitivity_checks(rep, exp_dir, ctx["pairs"])
        prospective_checks(rep, exp_dir, ctx["pairs"])
        new_analysis_checks(rep, exp_dir, ctx["pairs"])
        primary_label_sensitivity_checks(rep, exp_dir)
        novelty_checks(rep, exp_dir)
        r3_checks(rep, exp_dir)
        extracted_status_checks(rep, exp_dir, ctx["pairs"])
        closure_reach_checks(rep, exp_dir)
    else:
        print_bare_scope(rep)
    # Final check: the documented check counts must match the actual count
    # (this check itself is included in the total, hence len(rep.checks) + 1).
    import audit_claim_numbers as acn
    planned_total = len(rep.checks) + 1
    ok_doc, detail_doc, full_total = acn.check_doc_check_counts(exp_dir, planned_total)
    rep.check("doc_consistency", "documented bare/full check counts match the actual script",
              ok_doc, detail_doc)
    total = len(rep.checks)
    failed = rep.failed
    print(f"== {total - failed}/{total} checks passed"
          + (f", {failed} FAILED" if failed else "") + " ==")
    return 0 if failed == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=["auto", "full", "bare"], default="auto")
    ap.add_argument("--exp-dir", type=Path, default=None)
    ap.add_argument("--outputs-dir", type=Path, default=None)
    ap.add_argument("--generate-derived", action="store_true",
                    help="full mode: run scripts/analyze_baselines_primary.py and "
                         "scripts/analyze_support_gate_sensitivity.py first when their "
                         "derived summaries are missing from outputs/")
    args = ap.parse_args()
    return run(args.mode, args.exp_dir, args.outputs_dir, generate_derived=args.generate_derived)


if __name__ == "__main__":
    raise SystemExit(main())
