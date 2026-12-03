#!/bin/sh
# Regenerate every listing output in Chapter 10 from the lab (deterministic stand-ins, seeded).
cd "$(dirname "$0")"; PY=${PY:-python3}
for f in estimate_all failure_denied_api ranges customer_page phasing; do $PY $f.py > output/$f.txt; done
for t in a b c; do $PY tryit.py $t > output/tryit_$t.txt; done
# Definitive Edition Chapter 7: range-check lab
for m in shared customers calibration; do $PY de_range_check.py $m > output/de_range_$m.txt; done
$PY -m pytest -q -p no:cacheprovider test_de_ch07_labs.py > output/de_tests.txt 2>&1 || { cat output/de_tests.txt; exit 1; }
