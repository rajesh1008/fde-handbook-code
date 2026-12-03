"""Definitive Edition figure for new Chapter 7 (do the ranges hold?).
Data: 04-code/ch10/de_range_check.py (fieldkit.rangecheck) on the day-24 Pennant inventory; rho values are illustrative.
Run from anywhere: python 03-figures/ch10/make_de_figures.py"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch10"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fieldkit import rangecheck as R
from inventories import pennant
OUT = ROOT / "03-figures" / "ch10"; OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=200, gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.3})
inv = pennant(); cols = [TEAL, AMBER, CORAL, PURPLE]
for i, (rho, col) in enumerate(zip((0.0, 0.2, 0.4, 0.6), cols)):
    s = R.simulate_shared(inv, rho)
    a1.plot([s.p10, s.p90], [i, i], color=col, lw=9, solid_capstyle="butt")
    a1.plot([s.p50], [i], "o", color="white", mec=NAVY, mew=1.6, ms=8)
    a1.text(s.p90 + 12, i, f"{s.p10:,.0f} to {s.p90:,.0f} h", va="center", fontsize=9.5, color=NAVY)
a1.axvline(inv.total(), color=GREY, ls="--", lw=1.4); a1.text(inv.total() + 6, -0.42, "sum of most-likely lines, 1,500 h", fontsize=8.5, color=GREY)
a1.set_yticks(range(4)); a1.set_yticklabels([f"rho {r:.1f}" + (" (as in v1.4)" if r == 0 else "") for r in (0.0, 0.2, 0.4, 0.6)])
a1.set_ylim(3.5, -0.75); a1.set_xlim(1380, 2150); a1.set_xlabel("Pennant integration hours, P10 to P90 (dot = P50)")
a1.set_title("Lines that move together widen the range, not the median", color=NAVY, fontsize=11.5, loc="left"); clean(a1)
ps = [x / 100 for x in range(0, 51)]
for n, k, col in ((10, 2, CORAL), (31, 5, TEAL)):
    a2.plot([p * 100 for p in ps], [R.p_at_least(k + 1, n, p) * 100 for p in ps], color=col, lw=2.4,
            label=f"{n} engagements, flag at more than {k} above P90")
a2.axvline(10, color=LIGHT, lw=6, zorder=0); a2.text(10.5, 92, "calibrated:\n1 in 10 above P90", fontsize=8.5, color=GREY)
a2.axvline(25, color=LIGHT, lw=6, zorder=0); a2.text(25.5, 60, "1 in 4\nabove P90", fontsize=8.5, color=GREY)
a2.set_xlabel("true share of actuals above the signed P90, %"); a2.set_ylabel("chance the check flags the ranges, %")
a2.set_xlim(0, 50); a2.set_ylim(-2, 102); a2.legend(frameon=False, fontsize=9, loc="center right", bbox_to_anchor=(1.0, 0.25))
a2.set_title("Ten Build Completes are a weak test", color=NAVY, fontsize=11.5, loc="left"); clean(a2)
fig.savefig(OUT / "fig07-de-ranges.png", bbox_inches="tight", facecolor="white"); print(OUT / "fig07-de-ranges.png")
