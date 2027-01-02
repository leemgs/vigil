#!/usr/bin/env bash
# Build an anonymous supplementary-material zip for double-blind review.
#
#   ./make_supplementary.sh [-o OUT.zip] [-x EXTRA_DIR]...
#
# Stages the evaluation harness (scripts, tests, data schema and templates) with
# the English README and SUPPLEMENTARY_CONTENTS.md, adds the stored predictions
# and aggregate results of the controlled re-run (experiments/plre_reexperiment/
# outputs) only if they exist on disk, adds each EXTRA_DIR under extra/, scans
# every staged text file for identifying strings, and zips only if the scan is clean.
#
# Extra directories are where the author-held artifacts go (dataset, annotation
# guidelines, split files, SCOTUS testbed, ...). Nothing here creates them.
#
# Scan patterns: e-mail addresses, GitHub/GitLab user URLs, ORCID iDs, absolute
# home paths and Signed-off-by lines, plus the names in $ANON_PATTERNS (an
# extended regex, e.g. 'Smith|jsmith'). The author's own names MUST be added
# there; the script cannot know them.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE/plre_reexperiment"
OUT="$HERE/dist/supplementary_anonymous.zip"
EXTRAS=()

usage() { sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }
while getopts "o:x:h" opt; do
  case "$opt" in
    o) OUT="$OPTARG" ;;
    x) EXTRAS+=("$OPTARG") ;;
    h) usage 0 ;;
    *) usage 2 ;;
  esac
done

for d in "${EXTRAS[@]+"${EXTRAS[@]}"}"; do
  [[ -d "$d" ]] || { echo "extra directory not found: $d" >&2; exit 1; }
done

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
ROOT="$STAGE/supplementary"
mkdir -p "$ROOT"

cp -r "$SRC/scripts" "$SRC/tests" "$SRC/data" "$SRC/requirements.txt" "$SRC/requirements-lock.txt" "$SRC/requirements-openweight.txt" "$ROOT/"
# Third-party blind annotation kit: the annotator CSV, the returned (blinded)
# annotation CSV, its score report and instructions are safe to ship anonymously;
# the private key (gold labels behind blinded IDs) is deliberately excluded and
# stays with the authors.
if [[ -f "$SRC/blind_annotation/blind_50_annotator.csv" ]]; then
  mkdir -p "$ROOT/blind_annotation"
  cp "$SRC/blind_annotation/blind_50_annotator.csv" "$SRC/blind_annotation/README.md" "$ROOT/blind_annotation/"
  for f in "$SRC"/blind_annotation/blind_50_annotator_labeled.csv \
           "$SRC"/blind_annotation/blind_50_score.json \
           "$SRC"/blind_annotation/blind_50_score.md; do
    [[ -e "$f" ]] && cp "$f" "$ROOT/blind_annotation/"
  done
fi
cp "$HERE/SUPPLEMENTARY_README_EN.md" "$ROOT/README.md"
if [[ -f "$HERE/SUPPLEMENTARY_CONTENTS.md" ]]; then
  cp "$HERE/SUPPLEMENTARY_CONTENTS.md" "$ROOT/SUPPLEMENTARY_CONTENTS.md"
fi
# R19 appendix slimming: appendices moved out of the main PDF (paper/appendix_moved/)
if [[ -d "$HERE/../paper/appendix_moved" ]]; then
  mkdir -p "$ROOT/appendix_moved"
  cp -r "$HERE/../paper/appendix_moved/." "$ROOT/appendix_moved/"
  rm -f "$ROOT/appendix_moved/appendix_moved.aux" "$ROOT/appendix_moved/appendix_moved.log" \
        "$ROOT/appendix_moved/appendix_moved.out" "$ROOT/appendix_moved/appendix_moved.blg" \
        "$ROOT/appendix_moved/appendix_moved.bbl"
