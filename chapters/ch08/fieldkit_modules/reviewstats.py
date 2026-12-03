"""fieldkit.reviewstats (Definitive Edition, Chapter 8): what one sprint review can show.

A sprint review reports a point estimate, such as 18 of 23 points accepted. That share is a
binomial observation, not a rate a practice can plan on. This module reuses fieldkit.acceptance:

* `accept_interval(accepted, committed, conf=0.95)`: two-sided Clopper-Pearson interval for the
  acceptance share, and the matching one-sided 95% lower bound.
* `sprints_to_tell(good, bad, points_per_sprint, ...)`: how many sprints of that size are needed
  before a pass rule can tell a practice at `good` from one at `bad` (`find_plan`).
* `overdue_share(open_n, overdue_n)` and `ages_in_sprints(age_days, sprint_length)`: the open
  register, stated against the sprint length rather than as a list of ticket ages.

The counts, targets, risks and sprint length are inputs, not findings. Standard library only.
"""
from __future__ import annotations
from dataclasses import dataclass
from math import ceil
from .acceptance import clopper_pearson, accuracy_lower_bound, find_plan, Plan

REVIEWSTATS_VERSION = "1.0"


@dataclass(frozen=True)
class AcceptInterval:
    accepted: int
    committed: int
    rate: float
    lo: float
    hi: float
    lower_one_sided: float
    conf: float


def accept_interval(accepted: int, committed: int, conf: float = 0.95) -> AcceptInterval:
    if committed <= 0 or accepted < 0 or accepted > committed:
        raise ValueError("accepted must be between 0 and committed, with committed > 0")
    errors = committed - accepted
    lo, hi = clopper_pearson(errors, committed, conf)
    return AcceptInterval(accepted, committed, accepted / committed, lo, hi,
                          accuracy_lower_bound(errors, committed, conf), conf)


@dataclass(frozen=True)
class TellPlan:
    good: float
    bad: float
    points_per_sprint: int
    items: int
    c: int
    sprints: int
    vendor_risk: float
    customer_risk: float
    plan: Plan


def sprints_to_tell(good: float, bad: float, points_per_sprint: int,
                    vendor_risk: float = 0.05, customer_risk: float = 0.05) -> TellPlan:
    if points_per_sprint <= 0:
        raise ValueError("points_per_sprint must be positive")
    plan = find_plan(good, bad, vendor_risk, customer_risk)
    return TellPlan(good, bad, points_per_sprint, plan.n, plan.c, ceil(plan.n / points_per_sprint),
                    plan.vendor_risk, plan.customer_risk, plan)


def overdue_share(open_n: int, overdue_n: int) -> float:
    if open_n < 0 or overdue_n < 0 or overdue_n > open_n:
        raise ValueError("overdue_n must be between 0 and open_n")
    if open_n == 0:
        return 0.0
    return overdue_n / open_n


@dataclass(frozen=True)
class AgeInSprints:
    age_days: int
    sprint_length: int
    complete_sprints: int
    leftover_days: int


def ages_in_sprints(age_days: int, sprint_length: int = 14) -> AgeInSprints:
    if age_days < 0 or sprint_length <= 0:
        raise ValueError("age_days must be >= 0 and sprint_length > 0")
    return AgeInSprints(age_days, sprint_length, age_days // sprint_length, age_days % sprint_length)
