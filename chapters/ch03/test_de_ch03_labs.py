"""Chapter 3 Definitive Edition labs: the outputs the chapter quotes."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))


def run(script):
    return subprocess.run([sys.executable, os.path.join(HERE, script)], capture_output=True, text=True, check=True).stdout


def test_path_lab_runs_and_replay_is_earlier():
    out = run("de_first_week_path.py")
    assert "critical path route -> privacy -> firstrun -> gate" in out
    assert "gate on day 35.0" in out and "gate on day 32.0" in out
    assert "P(gate by day 15) = 0%" in out


def test_inventory_lab_v0_findings_v1_clean():
    out = run("de_action_inventory.py")
    assert "3 actions, 15 findings" in out and "4 actions, 0 findings" in out
    assert "NOBODY NAMED" in out
