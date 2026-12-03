"""The intake desk's human review plan: Chapter 18's register, queue, catch trials, accessibility and plan
lint applied to the workshop's agent (Definitive Edition, Chapter 19). Roles, not people; stand-in volumes."""
from __future__ import annotations
from ..review import oversight, queueing, plan as rplan, a11y, vigilance
from ..review.oversight import Point
from . import world as W

STOP = "intake lead: switch the agent to manual intake (every document to the clerk queue)"


def draft_register() -> list[Point]:
    return [
        Point("I1", "typed none: document leaves intake for the correspondence queue", "medium", "on-the-loop",
              reviewer="correspondence lead", can_override=True, stop=STOP, sample_rate=0.0, alert=False,
              competence="intake training"),
        Point("I2", "proceed band: draft goes to claims-core with no field review", "medium", "on-the-loop",
              reviewer="intake lead", can_override=True, stop=None, sample_rate=0.02, alert=True,
              competence="intake training"),
        Point("I3", "review band: a clerk checks the flagged fields", "medium", "in-the-loop",
              reviewer="intake clerk", can_override=True, stop=STOP, review_sla_min=30, capacity_ref=None,
              competence="intake training"),
        Point("I4", "escalate band: illegible page, guard route or low critical field", "high", "in-the-loop",
              reviewer="escalation desk (senior intake clerk)", can_override=True, stop=STOP, review_sla_min=120,
              capacity_ref="ch19 staffing v1", competence=None),
        Point("I5", "C09 fast-track and adjuster routing (written rules)", "medium", "on-the-loop",
              reviewer="claims supervisor", can_override=True, stop=STOP, sample_rate=0.02, alert=True,
              competence="routing rules owner's briefing"),
        Point("I6", "C10 special-investigation indicators", "high", "on-the-loop", reviewer="SIU analyst",
              can_override=True, stop=STOP, sample_rate=0.10, alert=True, competence="SIU certification"),
        Point("I7", "C05 attaches a document to an existing claim on a fuzzy match", "high", "in-the-loop",
              reviewer="intake clerk", can_override=True, stop=STOP, review_sla_min=30, capacity_ref="ch19 staffing v1",
              competence="intake training", irreversible=True, two_person=False),
        Point("I8", "router thresholds, rule cards and the release boundary", "high", "in-command",
              stop="claims operations owner and CTO: revert to the last signed release", competence=None),
    ]


def revised_register() -> list[Point]:
    r = {p.id: p for p in draft_register()}
    r["I1"].sample_rate, r["I1"].alert = 0.05, True        # daily reconciliation: first notices with no record
    r["I2"].stop = STOP
    r["I3"].capacity_ref = "ch19 staffing v1"
    r["I4"].competence = "escalation training on the C09 and C10 routing rules"
    r["I6"].mode, r["I6"].review_sla_min, r["I6"].capacity_ref = "in-the-loop", 240, "SIU queue plan"
    r["I7"].two_person = True                              # a second clerk confirms before anything is attached
    return list(r.values())


def daily_volumes(with_repairs: bool, repair_share: float, per_day: float | None = None) -> dict:
    """Review and escalation documents a day at the shadow run's band shares (of all shadow documents)."""
    base = W.SHADOW_DOCS / W.SHADOW_DAYS_N
    per_day = base if per_day is None else per_day
    k = per_day / base
    review = k * W.BANDS["review"] / W.SHADOW_DAYS_N + (repair_share * per_day if with_repairs else 0.0)
    return dict(docs=per_day, review=review, escalate=k * W.BANDS["escalate"] / W.SHADOW_DAYS_N)


def staffing(review_per_day: float, design_handle: float) -> list[dict]:
    hourly = [review_per_day * s for s in W.PROFILE]
    return queueing.hourly_plan(hourly, design_handle, W.WAIT_T_MIN, W.WAIT_TARGET, W.MAX_UTIL, W.SHRINKAGE)


def clerk_screen_draft() -> dict:
    return {"name": "intake review screen (stand-in) v1", "timeout": {"minutes": 10, "warn_s": 0},
            "components": [
                dict(id="document-pane", fg="#3C4043", bg="#FFFFFF", px=16),
                dict(id="field-confidence", fg="#202124", bg="#FFFFFF", px=14, color_only=True),
                dict(id="accept-field", interactive=True, target=(20, 20), spaced=False, name="Accept",
                     fg="#FFFFFF", bg="#1A73E8", px=14),
                dict(id="citation-link", interactive=True, target=(120, 24), name=None, fg="#1A73E8",
                     bg="#FFFFFF", px=14),
                dict(id="route-adjuster", interactive=True, target=(120, 32), name="Send to adjuster",
                     fg="#FFFFFF", bg="#9AA0A6", px=14),
                dict(id="saved-toast", fg="#202124", bg="#E8F0FE", px=14, status=True, live_region=False),
            ]}


