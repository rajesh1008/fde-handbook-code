"""Definitive Edition, Chapter 3: the first week as a schedule and as an action inventory.

Two small instruments for days 1 to 5 of an engagement.

* A critical-path model of the work that leads from kickoff to the first gate. Tasks carry an owner, a start
  condition (dependencies and an earliest day) and a duration that is either fixed or triangular (low, mode,
  high) in calendar days. ``cpm`` gives earliest and latest starts, slack and the critical path for one set of
  durations; ``simulate`` draws durations many times and reports percentiles of the finish day and each task's
  criticality index (the share of draws in which it sat on the critical path).
* An action inventory for a product that acts. Each planned action records its reversibility class (read,
  draft, reversible write, irreversible), environment, identity, where its logs go, who approves it and who can
  stop it. ``lint_actions`` returns the findings an enterprise architect would raise on day 4; ``six_questions``
  prints the three architecture questions of Chapter 3 plus the three an acting system adds.

Standard library only. Durations in the chapter's fixtures are illustrative, not measured.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------- critical path
@dataclass(frozen=True)
class Task:
    key: str
    name: str
    owner: str
    duration: Tuple[float, float, float]          # (low, mode, high); a fixed duration repeats one value
    deps: Tuple[str, ...] = ()
    not_before: float = 0.0                       # earliest calendar day the task can start (e.g. the day it is opened)

    def __post_init__(self):
        lo, mo, hi = self.duration
        if not (0 <= lo <= mo <= hi):
            raise ValueError(f"{self.key}: duration must satisfy 0 <= low <= mode <= high")
        if not self.owner:
            raise ValueError(f"{self.key}: a task without an owner is not a task")


def _order(tasks: Sequence[Task]) -> List[Task]:
    by = {t.key: t for t in tasks}
    if len(by) != len(tasks):
        raise ValueError("duplicate task keys")
    for t in tasks:
        for d in t.deps:
            if d not in by:
                raise ValueError(f"{t.key}: unknown dependency {d}")
    seen, out, stack = set(), [], set()

    def visit(k):
        if k in seen:
            return
        if k in stack:
            raise ValueError(f"cycle through {k}")
        stack.add(k)
        for d in by[k].deps:
            visit(d)
        stack.discard(k); seen.add(k); out.append(by[k])
    for t in tasks:
        visit(t.key)
    return out


def cpm(tasks: Sequence[Task], durations: Optional[Dict[str, float]] = None, start_day: float = 1.0) -> dict:
    """Critical-path method. ``durations`` overrides each task's mode. Returns per-task es, ef, ls, lf, slack,
    the finish day and the critical path (zero-slack chain ending at the latest finisher)."""
    order = _order(tasks)
    dur = {t.key: (durations or {}).get(t.key, t.duration[1]) for t in order}
    es, ef = {}, {}
    for t in order:
        es[t.key] = max([start_day, t.not_before] + [ef[d] for d in t.deps])
        ef[t.key] = es[t.key] + dur[t.key]
    finish = max(ef.values())
    succ: Dict[str, List[str]] = {t.key: [] for t in order}
    for t in order:
        for d in t.deps:
            succ[d].append(t.key)
    ls, lf = {}, {}
    for t in reversed(order):
        lf[t.key] = min([ls[s] for s in succ[t.key]], default=finish)
        ls[t.key] = lf[t.key] - dur[t.key]
    slack = {k: round(ls[k] - es[k], 9) for k in es}
    # walk back from the finisher along zero-slack predecessors that bind
    end = max(order, key=lambda t: (ef[t.key], t.key))
    path, cur = [end.key], end
    while True:
        binding = [d for d in cur.deps if abs(ef[d] - es[cur.key]) < 1e-9 and slack[d] < 1e-9]
        if not binding:
            break
        cur = next(t for t in order if t.key == sorted(binding)[0]); path.append(cur.key)
    path.reverse()
    return dict(es=es, ef=ef, ls=ls, lf=lf, slack=slack, finish=finish, critical=path)


def _tri(rng: random.Random, lo: float, mo: float, hi: float) -> float:
    return lo if hi == lo else rng.triangular(lo, hi, mo)


def simulate(tasks: Sequence[Task], draws: int = 20000, seed: int = 7, start_day: float = 1.0,
             quantiles: Iterable[float] = (0.5, 0.8, 0.95)) -> dict:
    """Monte Carlo over triangular durations. Returns finish-day quantiles, the mean, and each task's
    criticality index (share of draws in which the task was on the critical path)."""
    rng = random.Random(seed)
    finishes, crit = [], {t.key: 0 for t in tasks}
    for _ in range(draws):
        d = {t.key: _tri(rng, *t.duration) for t in tasks}
        r = cpm(tasks, d, start_day)
        finishes.append(r["finish"])
        for k in r["critical"]:
            crit[k] += 1
    finishes.sort()
    q = {p: finishes[min(len(finishes) - 1, int(p * len(finishes)))] for p in quantiles}
    return dict(quantiles=q, mean=sum(finishes) / len(finishes), criticality={k: v / draws for k, v in crit.items()},
                finishes=finishes)


def p_by(finishes: Sequence[float], day: float) -> float:
    """Share of simulated finishes on or before ``day``."""
    return sum(1 for f in finishes if f <= day) / len(finishes)


# ---------------------------------------------------------------- action inventory
CLASSES = ("read", "draft", "reversible write", "irreversible")


@dataclass
class Action:
    name: str
    system: str
    cls: str                       # one of CLASSES
    environment: str               # e.g. "vendor laptop", "customer sandbox", "customer pre-production", "production"
    identity: str                  # the identity the call runs under
    identity_owner: str            # "customer" or "vendor"
    logs_to: str                   # where the call's inputs and outputs are logged
    logs_visible_to_customer: bool
    approver: str = ""             # person who approves each instance (required for writes)
    stop_owner: str = ""           # person who can stop it, and is reachable
    undo: str = ""                 # how an instance is undone or compensated
    unattended: bool = False       # runs with nobody watching

    def __post_init__(self):
        if self.cls not in CLASSES:
            raise ValueError(f"{self.name}: class must be one of {CLASSES}")


def lint_actions(actions: Sequence[Action], week: int = 1) -> List[Tuple[str, str, str]]:
    """Findings as (action, rule, why). Empty means nothing an architect should have to find."""
    f = []
    for a in actions:
        if a.identity_owner != "customer":
            f.append((a.name, "identity", f"runs as {a.identity}, an identity the customer does not own"))
        if not a.logs_visible_to_customer:
            f.append((a.name, "logs", f"logs in {a.logs_to}, which the customer cannot see"))
        if a.environment in ("vendor laptop", "vendor account"):
            f.append((a.name, "environment", f"runs in {a.environment}, outside the customer's estate"))
        if a.cls != "read" and not a.stop_owner:
            f.append((a.name, "stop", "nobody named who can stop it"))
        if a.cls in ("reversible write", "irreversible") and not a.approver:
            f.append((a.name, "approval", "writes without a named approver per instance"))
        if a.cls == "reversible write" and not a.undo:
            f.append((a.name, "undo", "a reversible write with no stated way to undo it is not reversible"))
        if a.cls == "irreversible" and a.unattended:
            f.append((a.name, "unattended", "an irreversible action runs with nobody watching"))
        if a.cls in ("reversible write", "irreversible") and a.environment == "production" and week <= 1:
            f.append((a.name, "too early", "writes to production in the first week, before any gate"))
    return f


QUESTIONS = ("Where does this run?", "Under whose identity?", "Who sees the logs?",
             "What can it change?", "How is a change undone?", "Who can stop it?")


def six_questions(a: Action) -> List[Tuple[str, str]]:
    """The architect's three questions and the three an acting system adds, answered from the inventory row."""
    change = {"read": "nothing", "draft": "nothing until a person applies the draft"}.get(a.cls, f"{a.system} ({a.cls})")
    undo = a.undo or ("nothing to undo" if a.cls in ("read", "draft") else "NOT STATED")
    return [(QUESTIONS[0], a.environment), (QUESTIONS[1], f"{a.identity} ({a.identity_owner}-owned)"),
            (QUESTIONS[2], a.logs_to + ("" if a.logs_visible_to_customer else " (not visible to the customer)")),
            (QUESTIONS[3], change), (QUESTIONS[4], undo), (QUESTIONS[5], a.stop_owner or "NOBODY NAMED")]
