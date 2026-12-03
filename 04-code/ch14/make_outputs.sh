#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
mkdir -p output
for s in rooms classify_pipeline five_day_run day_five scope_doc_run tryit; do
  $PY $s.py >| output/$s.txt
done
$PY five_day_run.py --no-fax >| output/five_day_run_nofax.txt
$PY -m pytest -q test_ch14.py >| output/tests.txt
for m in coverage lint volume; do $PY de_week_miss.py $m >| output/de_week_$m.txt; done
$PY -m pytest -q -p no:cacheprovider test_de_ch08_labs.py >| output/de_tests.txt 2>&1 || { cat output/de_tests.txt; exit 1; }
echo done
