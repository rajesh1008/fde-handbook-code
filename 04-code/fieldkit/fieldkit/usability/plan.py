"""A lint for a usability test plan of the delivered end-user surface.

Rules U1-U10 encode what makes a small test worth running before a pilot: real tasks from the mapped workflow,
written success criteria, participants from the user population, at least one participant who uses assistive
technology, two independent evaluators, a severity scale and a decision rule fixed before the first session,
neutral task wording, a recording and consent plan, and test data the access ladder allows."""
from __future__ import annotations
import re

LEADING = re.compile(r"\b(click|tap|button|menu|tab|banner|chip|icon|link)\b", re.I)
NOT_USERS = {"fde", "vendor", "engineer", "product manager", "champion-only"}


def lint(p: dict) -> list[tuple[str, str]]:
    out = []
    steps = set(p.get("workflow_steps", []))
    for t in p.get("tasks", []):
        if t.get("step") not in steps:
            out.append(("U1", f"task {t['id']} is not drawn from a mapped workflow step"))
        if not t.get("success"):
            out.append(("U2", f"task {t['id']} has no written success criterion"))
        if LEADING.search(t.get("text", "")):
            out.append(("U7", f"task {t['id']} names the interface ('{LEADING.search(t['text']).group(0)}'); "
                              "say the goal, not the control"))
    roles = [r.lower() for r in p.get("participant_roles", [])]
    if not roles or any(r in NOT_USERS for r in roles):
        out.append(("U3", "participants must come from the people who will use the surface, not the team or champions only"))
    if not p.get("assistive_tech_participants", 0):
        out.append(("U4", "no participant who uses assistive technology (screen reader, magnifier, voice control)"))
    if p.get("evaluators", 1) < 2:
        out.append(("U5", "one evaluator codes the sessions; plan two who code independently, then reconcile"))
    if not p.get("severity_scale"):
        out.append(("U6", "no severity scale; findings cannot be ranked or gated"))
    if not p.get("recording_plan"):
        out.append(("U8", "no consent and recording plan (who keeps recordings, where, until when)"))
    if not p.get("decision_rule"):
        out.append(("U9", "no decision rule written before the first session"))
    if p.get("test_data") not in ("stand-in", "approved sample"):
        out.append(("U10", f"test data '{p.get('test_data')}' is not a stand-in or an approved sample (access ladder)"))
    return out


STEPS = ["look-up", "freshness", "source", "draft-change", "fallback", "report-error", "hand-off"]


def draft_plan() -> dict:
    return {"name": "claims card usability test v0", "workflow_steps": STEPS,
            "tasks": [
                {"id": "T1", "step": "look-up", "text": "Find the open reserve and what is blocking it", "success": "states amount and rule"},
                {"id": "T2", "step": "freshness", "text": "Check the banner and say whether the status is current", "success": ""},
                {"id": "T3", "step": "source", "text": "Click the source chip for the deductible", "success": "opens policy record"},
                {"id": "T4", "step": "draft-change", "text": "Draft a reserve change for approval", "success": "draft sent to approver"},
                {"id": "T5", "step": "demo", "text": "Explore the new features", "success": ""},
            ],
            "participant_roles": ["FDE", "champion-only"], "assistive_tech_participants": 0, "evaluators": 1,
            "severity_scale": None, "recording_plan": None, "decision_rule": None, "test_data": "production export"}


def revised_plan() -> dict:
    return {"name": "claims card usability test v1", "workflow_steps": STEPS,
            "tasks": [
                {"id": "T1", "step": "look-up", "text": "Find the open reserve on this claim and what is blocking it", "success": "states amount and blocking rule"},
                {"id": "T2", "step": "freshness", "text": "Decide whether the claim status you see is current", "success": "says 'as of last sync' and names the late source"},
                {"id": "T3", "step": "source", "text": "Show where the deductible figure comes from", "success": "opens the policy record behind the figure"},
                {"id": "T4", "step": "draft-change", "text": "Ask for the reserve to be raised and send it for approval", "success": "draft reaches the named approver"},
                {"id": "T5", "step": "fallback", "text": "Finish the look-up while the assistant is unavailable", "success": "uses the fallback route to the record"},
                {"id": "T6", "step": "report-error", "text": "Tell the team that one stated fact is wrong", "success": "report carries the turn's audit id"},
                {"id": "T7", "step": "hand-off", "text": "Continue this claim in the full claims system without retyping", "success": "lands on the same claim with context"},
            ],
            "participant_roles": ["adjuster", "senior adjuster", "claims clerk"], "assistive_tech_participants": 1,
            "evaluators": 2, "severity_scale": "1 cosmetic, 2 minor, 3 major, 4 blocks the task",
            "recording_plan": "consent form; recordings in the customer's tenant; deleted 90 days after the readout",
            "decision_rule": "no open severity 3-4 problem on any task, and each of T1-T5 succeeded at least 5 of 6, or the pilot is held", "test_data": "stand-in"}
