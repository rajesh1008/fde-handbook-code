"""Tests for fieldkit.privmeasure (Definitive Edition, Chapter 9)."""
import pytest
from fieldkit import privmeasure as P, acceptance as A


def test_optimistic_six_and_twenty_match_clopper():
    six = P.optimistic_interval(6)
    lo, hi = A.clopper_pearson(0, 6)
    assert six.successes == six.n == 6 and six.rate == 1.0
    assert (six.lo, six.hi) == (lo, hi)
    assert six.lower_one_sided == A.accuracy_lower_bound(0, 6)
    assert 0.540 < six.lo < 0.542 and six.hi == 1.0
    twenty = P.optimistic_interval(20)
    assert 0.831 < twenty.lo < 0.832 and twenty.hi == 1.0


def test_six_perfect_interval_includes_sixty_and_eighty():
    iv = P.optimistic_interval(6)
    assert iv.lo < 0.60 < iv.hi and iv.lo < 0.80 < iv.hi


def test_twenty_perfect_sits_just_above_eighty():
    iv = P.optimistic_interval(20)
    assert iv.lo > 0.80 and iv.hi == 1.0
    # A single miss, if it occurred, would put 80% back inside the interval.
    miss = P.rate_interval(19, 20)
    assert miss.lo < 0.80 < miss.hi


def test_rate_interval_rejects_bad_counts():
    with pytest.raises(ValueError):
        P.rate_interval(7, 6)
    with pytest.raises(ValueError):
        P.rate_interval(0, 0)
    with pytest.raises(ValueError):
        P.optimistic_interval(0)


def test_n_to_tell_eighty_from_sixty_is_sixty_items():
    plan = P.n_to_tell(0.80, 0.60)
    assert plan.n == 60 and plan.c == 17
    assert plan.vendor_risk <= 0.05 and plan.customer_risk <= 0.05
    assert P.can_tell(60, 0.80, 0.60)
    assert not P.can_tell(6, 0.80, 0.60)
    assert not P.can_tell(20, 0.80, 0.60)
    assert P.can_tell(0, 0.80, 0.60) is False
    with pytest.raises(ValueError):
        P.can_tell(-1, 0.80, 0.60)


def test_suppress_under_k_drops_small_groups_only():
    rows = (
        [{"town": "A", "loss_type": "AUTO"}] * 5
        + [{"town": "B", "loss_type": "AUTO"}] * 4
        + [{"town": "A", "loss_type": "FIRE"}] * 6
    )
    s = P.suppress_under_k(rows, ("town", "loss_type"), k=5)
    assert s.total == 15 and s.kept == 11 and s.suppressed == 4
    assert s.groups_kept == 2 and s.k == 5
    assert abs(s.share - 4 / 15) < 1e-15
    with pytest.raises(ValueError):
        P.suppress_under_k(rows, ("town",), k=0)


def test_suppress_empty_and_all_kept():
    empty = P.suppress_under_k([], ("town",), k=5)
    assert empty.total == empty.kept == empty.suppressed == empty.groups_kept == 0
    rows = [{"g": "x"}] * 5
    s = P.suppress_under_k(rows, ("g",), k=5)
    assert s.suppressed == 0 and s.kept == 5 and s.groups_kept == 1
