#!/usr/bin/env bash
# Regenerates every output Chapter 33 quotes. Deterministic: same seeds, same numbers. No model calls.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
mkdir -p output
for s in classify evidence monitor validator review pyramid_run; do
  "$PY" "$s.py" > "output/$s.txt"
done
"$PY" pack.py v1 > output/pack_v1.txt
"$PY" pack.py v2 > output/pack_v2.txt
for p in a b c; do "$PY" tryit.py "$p" > "output/tryit_$p.txt"; done
for s in fairness contest purposes retention cards crosswalk public; do "$PY" de_governance.py "$s" > "output/de_$s.txt"; done
"$PY" -m pytest -q -p no:cacheprovider test_ch33.py test_de_ch21_lab.py ../fieldkit/tests > output/tests.txt 2>&1 || { cat output/tests.txt; exit 1; }
tail -1 output/tests.txt
