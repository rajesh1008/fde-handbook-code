"""Override audit and trust calibration on a two-week synthetic decision log.

Each row: reviewer, AI confidence band, the AI draft, the reviewer's final decision, dwell seconds, and for a
blind 5% sample a second reviewer's independent decision. The true label is known only because the lab is
synthetic; a real desk sees it only through the second-review sample.
"""
from __future__ import annotations
import math
import random
from collections import Counter, defaultdict
from .world import LABELS, LABEL_SHARE, REVIEWERS, HOURLY

BANDS = ((0.50, 0.70), (0.70, 0.85), (0.85, 0.95), (0.95, 1.00))
BAND_SHARE = (0.10, 0.20, 0.35, 0.35)
BAND_ACC = (0.62, 0.78, 0.90, 0.97)       # stand-in AI accuracy in each band
# reviewer behavior (stand-in): share of cases genuinely examined, chance of catching a wrong draft when
# examining, chance of keeping a right draft when examining
ENGAGE = dict(R1=0.85, R2=0.80, R3=0.90, R4=0.75, R5=0.82, R6=0.12, R7=0.88, R8=0.70)
CATCH = dict(R1=0.80, R2=0.78, R3=0.85, R4=0.76, R5=0.80, R6=0.80, R7=0.82, R8=0.74)
KEEP = dict(R1=0.985, R2=0.985, R3=0.93, R4=0.985, R5=0.985, R6=0.99, R7=0.985, R8=0.98)
SECOND_ACC = 0.96
SECOND_SHARE = 0.05
DWELL_FLOOR_S = 20.0    # stand-in: the shortest time in which the desk's timing study could read a case


def _other(rng, y):
    return rng.choice([l for l in LABELS if l != y])


def generate(seed: int, days: int = 10):
    rng = random.Random(seed)
    rows = []
    for day in range(days):
        n = sum(HOURLY)
        for i in range(n):
            r = REVIEWERS[i % len(REVIEWERS)]
            y = rng.choices(LABELS, LABEL_SHARE)[0]
            b = rng.choices(range(len(BANDS)), BAND_SHARE)[0]
            ai = y if rng.random() < BAND_ACC[b] else _other(rng, y)
            engaged = rng.random() < ENGAGE[r]
            if engaged:
                dwell = rng.lognormvariate(math.log(95), 0.45)
                if ai == y:
                    final = ai if rng.random() < KEEP[r] else _other(rng, y)
                else:
                    final = y if rng.random() < CATCH[r] else ai
            else:
                dwell = rng.lognormvariate(math.log(9), 0.35)
                final = ai
            second = None
            if rng.random() < SECOND_SHARE:
                second = y if rng.random() < SECOND_ACC else _other(rng, y)
            rows.append(dict(day=day, reviewer=r, band=b, truth=y, ai=ai, final=final, dwell=dwell, second=second))
    return rows


def kappa(pairs) -> float:
    """Cohen's kappa for two raters over nominal labels: (observed - chance) / (1 - chance)."""
    n = len(pairs)
    if n == 0:
        return float("nan")
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def kappa_ci(pairs, seed: int, reps: int = 1000):
    rng = random.Random(seed)
    ks = []
    for _ in range(reps):
        s = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        k = kappa(s)
        if not math.isnan(k):
            ks.append(k)
    ks.sort()
    return ks[int(0.025 * len(ks))], ks[int(0.975 * len(ks)) - 1]


def median(xs):
    xs = sorted(xs); n = len(xs)
    return (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2) if n else float("nan")


def by_reviewer(rows, seed: int):
    g = defaultdict(list)
    for x in rows:
        g[x["reviewer"]].append(x)
    out = {}
    for r in REVIEWERS:
        xs = g[r]
        pairs = [(x["final"], x["second"]) for x in xs if x["second"] is not None]
        k = kappa(pairs)
        lo, hi = kappa_ci(pairs, seed + int(r[1:]))
        wrong = [x for x in xs if x["ai"] != x["truth"]]
        dis = [x for x in xs if x["second"] is not None and x["second"] != x["ai"]]
        out[r] = dict(n=len(xs), override_rate=sum(x["final"] != x["ai"] for x in xs) / len(xs),
                      median_dwell=median([x["dwell"] for x in xs]),
                      below_floor=sum(x["dwell"] < DWELL_FLOOR_S for x in xs) / len(xs),
                      second_n=len(pairs), agree_second=sum(a == b for a, b in pairs) / len(pairs),
                      kappa=k, kappa_ci=(lo, hi),
                      disagree_n=len(dis), caught_disagree=sum(x["final"] == x["second"] for x in dis),
                      caught_truth=sum(x["final"] == x["truth"] for x in wrong) / len(wrong))
    return out


def flags(per, kappa_floor: float = 0.60, below_floor_max: float = 0.35, override_min: float = 0.02,
          override_max: float = 0.12):
    out = []
    for r, m in per.items():
        why = []
        if m["kappa_ci"][1] < kappa_floor:
            why.append(f"kappa upper bound {m['kappa_ci'][1]:.2f} below {kappa_floor:.2f}")
        if m["below_floor"] > below_floor_max:
            why.append(f"{m['below_floor']:.0%} of decisions under {DWELL_FLOOR_S:.0f} s")
        if m["override_rate"] < override_min:
            why.append(f"override rate {m['override_rate']:.1%}")
        if m["override_rate"] > override_max:
            why.append(f"override rate {m['override_rate']:.1%} above {override_max:.0%}")
        if why:
            out.append((r, why))
    return out


def trust_bands(rows):
    out = []
    for b, (lo, hi) in enumerate(BANDS):
        xs = [x for x in rows if x["band"] == b]
        wrong = [x for x in xs if x["ai"] != x["truth"]]
        sec = [x for x in xs if x["second"] is not None]
        acc = sum(x["ai"] == x["truth"] for x in xs) / len(xs)
        agree = sum(x["final"] == x["ai"] for x in xs) / len(xs)
        out.append(dict(band=f"{lo:.2f}-{hi:.2f}", n=len(xs), stated=(lo + hi) / 2, ai_acc=acc,
                        ai_acc_second=sum(x["ai"] == x["second"] for x in sec) / len(sec), second_n=len(sec),
                        agree=agree, gap=agree - acc,
                        overreliance=sum(x["final"] == x["ai"] for x in wrong) / len(wrong)))
    return out


def ece(bands) -> float:
    n = sum(b["n"] for b in bands)
    return sum(b["n"] / n * abs(b["stated"] - b["ai_acc"]) for b in bands)
