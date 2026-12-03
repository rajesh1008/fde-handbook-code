"""The human review plan: one document that ties the chapter's measurements together, and its lint."""
from __future__ import annotations

REQUIRED = {
    "P1": ("register", "oversight register with no open lint findings"),
    "P2": ("staffing", "reviewers by hour from the queue calculation, for the review design's handle time, with shrinkage"),
    "P3": ("catch_trials", "catch-trial rate and a detection floor"),
    "P4": ("breaks", "a longest continuous review block in minutes"),
    "P5": ("audit", "second-review share, kappa floor, dwell floor and cadence"),
    "P6": ("reliance", "reliance measured by confidence band, and the review design for each band"),
    "P7": ("accessibility", "automated WCAG 2.2 checks clean, manual checks with an owner, an assistive-technology session"),
    "P8": ("competence", "unassisted proficiency checks, a rotation onto unassisted work, a takeover drill"),
    "P9": ("adoption", "use metrics reported only with override, dwell and catch-trial detection"),
    "P10": ("stop", "who can stop the system, and the safe state"),
    "P11": ("reviewers", "reviewers consulted on the design, and their workload measured"),
}


def lint(plan: dict, needed_by_hour: list[int] | None = None, register_findings: int = 0) -> list[tuple[str, str]]:
    out = []
    for pid, (key, what) in REQUIRED.items():
        if not plan.get(key):
            out.append((pid, f"missing: {what}"))
    if plan.get("register") and register_findings:
        out.append(("P1", f"register has {register_findings} open lint findings"))
    st = plan.get("staffing")
    if st and needed_by_hour is not None:
        short = [h for h, (s, n) in enumerate(zip(st["scheduled"], needed_by_hour)) if s < n]
        if short:
            out.append(("P2", f"scheduled below the calculation in {len(short)} of {len(needed_by_hour)} hours"))
    br = plan.get("breaks")
    if br and br.get("max_block_min", 999) > 60:
        out.append(("P4", f"longest continuous block {br['max_block_min']} minutes"))
    ct = plan.get("catch_trials")
    if ct and ct.get("rate", 0) <= 0:
        out.append(("P3", "catch-trial rate is zero"))
    return out


def draft_plan():
    return {"register": "draft", "staffing": {"design": "ai-first", "scheduled": [8] * 10},
            "audit": {"second_share": 0.05}, "stop": "desk lead", "adoption": {"metrics": ["in-tool share"]}}


def revised_plan(scheduled):
    return {"register": "revised", "staffing": {"design": "decide-first below 0.85", "scheduled": scheduled},
            "catch_trials": {"rate": 0.03, "floor": 0.80}, "breaks": {"max_block_min": 50},
            "audit": {"second_share": 0.05, "kappa_floor": 0.60, "dwell_floor_s": 20, "cadence": "weekly"},
            "reliance": {"bands": "four", "design": {"<0.85": "decide-first", ">=0.85": "ai-first"}},
            "accessibility": {"automated": "clean", "manual_owner": "accessibility lead", "at_session": True},
            "competence": {"gold_n": 40, "rotation": "one day a week", "takeover_drill": "quarterly"},
            "adoption": {"metrics": ["in-tool share", "shadow share", "override", "dwell", "catch detection"]},
            "stop": "desk lead and fraud lead (register D1 to D8)", "reviewers": {"consulted": True, "tlx": "monthly"}}
