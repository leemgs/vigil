#!/usr/bin/env bash
# Build the standalone slim appendix (appendices kept out of the moved set:
# human-evaluation protocol, registry audit, 32-scenario check, prospective
# evaluation, mechanism) from 110-appendix-slim.tex -> appendix_slim.pdf.
# This PDF is staged into the anonymous supplementary ZIP by
# experiments/make_supplementary.sh; it is not part of the 9-page submission PDF.
# Uses pdflatex + bibtex when available, otherwise falls back to tectonic.
set -euo pipefail
cd "$(dirname "$0")"
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1798588800}"

if command -v pdflatex >/dev/null 2>&1; then
  pdflatex -interaction=nonstopmode appendix_slim.tex
  bibtex appendix_slim
  pdflatex -interaction=nonstopmode appendix_slim.tex
  pdflatex -interaction=nonstopmode appendix_slim.tex
  mv -f appendix_slim.pdf appendix_slim.pdf.tmp && mv -f appendix_slim.pdf.tmp appendix_slim.pdf
  rm -f appendix_slim.aux appendix_slim.log appendix_slim.out appendix_slim.blg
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
  "$TECTONIC" -X compile appendix_slim.tex --outdir .tectonic_out
  cp -f .tectonic_out/appendix_slim.pdf appendix_slim.pdf
  rm -rf .tectonic_out
fi
ls -l appendix_slim.pdf
