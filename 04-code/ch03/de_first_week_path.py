"""Definitive Edition Chapter 3 lab: the first week as a critical path (Caldwell, fictional).

python de_first_week_path.py          # both scenarios: modal schedule, critical path, 20,000 draws
Inputs and provenance: data/de_ch03_inputs.json. ALL DURATIONS ARE ILLUSTRATIVE. Nothing here calls a model.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "fieldkit"))
from fieldkit.first_week import Task, cpm, simulate, p_by  # noqa: E402

D = json.load(open(os.path.join(HERE, "data", "de_ch03_inputs.json")))
PER_DAY = D["subscription_per_month"] / D["days_per_month"]


def tasks(name):
    return [Task(t["key"], t["name"], t["owner"], tuple(t["duration"]), tuple(t["deps"]), t["not_before"])
            for t in D["scenarios"][name]]


def report(name, label):
    ts = tasks(name)
    r = cpm(ts)
    s = simulate(ts, draws=20000, seed=7)
    q = s["quantiles"]
    print(f"== {label} ==")
    print(f"{'task':<46}{'owner':<34}{'start':>6}{'end':>6}{'slack':>7}{'crit':>6}")
    for t in sorted(ts, key=lambda t: (r['es'][t.key], t.key)):
        print(f"{t.name[:45]:<46}{t.owner[:33]:<34}{r['es'][t.key]:>6.1f}{r['ef'][t.key]:>6.1f}"
              f"{r['slack'][t.key]:>7.1f}{s['criticality'][t.key]:>6.0%}")
    print(f"modal schedule: gate on day {r['finish']:.1f}; critical path " + " -> ".join(r["critical"]))
    print(f"20,000 draws: P50 day {q[0.5]:.1f}, P80 day {q[0.8]:.1f}, P95 day {q[0.95]:.1f}; "
          f"P(gate by day {D['deal_sheet_gate_day']}) = {p_by(s['finishes'], D['deal_sheet_gate_day']):.0%}, "
          f"P(by day 45) = {p_by(s['finishes'], 45):.0%}")
    return r, s


if __name__ == "__main__":
    print(f"target: {D['target']}; day 1 = kickoff; calendar days; durations illustrative")
    print(f"deal-sheet plan puts this gate on day {D['deal_sheet_gate_day']}, the field estimate on day "
          f"{D['field_estimate_gate_day']} (Section 2.7)\n")
    ra, sa = report("as_run", "AS RUN: the week in Sections 3.2 to 3.6")
    print()
    rb, sb = report("with_owners", "WITH OWNERS: the replayed week of Section 3.11")
    print()
    d50 = sa["quantiles"][0.5] - sb["quantiles"][0.5]; d80 = sa["quantiles"][0.8] - sb["quantiles"][0.8]
    print(f"difference: P50 {d50:.1f} days, P80 {d80:.1f} days; at ${PER_DAY:,.0f} of subscription per calendar day "
          f"that is ${d50 * PER_DAY:,.0f} (P50) to ${d80 * PER_DAY:,.0f} (P80) paid before the first gate")
    print("the first five days themselves are no faster in the replay: both weeks end on day 5")
