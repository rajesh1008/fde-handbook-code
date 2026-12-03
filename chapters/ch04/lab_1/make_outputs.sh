#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
mkdir -p output
for s in five_questions run_coverage failure_interview_vs_shadow tracer exceptions volumes permissions de_discovery_saturation de_observation_plan; do
  $PY $s.py >| output/$s.txt
done
for i in a b c; do $PY tryit.py $i >| output/try_$i.txt; done
$PY -m pytest -q test_ch06.py >| output/tests.txt
$PY -m pytest -q test_de_ch04_labs.py >| output/de_tests.txt
echo done
