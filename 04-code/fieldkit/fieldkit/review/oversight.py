"""Oversight register: one row per decision the AI system drafts or takes, and a lint for it.

Modes: in-the-loop (a person decides every case before it takes effect), on-the-loop (the system acts and a
person samples, monitors and can intervene), in-command (a person or board sets the system's scope and
thresholds and can switch it off). The lint encodes the register rules of Chapter 18, Section 18.1.
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict

MODES = ("in-the-loop", "on-the-loop", "in-command")


@dataclass
class Point:
    id: str
    decision: str
    stakes: str                  # low, medium, high
    mode: str | None
    reviewer: str | None = None
    can_override: bool = False   # may disregard, override or reverse the output
    stop: str | None = None      # who can halt it, and the safe state it halts to
    sample_rate: float = 0.0     # on-the-loop: share of actions sampled for review
    alert: bool = False          # on-the-loop: an alert routes anomalies to a person
    review_sla_min: float | None = None
    capacity_ref: str | None = None
    competence: str | None = None
    two_person: bool = False
    irreversible: bool = False
    logged: bool = True
    reason: str | None = None    # recorded reason for an exception to a rule


def lint(points: list[Point]) -> list[tuple[str, str, str]]:
    out = []
    for p in points:
        f = lambda rule, msg: out.append((p.id, rule, msg))
        if p.mode not in MODES:
            f("R1", "no oversight mode: nobody is named as overseeing this decision")
            continue
        if p.mode in ("in-the-loop", "on-the-loop"):
            if not p.reviewer:
                f("R2", "no reviewer role named")
            elif not p.can_override:
                f("R2", "the reviewer cannot disregard, override or reverse the output")
        if p.mode == "on-the-loop":
            if p.sample_rate <= 0:
                f("R3", "on-the-loop with no sampling: nobody looks at a normal day's actions")
            if not p.alert:
                f("R3", "on-the-loop with no alert to a person")
        if p.stakes == "high" and p.mode == "on-the-loop" and not p.reason:
            f("R4", "high-stakes decision overseen only on the loop, with no recorded reason")
        if not p.stop:
            f("R5", "no named stop and safe state")
        if p.mode == "in-the-loop":
            if p.review_sla_min is None:
                f("R6", "in-the-loop with no review time objective")
            elif not p.capacity_ref:
                f("R6", "review time objective not tied to a staffing calculation")
        if p.mode != "in-command" and not p.competence:
            f("R7", "no competence requirement for the reviewer")
        if p.irreversible and p.stakes == "high" and not p.two_person:
            f("R8", "irreversible high-stakes action confirmed by one person")
        if not p.logged:
            f("R9", "decisions and overrides are not logged")
    return out


def draft_register() -> list[Point]:
    return [
        Point("D1", "auto-refund disputes under $50 at AI confidence 0.95 or higher", "low", "on-the-loop",
              reviewer="desk lead", can_override=True, stop=None, sample_rate=0.0, alert=True,
              competence="KR-T1"),
        Point("D2", "refund $50 to $2,000", "medium", "in-the-loop", reviewer="reviewer", can_override=True,
              stop="desk lead: route all drafts to manual queue", review_sla_min=15, capacity_ref=None,
              competence="KR-T1"),
        Point("D3", "deny a dispute", "high", "in-the-loop", reviewer="reviewer", can_override=False,
              stop="desk lead: route all drafts to manual queue", review_sla_min=15, capacity_ref="staffing-v1",
              competence="KR-T1"),
        Point("D4", "ask the cardholder for evidence (letter text)", "low", "on-the-loop", reviewer="reviewer",
              can_override=True, stop="desk lead: hold letters", sample_rate=0.05, alert=False, competence=None),
        Point("D5", "recommend an account freeze for a fraud pattern", "high", "in-the-loop", reviewer="reviewer",
              can_override=True, stop="fraud lead: disable freeze recommendations", review_sla_min=30,
              capacity_ref="staffing-v1", competence="KR-T2", two_person=False, irreversible=True),
        Point("D6", "decision thresholds and the auto-refund ceiling", "high", "in-command",
              reviewer="model risk board", can_override=True, stop="board chair: set ceiling to $0"),
        Point("D7", "customer-facing explanation of the decision", "medium", "on-the-loop", reviewer="QA analyst",
              can_override=True, stop="desk lead: hold letters", sample_rate=0.02, alert=True, competence="KR-T1"),
        Point("D8", "which reviewer receives which dispute", "medium", None),
    ]


def revised_register() -> list[Point]:
    pts = draft_register()
    d = {p.id: p for p in pts}
    d["D1"].stop = "desk lead: set auto-refund ceiling to $0 (all disputes to the queue)"; d["D1"].sample_rate = 0.03
    d["D2"].capacity_ref = "staffing-v2"
    d["D3"].can_override = True; d["D3"].capacity_ref = "staffing-v2"
    d["D4"].alert = True; d["D4"].competence = "KR-T1"
    d["D5"].two_person = True; d["D5"].capacity_ref = "staffing-v2"
    d["D7"].sample_rate = 0.05
    d["D8"].mode = "on-the-loop"; d["D8"].reviewer = "desk lead"; d["D8"].can_override = True
    d["D8"].stop = "desk lead: round-robin assignment"; d["D8"].sample_rate = 1.0; d["D8"].alert = True
    d["D8"].competence = "KR-T3"
    return pts


def as_rows(points):
    return [asdict(p) for p in points]