fi
# Slim appendix (appendices kept out of the moved set: registry audit, human-
# evaluation protocol, 32-scenario check, prospective evaluation, mechanism),
# built by paper/build_appendix_slim.sh -> paper/appendix_slim.pdf.
if [[ -f "$HERE/../paper/appendix_slim.pdf" ]]; then
  cp "$HERE/../paper/appendix_slim.pdf" "$ROOT/appendix_slim.pdf"
fi
# Frozen 100-pair blind human-adjudication kit (blank response columns; the private
# reference key is excluded and stays with the authors).
if [[ -d "$SRC/human_eval_packet_100" ]]; then
  mkdir -p "$ROOT/human_eval_packet_100"
  cp "$SRC/human_eval_packet_100/vigil_100_blind_cases.csv" \
     "$SRC/human_eval_packet_100/vigil_100_blind_cases.xlsx" \
     "$SRC/human_eval_packet_100/vigil_100_response_template.csv" \
     "$SRC/human_eval_packet_100/annotator_GUIDELINES.md" \
     "$ROOT/human_eval_packet_100/"
  # Returned single non-author annotation (raw sheet, score report, README);
  # the private key is regenerated deterministically from the committed data.
  if [[ -d "$SRC/human_eval_packet_100/returns" ]]; then
    mkdir -p "$ROOT/human_eval_packet_100/returns"
    cp "$SRC/human_eval_packet_100/returns/"* "$ROOT/human_eval_packet_100/returns/" 2>/dev/null || true
  fi
fi
# V2 structured response kit: the same frozen 100 blind cases with the v2
# guidelines, blank structured response template and invitation text.
if [[ -d "$SRC/human_eval_packet_v2" ]]; then
  mkdir -p "$ROOT/human_eval_packet_v2"
  cp "$SRC/human_eval_packet_v2/annotator_GUIDELINES_v2.md" \
     "$SRC/human_eval_packet_v2/vigil_100_response_template_v2.csv" \
     "$SRC/human_eval_packet_v2/annotator_invitation_v2.md" \
     "$ROOT/human_eval_packet_v2/"
fi
# Checksum manifest and availability audit of the repository and outputs.
cp "$SRC/MANIFEST_SHA256.csv" "$SRC/ARTIFACT_AVAILABILITY.md" "$ROOT/" 2>/dev/null || true
# Anonymous data/graph card and the one-command reproduction script.
cp "$SRC/DATA_AND_GRAPH_CARD.md" "$SRC/reproduce_vigil.py" "$SRC/verification_environment.txt" "$ROOT/" 2>/dev/null || true
[[ ! -f "$SRC/REVISION_R28.md" ]] || cp "$SRC/REVISION_R28.md" "$ROOT/"
for d in "${EXTRAS[@]+"${EXTRAS[@]}"}"; do
  mkdir -p "$ROOT/extra"
  cp -r "$d" "$ROOT/extra/$(basename "$d")"
done
find "$ROOT" \( -name '__pycache__' -o -name '.pytest_cache' -o -name 'outputs' -o -name '.git' -o -name '.DS_Store' \) \
  -prune -exec rm -rf {} + 2>/dev/null || true

