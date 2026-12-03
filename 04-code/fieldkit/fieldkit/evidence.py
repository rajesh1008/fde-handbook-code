"""Definitive Edition, Chapter 2: how much a demo proves.

Interval estimates for small customer-scored samples (Wilson score interval; a document-level cluster
bootstrap, because fields on one document are not independent), reliability over repeated trials
(pass^k as defined by Yao et al. 2024, arXiv:2406.12045, with its unbiased estimator), compounding over
multi-step agent tasks, and the zero-failure sample size needed before a reliability claim is supportable.
Standard library only.
"""
import math
import random
from typing import List, Sequence, Tuple


def wilson(successes: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    """Wilson score interval for a binomial proportion (Wilson 1927)."""
    if n <= 0:
        raise ValueError("n must be positive")
    if not 0 <= successes <= n:
        raise ValueError("successes must be in [0, n]")
    p = successes / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, centre - half), min(1.0, centre + half)


def cluster_bootstrap(per_cluster: Sequence[Tuple[int, int]], draws: int = 20000, seed: int = 7,
                      level: float = 0.95) -> Tuple[float, float, float]:
    """Percentile bootstrap that resamples whole clusters (documents), each given as (correct, total).

    Returns (point, low, high). Resampling documents rather than fields keeps the within-document correlation,
    which is why the interval is usually wider than a field-level binomial interval.
    """
    if not per_cluster:
        raise ValueError("no clusters")
    rng = random.Random(seed)
    k = len(per_cluster)
    tot_c = sum(c for c, _ in per_cluster); tot_n = sum(n for _, n in per_cluster)
    stats = []
    for _ in range(draws):
        c = n = 0
        for _ in range(k):
            a, b = per_cluster[rng.randrange(k)]
            c += a; n += b
        stats.append(c / n)
    stats.sort()
    lo = stats[int((1 - level) / 2 * draws)]
    hi = stats[min(draws - 1, int((1 + level) / 2 * draws))]
    return tot_c / tot_n, lo, hi


def design_effect(per_cluster: Sequence[Tuple[int, int]]) -> float:
    """Ratio of the cluster-robust variance of the pooled proportion to its naive binomial variance."""
    tot_c = sum(c for c, _ in per_cluster); tot_n = sum(n for _, n in per_cluster)
    p = tot_c / tot_n
    k = len(per_cluster)
    if k < 2 or p in (0.0, 1.0):
        return 1.0
    mbar = tot_n / k
    # ratio-estimator variance with the usual k/(k-1) correction
    v_cluster = k / (k - 1) * sum((c - p * n) ** 2 for c, n in per_cluster) / (k * mbar) ** 2
    v_naive = p * (1 - p) / tot_n
    return v_cluster / v_naive


def pass_hat_k(c: int, n: int, k: int) -> float:
    """Unbiased estimate, for one task, of the chance that k i.i.d. trials all succeed: C(c,k)/C(n,k)."""
    if not (0 <= c <= n) or k < 1 or k > n:
        raise ValueError("need 0 <= c <= n and 1 <= k <= n")
    return math.comb(c, k) / math.comb(n, k)


def pass_at_k(c: int, n: int, k: int) -> float:
    """Unbiased estimate of the chance that at least one of k trials succeeds: 1 - C(n-c,k)/C(n,k)."""
    if not (0 <= c <= n) or k < 1 or k > n:
        raise ValueError("need 0 <= c <= n and 1 <= k <= n")
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def mean_pass_hat_k(results: Sequence[Tuple[int, int]], k: int) -> float:
    """pass^k averaged across tasks, each task given as (successes, trials)."""
    return sum(pass_hat_k(c, n, k) for c, n in results) / len(results)


def task_success(step_reliability: Sequence[float]) -> float:
    """Chance a sequential task succeeds when every step must succeed and steps fail independently."""
    out = 1.0
    for s in step_reliability:
        if not 0.0 <= s <= 1.0:
            raise ValueError("step reliability must be in [0, 1]")
        out *= s
    return out


def zero_failure_trials(target: float, confidence: float = 0.95) -> int:
    """Consecutive successes needed, with no failure, to claim reliability >= target at the given confidence.

    Solves target**n <= 1 - confidence; for target near 1 this is the 'rule of three' n ~ 3 / (1 - target).
    """
    if not 0 < target < 1 or not 0 < confidence < 1:
        raise ValueError("target and confidence must be in (0, 1)")
    return math.ceil(math.log(1 - confidence) / math.log(target))


def curated_demo_gap(difficulties: List[float], accuracy_at, demo_fraction: float = 0.1) -> Tuple[float, float]:
    """Expected accuracy on the easiest demo_fraction of inputs versus the whole population.

    accuracy_at maps a difficulty to the model's expected accuracy. Illustrates selection, not any real system.
    """
    ds = sorted(difficulties)
    m = max(1, int(len(ds) * demo_fraction))
    demo = sum(accuracy_at(d) for d in ds[:m]) / m
    field = sum(accuracy_at(d) for d in ds) / len(ds)
    return demo, field
