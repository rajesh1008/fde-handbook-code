"""Lab tests for the Definitive Edition Chapter 6 tender-scoring lab (de_tender_scoring.py)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(arg):
    return subprocess.run([sys.executable, os.path.join(HERE, "de_tender_scoring.py"), arg], capture_output=True,
                          text=True, check=True, cwd=HERE).stdout


def test_reversal_only_under_relative_formula():
    out = run("reversal")
    assert out.count("REVERSED") == 1 and out.count("unchanged") == 2


def test_point_values():
    out = run("value")
    assert "$   30,000 a point" in out and "ILLUSTRATIVE" not in out
