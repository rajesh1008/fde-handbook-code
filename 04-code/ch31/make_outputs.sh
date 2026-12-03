#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
export PYTHONDONTWRITEBYTECODE=1
mkdir -p output
for s in walkthrough tree failure_injection shadow_run scorecard memory; do $PY $s.py > output/$s.txt; done
$PY tryit.py abc > output/tryit.txt
for s in contract trajectory review; do $PY de_workshop.py $s > output/de_$s.txt; done
$PY -m pytest -q -p no:cacheprovider test_ch31.py test_de_ch19_lab.py ../fieldkit/tests > output/tests.txt 2>&1 || { cat output/tests.txt; exit 1; }
tail -1 output/tests.txt
