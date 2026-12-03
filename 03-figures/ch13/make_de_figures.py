"""Definitive Edition figure for new Chapter 8 (what one review can show).
Data: 04-code/ch13/de_review_evidence.py on the published Caldwell sprint-2 review (18 of 23 points)
and decision register (day 56). The 80% / 60% rates are illustrative.
Run from anywhere: python 03-figures/ch13/make_de_figures.py"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch13"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fieldkit import reviewstats as R, acceptance as A
import de_review_evidence as L
OUT = ROOT / "03-figures" / "ch13"; OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=200, gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.32})
iv = R.accept_interval(18, 23)
# left: interval
a1.plot([iv.lo * 100, iv.hi * 100], [0, 0], color=TEAL, lw=10, solid_capstyle="butt")
a1.plot([iv.rate * 100], [0], "o", color="white", mec=NAVY, mew=1.8, ms=10, zorder=5)
a1.plot([iv.lower_one_sided * 100], [0], "|", color=PURPLE, ms=20, mew=2.6)
a1.axvline(60, color=CORAL, ls="--", lw=1.4, label="60% (illustrative)")
a1.axvline(80, color=AMBER, ls="--", lw=1.4, label="80% (illustrative)")
a1.set_yticks([0]); a1.set_yticklabels(["Caldwell sprint 2\n18 of 23 points"])
a1.set_xlim(40, 100); a1.set_xlabel("acceptance share, % (95% exact interval; dot = observed 78%)")
a1.legend(loc="upper left", frameon=False, fontsize=9)
a1.set_title("One review cannot tell 80% from 60%", color=NAVY, fontsize=11.5, loc="left"); clean(a1)
a1.text(iv.lo * 100, 0.18, f"{iv.lo:.1%}", ha="center", color=NAVY, fontsize=9)
a1.text(iv.hi * 100, 0.18, f"{iv.hi:.1%}", ha="center", color=NAVY, fontsize=9)
a1.set_ylim(-0.7, 0.85)

# right: chance a 23-point sprint's share falls in an interval that still includes both rates
# Better: sample-size curve - sprints vs whether find_plan n is covered
# Show binomial sampling distribution of 23-point share, and cumulative sprints needed.
xs = list(range(1, 7))
ns = [23 * k for k in xs]
needed = R.sprints_to_tell(0.80, 0.60, 23)
colors = [CORAL if k < needed.sprints else TEAL for k in xs]
a2.bar(xs, ns, color=colors, width=0.7)
a2.axhline(needed.items, color=PURPLE, ls="--", lw=1.6, label=f"{needed.items} items (n, c) = ({needed.items}, {needed.c})")
for k, n, c in zip(xs, ns, colors):
    a2.text(k, n + 1.5, str(n), ha="center", fontsize=9, color=NAVY, fontweight="bold")
a2.set_xlabel("sprints of 23 committed points")
a2.set_ylabel("committed points accumulated")
a2.set_xticks(xs)
a2.set_ylim(0, 160)
a2.legend(frameon=False, fontsize=9, loc="upper left")
a2.set_title("Three sprints of this size cover the 60-item plan", color=NAVY, fontsize=11.5, loc="left"); clean(a2)
fig.savefig(OUT / "fig08-de-review.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig08-de-review.png")
