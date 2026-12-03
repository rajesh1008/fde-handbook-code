#!/usr/bin/env bash
# Regenerate every listing output in output/. Deterministic: no randomness, no network.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
for c in kickoff day12 day40 champions three oakley status series architects; do $PY lab.py $c > output/$c.txt; done
for t in 1 2 3; do $PY tryit.py $t > output/tryit_$t.txt; done
$PY -m pytest -q test_ch11.py > output/pytest.txt 2>&1 || true
# Definitive Edition labs (Chapter 5)
for c in v0 v1 load; do $PY de_change_impact.py $c > output/de_change_$c.txt; done
for c in ladder share series; do $PY de_adoption_measures.py $c > output/de_adoption_$c.txt; done
$PY -m pytest -q test_de_ch05_labs.py > output/de_tests.txt 2>&1 || true
echo "outputs written"
