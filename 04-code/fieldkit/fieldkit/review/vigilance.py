"""Workload, fatigue and vigilance: NASA-TLX scoring and catch trials by time on task.

The detection model is a stand-in chosen to show the shape of a vigilance decrement; it is not a measured
decrement and not a published curve. Catch trials are known-wrong AI drafts seeded into the queue, so the
desk can measure whether reviewers still catch errors without waiting for a real one.
"""
from __future__ import annotations
import math
import random

SUBSCALES = ("mental", "physical", "temporal", "performance", "effort", "frustration")


def tlx_raw(r: dict) -> float:
    assert set(r) == set(SUBSCALES) and all(0 <= v <= 100 for v in r.values())
    return sum(r.values()) / 6.0


def tlx_weighted(r: dict, tally: dict) -> float:
    """Weighted TLX: each subscale weighted by how often it was chosen in the 15 pairwise comparisons."""
    assert set(tally) == set(SUBSCALES) and sum(tally.values()) == 15, "15 pairwise choices required"
    assert all(0 <= v <= 5 for v in tally.values())
    return sum(r[k] * tally[k] for k in SUBSCALES) / 15.0


def tally_from_pairs(choices: list[tuple[str, str, str]]) -> dict:
    """choices: (a, b, chosen) for every pair of subscales."""
    pairs = {frozenset((a, b)) for a, b, _ in choices}
    assert len(pairs) == 15 and len(choices) == 15
    t = {k: 0 for k in SUBSCALES}
    for a, b, c in choices:
        assert c in (a, b)
        t[c] += 1
    return t


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def p_detect(minutes_on_task: float, base: float = 0.92, half_life: float = 75.0, floor: float = 0.55) -> float:
    """Stand-in detection probability of a seeded error after this many minutes without a break."""
    return floor + (base - floor) * 0.5 ** (minutes_on_task / half_life)


def schedule_blocks(kind: str, shift_min: int = 240):
    """Work blocks (start, end) in minutes for a 4-hour review session."""
    if kind == "unbroken":
        return [(0, shift_min)]
    if kind == "breaks-50-10":
        out, t = [], 0
        while t < shift_min:
            out.append((t, min(t + 50, shift_min))); t += 60
        return out
    raise ValueError(kind)


BINS = ((0, 30), (30, 60), (60, 120), (120, 240))


def catch_trials(kind: str, seed: int, reviewers: int = 8, days: int = 20, items_per_hour: int = 15,
                 catch_rate: float = 0.03):
    """Seed catch trials at catch_rate into each reviewer's work; return detections by minutes on task."""
    rng = random.Random(seed)
    res = {b: [0, 0] for b in BINS}
    total = [0, 0]
    for _ in range(reviewers * days):
        for a, b in schedule_blocks(kind):
            t = a
            while t < b:
                t += 60.0 / items_per_hour
                if t >= b:
                    break
                if rng.random() < catch_rate:
                    m = t - a
                    hit = rng.random() < p_detect(m)
                    for lo, hi in BINS:
                        if lo <= m < hi:
                            res[(lo, hi)][0] += hit; res[(lo, hi)][1] += 1
                    total[0] += hit; total[1] += 1
    return dict(bins=res, total=total)


def catch_trials_needed(p: float, half_width: float, z: float = 1.96) -> int:
    """Catch trials needed for a normal-approximation interval of +/- half_width around p."""
    return math.ceil(z * z * p * (1 - p) / (half_width * half_width))
