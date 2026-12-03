"""Tests for the Definitive Edition Chapter 7 range-check lab (de_range_check.py)."""
import _path  # noqa: F401
from inventories import pennant
from fieldkit import rangecheck as R


def test_rho_zero_reproduces_listing():
    inv = pennant(); a = inv.simulate(); b = R.simulate_shared(inv, 0.0)
    assert round(a.tax.p10, 2) == round(b.tax_p10, 2) == 2.90
    assert abs(a.tax.p90 - b.tax_p90) < 0.01


def test_pennant_widens_with_rho():
    inv = pennant(); s = [R.simulate_shared(inv, r) for r in (0.0, 0.4)]
    assert s[1].p90 > s[0].p90 + 100 and s[1].p10 < s[0].p10 - 100
    assert s[1].ratio < 1.5
