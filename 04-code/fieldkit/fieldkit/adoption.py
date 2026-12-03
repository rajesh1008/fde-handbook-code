"""Definitive Edition, Chapter 5: change on the desk, and adoption you can measure.

Two small tools. A change-impact register records, for every role whose work changes, what is removed,
added or changed, the weekly hours moved, the training, who tells them and when, and what they do when
the system is down; lint() refuses a register a rollout cannot be planned from. The adoption measures
turn usage records into a ladder (eligible, trained, logged in, used on a real case, active this week,
share of the work, accepted without rewrite), with clinic-clustered intervals and the number of clinics
an audit needs. Standard library only; the interval helpers come from fieldkit.evidence.
"""
import math
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

from .evidence import wilson, cluster_bootstrap, design_effect

# ---------------------------------------------------------------- change-impact register
NOTICE_DAYS = 21          # author guidance: people hear about a change to their work at least three weeks ahead
LINE_MESSENGERS = ("manager", "lead", "supervisor", "director")


@dataclass
class RoleChange:
    role: str
    people: int
    removed: Tuple[str, ...] = ()
    added: Tuple[str, ...] = ()
    changed: Tuple[str, ...] = ()
    hours_removed: float = 0.0        # hours a week per person
    hours_added: float = 0.0
    training_hours: float = 0.0
    messenger: str = ""               # who tells them, as "Name (relationship)"
    notice_day: int | None = None     # engagement day the people in the role are told
    fallback: str = ""                # what they do when the system is down or wrong
    consulted: bool = False           # did anyone in the role shape the design (observed or interviewed)?
    sponsor_told_of_load: bool = False

    @property
    def net_hours(self) -> float:
        return self.hours_added - self.hours_removed

    @property
    def changes(self) -> bool:
        return bool(self.removed or self.added or self.changed)


@dataclass
class ChangeRegister:
    customer: str
    go_live_day: int
    roles: List[RoleChange] = field(default_factory=list)


def lint(reg: ChangeRegister) -> List[Tuple[str, str, str]]:
    """Return (level, role, message). BLOCK findings must be cleared before a go-live date is promised."""
    out = []
    for r in reg.roles:
        if not r.changes:
            continue
        if not r.consulted:
            out.append(("BLOCK", r.role, "nobody in this role shaped the design; their hard cases are unknown"))
        if not r.messenger:
            out.append(("BLOCK", r.role, "nobody is named to tell these people their work is changing"))
        elif not any(w in r.messenger.lower() for w in LINE_MESSENGERS):
            out.append(("WARN", r.role, f"the messenger ({r.messenger}) is not in their line; news about your own work should come from your own manager"))
        if r.notice_day is None:
            out.append(("BLOCK", r.role, "no date on which the people in this role are told"))
        elif reg.go_live_day - r.notice_day < NOTICE_DAYS:
            out.append(("WARN", r.role, f"told on day {r.notice_day}, {reg.go_live_day - r.notice_day} days before go-live (guidance: at least {NOTICE_DAYS})"))
        if not r.fallback:
            out.append(("BLOCK", r.role, "no fallback: nobody has written what this role does when the system is down or wrong"))
        if r.added and r.training_hours <= 0:
            out.append(("BLOCK", r.role, "new tasks and no training"))
        if r.net_hours > 0 and not r.sponsor_told_of_load:
            out.append(("WARN", r.role, f"net load rises by {r.net_hours:+.1f} h a week per person and the sponsor has not been told"))
    return out


def load_summary(reg: ChangeRegister) -> List[Tuple[str, int, float, float]]:
    """(role, people, net hours a week per person, net hours a week for the role)."""
    return [(r.role, r.people, r.net_hours, r.net_hours * r.people) for r in reg.roles if r.changes]


# ---------------------------------------------------------------- adoption ladder
LADDER = ("eligible", "trained", "logged in", "used on a real case", "active this week",
          "work through the system", "accepted without rewrite")


@dataclass
class ClinicWeek:
    clinic: str
    eligible: int             # coordinators expected to use the system
    trained: int
    logged_in: int            # ever logged in
    used: int                 # ever completed a real referral with it
    active: int               # completed at least one real referral this week
    referrals: int            # referrals the clinic handled this week, by any route
    through_system: int       # of those, drafted through the system
    accepted: int             # of those, sent without a rewrite of the draft


def ladder(rows: Sequence[ClinicWeek]) -> List[Tuple[str, int, int, float]]:
    """(rung, count, denominator, share). People rungs use eligible coordinators; work rungs use referrals."""
    e = sum(r.eligible for r in rows); ref = sum(r.referrals for r in rows); thr = sum(r.through_system for r in rows)
    out = [("eligible", e, e, 1.0)]
    for name, attr in (("trained", "trained"), ("logged in", "logged_in"), ("used on a real case", "used"), ("active this week", "active")):
        c = sum(getattr(r, attr) for r in rows); out.append((name, c, e, c / e if e else 0.0))
    out.append(("work through the system", thr, ref, thr / ref if ref else 0.0))
    acc = sum(r.accepted for r in rows); out.append(("accepted without rewrite", acc, thr, acc / thr if thr else 0.0))
    return out


def share_of_work(rows: Sequence[ClinicWeek], draws: int = 20000, seed: int = 11):
    """Pooled share of referrals drafted through the system, with a naive Wilson interval and a clinic-clustered
    bootstrap interval, and the design effect. Returns dict."""
    per = [(r.through_system, r.referrals) for r in rows if r.referrals > 0]
    c = sum(a for a, _ in per); n = sum(b for _, b in per)
    lo_w, hi_w = wilson(c, n)
    p, lo_b, hi_b = cluster_bootstrap(per, draws=draws, seed=seed)
    return dict(share=p, wilson=(lo_w, hi_w), cluster=(lo_b, hi_b), deff=design_effect(per), clinics=len(per), referrals=n)


def icc_from_deff(deff: float, mean_cluster_size: float) -> float:
    """Intraclass correlation implied by a design effect, from the usual approximation deff = 1 + (m - 1) * icc (see Section 2.11)."""
    if mean_cluster_size <= 1:
        return 0.0
    return max(0.0, (deff - 1.0) / (mean_cluster_size - 1.0))


def clinics_needed(p: float, half_width: float, per_clinic: int, icc: float, z: float = 1.959963984540054) -> int:
    """Clinics to observe (an audit sample, or live clinics used to predict the rest), each contributing per_clinic referrals, for a normal-approximation interval of the given
    half-width on a share near p, allowing for clustering by clinic."""
    if not 0 < p < 1 or half_width <= 0 or per_clinic < 1:
        raise ValueError("bad arguments")
    n_srs = z * z * p * (1 - p) / (half_width * half_width)
    deff = 1 + (per_clinic - 1) * icc
    return math.ceil(n_srs * deff / per_clinic)


def logins_overstate(rows: Sequence[ClinicWeek]) -> float:
    """Ratio of the logged-in share of coordinators to the share of referrals actually drafted through the system."""
    e = sum(r.eligible for r in rows); ref = sum(r.referrals for r in rows)
    li = sum(r.logged_in for r in rows) / e if e else 0.0
    w = sum(r.through_system for r in rows) / ref if ref else 0.0
    return li / w if w else math.inf
