"""Definitive Edition Chapter 2: unit economics and demo evidence."""
import math
import pytest
from fieldkit.unit_economics import Workload, RunProfile, ledgers, breakeven_review_share, sweep, renewal_signal
from fieldkit.evidence import (wilson, cluster_bootstrap, design_effect, pass_hat_k, pass_at_k, mean_pass_hat_k,
                               task_success, zero_failure_trials, curated_demo_gap)

W = Workload("t", docs_per_month=1000, manual_minutes_per_doc=12, wage_per_hour=60, other_value_per_doc=2.0)
P = RunProfile("p", inference_cost_per_doc=0.1, retry_rate=0.2, review_share=0.2, review_minutes=3,
               exception_share=0.1, exception_minutes=15, platform_per_month=1000, sustain_fde_hours=10)


def test_ledgers_by_hand():
    l = ledgers(W, P, acv=60000)
    assert l.labor_before == pytest.approx(1000 * 12 / 60 * 60)            # 12,000
    assert l.residual_labor == pytest.approx(1000 * (0.2 * 3 + 0.1 * 15) / 60 * 60)   # 2,100
    assert l.other_value == pytest.approx(1000 * 0.9 * 2.0)
    assert l.subscription == pytest.approx(5000)
    assert l.customer_net == pytest.approx(12000 - 2100 + 1800 - 5000)
    assert l.inference == pytest.approx(1000 * 0.9 * 0.1 * 1.2)
    assert l.vendor_cost == pytest.approx(108 + 1000 + 1500)
    assert l.straight_through == pytest.approx(0.7)


def test_breakeven_is_a_root():
    from dataclasses import replace
    p = replace(P, review_minutes=10)
    s = breakeven_review_share(W, p, 60000)
    assert s == pytest.approx(0.73)
    assert ledgers(W, replace(p, review_share=s), 60000).customer_net == pytest.approx(0.0, abs=1e-6)


def test_breakeven_capped_when_review_is_cheap():
    assert breakeven_review_share(W, P, 60000) == pytest.approx(0.9)


def test_breakeven_none_when_under_water_at_zero_review():
    assert breakeven_review_share(W, P, acv=10_000_000) is None


def test_review_share_moves_customer_not_vendor():
    a, b = sweep(W, P, 60000, [0.0, 0.6])
    assert a.vendor_margin == pytest.approx(b.vendor_margin)
    assert b.customer_net < a.customer_net


def test_profile_validation():
    with pytest.raises(ValueError):
        RunProfile("bad", 0.1, 0.0, 0.8, 1, 0.3, 1, 0, 0)


def test_renewal_signal_flags_one_sided_health():
    from dataclasses import replace
    l = ledgers(W, replace(P, review_share=0.9, review_minutes=10), 120000)
    assert l.customer_net < 0 and renewal_signal(l).startswith("AT RISK: vendor margin healthy")


def test_wilson_known_values():
    lo, hi = wilson(58, 100)
    assert lo == pytest.approx(0.4821, abs=5e-4) and hi == pytest.approx(0.6720, abs=5e-4)
    lo, hi = wilson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.2775, abs=5e-4)


def test_cluster_bootstrap_wider_than_wilson_for_heterogeneous_docs():
    docs = [(10, 10), (10, 10), (9, 10), (8, 10), (6, 10), (5, 10), (4, 10), (3, 10), (2, 10), (1, 10)]
    p, lo, hi = cluster_bootstrap(docs, draws=5000)
    wl, wh = wilson(58, 100)
    assert p == pytest.approx(0.58)
    assert (hi - lo) > (wh - wl)
    assert design_effect(docs) > 1.5


def test_design_effect_near_one_for_homogeneous_docs():
    docs = [(6, 10)] * 5 + [(5, 10)] * 5
    assert design_effect(docs) < 1.0


def test_pass_k_estimators():
    assert pass_hat_k(8, 8, 8) == 1.0
    assert pass_hat_k(4, 8, 1) == pytest.approx(0.5)
    assert pass_hat_k(4, 8, 2) == pytest.approx(6 / 28)
    assert pass_at_k(4, 8, 2) == pytest.approx(1 - 6 / 28)
    assert mean_pass_hat_k([(8, 8), (0, 8)], 3) == pytest.approx(0.5)
    with pytest.raises(ValueError):
        pass_hat_k(3, 2, 1)


def test_pass_hat_k_matches_power_in_expectation():
    import random
    rng = random.Random(1); p, n, k, T = 0.8, 16, 4, 4000
    est = 0.0
    for _ in range(T):
        c = sum(rng.random() < p for _ in range(n)); est += pass_hat_k(c, n, k)
    assert est / T == pytest.approx(p ** k, abs=0.01)


def test_task_success_and_zero_failure():
    assert task_success([0.98] * 10) == pytest.approx(0.98 ** 10)
    assert zero_failure_trials(0.99) == 299
    assert zero_failure_trials(0.95) == 59
    assert 0.99 ** 299 <= 0.05 < 0.99 ** 298


def test_curated_demo_gap():
    demo, field = curated_demo_gap([i / 99 for i in range(100)], lambda d: 1 - 0.8 * d, 0.1)
    assert demo > field
