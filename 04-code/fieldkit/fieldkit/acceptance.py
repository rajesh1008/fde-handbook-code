"""Pass rules for rate criteria: how many documents prove a threshold (Definitive Edition, Chapter 6).

A signed criterion such as ">= 97% on the gold set of 500" is a pass rule, and every pass rule has two errors:
a system that truly meets the bar can fail it (the vendor's risk) and a system that truly misses it can pass
(the customer's risk). This module states a rule as (n, c): score n units, pass if at most c are wrong, and
computes both risks exactly from the binomial distribution. Standard library only; no randomness.

Clopper-Pearson (1934) exact bounds; the zero-failure sample size is the exact form of the "rule of three"
(Hanley and Lippman-Hand, 1983).
"""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil, exp, floor, lgamma, log, log1p


def _logpmf(k: int, n: int, p: float) -> float:
    if p <= 0.0:
        return 0.0 if k == 0 else float("-inf")
    if p >= 1.0:
        return 0.0 if k == n else float("-inf")
    return lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1) + k * log(p) + (n - k) * log1p(-p)


def binom_cdf(c: int, n: int, p: float) -> float:
    """P(X <= c) for X ~ Binomial(n, p), summed in log space (stable for n in the thousands)."""
    if c < 0:
        return 0.0
    if c >= n:
        return 1.0
    return min(1.0, sum(exp(_logpmf(k, n, p)) for k in range(0, c + 1)))


def accept_prob(n: int, c: int, error_rate: float) -> float:
    """Probability that a system with the given true error rate passes the rule (n, c)."""
    return binom_cdf(c, n, error_rate)


def _bisect(f, lo: float, hi: float, it: int = 200) -> float:
    for _ in range(it):
        mid = (lo + hi) / 2
        if f(mid):
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def error_upper_bound(errors: int, n: int, conf: float = 0.95) -> float:
    """One-sided exact (Clopper-Pearson) upper bound on the error rate after `errors` in `n`."""
    if errors >= n:
        return 1.0
    a = 1 - conf
    # smallest p with P(X <= errors | p) <= a
    return _bisect(lambda p: binom_cdf(errors, n, p) <= a, 0.0, 1.0)


def accuracy_lower_bound(errors: int, n: int, conf: float = 0.95) -> float:
    """One-sided exact lower bound on accuracy: 1 - error_upper_bound."""
    return 1 - error_upper_bound(errors, n, conf)


def clopper_pearson(errors: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Two-sided exact interval for the ACCURACY after `errors` wrong in `n`."""
    a = (1 - conf) / 2
    hi_err = error_upper_bound(errors, n, 1 - a)
    lo_err = 0.0 if errors == 0 else _bisect(lambda p: 1 - binom_cdf(errors - 1, n, p) >= a, 0.0, 1.0)
    return 1 - hi_err, 1 - lo_err


def point_rule_c(n: int, threshold: float) -> int:
    """Errors allowed when the rule is 'observed accuracy >= threshold' on n units."""
    return floor(n * (1 - threshold) + 1e-9)


def demonstration_rule_c(n: int, threshold: float, conf: float = 0.95) -> int | None:
    """Most errors that still leave the exact lower bound at or above the threshold; None if even 0 does not."""
    c = None
    for k in range(0, n + 1):
        if accuracy_lower_bound(k, n, conf) >= threshold:
            c = k
        else:
            break
    return c


def zero_failure_n(threshold: float, conf: float = 0.95) -> int:
    """Smallest n for which zero errors demonstrates accuracy >= threshold at the given confidence."""
    return ceil(log(1 - conf) / log(threshold) - 1e-12)


@dataclass(frozen=True)
class Plan:
    n: int
    c: int
    vendor_risk: float        # P(fail | accuracy = good)
    customer_risk: float      # P(pass | accuracy = bad)


def find_plan(good: float, bad: float, vendor_risk: float = 0.05, customer_risk: float = 0.05,
              n_max: int = 20000) -> Plan:
    """Smallest (n, c) such that a system at accuracy `good` passes with prob >= 1 - vendor_risk and one at
    accuracy `bad` passes with prob <= customer_risk. Searches n upward; for each n takes the largest c that
    keeps the customer's risk within bound, then checks the vendor's risk."""
    assert 0 < bad < good < 1
    eg, eb = 1 - good, 1 - bad
    lo = 1
    for n in range(lo, n_max + 1):
        # largest c with P(X <= c | eb) <= customer_risk
        c = -1
        while c + 1 <= n and binom_cdf(c + 1, n, eb) <= customer_risk:
            c += 1
        if c < 0:
            continue
        if 1 - binom_cdf(c, n, eg) <= vendor_risk:
            return Plan(n, c, 1 - binom_cdf(c, n, eg), binom_cdf(c, n, eb))
    raise ValueError("no plan within n_max")


def design_effect(units_per_cluster: float, icc: float) -> float:
    """Kish design effect for equal clusters: 1 + (m - 1) * ICC."""
    return 1 + (units_per_cluster - 1) * icc


def documents_needed(fields_needed: int, fields_per_document: float, icc: float) -> int:
    """Documents to score when a plan needs `fields_needed` independent fields but fields share a document."""
    return ceil(fields_needed * design_effect(fields_per_document, icc) / fields_per_document)


def rule_table(n: int, threshold: float, truths: tuple, conf: float = 0.95) -> list[dict]:
    """Both rules on one set: errors allowed and the pass probability at each true accuracy."""
    out = []
    cp, cd = point_rule_c(n, threshold), demonstration_rule_c(n, threshold, conf)
    for t in truths:
        out.append(dict(truth=t, point=accept_prob(n, cp, 1 - t),
                        demonstration=None if cd is None else accept_prob(n, cd, 1 - t)))
    return [dict(point_c=cp, demonstration_c=cd)] + out
