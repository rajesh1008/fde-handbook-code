"""Definitive Edition, Chapter 9 (Section 'What a signed sample can show'):

What Caldwell's published stratum sizes can, and cannot, show as rates.

The convenience sample of 200 held six mailed first notices of loss (Section 16.5).
The gold-set plan of 300 draws 20 in that stratum. This lab does not invent an
observed accuracy for mailed first notices. It reports the optimistic exact
interval (every item in the stratum succeeds) and the smallest n that tells
two illustrative rates apart. The 80% and 60% rates and the 5% risks are the
author's illustrative inputs, not Caldwell findings.

Run: python de_slice_power.py interval | tell
"""
import sys
import _paths  # noqa: F401
from fieldkit import privmeasure as P

# published stratum sizes (Section 16.5 / sample_plan.py)
CONVENIENCE_MAILED = 6
PLAN_MAILED = 20
# illustrative rates a practice might want one stratum to tell apart
GOOD, BAD, RISK = 0.80, 0.60, 0.05


def interval():
    print(f"{'stratum (published n)':<40}{'n':>5}{'successes':>11}   95% interval      one-sided 95% lower")
    for label, n in (("mailed first notices in the 200, if 6/6", CONVENIENCE_MAILED),
                     ("mailed first notices in the 300 plan, if 20/20", PLAN_MAILED)):
        iv = P.optimistic_interval(n)
        print(f"{label:<40}{iv.n:>5}{iv.successes:>11}"
              f"   {iv.lo:6.1%} to {iv.hi:6.1%}   {iv.lower_one_sided:7.1%}")
    six, twenty = P.optimistic_interval(CONVENIENCE_MAILED), P.optimistic_interval(PLAN_MAILED)
    miss = P.rate_interval(PLAN_MAILED - 1, PLAN_MAILED)
    print(f"6/6 includes both {BAD:.0%} and {GOOD:.0%}: "
          f"{'yes' if six.lo < BAD < six.hi and six.lo < GOOD < six.hi else 'no'}")
    print(f"20/20 lower bound is {twenty.lo:.1%}, just above {GOOD:.0%} — optimistic only, not an observed accuracy")
    print(f"if 19 of 20 succeeded (illustrative, not a Caldwell count): "
          f"{miss.lo:6.1%} to {miss.hi:6.1%}, which includes {GOOD:.0%}")
    print("n is the published count; 6/6 and 20/20 are the optimistic case (every item correct), "
          "not an observed Caldwell accuracy. The interval is exact Clopper-Pearson, "
          "the same arithmetic Sections 6.4 and 8.11 used")


def tell():
    plan = P.n_to_tell(GOOD, BAD, RISK, RISK)
    print(f"to tell a {GOOD:.0%} rate from a {BAD:.0%} one "
          f"(vendor and customer risk each {RISK:.0%}, illustrative):")
    print(f"  items needed (n, c)           {plan.n}  (pass if at most {plan.c} are not successes)")
    print(f"  vendor risk at {GOOD:.0%}           {plan.vendor_risk:.1%}")
    print(f"  customer risk at {BAD:.0%}        {plan.customer_risk:.1%}")
    for label, n in (("convenience sample, mailed first notices", CONVENIENCE_MAILED),
                     ("gold-set plan, mailed first notices", PLAN_MAILED),
                     ("items the plan needs in the stratum", plan.n)):
        ok = P.can_tell(n, GOOD, BAD, RISK, RISK)
        print(f"  n={n:<3} {label:<42}  {'enough' if ok else 'not enough'}")
    print(f"the 20-file allocation is one third of the {plan.n}-item rule; "
          f"the 6-file convenience count is one tenth")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "interval"
    {"interval": interval, "tell": tell}[mode]()
