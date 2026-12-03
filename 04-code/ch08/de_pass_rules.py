"""Definitive Edition lab (Chapter 6): how many documents prove a threshold.
Reads the seven criteria Caldwell signed on day 28 (caldwell_scope.py) and states each rate criterion as a pass
rule (n, c) with both risks. Exact binomial arithmetic, no randomness. The intraclass correlation used for C-03
is a STAND-IN value (not measured at Caldwell), chosen to show the effect of fields sharing a document."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fieldkit"))
from fieldkit.acceptance import (accept_prob, accuracy_lower_bound, demonstration_rule_c, design_effect,
                                 documents_needed, find_plan, point_rule_c, zero_failure_n)
from caldwell_scope import criteria

CRIT = {c.key: c for c in criteria()}
RATE = [k for k, c in CRIT.items() if c.threshold.startswith(">=") and c.threshold.endswith("%")]
which = sys.argv[1] if len(sys.argv) > 1 else "all"


def thr(c):
    return float(c.threshold.strip(">= %")) / 100


if which in ("rules", "all"):
    print("Rate criteria in the signed scope, read as pass rules on the set the scope names")
    print(f"  {'criterion':<10}{'bar':>7}{'set':>6}{'point rule':>14}{'95% demonstration':>21}")
    for k in RATE:
        c = CRIT[k]; t = thr(c); n = c.set_size
        if k == "C-03":
            print(f"  {k:<10}{t:>7.1%}   unit is the field sent without review; n waits on OD-4 (see 'fields')")
            continue
        cd = demonstration_rule_c(n, t)
        print(f"  {k:<10}{t:>7.1%}{n:>6}{'<= ' + str(point_rule_c(n, t)) + ' wrong':>14}"
              f"{('<= ' + str(cd) + ' wrong') if cd is not None else 'impossible':>21}"
              + ("   (n is at most 500: only matched documents count)" if k == "C-02" else ""))
    c = CRIT["C-01"]; t = thr(c); n = c.set_size
    cp, cd = point_rule_c(n, t), demonstration_rule_c(n, t)
    print(f"C-01 on {n} documents: chance of passing at each true accuracy")
    print(f"  {'true accuracy':<16}{'point rule (<= %d)' % cp:>20}{'demonstration (<= %d)' % cd:>24}")
    for truth in (0.95, 0.96, 0.97, 0.98, 0.99):
        print(f"  {truth:<16.0%}{accept_prob(n, cp, 1 - truth):>20.1%}{accept_prob(n, cd, 1 - truth):>24.1%}")
if which in ("c02", "all"):
    c = CRIT["C-02"]; t = thr(c)
    print(f"C-02 bar {t:.1%}; denominator: {c.denominator}")
    print(f"  zero false matches in 500 matched documents: exact 95% lower bound {accuracy_lower_bound(0, 500):.2%}")
    print(f"  matched documents needed for zero false matches to demonstrate {t:.1%}: {zero_failure_n(t)}"
          f" (rule of three: {3 / (1 - t):.0f})")
    for n in (600, 1000, 2000):
        print(f"  with {n:>5} matched documents the demonstration rule allows {demonstration_rule_c(n, t)} false matches")
if which in ("plan", "all"):
    print("Smallest plans that separate a good system from a bad one, 5% risk each way")
    print(f"  {'good':>6}{'bad':>6}{'n':>7}{'c':>5}{'vendor risk':>13}{'customer risk':>15}")
    for good, bad in ((0.98, 0.96), (0.98, 0.97), (0.99, 0.98), (0.995, 0.99)):
        p = find_plan(good, bad)
        print(f"  {good:>6.1%}{bad:>6.1%}{p.n:>7}{p.c:>5}{p.vendor_risk:>13.1%}{p.customer_risk:>15.1%}")
if which in ("fields", "all"):
    p = find_plan(0.99, 0.98)
    print(f"C-03 counts fields, not documents: a 99% vs 98% plan needs {p.n} independent fields (c = {p.c})")
    print("  documents to score when fields share a document (ICC is a stand-in, not a Caldwell measurement)")
    print(f"  {'fields sent per document':<26}{'ICC 0.00':>10}{'ICC 0.05':>10}{'ICC 0.10':>10}{'ICC 0.20':>10}")
    for m in (11, 7.7, 5.5):
        row = "".join(f"{documents_needed(p.n, m, icc):>10}" for icc in (0.0, 0.05, 0.10, 0.20))
        print(f"  {m:<26}{row}")
    print(f"  design effect at 11 fields and ICC 0.10: {design_effect(11, 0.10):.1f}")
