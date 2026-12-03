#!/usr/bin/env bash
# Regenerates every output Chapter 1 quotes (weeklog lab and the Definitive Edition need diagnostic). No model calls.
# output/pytest.txt is kept as captured for the original chapter (it recorded a wider test run); tests.txt is new.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
export PYTHONPATH="$(cd ../fieldkit && pwd)${PYTHONPATH:+:$PYTHONPATH}"
mkdir -p output
$PY make_weeks.py >| output/make_weeks.txt
$PY weeklog.py a >| output/week_a.txt
$PY weeklog.py b >| output/week_b.txt
$PY weeklog.py compare >| output/compare.txt
$PY weeklog.py greystone >| output/greystone.txt
$PY need_diagnostic.py all >| output/need_all.txt
$PY need_diagnostic.py tidewater >| output/need_tidewater.txt
$PY -m pytest -q -p no:cacheprovider test_need_diagnostic.py >| output/need_pytest.txt 2>&1
$PY -m pytest -q -p no:cacheprovider test_weeklog.py test_need_diagnostic.py 2>&1 | tail -1 | sed -E 's/ in [0-9.]+s//' >| output/tests.txt
echo done
