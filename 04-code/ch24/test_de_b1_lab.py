"""DE-021 (backfill B1) lab tests for Chapter 13: the outputs the chapter quotes are reproducible."""
import subprocess, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent


def run(arg):
    return subprocess.run([sys.executable, str(HERE / "de_b1_surface.py"), arg], capture_output=True, text=True, check=True).stdout


def test_outputs_match_the_stored_files():
    for arg in ("plan", "study", "a11y", "voice", "photos"):
        assert run(arg) == (HERE / "output" / f"de_b1_{arg}.txt").read_text()


def test_every_output_carries_the_synthetic_label():
    for arg in ("plan", "study", "a11y", "voice", "photos"):
        assert "Labeled synthetic" in run(arg)
