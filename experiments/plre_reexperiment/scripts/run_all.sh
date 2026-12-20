#!/usr/bin/env bash
# Run every single-call PLRE condition, B5, and the metrics.
set -euo pipefail
cd "$(dirname "$0")"

INPUT="${1:-../data/plre_test_100.confirmed.jsonl}"
if [[ ! -f "$INPUT" ]]; then
  echo "Missing $INPUT: pass a pair file, e.g. ../data/plre_test_100.confirmed.jsonl (see ../data/README_DATA.md)." >&2
  exit 1
fi

python run_plre_infer.py --input "$INPUT" \
  --systems vigil_full,gate_only,vigil_no_gate,date_filter,posthoc_filter
python run_b5_plre.py --input "$INPUT"
python compute_metrics.py --data "$INPUT" --pred-glob "../outputs/preds_*.jsonl" \
  --reference vigil_full --seed 0 --n-boot 10000 | tee ../outputs/metrics_seed0.txt
# Across-seed summary for every seed in PLRE_SEEDS (default 0,1,2,3,4).
python multi_seed_summary.py --data "$INPUT" --preds-dir ../outputs \
  --seeds "${PLRE_SEEDS:-0,1,2,3,4}" --reference vigil_full \
  --out ../outputs/metrics_multiseed.txt
python error_analysis.py --data "$INPUT" --pred-glob "../outputs/preds_*.jsonl" --seed 0
python analyze_label_effect.py --data "$INPUT" --preds-dir ../outputs --seed 0 \
  --out ../outputs/label_effect_seed0.md --csv ../outputs/label_effect_seed0.csv
python analyze_mechanism.py --data "$INPUT" --preds-dir ../outputs --seeds 0 \
  --out-dir ../outputs

# Additional experiments reported in Appendix I.4-I.5 (run separately; see README):
#   prompt-matched gate:  PLRE_OUT_DIR=../outputs/matched_gate PLRE_SEEDS=0 \
#       python run_plre_infer.py --input "$INPUT" --systems gate_only_matched
#   cross-model check:    python run_crossmodel.py --provider gemini \
#       --model gemini-3.5-flash-lite --model-slug gemini-3.5-flash-lite --seeds 0,1
#   offline summaries:    python analyze_matched_gate.py --data "$INPUT" --out-dir ../outputs \
#                             --out ../outputs/matched_gate_summary.md --csv ../outputs/matched_gate_summary.csv
#                         python analyze_crossmodel.py --data "$INPUT" --preds-dir ../outputs \
#                             --cross-dir ../outputs/crossmodel --out ../outputs/crossmodel_summary.md \
#                             --csv ../outputs/crossmodel_summary.csv
#   CourtListener audit:  python audit_courtlistener.py --registry ../data/authorities_2020_2025.csv --out-dir ../outputs
