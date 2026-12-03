"""Bounded-loop spec and validator (Chapter 25, Listing 25.8).

RECONSTRUCTED in the Definitive Edition (DE-003, 1 December 2026). The original 04-code/ch25/loop_spec.py was
missing from the repository, which broke 04-code/ch47/pod_loops.py. This file restores only what can be checked:

* validate() contains every line of the excerpt printed as Listing 25.8, unchanged, plus the two checks that the
  excerpt omits (trigger and intervention points). Their messages are the ones recorded in the committed output
  04-code/ch47/output/pod_loops.txt.
* LoopSpec carries the fields that ch47/pod_loops.py passes; PROPERTIES lists the seven properties named in
  Chapter 25 (trigger, stop condition, persisted state, independent verifier, cost bound, unattended changes,
  intervention points).
* Verification: with this file, ch47/pod_loops.py reproduces its committed output byte for byte.

NOT reconstructed: the rehearsal functions and output/loop_spec.json that Chapter 25 describes (LS-01 v0/v1,
the replayed nights of days 102 to 115). Their figures in the chapter cannot be regenerated from this repository.
"""
from dataclasses import dataclass, field

PROPERTIES = ("trigger", "stop condition", "persisted state", "independent verifier", "cost bound",
              "unattended changes", "intervention points")
DRAFT_OPS = frozenset({"create_draft", "write_loop_state"})     # what a loop may do with nobody watching
REQUIRED_INTERVENTIONS = ("pause", "stop on bound")             # named people for these, at least


@dataclass
class LoopSpec:
    id: str
    agent_identity: str
    trigger: str = ""
    stop: dict = field(default_factory=dict)
    state_store: str = ""
    verifier: dict = field(default_factory=dict)
    cost_bound_usd: float = 0.0
    cost_enforced_by: str = ""
    unattended_ops: tuple = ()
    intervention: dict = field(default_factory=dict)
    oversight: str = ""


def validate(spec, allowed_ops=DRAFT_OPS):
    f = []
    if not spec.trigger:
        f.append(("trigger", "nothing says what starts a run"))
    s = spec.stop
    if not s or s.get("judged_by") == spec.agent_identity:
        f.append(("stop condition", "none, or judged by the agent itself"))
    if not spec.state_store or spec.state_store == "context":
        f.append(("persisted state", "state lives in the prompt; it grows every attempt and dies with the run"))
    v = spec.verifier
    if not v or v.get("identity") in (spec.agent_identity, None) or v.get("same_model"):
        f.append(("independent verifier", "the agent, or the agent's model, checks its own work"))
    if spec.cost_bound_usd <= 0:
        f.append(("cost bound", "no ceiling in dollars"))
    elif spec.cost_enforced_by in ("", "agent"):
        f.append(("cost bound", "ceiling counted by the agent, not enforced outside it"))
    extra = set(spec.unattended_ops) - set(allowed_ops)
    if not spec.unattended_ops or extra:
        f.append(("unattended changes", f"not restricted to drafts: {sorted(extra) or 'unspecified'}"))
    missing = [k for k in REQUIRED_INTERVENTIONS if not (spec.intervention or {}).get(k)]
    if missing:
        f.append(("intervention points", f"unnamed: {missing}"))
    return f
