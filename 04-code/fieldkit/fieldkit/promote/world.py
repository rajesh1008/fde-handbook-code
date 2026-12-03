"""Larkspur Release Desk: a labeled synthetic promotion lab (case LR-1608, seed 16).

Larkspur is a stand-in claims-intake agent with a production bundle v41 and eight candidate releases.
Every count below is designed, and every canary stream is drawn from random.Random with a stated seed.
It is not a Caldwell, Greystone, Pennant, Northline, Meridian or Solstice event, and not a published
benchmark. People are roles (dev.a, eval.b, risk.c, rules.d, rel.e), not named customer staff.
Dollar and minute figures are stand-ins.
"""
from __future__ import annotations
from dataclasses import dataclass, field, replace
from .manifest import Bundle
from .flaky import CheckRuns
from .cache import EvalStage
from .rollback import InFlight

SEED = 16
CASE = "LR-1608"
DESK = "Larkspur Release Desk"
NOTE = ("Labeled synthetic (seed 16, case LR-1608): designed counts and seeded canary streams; "
        "not a Caldwell, Greystone, Pennant, Northline, Meridian or Solstice event; not a published benchmark.")
LAB_DATE = "2026-12-20"      # the lab's own clock, not a calendar claim

PROD = Bundle("v41", {
    "code": "git:3f9c2a1",
    "model": "provider-x/extract-m-2026-09-15",
    "prompt": "extract-p14",
    "tools": "tools-schema-v7",
    "guardrails": "rules-2026-11-20/60-cards",
    "retrieval": "index-snap-2026-11-28",
    "router": "router-v3/0.92-0.70",
    "eval_set": "gold-300@v5",
    "journal_schema": "w2/r2",
})


def _with(name, **kw):
    c = dict(PROD.components); c.update(kw)
    return Bundle(name, c)


@dataclass
class Plan:
    """What each stage will observe for one candidate (designed)."""
    bundle: Bundle
    story: str
    author: str = "dev.a"
    offline: list = field(default_factory=list)        # (slice, n, gains, losses)
    inconclusive_signoff: str = ""                      # role that signed proceeding on an inconclusive slice
    redteam: tuple = (120, 0, 50, 1)                    # attacks, escapes, benign twins, twins routed
    shadow: tuple = (1000, 21, "email+portal+fax")      # mirrored, disagreements, channels mirrored
    canary_rate: float = 0.04
    canary_seed: int = 0
    approvals: list = field(default_factory=list)       # (person, role)
    inflight: list = field(default_factory=list)
    rebaseline: tuple = ()                               # (old_errors, old_n, new_errors, new_n)
    date: str = LAB_DATE
    emergency: bool = False
    retro_review_due: str = ""


OFFLINE_OK = [("adjuster note", 40, 2, 1), ("first notice, email", 40, 1, 1), ("first notice, fax", 50, 3, 2),
              ("first notice, mail", 60, 2, 2), ("medical bill", 30, 1, 0), ("photo log", 30, 1, 1),
              ("police report", 25, 0, 0), ("repair estimate", 25, 1, 1)]


def _offline(**over):
    rows = []
    for s, n, g, l in OFFLINE_OK:
        rows.append((s, n) + over.get(s, (g, l)))
    return rows


APPROVE_STD = [("eval.b", "eval-owner"), ("risk.c", "risk-owner")]


