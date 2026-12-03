"""Definitive Edition, Chapter 4: how much discovery observation is enough, and where to observe next.

Saturation statistics borrowed from species estimation:
  * Good-Turing sample coverage, C = 1 - f1/n (Good, 1953): the estimated share of the next documents that
    belong to a path already seen at least once.
  * Chao2, the incidence form, when the sampling unit is a session rather than a document (Chao, 1987).
  * Chao1 lower bound on the number of paths, bias-corrected form S_obs + f1(f1-1)/(2(f2+1)) (Chao, 1984; 1987).
  Both extrapolate only inside the sampling frame: a path that never passes a place you watch has
  probability zero of being seen, and no estimator computed from the watching can reveal it.
Observation planning for the time-and-cost estimate:
  * stratified estimate of monthly hands-on hours, sum over paths of V_p * mean_p, with its standard error;
  * Neyman allocation of the next n observed documents, n_p proportional to V_p * s_p (Neyman, 1934).
"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
import math


def freq_of_freqs(counts):
    """counts: {class: times seen}. Returns {k: number of classes seen exactly k times}, k >= 1."""
    return dict(sorted(Counter(c for c in counts.values() if c > 0).items()))


def good_turing_coverage(counts):
    n = sum(counts.values())
    if n == 0:
        return 0.0
    f1 = sum(1 for c in counts.values() if c == 1)
    return 1.0 - f1 / n


def chao1(counts):
    s_obs = sum(1 for c in counts.values() if c > 0)
    f1 = sum(1 for c in counts.values() if c == 1)
    f2 = sum(1 for c in counts.values() if c == 2)
    return s_obs + f1 * (f1 - 1) / (2 * (f2 + 1))


def chao2(incidence):
    """incidence: list of sets, one per sampling unit (a shadowing session). Incidence-based estimator,
    bias-corrected form S_obs + ((m-1)/m) * Q1(Q1-1)/(2(Q2+1)), where Q1 and Q2 are the classes found in exactly
    one and exactly two units (Chao, 1987). Use it when observations arrive in clusters, as shadowing does."""
    m = len(incidence)
    seen = Counter(c for unit in incidence for c in set(unit))
    s_obs = len(seen)
    if m == 0:
        return 0.0
    q1 = sum(1 for v in seen.values() if v == 1)
    q2 = sum(1 for v in seen.values() if v == 2)
    return s_obs + ((m - 1) / m) * q1 * (q1 - 1) / (2 * (q2 + 1))


def incidence_counts(incidence):
    seen = Counter(c for unit in incidence for c in set(unit))
    return sum(1 for v in seen.values() if v == 1), sum(1 for v in seen.values() if v == 2)


@dataclass
class Saturation:
    n: int
    observed: int
    f1: int
    f2: int
    chao1: float
    coverage: float


def saturation(counts):
    f = freq_of_freqs(counts)
    return Saturation(sum(counts.values()), sum(1 for c in counts.values() if c > 0), f.get(1, 0), f.get(2, 0),
                      chao1(counts), good_turing_coverage(counts))


def mean_sd(xs):
    n = len(xs)
    if n == 0:
        return None, None
    m = sum(xs) / n
    if n < 2:
        return m, None
    return m, math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def stratified_total(volumes, samples, fallback_sd=None):
    """volumes: {path: documents a month}; samples: {path: [minutes per watched document]}.
    Returns (hours a month, standard error in hours, {path: (n, mean, sd)}). Paths with fewer than two
    observations use fallback_sd (if given) and are reported; paths with none are excluded and reported."""
    total, var, detail = 0.0, 0.0, {}
    for p, v in volumes.items():
        xs = samples.get(p, [])
        m, s = mean_sd(xs)
        detail[p] = (len(xs), m, s)
        if m is None:
            continue
        s = s if s is not None else fallback_sd
        total += v * m
        if s is not None:
            var += (v * s) ** 2 / len(xs)
    return total / 60.0, math.sqrt(var) / 60.0, detail


def neyman(weights, n, minimum=0):
    """Allocate n units across strata in proportion to weights (V_p * s_p), each stratum at least `minimum`.
    Largest-remainder rounding; returns {stratum: units}."""
    keys = list(weights)
    alloc = {k: minimum for k in keys}
    left = n - minimum * len(keys)
    if left < 0:
        raise ValueError("minimum too large for n")
    tot = sum(weights.values())
    raw = {k: left * weights[k] / tot for k in keys} if tot > 0 else {k: left / len(keys) for k in keys}
    base = {k: int(math.floor(raw[k])) for k in keys}
    rest = left - sum(base.values())
    for k in sorted(keys, key=lambda k: raw[k] - base[k], reverse=True)[:rest]:
        base[k] += 1
    return {k: alloc[k] + base[k] for k in keys}


def projected_se(volumes, sds, current_n, extra):
    """Standard error (hours a month) of the stratified total after adding extra[p] documents per path,
    holding each path's standard deviation at its current estimate."""
    var = 0.0
    for p, v in volumes.items():
        s = sds.get(p)
        n = current_n.get(p, 0) + extra.get(p, 0)
        if s is None or n == 0:
            continue
        var += (v * s) ** 2 / n
    return math.sqrt(var) / 60.0
