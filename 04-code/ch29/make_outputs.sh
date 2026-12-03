#!/usr/bin/env bash
# Regenerates every output shown in Chapter 29 (deterministic stand-in data; nothing here is Caldwell's).
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
export PYTHONDONTWRITEBYTECODE=1
mkdir -p output
for s in why_not_enough layers rules faithfulness scenarios failure_injection control streams month evidence; do $PY $s.py > output/$s.txt; done
$PY de_promote.py > output/de_promote.txt
for v in a b c; do echo "== tryit $v"; $PY tryit.py $v; done > output/tryit.txt
$PY -m pytest -q -p no:cacheprovider test_ch29.py ../fieldkit/tests > output/tests.txt 2>&1 || { cat output/tests.txt; exit 1; }
tail -1 output/tests.txt
