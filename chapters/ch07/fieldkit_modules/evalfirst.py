"""fieldkit.evalfirst (Definitive Edition, Chapter 7): write the evaluation before the build.

Chapter 7 classifies each workflow step (deterministic service, rules plus guardrails, constrained small model,
frontier model with retrieval) and counts three outcomes per step: correct, caught (wrong loudly) and silent
(wrong silently). This module turns those counts into what an evaluation can and cannot show, and into an
evaluation contract per step that is written before the step is built:

* `StepResult` and `silent_interval`: an exact (Clopper-Pearson) interval on a step's silent-error rate. Zero
  silent errors in n documents is not a zero rate; it is an upper bound of about 3/n.
* `docs_to_show`: documents needed to show a silent rate at or below a target with zero silent errors.
* `EvalContract` and `contract_for`: the smallest scored set and allowed silent count that pass a step at its
  target rate with high probability and fail it at a worse rate with high probability (fieldkit.acceptance).
* `label_hours`: the person-hours of scoring one shared evaluation set, by step; this is a line in the
  integration estimate, not a free by-product of the build.
* `lint`: refusals before a build starts (a model step with no contract, no owner or no scorer).

The arithmetic is exact binomial (standard library only). Targets and minutes per document are inputs.
"""
from __future__ import annotations
from dataclasses import dataclass
from . import acceptance as acc

EVALFIRST_VERSION = "1.0"
MODEL_CLASSES = ("small", "frontier")


@dataclass(frozen=True)
class StepResult:
    step: str
    cls: str          # det, rules, small, frontier
    correct: int
    caught: int
    silent: int

    @property
    def n(self) -> int:
        return self.correct + self.caught + self.silent


def silent_interval(r: StepResult, conf: float = 0.95) -> tuple[float, float]:
    """Two-sided exact interval on the silent-error rate; for 0 silent the lower end is 0."""
    lo_acc, hi_acc = acc.clopper_pearson(r.silent, r.n, conf)   # interval on the share NOT silent
    return 1 - hi_acc, 1 - lo_acc


def silent_upper(r: StepResult, conf: float = 0.95) -> float:
    """One-sided upper bound on the silent-error rate."""
    return acc.error_upper_bound(r.silent, r.n, conf)


def docs_to_show(target_silent: float, conf: float = 0.95) -> int:
    """Smallest n with zero silent errors whose one-sided upper bound is at or below the target."""
    return acc.zero_failure_n(1 - target_silent, conf)


@dataclass(frozen=True)
class EvalContract:
    step: str
    cls: str
    target: float     # silent rate the step is built to
    worse: float      # silent rate the evaluation must reject
    n: int            # documents scored
    c: int            # silent errors allowed
    pass_at_target: float
    pass_at_worse: float
    owner: str = ""   # customer role that owns the outcome
    scorer: str = ""  # who scores the set


def contract_for(step: str, cls: str, target: float, worse: float, owner: str = "", scorer: str = "",
                 vendor_risk: float = 0.05, customer_risk: float = 0.05) -> EvalContract:
    p = acc.find_plan(1 - target, 1 - worse, vendor_risk, customer_risk)
    return EvalContract(step, cls, target, worse, p.n, p.c, acc.accept_prob(p.n, p.c, target),
                        acc.accept_prob(p.n, p.c, worse), owner, scorer)


def label_hours(contracts: list[EvalContract], minutes_per_doc: dict[str, float]) -> dict[str, float]:
    """Scoring hours by step for one shared set: every step is scored on the largest n any contract needs."""
    n = max(c.n for c in contracts)
    return {c.step: n * minutes_per_doc[c.step] / 60 for c in contracts}


def lint(steps: list[tuple[str, str]], contracts: list[EvalContract]) -> list[str]:
    """steps: (step, cls). Refuse a model step with no contract, or a contract with no owner or scorer."""
    by = {c.step: c for c in contracts}; out = []
    for step, cls in steps:
        if cls in MODEL_CLASSES and step not in by:
            out.append(f"{step}: {cls} step with no evaluation contract")
    for c in contracts:
        if not c.owner: out.append(f"{c.step}: contract has no owner")
        if not c.scorer: out.append(f"{c.step}: contract has no scorer")
    return out
