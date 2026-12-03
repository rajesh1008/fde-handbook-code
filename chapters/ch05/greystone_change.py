"""Definitive Edition stand-in data for Chapter 5: Greystone's change-impact register for the two-clinic pilot,
and an illustrative twelve-clinic rollout for the adoption measures.

All counts, hours and days here are the book's deterministic stand-in data, built to be consistent with the
running case (pilot projected for day 140; pilot sites are Keisha Monroe's suburban clinic and Luis Ortega's
downtown clinic). The twelve-clinic rollout is ILLUSTRATIVE: it is not a Greystone result.
"""
import _path  # noqa: F401
from dataclasses import replace
from fieldkit.adoption import RoleChange, ChangeRegister, ClinicWeek

GO_LIVE = 140

V0 = ChangeRegister("Greystone Health", GO_LIVE, [
    RoleChange("referral coordinators, suburban clinic", 5,
               removed=("retype referral fields into three screens",),
               added=("check and correct the drafted request", "flag a draft that is wrong"),
               hours_removed=6.0, hours_added=3.5, training_hours=4,
               messenger="Northlight FDE at the training session", notice_day=None,
               fallback="", consulted=True),
    RoleChange("referral coordinators, downtown clinic", 6,
               removed=("retype referral fields into three screens",),
               added=("check and correct the drafted request", "flag a draft that is wrong"),
               hours_removed=6.0, hours_added=3.5, training_hours=4,
               messenger="", notice_day=None, fallback="", consulted=True),
    RoleChange("prior-authorization clinical reviewers", 3,
               added=("adjudicate drafts a coordinator disputes",),
               changed=("review queue sorted by the system, not by arrival",),
               hours_removed=0.0, hours_added=1.5, training_hours=0,
               messenger="", notice_day=None, fallback="", consulted=False),
    RoleChange("clinic managers", 2,
               changed=("weekly queue report comes from the system",),
               added=("decide when the clinic switches back to the manual queue",),
               hours_removed=1.0, hours_added=0.5, training_hours=1,
               messenger="Michael Hart's office (email)", notice_day=126, fallback="", consulted=False),
    RoleChange("IT service desk", 4,
               added=("first-line tickets for the drafting tool",),
               hours_removed=0.0, hours_added=1.0, training_hours=0,
               messenger="", notice_day=None, fallback="", consulted=False),
])

V1 = ChangeRegister("Greystone Health", GO_LIVE, [
    replace(V0.roles[0], messenger="Keisha Monroe (coordinator lead)", notice_day=112,
            fallback="manual queue in the current referral screens; Keisha switches the clinic back"),
    replace(V0.roles[1], messenger="Luis Ortega with the downtown clinic manager", notice_day=112,
            fallback="manual queue in the current referral screens; clinic manager switches back"),
    replace(V0.roles[2], training_hours=2, messenger="prior-authorization nursing manager", notice_day=112,
            fallback="review in arrival order from the manual queue", consulted=True, sponsor_told_of_load=True),
    replace(V0.roles[3], messenger="regional clinic operations director", notice_day=112,
            fallback="switch-back checklist, one page, posted at the coordinator desks", consulted=True),
    replace(V0.roles[4], training_hours=2, messenger="service desk manager", notice_day=119,
            fallback="route to Ravi Shah's integration team within one hour", consulted=True, sponsor_told_of_load=True),
])

# ---- illustrative rollout: 12 clinics, 8 weeks (not a Greystone result)
CLINICS = [  # (clinic, coordinators, referrals a week, how much of the work moves by week 8, week it starts)
    ("C01", 5, 110, 0.86, 1), ("C02", 6, 132, 0.81, 1), ("C03", 4, 88, 0.12, 1), ("C04", 5, 105, 0.74, 2),
    ("C05", 3, 66, 0.90, 2), ("C06", 6, 140, 0.08, 2), ("C07", 4, 92, 0.69, 3), ("C08", 5, 118, 0.77, 3),
    ("C09", 4, 84, 0.18, 3), ("C10", 5, 112, 0.83, 4), ("C11", 3, 70, 0.62, 4), ("C12", 6, 126, 0.71, 4),
]


def rollout(week: int):
    rows = []
    for name, n, ref, top, start in CLINICS:
        age = max(0, week - start + 1)
        ramp = min(1.0, age / 4)
        trained = n if age > 0 else 0
        logged = n if age > 0 else 0                      # everyone logs in at training
        used = min(n, round(n * min(1.0, 0.4 + top) * ramp)) if age > 0 else 0
        thr = round(ref * top * ramp)
        active = min(used, max(1 if thr else 0, round(n * min(1.0, top + 0.15) * ramp))) if age > 0 else 0
        acc = round(thr * (0.55 + 0.35 * ramp) * (0.9 if top > 0.5 else 0.6))
        rows.append(ClinicWeek(name, n, trained, logged, used, active, ref, thr, acc))
    return rows
