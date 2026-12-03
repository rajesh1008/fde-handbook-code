"""Definitive Edition Chapter 2 lab: what the day-2 demo proved, and what an agentic demo cannot.

python de_demo_evidence.py              # intervals, clustering, channels, pass^k, compounding, zero-failure trials
Day-2 scores are the C053 fixture (04-code/ch03/output/day2_demo_score.txt). The reliability tables are arithmetic,
not measurements of any system.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "fieldkit"))
from fieldkit.evidence import (wilson, cluster_bootstrap, design_effect, task_success, zero_failure_trials,  # noqa: E402
                               pass_hat_k, curated_demo_gap)

D = json.load(open(os.path.join(HERE, "data", "de_ch02_inputs.json")))["day2_demo"]


def pct(a, b=None):
    return f"{a:.0%}" if b is None else f"{a:.0%}-{b:.0%}"


def main():
    per = [(v, D["fields_per_doc"]) for v in D["caldwell_fields_right_per_doc"].values()]
    c = sum(a for a, _ in per); n = sum(b for _, b in per)
    print("WHAT THE DAY-2 DEMO PROVED  (Caldwell fixture, scored by Anne Kessler; 95% intervals)")
    lo, hi = wilson(D["demo_set_right"], D["demo_set_fields"])
    print(f"  Northlight demo set, self-scored : {D['demo_set_right']}/{D['demo_set_fields']}  Wilson {pct(lo, hi)}   (typed forms, wrong population)")
    lo, hi = wilson(c, n)
    print(f"  Caldwell, fields as independent  : {c}/{n}  Wilson {pct(lo, hi)}")
    p, blo, bhi = cluster_bootstrap(per)
    deff = design_effect(per)
    print(f"  Caldwell, documents resampled    : {p:.0%}  bootstrap {pct(blo, bhi)}   design effect {deff:.2f},"
          f" effective n {n / deff:.0f} fields")
    full = sum(1 for a, b in per if a == b)
    lo, hi = wilson(full, len(per))
    print(f"  documents with every field right : {full}/{len(per)}  Wilson {pct(lo, hi)}")
    print("  by channel:")
    for ch, (a, b) in D["by_channel"].items():
        lo, hi = wilson(a, b)
        print(f"    {ch:<6} {a:>2}/{b}  {a / b:.0%}  Wilson {pct(lo, hi)}")
    print("  planned gold set (the rewritten accuracy claim: 300 documents, production mix), same accuracy and clustering:")
    for docs in (10, 30, 100, 300):
        nf = docs * D["fields_per_doc"]; eff = nf / deff
        lo, hi = wilson(round(0.58 * eff), round(eff))
        print(f"    {docs:>3} documents  {nf:>5} fields  effective {eff:>6.0f}  interval {pct(lo, hi)}  half-width {(hi - lo) / 2 * 100:.1f} points")
    print()
    print("SELECTION: a demo drawn from the easiest tenth of inputs (illustrative accuracy curve 0.99 - 0.6 d^2)")
    ds = [i / 999 for i in range(1000)]
    demo, field = curated_demo_gap(ds, lambda d: 0.99 - 0.6 * d * d, 0.10)
    print(f"  expected accuracy on the demo slice {demo:.1%}, on the whole population {field:.1%}")
    print()
    print("COMPOUNDING: chance a sequential agent task succeeds, steps independent, every step must succeed")
    steps = [1, 5, 10, 20, 40]
    print("  step reliability " + "".join(f"{m:>8} st" for m in steps))
    for s in (0.999, 0.99, 0.98, 0.95, 0.90):
        print(f"  {s:<16} " + "".join(f"{task_success([s] * m):>11.1%}" for m in steps))
    print()
    print("CONSISTENCY: pass^k for one task under independent trials with per-trial success p (pass^k = p^k)")
    ks = [1, 2, 4, 8, 16]
    print("  p      " + "".join(f"{'k=' + str(k):>9}" for k in ks))
    for pr in (0.99, 0.95, 0.90, 0.80, 0.60):
        print(f"  {pr:<6} " + "".join(f"{pr ** k:>9.1%}" for k in ks))
    print("  estimator on recorded trials, 8 runs of one task with 6 successes:"
          f" pass^1 {pass_hat_k(6, 8, 1):.3f}  pass^2 {pass_hat_k(6, 8, 2):.3f}  pass^4 {pass_hat_k(6, 8, 4):.3f}"
          f"  pass^8 {pass_hat_k(6, 8, 8):.3f}")
    print()
    print("ZERO-FAILURE EVIDENCE: consecutive successes needed to claim reliability >= target (95% confidence)")
    for t in (0.90, 0.95, 0.98, 0.99, 0.995, 0.999):
        print(f"  {t:<6} {zero_failure_trials(t):>5} trials")
    vol = 14800 / 21.7
    print()
    print(f"AT VOLUME: Caldwell's ~{vol:.0f} documents a working day (14,800 a month / 21.7 days), expected failures a day")
    for s in (0.99, 0.98, 0.95):
        for m in (1, 5, 10):
            f = vol * (1 - task_success([s] * m))
            print(f"  step {s}  steps {m:>2}  task success {task_success([s] * m):6.1%}  failures/day {f:6.1f}")


if __name__ == "__main__":
    main()
