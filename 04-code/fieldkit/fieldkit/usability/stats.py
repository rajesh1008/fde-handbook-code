"""Small-sample statistics for usability tests.

- Task success: the adjusted Wald interval of Agresti and Coull (1998): add z^2/2 successes and z^2/2 failures
  (about two of each at 95%) and use the Wald formula.
- Task time: times are right-skewed, so report the geometric mean with a t interval computed on log times.
- Problem discovery: Nielsen and Landauer (1993) model the share of problems found with n participants as
  1 - (1 - L)^n, where L is the share a single participant reveals. Estimating L from the study itself is
  optimistic, because problems nobody hit are absent from the matrix, and a think-aloud study coded by one
  evaluator misses problems another would log (Hertzum and Jacobsen, 2001)."""
from __future__ import annotations
import math
from statistics import NormalDist, mean, stdev

Z95 = NormalDist().inv_cdf(0.975)
# two-sided 95% Student t quantiles, df 1..30 (standard table values)
T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
        11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093,
        20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048,
        29: 2.045, 30: 2.042}


def t975(df: int) -> float:
    return T975[df] if df in T975 else Z95


def adjusted_wald(x: int, n: int, z: float = Z95) -> tuple[float, float, float]:
    """(point estimate p_tilde, low, high) for x successes in n trials, clipped to [0, 1]."""
    if n <= 0 or not 0 <= x <= n:
        raise ValueError("need 0 <= x <= n and n > 0")
    nt = n + z * z
    pt = (x + z * z / 2) / nt
    half = z * math.sqrt(pt * (1 - pt) / nt)
    return pt, max(0.0, pt - half), min(1.0, pt + half)


def wald(x: int, n: int, z: float = Z95) -> tuple[float, float, float]:
    """The plain Wald interval, kept to show its collapse at 0/n and n/n."""
    p = x / n
    half = z * math.sqrt(p * (1 - p) / n)
    return p, max(0.0, p - half), min(1.0, p + half)


def geo_mean_ci(times: list[float]) -> tuple[float, float, float]:
    logs = [math.log(t) for t in times]
    m = mean(logs)
    if len(logs) < 2:
        return math.exp(m), math.exp(m), math.exp(m)
    half = t975(len(logs) - 1) * stdev(logs) / math.sqrt(len(logs))
    return math.exp(m), math.exp(m - half), math.exp(m + half)


def mean_ci(values: list[float]) -> tuple[float, float, float]:
    m = mean(values)
    half = t975(len(values) - 1) * stdev(values) / math.sqrt(len(values))
    return m, m - half, m + half


def discovered(L: float, n: int) -> float:
    return 1 - (1 - L) ** n


def users_needed(L: float, target: float) -> int:
    """Smallest n with 1 - (1 - L)^n >= target."""
    if not 0 < L < 1:
        raise ValueError("L must be in (0, 1)")
    return math.ceil(math.log(1 - target) / math.log(1 - L) - 1e-12)


def estimate_L(matrix: dict[str, set[str]]) -> float:
    """Mean share of the found problems that each participant revealed (participant -> problem ids)."""
    found = set().union(*matrix.values())
    if not found:
        return 0.0
    return mean(len(p) / len(found) for p in matrix.values())


def any_two_agreement(a: set[str], b: set[str]) -> float:
    """Hertzum and Jacobsen's any-two agreement for two evaluators: |A and B| / |A or B|."""
    u = a | b
    return len(a & b) / len(u) if u else 1.0
