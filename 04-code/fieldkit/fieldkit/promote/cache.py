"""Evaluation cost in CI: cache each scored item on the digests of the components it depends on.

A change to the router should not re-run the extractor on 300 documents. A change to the model must.
Prices are stand-ins, labeled as such.
"""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class EvalStage:
    name: str
    items: int
    unit_cost: float            # stand-in dollars per item
    depends: tuple[str, ...]    # component kinds whose change invalidates the cache
    minutes: float              # stand-in wall minutes for the full stage


def stage_cost(stages: list[EvalStage], changed: list[str], cached: bool = True) -> dict:
    rows, total, minutes = [], 0.0, 0.0
    for s in stages:
        rerun = (not cached) or any(k in s.depends for k in changed) or any(k not in KNOWN for k in changed)
        cost = s.items * s.unit_cost if rerun else 0.0
        mins = s.minutes if rerun else 0.0
        rows.append(dict(stage=s.name, rerun=rerun, cost=round(cost, 4), minutes=mins))
        total += cost; minutes += mins
    return dict(rows=rows, cost=round(total, 4), minutes=round(minutes, 2))


KNOWN = ("code", "model", "prompt", "tools", "guardrails", "retrieval", "router", "eval_set", "journal_schema")
