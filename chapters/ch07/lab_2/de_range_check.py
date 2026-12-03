"""Definitive Edition, Chapter 7 (Section 'Do the ranges hold?'): the day-24 Pennant estimate and the other two
inventories re-run with lines that move together, and what ten Build Completes can say about calibration.

rho is the correlation between any two lines' draws (Gaussian copula, one shared factor); fieldkit.integration
draws lines independently (rho = 0). The rho values are illustrative inputs, not measurements.
Run: python de_range_check.py shared | customers | calibration
"""
import sys
import _path  # noqa: F401
from inventories import ALL, pennant
from fieldkit import rangecheck as R

RHOS = (0.0, 0.2, 0.4, 0.6)


def shared():
    inv = pennant(); base = inv.simulate()
    print("PENNANT day 24  20,000 draws, seed 10; lines drawn with a shared factor")
    print(f"  fieldkit.integration (independent): hours P10 {base.hours.p10:,.0f}  P90 {base.hours.p90:,.0f};"
          f" tax {base.tax.p10:.2f} to {base.tax.p90:.2f}")
    print(f"{'rho':>5}{'hours P10':>11}{'P50':>7}{'P90':>7}{'tax P10':>9}{'P50':>6}{'P90':>6}{'P90/P10':>9}")
    for rho in RHOS:
        s = R.simulate_shared(inv, rho)
        print(f"{rho:>5.1f}{s.p10:>11,.0f}{s.p50:>7,.0f}{s.p90:>7,.0f}{s.tax_p10:>9.2f}{s.tax_p50:>6.2f}{s.tax_p90:>6.2f}{s.ratio:>9.2f}")


def customers():
    print(f"{'customer':<18}{'tax P10 to P90, rho 0':>24}{'rho 0.4':>16}{'ratio':>7}{'ratio':>7}")
    for k, m in ALL.items():
        inv = m(); a, b = R.simulate_shared(inv, 0.0), R.simulate_shared(inv, 0.4)
        print(f"{inv.customer:<18}{a.tax_p10:>15.2f} to {a.tax_p90:.2f}{b.tax_p10:>9.2f} to {b.tax_p90:.2f}{a.ratio:>7.2f}{b.ratio:>7.2f}")


def calibration():
    r = R.calibration_check(10, 2, 0.25)
    print("ten Build Completes, each actual set against its signed P10 to P90")
    print(f"  ranges exactly calibrated: chance of 3 or more above P90      {r.false_alarm:6.1%}")
    print(f"  P90 really exceeded 1 time in 4: chance of 3 or more above   {r.detection:6.1%}")
    print(f"  ranges exactly calibrated: chance of fewer than 8 inside     {R.inside_fewer_than(8, 10, 0.8):6.1%}")
    e = R.engagements_needed(0.25, 0.10, 0.10, 0.80)
    print(f"  to flag a 1-in-4 miss rate 80% of the time with at most 10% false alarms:")
    print(f"    {e.n} engagements, flag when more than {e.max_above} land above P90 (false alarm {e.false_alarm:.1%}, detection {e.detection:.1%})")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "shared"
    {"shared": shared, "customers": customers, "calibration": calibration}[mode]()
