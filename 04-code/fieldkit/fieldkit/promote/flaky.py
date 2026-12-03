"""Nondeterministic checks: classify reruns, price the single-run gate, and size a rate check.

A hosted model at temperature 0 is not a deterministic function. A scenario that passes 15 of 20 reruns
is neither a pass nor a fail; it is a rate, and a gate that treats one run as the answer is a coin.
"""
from __future__ import annotations
from dataclasses import dataclass
from .. import acceptance as acc
from ..subeval.rates import wilson


@dataclass(frozen=True)
class CheckRuns:
    name: str
    passes: int
    runs: int

    @property
    def rate(self) -> float:
        return self.passes / self.runs

    @property
    def status(self) -> str:
        if self.passes == self.runs:
            return "stable-pass"
        if self.passes == 0:
            return "stable-fail"
        return "flaky"


def classify(checks: list[CheckRuns]) -> dict:
    return {c.name: dict(status=c.status, passes=c.passes, runs=c.runs, rate=round(c.rate, 6),
                         wilson=tuple(round(x, 6) for x in wilson(c.passes, c.runs)),
                         failure_upper95=round(acc.error_upper_bound(c.runs - c.passes, c.runs), 6))
            for c in checks}


def single_run_block_rate(checks: list[CheckRuns]) -> float:
    """Chance a change that alters nothing is blocked when every check must pass once."""
    p = 1.0
    for c in checks:
        p *= c.rate
    return 1 - p


def retry_until_green(block: float, retries: int) -> float:
    """Chance that a no-op change goes green within `retries` attempts (the habit that hides real failures)."""
    return 1 - block ** retries


def masked_by_retries(rate: float, retries: int) -> float:
    """Chance that a check which really fails with probability 1-rate shows green at least once in `retries`."""
    return 1 - (1 - rate) ** retries


def rate_plan(target_fail: float, worse_fail: float, risk: float = 0.05):
    """Reruns needed to tell a target failure rate from a worse one (Section 6.4 arithmetic)."""
    plan = acc.find_plan(1 - target_fail, 1 - worse_fail, risk, risk)
    return dict(n=plan.n, c=plan.c, zero_failure_n=acc.zero_failure_n(1 - target_fail))
