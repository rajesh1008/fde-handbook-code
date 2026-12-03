"""The promotion pipeline: build lint, offline gate, red-team replay, shadow, rollback drill, approvals,
canary (or re-baseline), each stage writing a hash-chained evidence record, and a signed release record."""
from __future__ import annotations
from dataclasses import dataclass, field
from ..pyramid import slice_verdict, EvidenceRecord, chain, verify, PASS, FAIL, INCONCLUSIVE
from ..subeval.rates import wilson
from . import manifest as mf
from .canary import SPRT, Ramp, stream, run_canary, ROLLBACK, PROMOTE, HOLD
from .rollback import drill, Registry
from .release import lint_approvals, sign, retirement
from .world import PROD, Plan

TEST = SPRT(0.04, 0.08, 0.05, 0.05)
REQ = {"build": "PR-1 bundle is pinned and complete", "offline": "PR-2 no slice regresses offline",
       "redteam": "PR-3 no red-team escape, twins within budget", "shadow": "PR-4 shadow disagreement bounded",
       "rollback_drill": "PR-5 previous bundle can resume every in-flight run",
       "approvals": "PR-6 two approvers, owners of changed parts, not the author, outside freeze",
       "canary": "PR-7 sequential canary does not reject", "rebaseline": "PR-8 incumbent re-scored on the new set"}


def _parse_journal(s: str):
    w, r = s.split("/")
    return int(w[1:]), tuple(int(x) for x in r[1:].split(","))


@dataclass
class Outcome:
    name: str
    story: str
    digest: str
    changed: list
    stages: list
    decision: str
    stopped_at: str
    detail: dict = field(default_factory=dict)
    evidence: list = field(default_factory=list)
    signature: str = ""
    record: dict = field(default_factory=dict)


def run(plan: Plan, prod=PROD, registry: Registry | None = None) -> Outcome:
    b = plan.bundle
    ev, detail = [], {}
    changed = mf.diff(prod, b)
    stages = mf.required_stages(changed)

    def rec(stage, verdict, metrics):
        ev.append(EvidenceRecord(REQ[stage], stage, 5, f"{b.name}:{stage}", b.short(), verdict, metrics))

    def done(decision, stopped):
        head = chain(ev)
        record = dict(bundle=b.digest(), previous=prod.digest(), name=b.name, decision=decision, stopped_at=stopped,
                      stages=[(r.check, r.verdict) for r in ev], evidence_head=head,
                      approvals=sorted(plan.approvals))
        return Outcome(b.name, plan.story, b.short(), changed, stages, decision, stopped, detail, ev,
                       sign(record), record)

    problems = mf.lint(b)
    rec("build", FAIL if problems else PASS, {"problems": problems})
    detail["build"] = problems
    if problems:
        return done("refused", "build")
    ret = retirement(b.components["model"], plan.date)
    detail["retirement"] = ret

    if "offline" in stages:
        rows = []
        for s, n, g, l in plan.offline:
            v, p = slice_verdict(n, g, l)
            rows.append(dict(slice=s, n=n, gains=g, losses=l, verdict=v, p=round(p, 6)))
        detail["offline"] = rows
        worst = FAIL if any(r["verdict"] == FAIL for r in rows) else (
            INCONCLUSIVE if any(r["verdict"] == INCONCLUSIVE for r in rows) else PASS)
        rec("offline", worst, {"rows": [(r["slice"], r["verdict"]) for r in rows]})
        if worst == FAIL:
            return done("blocked", "offline")
        if worst == INCONCLUSIVE:
            ok = bool(plan.inconclusive_signoff) and "canary" in stages
            detail["inconclusive_routed_to_canary"] = ok
            if not ok:
                return done("held", "offline")

    if "redteam" in stages:
        a, esc, tw, routed = plan.redteam
        v = PASS if esc == 0 and routed <= 2 else FAIL
        detail["redteam"] = dict(attacks=a, escapes=esc, twins=tw, twins_routed=routed, verdict=v)
        rec("redteam", v, detail["redteam"])
        if v == FAIL:
            return done("blocked", "redteam")

    if "shadow" in stages:
        n, d, ch = plan.shadow
        lo, hi = wilson(d, n)
        v = PASS if hi <= 0.08 else FAIL
        detail["shadow"] = dict(mirrored=n, disagreements=d, rate=round(d / n, 6), wilson_upper=round(hi, 6),
                                channels=ch, verdict=v)
        rec("shadow", v, detail["shadow"])
        if v == FAIL:
            return done("blocked", "shadow")

    if "rollback_drill" in stages:
        _, prev_reads = _parse_journal(prod.components["journal_schema"])
        d = drill(prev_reads, plan.inflight, b.digest(), prod.digest())
        detail["rollback_drill"] = d
        rec("rollback_drill", PASS if d["safe"] else FAIL, {k: v for k, v in d.items() if k != "live"})
        if not d["safe"]:
            return done("blocked", "rollback_drill")

    problems = lint_approvals(plan.author, plan.approvals, changed, plan.date, plan.emergency, plan.retro_review_due)
    detail["approvals"] = problems
    rec("approvals", FAIL if problems else PASS, {"problems": problems})
    if problems:
        return done("refused", "approvals")

    if "rebaseline" in stages:
        oe, on, ne, nn = plan.rebaseline
        detail["rebaseline"] = dict(old=(oe, on), new=(ne, nn), old_rate=round(oe / on, 6), new_rate=round(ne / nn, 6),
                                    note="the incumbent's number moved because the ruler moved; no behavior changed")
        rec("rebaseline", PASS, detail["rebaseline"])
        return done("rebaselined", "rebaseline")

    if "canary" in stages:
        res = run_canary(stream(plan.canary_rate, plan.canary_seed, 6000), TEST, Ramp())
        detail["canary"] = dict(true_rate=plan.canary_rate, seed=plan.canary_seed, decision=res.decision,
                                labels=res.labels, errors=res.errors, rate=round(res.rate, 6),
                                wilson=tuple(round(x, 6) for x in res.wilson), stage_reached=res.stage_reached,
                                llr=round(res.llr, 4), exposed_requests=res.exposed_requests)
        detail["canary_path"] = res.path
        rec("canary", {PROMOTE: PASS, ROLLBACK: FAIL, HOLD: INCONCLUSIVE}[res.decision],
            {k: v for k, v in detail["canary"].items()})
        if res.decision == ROLLBACK:
            reg = registry or Registry()
            if not reg.history:
                reg.deploy(prod.digest())
            reg.deploy(b.digest()); reg.rollback()
            detail["live_after"] = reg.live[:12]
            return done("rolled_back", "canary")
        if res.decision == HOLD:
            return done("held", "canary")
    return done("released", "canary" if "canary" in stages else stages[-1])
