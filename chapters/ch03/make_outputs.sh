#!/usr/bin/env bash
# Regenerates every output Chapter 3 quotes (original labs plus the Definitive Edition additions). The demo model is a deterministic stand-in; no model is called.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
export PYTHONPATH="$(cd ../fieldkit && pwd)${PYTHONPATH:+:$PYTHONPATH}"
mkdir -p output
for s in day2_demo_score day5_status day6_promises de_first_week_path de_action_inventory; do $PY $s.py >| output/$s.txt; done
for v in a b c; do $PY tryit.py $v >| output/tryit_$v.txt; done
$PY -m pytest -q -p no:cacheprovider test_de_ch03_labs.py 2>&1 | tail -1 | sed -E 's/ in [0-9.]+s//' >| output/tests.txt
echo done
