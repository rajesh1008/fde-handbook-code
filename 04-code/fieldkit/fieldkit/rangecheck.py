"""fieldkit.rangecheck (Definitive Edition, Chapter 7): do the estimate's ranges hold?

fieldkit.integration (v1.4) draws every line of an inventory independently. Real overruns move together: the
same team, the same estate and the same misread of the customer push many lines high at once. This module
re-runs an inventory with a shared factor and checks, against delivered hours, whether ranges are calibrated:

* `tri_inv`: inverse CDF of the triangular distribution (low, likely, high).
* `simulate_shared(inv, rho)`: each line's quantile comes from a Gaussian copula with one common factor; rho is
  the correlation between any two lines' latent draws (0 = independent, as in fieldkit.integration). Model hours
  stay independent of integration hours. Seeded and repeatable.
* `calibration_check`: how much ten (or n) Build Completes can say. For ranges that are exactly calibrated, the
  chance of k or more actuals above P90, or fewer than m inside P10 to P90, is binomial; so is the chance of
  catching ranges whose P90 is really exceeded at some higher rate.
* `engagements_needed`: the smallest number of engagements for which an "above P90" rule has a false-alarm
  rate and a detection rate the practice can live with.

Standard library only. rho, the miss rates and the risks are inputs, not findings.
"""
from __future__ import annotations
import math, random
from dataclasses import dataclass
from .acceptance import binom_cdf

RANGECHECK_VERSION = "1.0"


def phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def tri_inv(u: float, low: float, likely: float, high: float) -> float:
    if high <= low: return low
    fc = (likely - low) / (high - low)
    if u < fc: return low + math.sqrt(u * (high - low) * (likely - low))
    return high - math.sqrt((1 - u) * (high - low) * (high - likely))


@dataclass(frozen=True)
class Spread:
    rho: float
    p10: float
    p50: float
    p90: float
    tax_p10: float
    tax_p50: float
    tax_p90: float

    @property
    def ratio(self) -> float:      # P90 over P10 of the tax
        return self.tax_p90 / self.tax_p10


def simulate_shared(inv, rho: float, n: int = 20000, seed: int = 10) -> Spread:
    assert 0 <= rho < 1
    rng = random.Random(seed); hs, ts = [], []
    ml, mm, mh = inv.model_hours
    a, b = math.sqrt(rho), math.sqrt(1 - rho)
    for _ in range(n):
        z = rng.gauss(0, 1); h = 0.0
        for l in inv.lines:
            u = phi(a * z + b * rng.gauss(0, 1))
            h += tri_inv(u, l.low, l.likely, l.stretched_high)
        m = rng.triangular(ml, mh, mm)
        hs.append(h); ts.append(h / m)
    hs.sort(); ts.sort()
    q = lambda xs, p: xs[int(p * (len(xs) - 1))]
    return Spread(rho, q(hs, .1), q(hs, .5), q(hs, .9), q(ts, .1), q(ts, .5), q(ts, .9))


@dataclass(frozen=True)
class CalibrationRule:
    n: int                  # engagements
    max_above: int          # flag the stretch factors if more than this many actuals land above P90
    false_alarm: float      # chance of a flag when ranges are calibrated (10% above P90)
    detection: float        # chance of a flag when the true above-P90 rate is `bad_rate`
    bad_rate: float


def p_at_least(k: int, n: int, p: float) -> float:
    return 1.0 if k <= 0 else 1 - binom_cdf(k - 1, n, p)


def calibration_check(n: int = 10, max_above: int = 2, bad_rate: float = 0.25, good_rate: float = 0.10) -> CalibrationRule:
    return CalibrationRule(n, max_above, p_at_least(max_above + 1, n, good_rate), p_at_least(max_above + 1, n, bad_rate), bad_rate)


def inside_fewer_than(m: int, n: int = 10, coverage: float = 0.8) -> float:
    """Chance that fewer than m of n actuals land inside P10 to P90 when the ranges are exactly calibrated."""
    return binom_cdf(m - 1, n, coverage)


def engagements_needed(bad_rate: float = 0.25, good_rate: float = 0.10, max_false_alarm: float = 0.10,
                       min_detection: float = 0.80, n_max: int = 500) -> CalibrationRule:
    for n in range(1, n_max + 1):
        for k in range(n + 1):
            r = calibration_check(n, k, bad_rate, good_rate)
            if r.false_alarm <= max_false_alarm:
                if r.detection >= min_detection: return r
                break
    raise ValueError("no rule within n_max")
