"""Lab tests for the Definitive Edition Chapter 6 pass-rule lab (de_pass_rules.py)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(arg):
    return subprocess.run([sys.executable, os.path.join(HERE, "de_pass_rules.py"), arg], capture_output=True,
                          text=True, check=True, cwd=HERE).stdout


def test_rules_read_the_signed_criteria():
    out = run("rules")
    assert "C-01        97.0%   500   <= 15 wrong           <= 8 wrong" in out
    assert "impossible" in out.splitlines()[3]


def test_c02_needs_598_matched_documents():
    assert "demonstrate 99.5%: 598" in run("c02")


def test_fields_label_the_stand_in():
    out = run("fields")
    assert "stand-in" in out and "1567 independent fields" in out
