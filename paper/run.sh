#!/usr/bin/env bash
# Build the IJCAI 2027 submission PDF (9-page ceiling: at most 7 pages of body
# plus up to 2 pages for references / Ethical Statement / Use of AI) from
# ijcai_main.tex -> main.pdf.
#
# Uses pdflatex + bibtex when available (official IJCAI-27 toolchain, Times via
# the PSNFSS `times` package); otherwise falls back to tectonic (XeTeX), which
# uses the metric-compatible Liberation Serif Times clone.
# SOURCE_DATE_EPOCH fixes the PDF CreationDate to 2026-12-30 00:00 UTC, which is
# timezone-free (-00'00') and reproducible.
set -euo pipefail
cd "$(dirname "$0")"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1798588800}"

if command -v pdflatex >/dev/null 2>&1; then
  pdflatex -interaction=nonstopmode ijcai_main.tex
  bibtex ijcai_main
  pdflatex -interaction=nonstopmode ijcai_main.tex
  pdflatex -interaction=nonstopmode ijcai_main.tex
  pdflatex -interaction=nonstopmode ijcai_main.tex
  cp -f ijcai_main.pdf main.pdf
  rm -f ijcai_main.aux ijcai_main.log ijcai_main.out ijcai_main.blg
else
  TECTONIC="${TECTONIC:-}"
  if [ -z "$TECTONIC" ]; then
    if command -v tectonic >/dev/null 2>&1; then
      TECTONIC=tectonic
    elif [ -x /workspace/.tools/tectonic ]; then
      TECTONIC=/workspace/.tools/tectonic
    else
      echo "error: neither pdflatex nor tectonic is available" >&2
      exit 1
    fi
  fi
  rm -rf .tectonic_out && mkdir -p .tectonic_out
  "$TECTONIC" -X compile ijcai_main.tex --outdir .tectonic_out
  cp -f .tectonic_out/ijcai_main.pdf main.pdf
  rm -rf .tectonic_out
fi
ls -l main.pdf
