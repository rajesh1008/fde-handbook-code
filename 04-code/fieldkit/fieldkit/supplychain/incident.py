"""The security incident playbook for an agent, linted and timed.

A playbook is a set of steps with an owner, a phase, the steps it waits for, a stand-in duration and the evidence
it touches. `lint` checks the rules a tabletop exercise usually finds broken: every owner is one on-call role the
roster maps to a single person at the time (not a team, not "TBD"); containment comes before eradication; the
evidence is preserved before anything is cleaned; the customer is told within the contract's notice window and
that notice does not wait for recovery; a compromised key or token is rotated; recovery restores from the pinned
manifest, not from whatever the registry serves today. `timeline` computes earliest start and finish for each
step and the critical path."""
from __future__ import annotations
from dataclasses import dataclass

PHASES = ("detect", "triage", "contain", "preserve", "eradicate", "recover", "notify", "review")
ROSTER = ("incident commander", "FDE on call", "customer security lead", "platform engineer on call",
          "vendor counsel", "customer privacy officer")


@dataclass(frozen=True)
class Step:
    id: str
    name: str
    phase: str
    owner: str
    after: tuple = ()
    minutes: int = 0
    evidence: tuple = ()

    def __post_init__(self):
        assert self.phase in PHASES, self.phase


def _ancestors(steps: dict, sid: str, acc=None) -> set:
    acc = set() if acc is None else acc
    for p in steps[sid].after:
        if p not in acc:
            acc.add(p); _ancestors(steps, p, acc)
    return acc


def timeline(playbook) -> dict:
    steps = {s.id: s for s in playbook}
    order, seen, temp = [], set(), set()

    def visit(i):
        if i in seen:
            return
        if i in temp:
            raise ValueError(f"cycle at {i}")
        temp.add(i)
        for p in steps[i].after:
            visit(p)
        temp.discard(i); seen.add(i); order.append(i)
    for i in steps:
        visit(i)
    start, finish, prev = {}, {}, {}
    for i in order:
        s = steps[i]
        start[i] = max((finish[p] for p in s.after), default=0)
        prev[i] = max(s.after, key=lambda p: finish[p]) if s.after else None
        finish[i] = start[i] + s.minutes
    end = max(finish, key=finish.get)
    path, cur = [], end
    while cur:
        path.append(cur); cur = prev[cur]
    by = lambda ph: max((finish[i] for i in steps if steps[i].phase == ph), default=None)
    return {"start": start, "finish": finish, "critical": path[::-1], "total": finish[end],
            "contained": by("contain"), "notified": by("notify"), "recovered": by("recover")}


def lint(playbook, notice_minutes: int, key_compromised: bool) -> list[str]:
    steps = {s.id: s for s in playbook}
    errs, unknown = [], []
    for s in playbook:
        if s.owner not in ROSTER:
            errs.append(f"{s.id}: owner '{s.owner}' is not one on-call role on the roster")
        for p in s.after:
            if p not in steps:
                unknown.append(f"{s.id}: waits for unknown step {p}")
    if unknown:
        return errs + unknown
    contain = [i for i, s in steps.items() if s.phase == "contain"]
    preserve = [i for i, s in steps.items() if s.phase == "preserve"]
    for i, s in steps.items():
        anc = _ancestors(steps, i)
        if s.phase == "eradicate":
            if not contain or not set(contain) & anc:
                errs.append(f"{i}: eradication does not wait for containment")
            if not preserve or not set(preserve) & anc:
                errs.append(f"{i}: eradication does not wait for evidence preservation")
        if s.phase == "notify" and any(steps[a].phase == "recover" for a in anc):
            errs.append(f"{i}: customer notice waits for recovery")
    if not preserve:
        errs.append("no evidence-preservation step")
    if not any(s.phase == "notify" for s in playbook):
        errs.append("no customer-notice step")
    else:
        t = timeline(playbook)
        if t["notified"] > notice_minutes:
            errs.append(f"customer notice at {t['notified']} min, after the {notice_minutes}-min window")
    if key_compromised and not any("rotate" in s.name.lower() for s in playbook):
        errs.append("a key or token is compromised and no step rotates it")
    if not any(s.phase == "recover" and "manifest" in " ".join(s.evidence) for s in playbook):
        errs.append("recovery does not restore from the pinned manifest")
    return errs
