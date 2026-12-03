"""Definitive Edition lab (Chapter 5): adoption you can measure.
The adoption ladder, share of work with naive and clinic-clustered intervals, the login overstatement, and the
number of clinics an audit needs. Data: an ILLUSTRATIVE twelve-clinic rollout from greystone_change.py
(stand-in data, not a Greystone result)."""
import _path  # noqa: F401
import sys
from fieldkit.adoption import ladder, share_of_work, icc_from_deff, clinics_needed, logins_overstate
import greystone_change as g

WEEK = 8
rows = g.rollout(WEEK)
which = sys.argv[1] if len(sys.argv) > 1 else "all"
if which in ("ladder", "all"):
    print(f"Adoption ladder, week {WEEK} of an illustrative twelve-clinic rollout")
    for rung, c, d, s in ladder(rows):
        print(f"  {rung:<26}{c:>6} of {d:<6}{s:>7.1%}")
    print(f"  logins overstate the work moved by a factor of {logins_overstate(rows):.2f}")
if which in ("share", "all"):
    r = share_of_work(rows)
    m = r["referrals"] / r["clinics"]
    icc = icc_from_deff(r["deff"], m)
    print(f"Share of the week's referrals drafted through the system: {r['share']:.1%} ({r['referrals']} referrals, {r['clinics']} clinics)")
    print(f"  naive Wilson 95% interval      {r['wilson'][0]:.1%} to {r['wilson'][1]:.1%}")
    print(f"  clinic-clustered bootstrap 95% {r['cluster'][0]:.1%} to {r['cluster'][1]:.1%}")
    print(f"  design effect {r['deff']:.1f}; implied intraclass correlation {icc:.2f} at {m:.0f} referrals a clinic")
    print("By clinic (week %d): share through the system" % WEEK)
    for x in sorted(rows, key=lambda x: x.through_system / x.referrals):
        flag = "  <- workaround: logged in, work still done the old way" if x.through_system / x.referrals < 0.3 else ""
        print(f"  {x.clinic}  {x.through_system:>4}/{x.referrals:<4}{x.through_system / x.referrals:>6.0%}  active {x.active}/{x.eligible}{flag}")
    print("These twelve shares are a census from the system's own logs. To predict the share at clinics not yet")
    print("live, the clinic is the unit of evidence: clinics needed for an interval of the given half-width")
    print(f"  {'referrals per clinic':<22}{'+/-5 points':>12}{'+/-10 points':>14}")
    for per in (10, 40, 104):
        print(f"  {per:<22}{clinics_needed(r['share'], 0.05, per, icc):>12}{clinics_needed(r['share'], 0.10, per, icc):>14}")
if which in ("series", "all"):
    print("Weekly series (all twelve clinics): logged in vs active vs share of work")
    for w in range(1, WEEK + 1):
        L = {k: s for k, c, d, s in ladder(g.rollout(w))}
        print(f"  week {w}: logged in {L['logged in']:.0%}  active {L['active this week']:.0%}  work through system {L['work through the system']:.0%}  accepted {L['accepted without rewrite']:.0%}")
