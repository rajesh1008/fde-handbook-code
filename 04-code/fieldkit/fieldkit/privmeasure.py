"""Privacy-constrained measurement (Chapter 9).

A signed sample and a de-identified release are the windows an FDE is usually
allowed to measure through. This module states what those windows can, and
cannot, show: an exact interval on a stratum of size n, the optimistic interval
when every item in the stratum succeeds, and the smallest n that tells two
illustrative rates apart. Suppression under k-anonymity is the cost of a
released table, counted as rows dropped and groups that remain.

The arithmetic is the Clopper-Pearson interval and the acceptance-plan search
already in fieldkit.acceptance (Sections 6.4 and 8.11). This module does not
invent observations. Rates passed to n_to_tell are the caller's inputs.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .acceptance import clopper_pearson, find_plan, accuracy_lower_bound
from .acceptance import Plan


@dataclass(frozen=True)
class SliceInterval:
    successes: int
    n: int
    rate: float
    lo: float
    hi: float
    lower_one_sided: float
    conf: float


def rate_interval(successes: int, n: int, conf: float = 0.95) -> SliceInterval:
    """Exact interval on successes in n items. successes must lie in 0..n; n must be > 0."""
    if n <= 0 or successes < 0 or successes > n:
        raise ValueError(f"need 0 <= successes <= n and n > 0, got {successes}, {n}")
    lo, hi = clopper_pearson(n - successes, n, conf)
    return SliceInterval(successes, n, successes / n, lo, hi, accuracy_lower_bound(n - successes, n, conf), conf)


def optimistic_interval(n: int, conf: float = 0.95) -> SliceInterval:
    """Interval if every one of the n items succeeds — the narrowest two-sided interval of that size."""
    return rate_interval(n, n, conf)


def n_to_tell(good: float, bad: float, vendor_risk: float = 0.05, customer_risk: float = 0.05) -> Plan:
    """Smallest pass rule that tells an illustrative good rate from an illustrative bad rate."""
    return find_plan(good, bad, vendor_risk, customer_risk)


def can_tell(n: int, good: float, bad: float, vendor_risk: float = 0.05, customer_risk: float = 0.05) -> bool:
    """True when a stratum of size n is large enough for n_to_tell(good, bad, ...)."""
    if n < 0:
        raise ValueError(f"n must be >= 0, got {n}")
    return n >= n_to_tell(good, bad, vendor_risk, customer_risk).n


@dataclass(frozen=True)
class Suppression:
    total: int
    kept: int
    suppressed: int
    groups_kept: int
    k: int

    @property
    def share(self) -> float:
        return 0.0 if self.total == 0 else self.suppressed / self.total


def suppress_under_k(records, keys, k: int) -> Suppression:
    """Drop groups smaller than k on the given keys; return counts only (no residual rows)."""
    if k < 1:
        raise ValueError(f"k must be >= 1, got {k}")
    recs = list(records)
    groups = Counter(tuple(r[key] for key in keys) for r in recs)
    kept_n = sum(c for c in groups.values() if c >= k)
    groups_kept = sum(1 for c in groups.values() if c >= k)
    return Suppression(len(recs), kept_n, len(recs) - kept_n, groups_kept, k)
