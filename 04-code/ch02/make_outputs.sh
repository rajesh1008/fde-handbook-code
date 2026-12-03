#!/usr/bin/env bash
# Regenerates every output Chapter 2 quotes (original Chapter 2 labs plus the Definitive Edition additions).
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
mkdir -p output
for s in run_margin hours_ledger integration_tax failure_tm_on_fixed pilot_cost gate_timeline de_unit_economics de_demo_evidence; do
  $PY $s.py >| output/$s.txt
done
for v in 1 2 3; do $PY try_it.py $v >| output/try_$v.txt; done
$PY -m pytest -q test_ch02.py test_de_ch02_labs.py 2>&1 | tail -1 | sed -E 's/ in [0-9.]+s//' >| output/tests.txt
echo done