# Per-instance predictions and aggregate results of the controlled re-run. They
# are git-ignored in the working repository (outputs/), so they are staged here
# from the local run and travel only inside this zip. Every file is covered by
# the identifying-string scan below.
ROUNDIR="$SRC/outputs"
if [[ -d "$ROUNDIR" ]]; then
  mkdir -p "$ROOT/outputs"
  for pat in 'preds_*.jsonl' 'metrics_seed*.txt' 'metrics_multiseed.txt' \
             'label_effect_seed*.md' 'label_effect_seed*.csv' \
             'error_analysis_seed*.md' 'error_analysis_seed*.csv' \
             'mechanism_seed*.md' 'mechanism_summary.csv' \
             'error_anatomy.*' 'inference_summary.*' 'generalization_summary.*' \
             'weighting_paths_summary.*' 'loao_instability_summary.*' 'defendant_complexity_summary.*' \
             'validity_algebra_summary.*' 'channel_decomposition_summary.*' 'support_gate_summary.*' 'temporal_controls_summary.*' \
             'dispute_clustered_summary.*' 'support_gate_cv_summary.*' \
             'baselines_primary_summary.*' 'support_gate_sensitivity_summary.*' \
             'equivalence_tost_summary.*' 'prospective_label_sensitivity_summary.*' \
             'primary_label_sensitivity_summary.*' \
             'gate_error_propagation_summary.*' \
             'external_baselines_summary.*' 'extraction_phase_summary.*' \
             'premature_sensitivity_summary.*' 'prospective_mechanism_summary.*' \
             'reinstatement_theory_summary.*' 'full_interval_gate_summary.*' \
             'noisy_status_sensitivity_summary.*' 'support_gate_operating_condition_summary.*' \
             'p2_rate_bins_summary.*' 'power_curve_summary.*' \
             'closure_reach_sensitivity_summary.*' \
             'release_package_audit.*' \
             'human_100_score.json' 'human_100_summary.csv' 'human_100_score.md' \
             'matched_gate_summary.*' 'crossmodel_summary.*' \
             'courtlistener_audit.csv' 'courtlistener_audit.md' 'courtlistener_audit.json' \
             'courtlistener_primary_verification.json' 'courtlistener_primary_verification.md' \
             'authority_evidence_summary.csv' 'authority_evidence_summary.md'; do
    for f in "$ROUNDIR"/$pat; do
      [[ -e "$f" ]] && cp "$f" "$ROOT/outputs/"
    done
  done
  # Prompt-matched gate predictions and the cross-model predictions, kept in
  # subdirectories so the single-model scripts that glob outputs/preds_*.jsonl
  # never mix them with the GPT-4o runs.
  if [[ -d "$ROUNDIR/matched_gate" ]]; then
    mkdir -p "$ROOT/outputs/matched_gate"
    cp "$ROUNDIR"/matched_gate/*.jsonl "$ROOT/outputs/matched_gate/" 2>/dev/null || true
  fi
  if [[ -d "$ROUNDIR/crossmodel" ]]; then
    mkdir -p "$ROOT/outputs/crossmodel"
    cp "$ROUNDIR"/crossmodel/preds_*.jsonl "$ROUNDIR"/crossmodel/subset39.jsonl "$ROOT/outputs/crossmodel/" 2>/dev/null || true
  fi
  # Open-weight five-seed predictions and summary (Qwen2.5-7B-Instruct and
  # Mistral-7B-Instruct-v0.3, seeds 0-4), kept under their own subdirectories.
  if [[ -d "$ROUNDIR/openweight" ]]; then
    for ow in "$ROUNDIR"/openweight/*/; do
      ow_name="$(basename "$ow")"
      [[ -f "${ow}metrics_multiseed.txt" ]] || continue
      mkdir -p "$ROOT/outputs/openweight/$ow_name"
      for pat in 'preds_*.jsonl' 'metrics_seed0.txt' 'metrics_multiseed.txt' \
                 'openweight_summary.md' 'openweight_summary.csv'; do
        for f in "$ow"/$pat; do
          [[ -e "$f" ]] && cp "$f" "$ROOT/outputs/openweight/$ow_name/"
        done
      done
    done
  fi
  # Pre-registered prospective single-look evaluation of the support gate
  # (VIGIL-SUPPORT-GATE-PROSPECTIVE-v1; Qwen2.5-7B-Instruct 4-bit, seed 0).
  if [[ -d "$ROUNDIR/prospective/qwen2.5-7b-instruct-prospective" ]]; then
    mkdir -p "$ROOT/outputs/prospective/qwen2.5-7b-instruct-prospective"
    for pat in 'preds_*.jsonl' 'prospective_gate_summary.md' 'prospective_gate_summary.json' \
               'run_info.json' 'prospective_freeze_manifest.json' 'analyze_prospective_gate.py'; do
      for f in "$ROUNDIR/prospective/qwen2.5-7b-instruct-prospective"/$pat; do
        [[ -e "$f" ]] && cp "$f" "$ROOT/outputs/prospective/qwen2.5-7b-instruct-prospective/"
      done
    done
  fi
  # Pre-registered W5 2x2 factorial (passage removal x validity cue;
  # Qwen2.5-7B-Instruct primary, Mistral-7B-Instruct-v0.3 replication).
  if [[ -d "$ROUNDIR/w5_factorial" ]]; then
    mkdir -p "$ROOT/outputs/w5_factorial"
    for pat in 'preds_*.jsonl' 'w5_summary.md' 'w5_summary.json' 'w5_mde_design.json' 'run_meta.json'; do
      for f in "$ROUNDIR"/w5_factorial/$pat; do
        [[ -e "$f" ]] && cp "$f" "$ROOT/outputs/w5_factorial/"
      done
    done
  fi
  # Pre-registered W2 improved Stage A extractor v2 (constrained schema,
  # two-shot examples, abstention/confidence gate; Qwen2.5-7B-Instruct).
  if [[ -d "$ROUNDIR/w2_v2" ]]; then
    mkdir -p "$ROOT/outputs/w2_v2"
    for pat in 'edge_extractions_v2.jsonl' 'edge_extraction_v2_run_meta.json' \
               'w2_comparison.json' 'vigil-w2-improved-extractor.log'; do
      for f in "$ROUNDIR"/w2_v2/$pat; do
        [[ -e "$f" ]] && cp "$f" "$ROOT/outputs/w2_v2/"
      done
    done
  fi
  # Open-weight extracted-status run (Stage A records, derived sidecars,
  # Stage B predictions, analysis summaries, run info and deviations).
  if [[ -d "$ROUNDIR/extracted_status" ]]; then
    mkdir -p "$ROOT/outputs/extracted_status"
    for pat in 'edge_extractions.jsonl' 'edge_extraction_run_meta.json' 'edge_extraction_prompt.txt' \
               'extracted_status_instances.csv' 'extracted_query_states.csv' 'extracted_edges.csv' \
               'derive_meta.json' 'DEVIATIONS.md'; do
      for f in "$ROUNDIR/extracted_status"/$pat; do
        [[ -e "$f" ]] && cp "$f" "$ROOT/outputs/extracted_status/"
      done
    done
    if [[ -d "$ROUNDIR/extracted_status/openweight" ]]; then
      mkdir -p "$ROOT/outputs/extracted_status/openweight"
      cp -r "$ROUNDIR/extracted_status/openweight/"/. "$ROOT/outputs/extracted_status/openweight/" 2>/dev/null || true
    fi
  fi
