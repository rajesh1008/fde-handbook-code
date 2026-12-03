"""DE-020 lab tests: the printed results of de_security.py (labeled synthetic, case SR-2032, seed 20)."""
import _paths  # noqa: F401
import de_security as L


def out(fn, capsys):
    fn(); return capsys.readouterr().out


def test_mcp_gate_blocks_four_changes(capsys):
    s = out(L.mcp, capsys)
    assert "release gate: blocked (4 blocking changes on 3 servers)" in s and "PA-6: reject (replayed nonce)" in s


def test_suite_totals(capsys):
    s = out(L.suite, capsys)
    assert "4 of 14" in s and "18 of 29" in s and "6 of 29" in s
    assert "4 regressions ['TR-2', 'TR-3', 'TR-4', 'TR-5']" in s and "0 regressions []" in s


def test_memory_gate(capsys):
    s = out(L.memory, capsys)
    assert "influenced 24" in s and "influenced 0" in s and "quoted data 10" in s


def test_supply_chain(capsys):
    s = out(L.supply, capsys)
    assert "allowed: 10 of 15" in s and "CycloneDX 1.7, 14 components" in s
    assert "same MAC verifies: False" in s and "[('builtins', 'print')]" in s


def test_threat_and_incident(capsys):
    assert "residual medium or high: ['TS-02', 'TS-03', 'TS-06', 'TS-08']" in out(L.threat, capsys)
    s = out(L.incident, capsys)
    assert "Playbook (draft), 6 steps: 8 lint errors" in s and "contained by 40 min" in s
