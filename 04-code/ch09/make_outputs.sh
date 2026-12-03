#!/usr/bin/env bash
# Regenerates every output Chapter 9 quotes. Prices, latencies and model error rates are seeded stand-ins.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
mkdir -p output
for s in classify_all compounding intake_paths cost_run accuracy_run ltv_failure frontier_steps; do $PY $s.py >| output/$s.txt; done
for v in 1 2 3; do $PY tryit.py $v >| output/tryit_$v.txt; done
$PY -m pytest -q -p no:cacheprovider test_ch09.py 2>&1 | tail -1 | sed -E 's/ in [0-9.]+s//' >| output/tests.txt
# Definitive Edition Chapter 7: evaluation-first lab
for m in bounds contracts hours; do $PY de_eval_first.py $m >| output/de_eval_$m.txt; done
$PY -m pytest -q -p no:cacheprovider test_de_ch07_labs.py >| output/de_tests.txt 2>&1 || { cat output/de_tests.txt; exit 1; }
echo done