else
  echo "NOTE: outputs/ not present; building the snapshot without per-run predictions (see SUPPLEMENTARY_CONTENTS.md)"
fi

if [[ ${#EXTRAS[@]} -gt 0 ]]; then
  {
    printf '\n## Additional material\n\n'
    for d in "${EXTRAS[@]}"; do printf -- '- `extra/%s/`\n' "$(basename "$d")"; done
  } >> "$ROOT/README.md"
fi

PATTERNS='[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
PATTERNS+='|github\.com/[A-Za-z0-9_.-]+|gitlab\.com/[A-Za-z0-9_.-]+'
PATTERNS+='|orcid\.org|[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]'
PATTERNS+='|/home/[a-z]|/Users/[A-Za-z]|Signed-off-by|Co-Authored-By'
[[ -n "${ANON_PATTERNS:-}" ]] && PATTERNS+="|${ANON_PATTERNS}"

status=0
echo "== scanning text files for identifying strings (case-insensitive)"
# ijcai27.sty is the official IJCAI-27 author-kit style file (byte-identical
# to the public kit, see paper/VENUE.md); its comments contain the upstream
# template maintainers' e-mail addresses, which are not author identifiers.
if hits="$(grep -rIniE --binary-files=without-match --exclude=ijcai27.sty -e "$PATTERNS" "$ROOT" 2>/dev/null)"; then
  # One documented exception (R8): the real U.S. Supreme Court case name
  # "Samsung Electronics Co. v. Apple Inc." (580 U.S. 53, 2016) is a public
  # party name in the CourtListener case-metadata export, not an author
  # identifier; every other hit still fails the scan.
  hits_filtered="$(printf '%s\n' "$hits" | grep -vE 'external_scotus_cases\.csv:[0-9]+:[0-9]+,Samsung Electronics Co\. v\. Apple Inc\.,' || true)"
  if [[ -n "$hits_filtered" ]]; then
    printf '%s\n' "$hits_filtered" | sed "s|$ROOT/||" | cut -c1-200
    status=1
  else
    echo "scan exception applied: 1 real public SCOTUS case-name row (Samsung Electronics Co. v. Apple Inc.)"
  fi
fi

echo "== scanning Office (xlsx/docx/pptx) XML parts for identifying strings (case-insensitive)"
if ! python3 - "$ROOT" "$PATTERNS" <<'PY'
import re, sys, zipfile
from pathlib import Path
root, patterns = Path(sys.argv[1]), sys.argv[2]
rx = re.compile(patterns, re.IGNORECASE)
clean = True
for p in sorted(root.rglob("*")):
    if p.suffix.lower() not in {".xlsx", ".docx", ".pptx"}:
        continue
    try:
        with zipfile.ZipFile(p) as z:
            for name in z.namelist():
                if not name.endswith(".xml"):
                    continue
                text = z.read(name).decode("utf-8", errors="ignore")
                for m in rx.finditer(text):
                    clean = False
                    print(f"{p.relative_to(root)} :: {name} :: {m.group(0)}")
    except zipfile.BadZipFile:
        clean = False
        print(f"bad zip: {p.relative_to(root)}")
sys.exit(0 if clean else 1)
PY
then
  status=1
fi

echo "== checking file metadata that grep cannot read"
while IFS= read -r -d '' f; do
  case "$f" in
    *.pdf)
      if command -v pdfinfo >/dev/null 2>&1; then
        meta="$(pdfinfo "$f" 2>/dev/null | grep -E '^(Author|Creator|Producer|Title):' | sed 's/^[A-Za-z]*: *//' | tr -d '[:space:]' || true)"
        [[ -n "$meta" ]] && { echo "PDF metadata present: ${f#"$ROOT"/}"; status=1; }
      else
        echo "not scanned (pdfinfo missing): ${f#"$ROOT"/}"
      fi ;;
    *.docx|*.xlsx|*.pptx|*.png|*.jpg|*.jpeg|*.zip|*.gz|*.parquet)
      echo "not scanned (binary, check metadata by hand): ${f#"$ROOT"/}" ;;
  esac
done < <(find "$ROOT" -type f -print0)

if [[ $status -ne 0 ]]; then
  echo "FAILED: identifying strings or metadata found; no zip written." >&2
  exit 1
fi

(cd "$ROOT" && find . -type f | sort) | sed 's|^\./||' > "$ROOT/MANIFEST.txt"
mkdir -p "$(dirname "$OUT")"
rm -f "$OUT"
python3 - "$STAGE" "$OUT" <<'PY'
import sys, zipfile
from pathlib import Path
stage, out = Path(sys.argv[1]), Path(sys.argv[2])
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted((stage / "supplementary").rglob("*")):
        if p.is_file():
            zi = zipfile.ZipInfo.from_file(p, p.relative_to(stage))
            zi.date_time = (1980, 1, 1, 0, 0, 0)  # drop modification times
            zi.external_attr = 0o644 << 16
            z.writestr(zi, p.read_bytes(), zipfile.ZIP_DEFLATED)
PY
echo "OK: $(wc -l < "$ROOT/MANIFEST.txt") files -> $OUT"
