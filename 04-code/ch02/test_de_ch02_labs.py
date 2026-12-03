"""Definitive Edition Chapter 2 labs: the printed numbers the chapter quotes."""
import subprocess, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import de_unit_economics as ue  # noqa: E402
from fieldkit.unit_economics import ledgers, breakeven_review_share  # noqa: E402


def test_caldwell_workload_derivations():
    w, profiles, acv, minutes, exc = ue.caldwell()
    assert round(minutes, 2) == 9.53
    assert round(exc, 1) == 17.7
    assert round(ledgers(w, profiles[0], acv).labor_before) == 108146   # 2,351 h x $46


def test_one_sided_health_is_reproduced():
    w, profiles, acv, *_ = ue.caldwell()
    m3 = ledgers(w, profiles[1], acv)
    assert m3.customer_net < 0 < m3.vendor_margin
    assert round(breakeven_review_share(w, profiles[1], acv), 2) == 0.29
    assert breakeven_review_share(w, profiles[2], acv) is None


def test_scripts_run_and_match_committed_output():
    for s in ("de_unit_economics", "de_demo_evidence"):
        out = subprocess.run([sys.executable, os.path.join(HERE, s + ".py")], capture_output=True, text=True, check=True).stdout
        with open(os.path.join(HERE, "output", s + ".txt")) as f:
            assert out == f.read()
