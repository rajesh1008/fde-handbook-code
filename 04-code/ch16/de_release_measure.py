"""Definitive Edition, Chapter 9 (Section 'What a de-identified release can still measure'):

The k=5 suppression options already printed by deid_attack.py (Listing 16.8) on
the 105-row structured table of the 200, and what the chosen release can still
slice. No new rows or quasi-identifiers are added.

Run: python de_release_measure.py options | chosen
"""
import sys
from collections import Counter
import _paths  # noqa: F401
from standin_sample import sample
from claimsgen import TOWNS
from fieldkit.deid import shift_days
from fieldkit import privmeasure as P

K = 5
SECRET = "held-by-caldwell-privacy-office"  # same key as Listing 16.8; never leaves Caldwell
COUNTY = {t: "Hartford County" for t in TOWNS}
COUNTY.update({"Middletown": "Middlesex County", "Meriden": "New Haven County"})


def town(d):
    loc = d["gold"]["loss_location"]
    return loc.rsplit(", ", 1)[-1] if loc else None


def rows():
    real = sample()
    return [dict(i=i, loss_date=d["gold"]["loss_date"], town=town(d), loss_type=d["gold"]["loss_type"], claim=d["id"])
            for i, d in enumerate(real) if town(d) and d["gold"]["loss_date"]]


def generalize(r, grain):
    y, m, dd = (int(x) for x in r["loss_date"].split("-"))
    s = shift_days(r.get("claim", r["loss_date"]), SECRET)
    m2 = max(1, min(12, m + (1 if dd + s > 28 else -1 if dd + s < 1 else 0)))
    when = f"2026-{m2:02d}" if grain == "month" else f"2026-Q{(m2 - 1) // 3 + 1}" if grain == "quarter" else "dropped"
    return dict(loss_date=when, town=COUNTY[r["town"]], loss_type=r["loss_type"])


OPTIONS = (
    ("month", ["loss_date", "town", "loss_type"]),
    ("quarter", ["loss_date", "town", "loss_type"]),
    ("quarter", ["loss_date", "loss_type"]),
    ("no date", ["town", "loss_type"]),
)


def _eval(grain, keys, source):
    gen = [generalize(r, grain) for r in source]
    return gen, P.suppress_under_k(gen, keys, K)


def options():
    source = rows()
    print(f"v2 options for the structured table (k={K}): {len(source)} rows (the published release table)")
    print(f"{'grain':<10}{'keys':<28}{'suppressed':>11}{'kept':>8}{'groups kept':>13}")
    chosen = None
    for grain, keys in OPTIONS:
        gen, s = _eval(grain, keys, source)
        print(f"{grain:<10}{'+'.join(k.replace('_', ' ') for k in keys):<28}{s.suppressed:>11}{s.kept:>8}{s.groups_kept:>13}")
        if chosen is None or s.kept > chosen[2].kept:
            chosen = (grain, keys, s)
    grain, keys, s = chosen
    print(f"chosen: {grain}, {' + '.join(k.replace('_', ' ') for k in keys)}  "
          f"(keeps the most rows; the regression slice does not need a date)")
    print("these are the published Listing 16.8 options, restated with kept counts and remaining groups")


def chosen():
    source = rows()
    grain, keys = "no date", ["town", "loss_type"]
    gen, s = _eval(grain, keys, source)
    print(f"chosen release: {grain}, {' + '.join(k.replace('_', ' ') for k in keys)}, k={K}")
    print(f"  rows in the table             {s.total}")
    print(f"  suppressed (groups smaller than k={K})  {s.suppressed}  ({s.share:.0%})")
    print(f"  rows kept                     {s.kept}")
    print(f"  groups that remain            {s.groups_kept}")
    # month is not a key of the chosen table
    print("  measurable slices              town + loss type (county-generalized)")
    print("  not measurable on this release month or quarter of loss (the date was dropped)")
    with_date, s_month = _eval("month", ["loss_date", "town", "loss_type"], source)
    print(f"  cost of keeping a month slice {s_month.suppressed} of {s_month.total} rows suppressed, "
          f"against {s.suppressed} of {s.total} on the chosen table")
    print("no new quasi-identifiers; the table is the published 200-file release")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "options"
    {"options": options, "chosen": chosen}[mode]()
