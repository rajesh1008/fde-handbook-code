"""DE-022 lab tests: the printed results of de_governance.py (labeled synthetic, case GV-2122, seed 22)."""
import pathlib
import subprocess
import sys
import _paths  # noqa: F401
import de_governance as L

HERE = pathlib.Path(__file__).resolve().parent


def out(fn, capsys):
    fn(); return capsys.readouterr().out


def test_fairness(capsys):
    s = out(L.fairness, capsys)
    assert "IR 0.875 [0.803, 0.954]" in s and "chosen: M1 device signal removed" in s
    assert "Female                                 207/540  rate 0.383  IR 0.807 [0.703, 0.926]" in s
    assert "2 cells below 4/5" in s and "Fairness decision record v1: 10 findings" in s and "v2: 0 findings" in s


def test_contest(capsys):
    s = out(L.contest, capsys)
    assert "reason findings 40, path findings 8, provenance findings 6" in s
    assert "10 of 40 appealed, 10 replayed from provenance, 4 overturned, 1 past the 30-day deadline" in s


def test_purposes_retention_cards(capsys):
    assert "Purpose register v1: 9 purposes, 7 findings" in out(L.purposes, capsys)
    s = out(L.retention, capsys)
    assert "Retention schedule v1: 15 stores, 8 findings" in s and "v2: 15 stores, 0 findings" in s and "reaches 8 stores" in s
    s = out(L.cards, capsys)
    assert "Cards v1: 3 cards, 9 findings" in s and "Cards v2: 3 cards, 0 findings" in s


def test_crosswalk_and_public(capsys):
    s = out(L.crosswalk, capsys)
    assert "21 controls, 11 findings" in s and "21 controls, 0 findings" in s and "50 mappings (2.38" in s
    s = out(L.public, capsys)
    assert s.count("0 after the overlay") == 4 and "1 items, 0 unmapped" in s


def test_stored_outputs_match_fresh_runs():
    for name in L.FNS:
        fresh = subprocess.run([sys.executable, "de_governance.py", name], cwd=HERE, capture_output=True, text=True, check=True).stdout
        stored = (HERE / "output" / f"de_{name}.txt").read_text()
        assert fresh == stored and fresh.startswith("Labeled synthetic")
