"""Tests for fieldkit.need (Definitive Edition, Chapter 1)."""
import math
import pytest
from fieldkit.need import (Case, Tri, DIMENSIONS, complexity_index, breakeven_uplift, diagnose,
                           simulate, sensitivity)


def base(**kw):
    c = dict(name="t", provenance="test", preconditions=dict(owner=True, workflow=True, data_path=True, authority=True),
             scores={d: 2 for d in DIMENSIONS}, outcome_level=2, self_serve_peers=0,
             annual_value=Tri(1e6, 1e6, 1e6), horizon_years=3, fde_hours=Tri(2000, 2000, 2000), loaded_rate=150,
             p_with=Tri(0.7, 0.7, 0.7), p_without=Tri(0.1, 0.1, 0.1), acv=1e6, contract_years=3)
    c.update(kw)
    return Case(**c)


def test_complexity_bounds_and_weights():
    assert complexity_index({d: 0 for d in DIMENSIONS}) == 0
    assert complexity_index({d: 3 for d in DIMENSIONS}) == 1
    assert math.isclose(complexity_index({d: 2 for d in DIMENSIONS}), 2 / 3)
    with pytest.raises(ValueError):
        complexity_index({d: 4 for d in DIMENSIONS})
    with pytest.raises(ValueError):
        complexity_index({"integration_surfaces": 1})


def test_breakeven_closed_form():
    # dp* = h r / (V T) = 2000*150 / (1e6*3) = 0.1
    assert math.isclose(breakeven_uplift(2000, 150, 1e6, 3), 0.1)
    assert breakeven_uplift(1, 1, 0, 3) == float("inf")


def test_fixed_inputs_give_exact_net_value():
    cust, vend = simulate(base(), draws=50)
    # N = (0.7-0.1)*1e6*3 - 2000*150 = 1.8e6 - 3e5 = 1.5e6, identical every draw
    assert all(math.isclose(x, 1.5e6) for x in cust)
    assert all(math.isclose(x, 1.5e6) for x in vend)


def test_monte_carlo_mean_matches_closed_form():
    c = base(annual_value=Tri(5e5, 1e6, 2e6), fde_hours=Tri(1000, 2000, 4000),
             p_with=Tri(0.6, 0.7, 0.8), p_without=Tri(0.05, 0.1, 0.2))
    cust, _ = simulate(c, draws=40000, seed=11)
    expected = (c.p_with.mean - c.p_without.mean) * c.annual_value.mean * 3 - c.fde_hours.mean * 150
    assert abs(sum(cust) / len(cust) - expected) / expected < 0.02


def test_deterministic_with_seed():
    c = base(annual_value=Tri(5e5, 1e6, 2e6))
    assert diagnose(c, seed=3).p_positive == diagnose(c, seed=3).p_positive


def test_preconditions_dominate():
    d = diagnose(base(preconditions=dict(owner=False, workflow=True, data_path=True, authority=True)))
    assert d.verdict == "NOT READY" and d.failed_preconditions == ["owner"]


def test_self_serve_needs_low_K_and_peers():
    low = {d: 0 for d in DIMENSIONS}
    assert diagnose(base(scores=low, self_serve_peers=3)).verdict == "SELF-SERVE"
    # low complexity but no peer evidence is not self-serve
    assert diagnose(base(scores=low, self_serve_peers=0)).verdict != "SELF-SERVE"


def test_capability_buyer_is_integration_project():
    assert diagnose(base(outcome_level=1)).verdict == "INTEGRATION PROJECT"


def test_probe_when_economics_fail():
    d = diagnose(base(annual_value=Tri(5e4, 1e5, 1.5e5)))
    assert d.verdict == "TIME-BOXED PROBE"


def test_vendor_customer_disagreement_is_reported():
    d = diagnose(base(annual_value=Tri(5e4, 1e5, 1.5e5), acv=5e5))
    assert d.verdict == "TIME-BOXED PROBE"
    assert any("disagree" in r for r in d.reasons)


def test_sensitivity_monotone_in_value():
    c = base(annual_value=Tri(5e4, 1.5e5, 3e5), fde_hours=Tri(800, 1200, 2000))
    ps = [p for _, p in sensitivity(c, "annual_value", draws=3000)]
    assert ps == sorted(ps)


def test_tri_validation():
    with pytest.raises(ValueError):
        Tri(3, 2, 1)
