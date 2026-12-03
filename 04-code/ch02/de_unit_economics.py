"""Definitive Edition Chapter 2 lab: the two ledgers of one running deployment (Caldwell, fictional).

python de_unit_economics.py            # ledgers for four run profiles, break-even review share, sweep
Inputs and their provenance: data/de_ch02_inputs.json. Nothing here calls a model.
"""
import json, os, sys
from dataclasses import replace
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "fieldkit"))
from fieldkit.unit_economics import Workload, RunProfile, ledgers, breakeven_review_share, sweep, renewal_signal  # noqa: E402

D = json.load(open(os.path.join(HERE, "data", "de_ch02_inputs.json")))


def caldwell():
    c = D["caldwell_workload"]; v = lambda k: c[k]["value"]
    minutes = v("hands_on_hours_per_month") * 60 / v("docs_per_month")
    w = Workload("Caldwell Mutual", v("docs_per_month"), minutes, v("wage_per_hour"), v("other_value_per_doc"))
    exc_minutes = v("exception_minute_share") * minutes / v("exception_doc_share")
    run = D["vendor_run"]; profiles = []
    for label, p in D["profiles"].items():
        em = p["exception_minutes"] if p["exception_minutes"] is not None else exc_minutes
        profiles.append(RunProfile(label, p["inference_cost_per_doc"], p["retry_rate"], p["review_share"],
                                   p["review_minutes"], p["exception_share"], em, run["platform_per_month"],
                                   run["sustain_fde_hours"], run["loaded_rate"]))
    return w, profiles, v("acv"), minutes, exc_minutes


def k(x):
    return f"{x / 1000:,.1f}k"


def main():
    w, profiles, acv, minutes, exc_minutes = caldwell()
    print("TWO LEDGERS, ONE DEPLOYMENT  Caldwell Mutual, production steady state, per month (fictional; profiles illustrative)")
    print(f"workload: {w.docs_per_month:,.0f} docs/month, {minutes:.2f} hands-on min/doc before, ${w.wage_per_hour}/h;"
          f" routine-only exception minutes {exc_minutes:.1f}")
    print(f"labor before: {k(ledgers(w, profiles[0], acv).labor_before)}  subscription: {k(acv / 12)}")
    print()
    print(f"{'profile':<16}{'STP':>6}{'residual':>10}{'avoided':>10}{'other':>9}{'cust net':>10}{'vend cost':>11}{'vend mgn':>9}  signal")
    for p in profiles:
        l = ledgers(w, p, acv)
        print(f"{p.label:<16}{l.straight_through:>6.0%}{k(l.residual_labor):>10}{k(l.labor_avoided):>10}{k(l.other_value):>9}"
              f"{k(l.customer_net):>10}{k(l.vendor_cost):>11}{l.vendor_margin:>9.0%}  {renewal_signal(l)}")
    print()
    print("break-even review share (customer net = 0, other inputs held):")
    for p in profiles:
        b = breakeven_review_share(w, p, acv)
        cap = 1 - p.exception_share
        txt = ("none: under water at zero review" if b is None else
               f"not reached: positive even at the {cap:.0%} ceiling" if abs(b - cap) < 1e-9 else f"{b:.0%}")
        print(f"  {p.label:<16} {txt}")
    print()
    print("sweep, 'field, month 3' profile, review share 0% to 80%:")
    base = profiles[1]
    for l in sweep(w, base, acv, [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]):
        print(f"  {l.profile:<12} customer net {k(l.customer_net):>8}   vendor margin {l.vendor_margin:.0%}")
    annual = {p.label: 12 * ledgers(w, p, acv).customer_net for p in profiles}
    print()
    print("customer net per year: " + "; ".join(f"{a} {k(v)}" for a, v in annual.items()))


if __name__ == "__main__":
    main()
