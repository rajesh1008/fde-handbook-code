"""Tests for fieldkit.evalfirst and fieldkit.rangecheck (Definitive Edition, Chapter 7)."""
import math
import random
from fieldkit import evalfirst as E, rangecheck as R, acceptance as A
from fieldkit.integration import Inventory, Line


def test_zero_silent_is_not_zero_rate():
    r = E.StepResult("p", "det", 379, 21, 0)
    lo, hi = E.silent_interval(r)
    assert lo == 0.0 and 0.009 < hi < 0.0093
    assert abs(E.silent_upper(r) - (1 - 0.05 ** (1 / 400))) < 1e-6   # exact bound for zero failures


def test_interval_brackets_observed_rate():
    r = E.StepResult("s", "frontier", 367, 16, 17)
    lo, hi = E.silent_interval(r)
    assert lo < 17 / 400 < hi and round(lo, 4) == 0.0249 and round(hi, 4) == 0.0672


def test_docs_to_show_matches_acceptance():
    assert E.docs_to_show(0.005) == A.zero_failure_n(0.995) == 598
    assert E.docs_to_show(0.01) == 299


def test_contract_risks():
    c = E.contract_for("doc type", "small", 0.02, 0.04, "o", "s")
    assert (c.n, c.c) == (781, 22)
    assert c.pass_at_target >= 0.95 and c.pass_at_worse <= 0.05


def test_lint_refuses_missing_contract_and_scorer():
    c = E.contract_for("summary", "frontier", 0.03, 0.06, "owner", "")
    out = E.lint([("summary", "frontier"), ("loss", "small"), ("parse", "det")], [c])
    assert "loss: small step with no evaluation contract" in out
    assert "summary: contract has no scorer" in out
    assert not any(x.startswith("parse") for x in out)


def test_label_hours_uses_largest_set():
    a = E.contract_for("a", "small", 0.02, 0.04, "o", "s"); b = E.contract_for("b", "small", 0.03, 0.06, "o", "s")
    h = E.label_hours([a, b], {"a": 1.0, "b": 6.0})
    assert h["b"] == 781 * 6 / 60 and h["a"] == 781 / 60


def test_tri_inv_endpoints_and_mode():
    assert R.tri_inv(0.0, 10, 20, 40) == 10 and abs(R.tri_inv(1.0, 10, 20, 40) - 40) < 1e-9
    assert abs(R.tri_inv(1 / 3, 10, 20, 40) - 20) < 1e-9        # F(mode) = (20 - 10) / 30


def test_tri_inv_mean():
    rng = random.Random(1); xs = [R.tri_inv(rng.random(), 10, 20, 40) for _ in range(40000)]
    assert abs(sum(xs) / len(xs) - 70 / 3) < 0.15


def _inv():
    inv = Inventory("T", (90, 100, 120), day=1)
    for i in range(12):
        inv.add(Line(f"L{i}", "formats", "s", "w", 10, 20, 40, "direct customer fact", "fact"))
    return inv


def test_rho_zero_matches_independent_simulation():
    inv = _inv(); a = inv.simulate(); b = R.simulate_shared(inv, 0.0)
    assert abs(a.hours.p50 - b.p50) / a.hours.p50 < 0.01 and abs(a.hours.p90 - b.p90) / a.hours.p90 < 0.01


def test_correlation_widens_not_shifts():
    inv = _inv(); a, b = R.simulate_shared(inv, 0.0), R.simulate_shared(inv, 0.6)
    assert b.p90 - b.p10 > 1.5 * (a.p90 - a.p10)
    assert abs(b.p50 - a.p50) / a.p50 < 0.03


def test_calibration_check_exact():
    r = R.calibration_check(10, 2, 0.25)
    assert abs(r.false_alarm - (1 - sum(math.comb(10, k) * 0.1 ** k * 0.9 ** (10 - k) for k in range(3)))) < 1e-12
    assert round(r.detection, 3) == 0.474
    assert round(R.inside_fewer_than(8, 10, 0.8), 3) == 0.322


def test_engagements_needed():
    e = R.engagements_needed(0.25, 0.10, 0.10, 0.80)
    assert (e.n, e.max_above) == (31, 5) and e.false_alarm <= 0.10 and e.detection >= 0.80
    smaller = R.calibration_check(30, 5, 0.25)
    assert smaller.detection < 0.80 or smaller.false_alarm > 0.10