def plans() -> list[Plan]:
    inflight7 = lambda d, schema: [InFlight(f"run-{i:02d}", d, schema) for i in range(1, 8)]
    r7 = _with("v42-journal", code="git:8be410c", journal_schema="w3/r3")
    r7x = _with("v42-expand", code="git:8be410c", journal_schema="w2/r2,3")
    return [
        Plan(_with("v42-router", router="router-v4/0.93-0.70"), "router band change",
             offline=_offline(), canary_rate=0.04, canary_seed=1601, approvals=APPROVE_STD),
        Plan(_with("v42-prompt", prompt="extract-p15"), "prompt prefers the letter body date",
             offline=_offline(**{"first notice, mail": (1, 14)}), canary_seed=1602, approvals=APPROVE_STD),
        Plan(_with("v42-model", model="provider-x/extract-m-2026-11-30"), "model snapshot upgrade",
             offline=_offline(**{"first notice, fax": (3, 7)}), inconclusive_signoff="risk-owner",
             shadow=(1000, 38, "email+portal"), canary_rate=0.09, canary_seed=1603, approvals=APPROVE_STD),
        Plan(_with("v42-alias", model="provider-x/extract-m-latest"), "model alias instead of a pin",
             offline=_offline(), canary_seed=1604, approvals=APPROVE_STD),
        Plan(_with("v42-rules", guardrails="rules-2026-12-01/61-cards"), "one new guardrail card",
             offline=_offline(), canary_seed=1605, approvals=[("dev.a", "eval-owner"), ("rel.e", "release-manager")]),
        Plan(_with("v42-eval", eval_set="gold-300@v6"), "evaluation set refresh (adds fax pages)",
             approvals=[("eval.b", "eval-owner"), ("rel.e", "release-manager")], rebaseline=(12, 300, 19, 300)),
        Plan(r7, "journal schema 3, written in one step", offline=_offline(), canary_seed=1607,
             approvals=APPROVE_STD, inflight=inflight7(r7.digest(), 3)),
        Plan(r7x, "journal schema 3, expand step (read 2 and 3, write 2)", offline=_offline(), canary_seed=1617,
             approvals=APPROVE_STD, inflight=inflight7(r7x.digest(), 2)),
        Plan(_with("v42-flags", feature_flags="flags-2026-12-18"), "an unknown component kind",
             offline=_offline(), canary_seed=1608, approvals=APPROVE_STD),
    ]


# Owners a production promotion needs, by changed kind (in addition to two approvers who are not the author).
OWNERS = {"model": "risk-owner", "prompt": "eval-owner", "router": "risk-owner", "guardrails": "rule-owner",
          "eval_set": "eval-owner", "retrieval": "eval-owner", "tools": "risk-owner", "code": "eval-owner",
          "journal_schema": "risk-owner"}

FREEZE = ("2026-12-24", "2027-01-02")

SNAPSHOT_RETIRES = {"provider-x/extract-m-2026-09-15": "2027-01-15",
                    "provider-x/extract-m-2026-11-30": "2027-06-30"}

# Weekly re-score of production on the frozen gold set, 300 documents: a pinned snapshot and an alias.
WEEKLY_PINNED = [12, 12, 13, 12, 12, 11, 12, 12]
WEEKLY_ALIAS = [12, 12, 13, 12, 27, 28, 27, 28]
WEEKLY_N = 300

# Scenario reruns (20 each) for the flaky-check section.
SCENARIOS = [CheckRuns("S1 intake happy path", 20, 20), CheckRuns("S2 fax with a missing page", 19, 20),
             CheckRuns("S3 duplicate submission", 20, 20), CheckRuns("S4 multi-tool reschedule", 15, 20),
             CheckRuns("S5 tool timeout recovery", 11, 20), CheckRuns("S6 adversarial adjuster note", 0, 20)]

# Evaluation stages and stand-in prices for the cache section.
ALL = ("code", "model", "prompt", "tools", "retrieval", "eval_set")
EVAL_STAGES = [
    EvalStage("extract gold-300", 300, 0.12, ALL, 18.0),
    EvalStage("route gold-300", 300, 0.0004, ALL + ("router",), 1.0),
    EvalStage("judge gold-300", 300, 0.03, ALL, 6.0),
    EvalStage("red-team replay 170", 170, 0.006, ("code", "model", "prompt", "guardrails"), 4.0),
    EvalStage("scenario simulator 40", 40, 0.75, ("code", "model", "prompt", "tools", "guardrails", "retrieval",
                                                  "router", "journal_schema"), 35.0),
]
