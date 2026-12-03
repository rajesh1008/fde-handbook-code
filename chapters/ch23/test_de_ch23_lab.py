"""Regression tests for Chapter 23 Definitive Edition lab (04-code/ch38/de_secworkshop.py)."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def test_secworkshop_outputs_match():
    for cmd in ("q2e", "supplychain", "defeaters"):
        proc = subprocess.run(
            [sys.executable, str(HERE / "de_secworkshop.py"), cmd],
            cwd=str(HERE),
            capture_output=True,
            text=True,
            check=True,
        )
        assert proc.stdout == (HERE / "output" / f"de_{cmd}.txt").read_text()
