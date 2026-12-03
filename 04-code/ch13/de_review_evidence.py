"""Definitive Edition, Chapter 8 (Section 'What one review can show'): what Caldwell's sprint-2
review and decision register, already published in sprint_review.py and decision_register.py, can
show as rates rather than as a point estimate.

The 18 of 23 accepted points, the 3 open and overdue records, and D-01's age of 51 days on day 56
are the chapter's existing lab outputs. The 80% and 60% rates, the 5% risks and the 14-day sprint
length are the author's illustrative inputs, not Caldwell findings.
Run: python de_review_evidence.py interval | tell | register
"""
import sys
import _path  # noqa: F401
from cadence_data import caldwell_register, caldwell_sprint2
from fieldkit.cadence import review
from fieldkit import reviewstats as R

# illustrative rates a practice might want one review to tell apart
GOOD, BAD, RISK = 0.80, 0.60, 0.05
SPRINT_LEN = 14
TODAY = 56


def _review():
    items = [i for i in caldwell_sprint2() if i.key != "C-06"]  # C-06 (P3) was not planned
    return review("sprint 2", items, TODAY)


def interval():
    r = _review()
    iv = R.accept_interval(r.accepted_points, r.committed)
    print(f"{'item':<28}{'n':>5}{'accepted':>10}{'rate':>8}   95% interval      one-sided 95% lower")
    print(f"{'Caldwell sprint 2 points':<28}{iv.committed:>5}{iv.accepted:>10}"
          f"{iv.rate:>8.1%}   {iv.lo:6.1%} to {iv.hi:6.1%}   {iv.lower_one_sided:7.1%}")
    print(f"the interval includes both {GOOD:.0%} and {BAD:.0%}: "
          f"{'yes' if iv.lo < BAD < iv.hi and iv.lo < GOOD < iv.hi else 'no'}")
    print("18 of 23 accepted is the published sprint-2 count; the interval is exact Clopper-Pearson, "
          "the same arithmetic Section 6.4 used for signed criteria")


def tell():
    r = _review()
    t = R.sprints_to_tell(GOOD, BAD, r.committed, RISK, RISK)
    print(f"to tell a {GOOD:.0%} practice from a {BAD:.0%} one "
          f"(vendor and customer risk each {RISK:.0%}, illustrative):")
    print(f"  items needed (n, c)     {t.items}  (pass if at most {t.c} points are not accepted)")
    print(f"  sprints of {t.points_per_sprint} points   {t.sprints}")
    print(f"  vendor risk at {GOOD:.0%}     {t.vendor_risk:.1%}")
    print(f"  customer risk at {BAD:.0%}  {t.customer_risk:.1%}")
    print(f"  one sprint of {t.points_per_sprint} is not enough; {t.sprints} sprints of that size cover the {t.items}-item plan")


def register():
    reg = caldwell_register()
    recs = list(reg.records.values())
    open_recs = [rec for rec in recs if rec.status == "open"]
    overdue = [a for a in reg.alerts(TODAY) if a[1] == "OVERDUE"]
    open_n, overdue_n = len(open_recs), len(overdue)
    share = R.overdue_share(open_n, overdue_n)
    oldest = max(open_recs, key=lambda rec: rec.age(TODAY))
    age = R.ages_in_sprints(oldest.age(TODAY), SPRINT_LEN)
    print(f"Caldwell register, day {TODAY}")
    print(f"  open records              {open_n}")
    print(f"  overdue of those          {overdue_n}  ({share:.0%})")
    print(f"  oldest open               {oldest.key}  {oldest.age(TODAY)} days  "
          f"({age.complete_sprints} complete {SPRINT_LEN}-day sprints + {age.leftover_days} days)")
    print(f"  {SPRINT_LEN}-day sprint length and the overdue share are read from the published register; "
          f"no new events are added")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "interval"
    {"interval": interval, "tell": tell, "register": register}[mode]()
