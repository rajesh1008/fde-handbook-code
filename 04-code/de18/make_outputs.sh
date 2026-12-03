#!/usr/bin/env bash
# Regenerates every output shown in Chapter 18 (labeled synthetic Kestrel Review Desk, seed 18).
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=4
mkdir -p output
$PY de_review.py > output/de_review.txt
$PY -m pytest -q -p no:cacheprovider ../fieldkit/tests > output/tests.txt 2>&1 || { cat output/tests.txt; exit 1; }
tail -1 output/tests.txt
