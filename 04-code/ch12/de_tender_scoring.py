"""Definitive Edition lab (Chapter 6): how the buyer scores the bid.
An ILLUSTRATIVE three-bid tender (not Harbourline's evaluation, whose method is not in the record): 60% quality,
40% price, scored under three common price formulas. Shows rank reversal when a third bid enters, and what one
quality point is worth in money for bid A under each formula. Deterministic; no randomness."""
import _path  # noqa: F401
import sys
from fieldkit.tender import Bid, Sheet, rank, reversal, point_value, margin_to_win

A = Bid("Bid A", 80, 1_450_000)
B = Bid("Bid B", 70, 1_200_000)
C = Bid("Bid C", 40, 800_000)
SHEETS = {"relative to lowest": Sheet(0.6, 0.4, "relative_to_lowest"),
          "linear to lowest (0 at 2x)": Sheet(0.6, 0.4, "linear_to_lowest", floor_ratio=2.0),
          "linear to budget ($2.0M)": Sheet(0.6, 0.4, "linear_to_budget", budget=2_000_000)}
which = sys.argv[1] if len(sys.argv) > 1 else "all"
if which in ("reversal", "all"):
    print("Illustrative tender: quality 60%, price 40%")
    for b in (A, B, C):
        print(f"  {b.name}: quality {b.quality:.0f} of 100, price ${b.price:,.0f}")
    for name, s in SHEETS.items():
        r = reversal(s, [A, B], C)
        two = ", ".join(f"{n} {x:.1f}" for n, x in rank(s, [A, B]))
        three = ", ".join(f"{n} {x:.1f}" for n, x in r["scores"])
        print(f"{name}:")
        print(f"  A and B only:   {two}")
        print(f"  C enters:       {three}")
        print(f"  order of A and B {'REVERSED by a bid that cannot win' if r['reversed'] else 'unchanged'}")
if which in ("value", "all"):
    print("What one quality point is worth to Bid A, as a price cut with the same effect on its total")
    for name, s in SHEETS.items():
        v = point_value(s, A, [A, B, C])
        gap = margin_to_win(s, A, [A, B, C])
        lead = rank(s, [A, B, C])[0][0]
        tail = "A leads" if gap == 0 else f"leader {lead}; A needs {gap:.1f} quality points to tie"
        print(f"  {name:<28}${v:>9,.0f} a point   {tail}")
    s = SHEETS["linear to budget ($2.0M)"]
    print(f"  under the budget formula a 5-point answer is worth ${5 * point_value(s, A, [A, B, C]):,.0f} of price; "
          "under 'relative to lowest' its value moves with the other bids")