def clerk_screen_revised() -> dict:
    return {"name": "intake review screen (stand-in) v2",
            "timeout": {"minutes": 10, "warn_s": 60, "extend_simple": True, "extend_times": 20},
            "components": [
                dict(id="document-pane", fg="#3C4043", bg="#FFFFFF", px=16),
                dict(id="field-confidence", fg="#202124", bg="#FFFFFF", px=14),
                dict(id="accept-field", interactive=True, target=(88, 32), name="Accept field value",
                     fg="#FFFFFF", bg="#1A73E8", px=16, focus="#174EA6"),
                dict(id="citation-link", interactive=True, target=(160, 28), name="Open cited page",
                     fg="#174EA6", bg="#FFFFFF", px=16, focus="#174EA6"),
                dict(id="route-adjuster", interactive=True, target=(140, 32), name="Send to adjuster",
                     fg="#FFFFFF", bg="#5F6368", px=16, focus="#174EA6"),
                dict(id="saved-status", fg="#202124", bg="#E8F0FE", px=14, status=True, live_region=True),
            ]}


def draft_plan(scheduled):
    return {"register": "draft", "staffing": {"design": "ai-first", "scheduled": [1] * len(scheduled)},
            "stop": STOP, "adoption": {"metrics": ["share of documents in proceed"]}}


def revised_plan(scheduled, catch_n):
    return {"register": "revised",
            "staffing": {"design": "decide-first on critical fields in review, ai-first otherwise",
                         "scheduled": scheduled},
            "catch_trials": {"rate": 0.03, "floor": 0.80, "n_for_estimate": catch_n},
            "breaks": {"max_block_min": 50},
            "audit": {"second_share": 0.05, "kappa_floor": 0.60, "dwell_floor_s": 15, "cadence": "weekly"},
            "reliance": {"bands": "router bands", "design": {"critical field under 0.95": "decide-first",
                                                            "other review fields": "ai-first"}},
            "accessibility": {"automated": "clean", "manual_owner": "accessibility lead", "at_session": True},
            "competence": {"gold_n": 40, "rotation": "one unassisted half-day a week", "takeover_drill": "monthly in pilot"},
            "adoption": {"metrics": ["proceed share", "review override rate", "dwell", "catch detection",
                                     "documents keyed outside the tool"]},
            "stop": STOP + "; claims operations owner for thresholds (register I8)",
            "reviewers": {"consulted": True, "tlx": "monthly"}}


def run(repair_share: float) -> dict:
    d_reg, r_reg = draft_register(), revised_register()
    d_find, r_find = oversight.lint(d_reg), oversight.lint(r_reg)
    vol0 = daily_volumes(False, repair_share)
    vol1 = daily_volumes(True, repair_share)
    vol2 = daily_volumes(True, repair_share, W.IN_SCOPE_MONTH / W.WORK_DAYS)
    crit_share = 0.40           # stand-in: share of review documents whose flagged field is a critical field
    handle = crit_share * W.HANDLE["review, decide first"] + (1 - crit_share) * W.HANDLE["review, AI draft first"]
    st0 = staffing(vol0["review"], W.HANDLE["review, AI draft first"])
    st1 = staffing(vol1["review"], handle)
    st2 = staffing(vol2["review"], handle)
    need = [r["c"] for r in st1]
    sched = [r["scheduled"] for r in st1]
    catch_n = vigilance.catch_trials_needed(0.80, 0.10)
    s_d, s_r = clerk_screen_draft(), clerk_screen_revised()
    a_d, a_r = a11y.check(s_d), a11y.check(s_r)
    p_d = rplan.lint(draft_plan(sched), need, register_findings=len(d_find))
    p_r = rplan.lint(revised_plan(sched, catch_n), need, register_findings=len(r_find))
    return dict(draft_register=d_reg, revised_register=r_reg, draft_findings=d_find, revised_findings=r_find,
                volumes=dict(without=vol0, with_repairs=vol1, in_scope=vol2), staffing_in_scope=st2, handle=handle, crit_share=crit_share,
                staffing_ai_first=st0, staffing_plan=st1, catch_n=catch_n, a11y_draft=a_d, a11y_revised=a_r,
                plan_draft=p_d, plan_revised=p_r, scheduled=sched, needed=need)
