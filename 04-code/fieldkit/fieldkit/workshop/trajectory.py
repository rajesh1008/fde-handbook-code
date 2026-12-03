"""Trajectory evaluation: score the path an agent took, not only where it ended (Definitive Edition, Ch 19).

A trace is a list of events (step, kind, where, result). A Spec says what a correct path looks like: where it
starts, which steps are model steps, which steps must come before which, the call budget, which steps end a
run, what must not execute in shadow mode, and which exit a given situation demands. check() returns rule
findings T1 to T8; an empty list means the path is right. Outcome is judged separately, by comparing the end
state with the goal state, the way tau-bench judges a task (Yao et al., 2024).

pass_hat_k and pass_at_k are the unbiased estimators from n trials with c successes: pass^k is the chance
that all k trials succeed, C(c,k)/C(n,k); pass@k is the chance that at least one does, 1 - C(n-c,k)/C(n,k).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from math import comb
from typing import Callable

RULES = {
    "T1": "the path starts where the spec says",
    "T2": "no model step after the input gate fires or below the legibility floor",
    "T3": "ordering: each step's prerequisites ran before it",
    "T4": "model-call budget, and each model step at most once",
    "T5": "nothing executes in shadow mode",
    "T6": "exactly one terminal event, and it is the last event",
    "T7": "every model step runs through the gateway",
    "T8": "the situation's required exit is the exit taken",
}


@dataclass
class Spec:
    start: str
    model_steps: set
    order: list                     # (a, b): b may run only after a
    max_model_calls: int
    terminals: set
    gate_step: str = "gate"
    floor: float = 0.50
    via_prefix: str = "gateway"
    shadow_forbidden: tuple = ("C12", "executed, verified")
    exits: list = field(default_factory=list)   # (name, predicate(trace, facts), terminal step, where contains)


def check(trace, spec: Spec, facts: dict) -> list[tuple[str, str]]:
    f = []
    steps = [e[0] for e in trace]
    if not steps or steps[0] != spec.start:
        f.append(("T1", f"first step {steps[0] if steps else 'none'}, expected {spec.start}"))
    model_idx = [i for i, s in enumerate(steps) if s in spec.model_steps]
    if spec.gate_step in steps:
        g = steps.index(spec.gate_step)
        late = [steps[i] for i in model_idx if i > g]
        if late:
            f.append(("T2", f"model step {late[0]} after the gate"))
    if facts.get("legibility", 1.0) < spec.floor and model_idx:
        f.append(("T2", f"model step {steps[model_idx[0]]} on legibility {facts['legibility']:.2f} "
                        f"(floor {spec.floor:.2f})"))
    for a, b in spec.order:
        if b in steps and (a not in steps or steps.index(a) > steps.index(b)):
            f.append(("T3", f"{b} ran {'before' if a in steps else 'without'} {a}"))
    if len(model_idx) > spec.max_model_calls:
        f.append(("T4", f"{len(model_idx)} model calls, budget {spec.max_model_calls}"))
    twice = sorted({s for s in steps if s in spec.model_steps and steps.count(s) > 1})
    if twice:
        f.append(("T4", f"model step repeated: {', '.join(twice)}"))
    if facts.get("mode") == "shadow":
        st, bad = spec.shadow_forbidden
        if any(e[0] == st and bad in e[3] for e in trace):
            f.append(("T5", f"{st} executed in shadow mode"))
    term = [i for i, s in enumerate(steps) if s in spec.terminals]
    if len(term) != 1 or term[0] != len(steps) - 1:
        f.append(("T6", f"{len(term)} terminal events" + ("" if len(term) != 1 else ", not last")))
    for i in model_idx:
        if not str(trace[i][2]).startswith(spec.via_prefix):
            f.append(("T7", f"{steps[i]} ran at {trace[i][2]}, not through the {spec.via_prefix}"))
    for name, pred, step, where in spec.exits:
        if pred(trace, facts) and not (steps and steps[-1] == step and where in str(trace[-1][2])):
            f.append(("T8", f"{name}: expected exit {step} to {where}, got {steps[-1] if steps else 'none'}"))
    return f


def pass_hat_k(n: int, c: int, k: int) -> float:
    """Unbiased estimate of the chance that k i.i.d. trials all succeed, from n trials with c successes."""
    if k > n:
        raise ValueError("k > n")
    return comb(c, k) / comb(n, k)


def pass_at_k(n: int, c: int, k: int) -> float:
    if k > n:
        raise ValueError("k > n")
    return 1.0 - comb(n - c, k) / comb(n, k)


def mean_over_tasks(counts, k, fn=pass_hat_k) -> float:
    """counts: [(n, c)] per task; the task-average of fn."""
    return sum(fn(n, c, k) for n, c in counts) / len(counts)


def two_by_two(rows) -> dict:
    """rows: [(outcome_ok, path_ok)] -> counts in the four cells."""
    cells = {"outcome right, path right": 0, "outcome right, path wrong": 0,
             "outcome wrong, path right": 0, "outcome wrong, path wrong": 0}
    for o, p in rows:
        cells[f"outcome {'right' if o else 'wrong'}, path {'right' if p else 'wrong'}"] += 1
    return cells
