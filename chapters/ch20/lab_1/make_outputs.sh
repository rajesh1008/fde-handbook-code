#!/usr/bin/env bash
# Regenerates every output the chapter quotes. Deterministic: same data, same numbers.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
mkdir -p output
for s in pack_check triage evidence_map threat_model dataflows review remediation gatestack answer_cards; do
  "$PY" "$s.py" > "output/$s.txt"
done
for p in a b c; do "$PY" tryit.py "$p" > "output/tryit_$p.txt"; done
for s in mcp suite memory supply threat incident; do "$PY" de_security.py "$s" > "output/de_$s.txt"; done
"$PY" -m pytest -q -p no:cacheprovider test_ch32.py test_de_ch20_lab.py ../fieldkit/tests > output/tests.txt 2>&1 || { cat output/tests.txt; exit 1; }
tail -1 output/tests.txt
