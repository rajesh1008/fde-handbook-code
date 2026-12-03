"""Regression tests for Chapter 22 Definitive Edition lab (04-code/ch34/de_procurement.py)."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SUBCOMMANDS = ("questionnaire", "sow", "risks", "gates", "expiry", "change", "delay", "approval")


def test_all_subcommands_match_stored_outputs():
    for cmd in SUBCOMMANDS:
        proc = subprocess.run(
            [sys.executable, str(HERE / "de_procurement.py"), cmd],
            cwd=str(HERE),
            capture_output=True,
            text=True,
            check=True,
        )
        stored = (HERE / "output" / f"de_{cmd}.txt").read_text()
        assert proc.stdout == stored, f"output drift for {cmd}"


def test_invalid_subcommand_exits_nonzero():
    proc = subprocess.run(
        [sys.executable, str(HERE / "de_procurement.py"), "unknown_cmd"],
        cwd=str(HERE),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 2
