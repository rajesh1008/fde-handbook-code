"""Subgroup drift: an overall monitor can stay quiet while one group moves."""
from __future__ import annotations
from dataclasses import dataclass
from .rates import report, error_upper, wilson
from .world import Cell, insurance_language


@dataclass(frozen=True)
class DriftAlarm:
    group: str
    n: int
    errors_baseline: int
    errors_current: int
    rate_baseline: float
    rate_current: float
    delta: float
    alarm: bool
    reason: str


def alarm(baseline: Cell, current: Cell, min_n: int = 30, min_delta: float = 0.05) -> DriftAlarm:
    """Alarm if n is at least min_n and the error rate rises by at least min_delta.

    A second clause fires when the one-sided exact upper bound on the baseline rate is below the
    Wilson lower bound on the current rate (the intervals no longer touch).
    """
    assert baseline.n == current.n and baseline.group == current.group
    rb, rc = report(baseline), report(current)
    delta = rc.error_rate - rb.error_rate
    reason = "no alarm"
    fired = False
    if current.n >= min_n and delta >= min_delta:
        fired, reason = True, f"error rate rose {delta:.4f} (>= {min_delta:.2f}) with n={current.n}"
    else:
        lo_cur, _ = wilson(current.errors, current.n)
        up_base = error_upper(baseline.errors, baseline.n)
        if current.n >= min_n and up_base < lo_cur:
            fired, reason = True, "baseline exact upper bound is below the current Wilson lower bound"
        elif current.n < min_n:
            reason = f"n={current.n} is below the min_n={min_n} floor; no subgroup claim"
    return DriftAlarm(current.group, current.n, baseline.errors, current.errors,
                      rb.error_rate, rc.error_rate, delta, fired, reason)


def insurance_week8(min_n: int = 30, min_delta: float = 0.05) -> dict[str, DriftAlarm]:
    b = {c.group: c for c in insurance_language(0)}
    c = {c.group: c for c in insurance_language(8)}
    return {g: alarm(b[g], c[g], min_n=min_n, min_delta=min_delta) for g in ("en", "es", "overall")}
