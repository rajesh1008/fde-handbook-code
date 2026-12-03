"""Definitive Edition lab (Chapter 4): where to sit next.
Stratified estimate of Caldwell's monthly hands-on intake hours from the 202 watched documents, its standard
error, and three ways to spend the next 60 observed documents: repeat the same session mix, allocate in
proportion to volume, or Neyman allocation (volume times spread). Stand-in data from caldwell_discovery."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fieldkit"))
from collections import Counter, defaultdict
import caldwell_discovery as cd
from fieldkit.discovery_stats import stratified_total, neyman, projected_se

NEXT = 60
docs = cd.watched_documents()
samples = defaultdict(list)
for d in docs:
    samples[d.path].append(d.work_min)
vol = {p.pid: p.volume for p in cd.PATHS}
hours, se, detail = stratified_total(vol, samples)
print("Monthly hands-on intake hours from watched documents (paths with at least one observation)")
print(f"{'path':<5}{'vol/mo':>7}{'n':>4}{'mean min':>9}{'sd min':>7}{'hours/mo':>9}")
for p in vol:
    n, m, s = detail[p]
    if m is None:
        print(f"{p:<5}{vol[p]:>7,}{n:>4}{'-':>9}{'-':>7}{'-':>9}   not observed: excluded, flag it")
        continue
    print(f"{p:<5}{vol[p]:>7,}{n:>4}{m:>9.1f}{(s if s is not None else float('nan')):>7.1f}{vol[p] * m / 60:>9.0f}")
print(f"estimate: {hours:,.0f} hours a month, standard error {se:,.0f} ({se / hours:.1%}); 95% interval {hours - 1.96 * se:,.0f} to {hours + 1.96 * se:,.0f}")
sds = {p: detail[p][2] for p in vol if detail[p][2] is not None}
cur = {p: detail[p][0] for p in vol}
obs = [p for p in sds]
mix = Counter(d.path for d in docs)
same = {p: round(NEXT * mix[p] / len(docs)) for p in obs}
prop = neyman({p: vol[p] for p in obs}, NEXT)
ney = neyman({p: vol[p] * sds[p] for p in obs}, NEXT, minimum=1)
print()
print(f"spending the next {NEXT} observed documents")
print(f"{'path':<5}{'same mix':>9}{'by volume':>10}{'Neyman':>8}")
for p in obs:
    print(f"{p:<5}{same[p]:>9}{prop[p]:>10}{ney[p]:>8}")
for name, a in (("same session mix", same), ("in proportion to volume", prop), ("Neyman (volume x spread)", ney)):
    s2 = projected_se(vol, sds, cur, a)
    print(f"  {name:<26} projected standard error {s2:5.1f} hours ({s2 / hours:.1%})")
print("P11 has no observations; no allocation can estimate it until a session sits where it arrives.")
