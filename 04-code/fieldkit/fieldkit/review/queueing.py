"""Reviewer workload as a queue: Erlang C staffing for a review desk, and a simulation that checks it.

M/M/c (Erlang C) assumes Poisson arrivals and exponential handle times. The simulator uses Poisson arrivals
hour by hour and a two-type lognormal handle time instead, so the lab can show where the formula holds.
"""
from __future__ import annotations
import math
import random


def erlang_b(c: int, a: float) -> float:
    b = 1.0
    for k in range(1, c + 1):
        b = a * b / (k + a * b)
    return b


def erlang_c(c: int, a: float) -> float:
    """Probability that an arriving item waits (all c reviewers busy), offered load a = lambda / mu."""
    if c <= a:
        return 1.0
    b = erlang_b(c, a)
    return c * b / (c - a * (1 - b))


def p_wait_gt(c: int, lam: float, mu: float, t: float) -> float:
    """P(wait > t) in M/M/c; lam and mu per minute, t in minutes."""
    a = lam / mu
    if c <= a:
        return 1.0
    return erlang_c(c, a) * math.exp(-(c * mu - lam) * t)


def mean_wait(c: int, lam: float, mu: float) -> float:
    a = lam / mu
    if c <= a:
        return math.inf
    return erlang_c(c, a) / (c * mu - lam)


def staff(lam: float, mu: float, t: float, target: float, max_util: float = 1.0) -> int:
    """Fewest reviewers with P(wait > t) <= target and utilization <= max_util."""
    a = lam / mu
    c = max(1, math.floor(a) + 1)
    while p_wait_gt(c, lam, mu, t) > target or a / c > max_util:
        c += 1
    return c


def sqrt_staffing(a: float, beta: float) -> int:
    """Rule of thumb from the many-server regime: a + beta * sqrt(a), rounded up."""
    return math.ceil(a + beta * math.sqrt(a))


def scheduled(c: int, shrinkage: float) -> int:
    """Reviewers to schedule so that c are at the desk after breaks, training and calibration."""
    return math.ceil(c / (1 - shrinkage) - 1e-9)


def hourly_plan(hourly, handle_min, t, target, max_util, shrinkage):
    mu = 1.0 / handle_min
    rows = []
    for h, n in enumerate(hourly):
        lam = n / 60.0
        a = lam / mu
        c = staff(lam, mu, t, target, max_util)
        rows.append(dict(hour=h, arrivals=n, load=a, c=c, util=a / c, p_wait=erlang_c(c, a),
                         p_wait_gt_t=p_wait_gt(c, lam, mu, t), mean_wait=mean_wait(c, lam, mu),
                         scheduled=scheduled(c, shrinkage)))
    return rows


def handle_sampler(handle: dict, mix: dict, sigma: float = 0.5):
    """Lognormal handle times with the stated means for each case type."""
    kinds = list(mix)
    weights = [mix[k] for k in kinds]

    def draw(rng: random.Random) -> float:
        k = rng.choices(kinds, weights)[0]
        m = handle[k]
        mu_log = math.log(m) - sigma * sigma / 2
        return rng.lognormvariate(mu_log, sigma)
    return draw


def simulate(hourly, staffing, draw, seed: int, days: int = 20, scale: float = 1.0):
    """FCFS multi-server simulation of a business day, hour by hour.

    staffing[h] reviewers are at the desk during hour h. An item starts with the reviewer who is free first
    among those on shift at that moment; a reviewer finishes the item in hand after the hour ends.
    Returns per-hour waits (minutes) pooled over days and overall utilization.
    """
    rng = random.Random(seed)
    H = len(hourly)
    nmax = max(staffing)
    waits_by_hour = [[] for _ in range(H)]
    busy = 0.0
    avail = sum(staffing) * 60.0 * days
    for _ in range(days):
        free = [0.0] * nmax
        arr = []
        for h, n in enumerate(hourly):
            lam = n * scale / 60.0
            t = h * 60.0
            while True:
                t += rng.expovariate(lam)
                if t >= (h + 1) * 60.0:
                    break
                arr.append(t)

        def on(i, t):
            h = int(t // 60)
            return h < H and i < staffing[h]

        def next_on(i, t):
            if on(i, t):
                return t
            h = int(t // 60) + 1
            while h < H and i >= staffing[h]:
                h += 1
            return h * 60.0 if h < H else math.inf
        for t in arr:
            best, bi = math.inf, None
            for i in range(nmax):
                s = next_on(i, max(free[i], t))
                if s < best:
                    best, bi = s, i
            if bi is None:   # nobody left on shift: carried to the next morning, counted as a 24-hour wait
                waits_by_hour[min(int(t // 60), H - 1)].append(24 * 60.0)
                continue
            d = draw(rng)
            free[bi] = best + d
            busy += d
            waits_by_hour[min(int(t // 60), H - 1)].append(best - t)
    return dict(waits_by_hour=waits_by_hour, util=busy / avail)


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * q
    f = math.floor(k); c = math.ceil(k)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def summarize(sim, t):
    rows = []
    allw = []
    for h, ws in enumerate(sim["waits_by_hour"]):
        allw += ws
        rows.append(dict(hour=h, n=len(ws), p_gt_t=sum(w > t for w in ws) / max(1, len(ws)), p90=pct(ws, 0.9)))
    return dict(rows=rows, p_gt_t=sum(w > t for w in allw) / len(allw), p90=pct(allw, 0.9), mean=sum(allw) / len(allw),
                util=sim["util"], n=len(allw))
