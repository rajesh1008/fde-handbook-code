"""DE-021 (backfill B1) lab tests for Chapter 11: the page-image outputs the chapter quotes are reproducible."""
import subprocess, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent


def run(arg):
    return subprocess.run([sys.executable, str(HERE / "de_b1_pages.py"), arg], capture_output=True, text=True, check=True).stdout


def test_outputs_match_the_stored_files():
    for arg in ("route", "lineage"):
        assert run(arg) == (HERE / "output" / f"de_b1_{arg}.txt").read_text()


def test_outputs_carry_the_synthetic_label():
    assert all("Labeled synthetic" in run(a) for a in ("route", "lineage"))
