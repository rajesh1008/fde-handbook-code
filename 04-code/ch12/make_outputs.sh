#!/bin/sh
# Regenerate every captured output of the Chapter 12 lab.
cd "$(dirname "$0")"
PY=${PY:-python3}
for s in triage_run crosswalk_run extract_run failure_contradiction panel_run five_moves_run safety_net_run after_award; do
  $PY $s.py > output/$s.txt
done
for n in 1 2 3; do $PY tryit.py $n > output/tryit_$n.txt; done
# Definitive Edition lab (Chapter 6)
for c in reversal value; do $PY de_tender_scoring.py $c > output/de_tender_$c.txt; done
$PY -m pytest -q test_de_ch06_labs.py > output/de_tests.txt 2>&1 || true
