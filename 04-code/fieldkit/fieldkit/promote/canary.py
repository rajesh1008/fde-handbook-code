"""Canary promotion with a sequential test, a staged ramp, and an honest "hold".

Wald's sequential probability ratio test on a Bernoulli error stream: H0, the candidate errs at the
incumbent's rate p0; H1, it errs at a worse rate p1 the owner will not accept. The log-likelihood ratio
is updated on every labeled outcome; crossing the upper boundary rolls back, crossing the lower one
(after every ramp stage has its minimum) promotes, and reaching the cap without a decision holds.

Labeled outcomes on live traffic are a sample: only `label_rate` of canary requests are reviewed, so the
number of requests exposed is the number of labels divided by that rate.
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from ..subeval.rates import wilson

ROLLBACK, PROMOTE, HOLD = "rollback", "promote", "hold"


@dataclass(frozen=True)
class SPRT:
    p0: float
    p1: float
    alpha: float = 0.05
    beta: float = 0.05

    @property
    def upper(self) -> float:
        return math.log((1 - self.beta) / self.alpha)

    @property
    def lower(self) -> float:
        return math.log(self.beta / (1 - self.alpha))

    def step(self, err: int) -> float:
        if err:
            return math.log(self.p1 / self.p0)
        return math.log((1 - self.p1) / (1 - self.p0))


@dataclass(frozen=True)
class Ramp:
    shares: tuple[float, ...] = (0.01, 0.05, 0.25, 0.50)
    min_labels: tuple[int, ...] = (100, 150, 200, 250)
    cap: int = 4000
    label_rate: float = 0.10


@dataclass
class CanaryResult:
    decision: str
    labels: int
    errors: int
    stage_reached: float
    llr: float
    exposed_requests: int
    path: list = field(default_factory=list)   # (labels, llr) every 10 labels, for the figure

    @property
    def rate(self) -> float:
        return self.errors / self.labels if self.labels else 0.0

    @property
    def wilson(self):
        return wilson(self.errors, self.labels)


def stream(true_rate: float, seed: int, n: int) -> list[int]:
    rng = random.Random(seed)
    return [1 if rng.random() < true_rate else 0 for _ in range(n)]


def run_canary(outcomes: list[int], test: SPRT, ramp: Ramp = Ramp()) -> CanaryResult:
    llr, errs, stage = 0.0, 0, 0
    need = list(ramp.min_labels)
    cum_need = [sum(need[: i + 1]) for i in range(len(need))]
    path = [(0, 0.0)]
    for i, x in enumerate(outcomes[: ramp.cap], start=1):
        llr += test.step(x); errs += x
        while stage < len(cum_need) - 1 and i >= cum_need[stage]:
            stage += 1
        if i % 10 == 0:
            path.append((i, round(llr, 4)))
        if llr >= test.upper:
            path.append((i, round(llr, 4)))
            return CanaryResult(ROLLBACK, i, errs, ramp.shares[stage], llr, round(i / ramp.label_rate), path)
        if llr <= test.lower and i >= cum_need[-1]:
            path.append((i, round(llr, 4)))
            return CanaryResult(PROMOTE, i, errs, ramp.shares[stage], llr, round(i / ramp.label_rate), path)
    n = min(len(outcomes), ramp.cap)
    return CanaryResult(HOLD, n, errs, ramp.shares[stage], llr, round(n / ramp.label_rate), path)


def peeking_study(true_rate: float, p0: float, sims: int, n: int, every: int, seed: int,
                  test: SPRT | None = None) -> dict:
    """How often each rule rolls back a candidate whose true rate is `true_rate`.

    naive_peek: roll back at any look where the Wilson lower bound exceeds p0 (looks every `every` labels).
    fixed_end: one Wilson look at n labels.
    sprt: the sequential test, no ramp minimums, capped at n.
    """
    rng = random.Random(seed)
    test = test or SPRT(p0, 2 * p0)
    naive = fixed = sprt = 0
    for _ in range(sims):
        e = 0; llr = 0.0; peeked = False; s_done = False
        for i in range(1, n + 1):
            x = 1 if rng.random() < true_rate else 0
            e += x
            if not s_done:
                llr += test.step(x)
                if llr >= test.upper:
                    sprt += 1; s_done = True
                elif llr <= test.lower:
                    s_done = True
            if not peeked and i % every == 0 and wilson(e, i)[0] > p0:
                naive += 1; peeked = True
        if wilson(e, n)[0] > p0:
            fixed += 1
    return dict(true_rate=true_rate, sims=sims, n=n, every=every,
                naive_peek=naive / sims, fixed_end=fixed / sims, sprt=sprt / sims)


def outcome_study(true_rate: float, sims: int, seed: int, test: SPRT, ramp: Ramp = Ramp()) -> dict:
    """Run the staged canary many times on seeded streams and count its decisions."""
    rng = random.Random(seed)
    tally = {ROLLBACK: 0, PROMOTE: 0, HOLD: 0}; labels = 0
    for _ in range(sims):
        r = run_canary(stream(true_rate, rng.randrange(1 << 30), ramp.cap), test, ramp)
        tally[r.decision] += 1; labels += r.labels
    return dict(true_rate=true_rate, sims=sims, rollback=tally[ROLLBACK] / sims, promote=tally[PROMOTE] / sims,
                hold=tally[HOLD] / sims, mean_labels=round(labels / sims, 1))
