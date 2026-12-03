"""Definitive Edition lab (Chapter 4): how much watching is enough?
Saturation statistics for the Caldwell shadowing sessions of days 12 to 22 (the same 202 watched documents as
Listing 4.x / C053 6.6). Volumes are the system-report counts already in caldwell_discovery.PATHS.
All Caldwell numbers are the book's deterministic stand-in data, not a real customer's."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fieldkit"))
from collections import Counter
import caldwell_discovery as cd
from fieldkit.discovery_stats import saturation, chao2, incidence_counts

TOTAL = sum(p.volume for p in cd.PATHS)
print("Shadowing saturation, Caldwell Mutual (paths seen in watched documents only)")
print("document-level: f1, f2 = paths seen in exactly 1, 2 documents; session-level: Q1, Q2 = paths seen in exactly 1, 2 sessions")
print(f"{'day':>3} {'sess':>4} {'docs':>5} {'paths':>5} {'f1':>3} {'f2':>3} {'Chao1':>6} {'GT cov':>7} {'Q1':>3} {'Q2':>3} {'Chao2':>6}  {'true unseen volume':>18}")
for day in sorted({s[0] for s in cd.SESSIONS}):
    docs = cd.watched_documents(upto=day)
    counts = Counter(d.path for d in docs)
    s = saturation(counts)
    unseen = sum(p.volume for p in cd.PATHS if counts.get(p.pid, 0) == 0)
    inc = [set(c) for d0, who, where, c in cd.SESSIONS if d0 <= day]
    q1, q2 = incidence_counts(inc)
    print(f"{day:>3} {len(inc):>4} {s.n:>5} {s.observed:>5} {s.f1:>3} {s.f2:>3} {s.chao1:>6.1f} {s.coverage:>7.1%} {q1:>3} {q2:>3} {chao2(inc):>6.1f}  {unseen:>7,} ({unseen / TOTAL:.1%})")
docs = cd.watched_documents()
counts = Counter(d.path for d in docs)
never = [p for p in cd.PATHS if counts.get(p.pid, 0) == 0]
print()
print("never seen in any shadowing session:", ", ".join(f"{p.pid} {p.name} ({p.volume:,}/month)" for p in never))
print("  the estimators cannot see it: no session sat where it arrives (outside the sampling frame)")
exc = Counter(d.exception for d in docs if d.exception)
se = saturation(exc)
print()
print(f"exception kinds in watched documents: {sum(exc.values())} exceptions, {se.observed} of {len(cd.EXCEPTIONS)} kinds seen")
for k, c in exc.most_common():
    print(f"  {c:>3}  {k}")
print(f"  f1={se.f1} f2={se.f2}  Chao1={se.chao1:.1f}  coverage={se.coverage:.1%}")
