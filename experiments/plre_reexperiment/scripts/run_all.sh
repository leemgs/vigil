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
python error_analysis.py --data "$INPUT" --pred-glob "../outputs/preds_*.jsonl" --seed 0
python analyze_label_effect.py --data "$INPUT" --preds-dir ../outputs --seed 0 \
  --out ../outputs/label_effect_seed0.md --csv ../outputs/label_effect_seed0.csv
python analyze_mechanism.py --data "$INPUT" --preds-dir ../outputs --seeds 0 \
  --out-dir ../outputs
