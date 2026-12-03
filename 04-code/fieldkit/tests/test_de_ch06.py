"""Tests for the Definitive Edition Chapter 6 modules: fieldkit.acceptance and fieldkit.tender."""
from math import isclose

from fieldkit.acceptance import (accept_prob, accuracy_lower_bound, binom_cdf, clopper_pearson,
                                 demonstration_rule_c, design_effect, documents_needed, error_upper_bound,
                                 find_plan, point_rule_c, zero_failure_n)
from fieldkit.tender import Bid, Sheet, margin_to_win, point_value, rank, reversal


def test_binom_cdf_small_exact():
    # n = 3, p = 0.5: P(X <= 1) = 4/8
    assert isclose(binom_cdf(1, 3, 0.5), 0.5)
    assert binom_cdf(-1, 3, 0.5) == 0.0 and binom_cdf(3, 3, 0.5) == 1.0


def test_zero_failure_bound_closed_form():
    # with 0 errors the exact one-sided upper bound solves (1 - p)^n = alpha
    n = 500
    assert isclose(error_upper_bound(0, n), 1 - 0.05 ** (1 / n), rel_tol=1e-9)
    assert isclose(accuracy_lower_bound(0, n), 0.05 ** (1 / n), rel_tol=1e-9)


def test_zero_failure_n_and_rule_of_three():
    assert zero_failure_n(0.995) == 598
    assert abs(zero_failure_n(0.99) - 300) <= 2


def test_clopper_pearson_contains_point_and_is_ordered():
    lo, hi = clopper_pearson(2, 500)
    assert lo < 498 / 500 < hi < 1
    assert clopper_pearson(0, 50)[1] == 1.0


def test_point_and_demonstration_rules_c01():
    assert point_rule_c(500, 0.97) == 15
    assert demonstration_rule_c(500, 0.97) == 8
    assert demonstration_rule_c(500, 0.995) is None
    assert accuracy_lower_bound(8, 500) >= 0.97 > accuracy_lower_bound(9, 500)


def test_accept_prob_monotone_in_error_rate():
    ps = [accept_prob(500, 15, e) for e in (0.01, 0.02, 0.03, 0.04)]
    assert ps == sorted(ps, reverse=True)


def test_find_plan_meets_both_risks_and_is_minimal():
    p = find_plan(0.98, 0.96)
    assert p.vendor_risk <= 0.05 and p.customer_risk <= 0.05
    # one fewer unit cannot meet both risks with any c
    n = p.n - 1
    ok = any(binom_cdf(c, n, 0.04) <= 0.05 and 1 - binom_cdf(c, n, 0.02) <= 0.05 for c in range(n + 1))
    assert not ok


def test_design_effect_and_documents_needed():
    assert design_effect(11, 0.0) == 1.0
    assert isclose(design_effect(11, 0.1), 2.0)
    assert documents_needed(1100, 11, 0.0) == 100
    assert documents_needed(1100, 11, 0.1) == 200


A, B, C = Bid("A", 80, 1_450_000), Bid("B", 70, 1_200_000), Bid("C", 40, 800_000)


def test_relative_to_lowest_reverses_rank():
    r = reversal(Sheet(0.6, 0.4, "relative_to_lowest"), [A, B], C)
    assert r["before"] == ["B", "A"] and r["after"] == ["A", "B"] and r["reversed"]


def test_budget_formula_is_independent_of_other_bids():
    s = Sheet(0.6, 0.4, "linear_to_budget", budget=2_000_000)
    assert not reversal(s, [A, B], C)["reversed"]
    assert isclose(s.total(A, [A, B]), s.total(A, [A, B, C]))


def test_point_value_budget_closed_form():
    s = Sheet(0.6, 0.4, "linear_to_budget", budget=2_000_000)
    # one quality point = 0.6 total; one dollar = 0.4 * 100 / 2,000,000 total
    assert isclose(point_value(s, A, [A, B, C]), 0.6 / (0.4 * 100 / 2_000_000), rel_tol=1e-6)


def test_margin_to_win():
    s = Sheet(0.6, 0.4, "relative_to_lowest")
    assert margin_to_win(s, A, [A, B, C]) == 0.0
    gap = margin_to_win(s, A, [A, B])
    assert gap > 0 and isclose(s.total(Bid("A", 80 + gap, A.price), [Bid("A", 80 + gap, A.price), B]), rank(s, [A, B])[0][1])
