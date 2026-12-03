"""Definitive Edition figures for new Chapter 9 (signed-sample power and de-identified release).
Data: 04-code/ch16/de_slice_power.py and de_release_measure.py on published Caldwell counts.
Run from anywhere: python 03-figures/ch16/make_de_figures.py"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
sys.path.insert(0, str(ROOT / "04-code" / "ch16"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
from fieldkit import privmeasure as P
import de_release_measure as R
OUT = ROOT / "03-figures" / "ch16"; OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})

def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)

# ----- fig09-de-sample.png -----
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.8, 5.2), dpi=200, gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.38})
rows = [
    ("6 mailed first notices\nin the 200, if 6/6", P.optimistic_interval(6), TEAL),
    ("20 in the 300-file plan,\nif 20/20 (optimistic)", P.optimistic_interval(20), TEAL),
    ("20 in the plan, if 19/20\n(illustrative, not observed)", P.rate_interval(19, 20), GREY),
]
for i, (lab, iv, color) in enumerate(rows):
    y = 2 - i
    a1.barh([y], [iv.hi - iv.lo], left=iv.lo, height=0.5, color=color, edgecolor=NAVY, alpha=0.9 if color == TEAL else 0.75)
    a1.plot(iv.rate, y, "o", color="white", ms=8, markeredgecolor=NAVY, markeredgewidth=1.2, zorder=5)
    a1.plot(iv.lower_one_sided, y, "D", color=PURPLE, ms=6, zorder=5)
    a1.text(iv.lo - 0.015, y, f"{iv.lo:.1%}", ha="right", va="center", fontsize=8, color=NAVY)
    a1.text(min(iv.hi + 0.015, 1.0), y + 0.28, f"{iv.hi:.1%}", ha="right" if iv.hi > 0.98 else "left", va="bottom", fontsize=8, color=NAVY)
a1.axvline(0.60, color=CORAL, ls="--", lw=1.4, label="60% (illustrative)")
a1.axvline(0.80, color=AMBER, ls="--", lw=1.4, label="80% (illustrative)")
a1.set_xlim(0.28, 1.08)
a1.set_ylim(-0.55, 2.7)
a1.set_yticks([2, 1, 0])
a1.set_yticklabels([r[0] for r in rows], fontsize=8.3)
a1.set_xlabel("exact 95% interval on the stratum rate")
a1.set_title("Even a perfect 6-file slice includes 60% and 80%", color=NAVY, fontsize=11.5, loc="left")
handles = [Patch(facecolor=TEAL, edgecolor=NAVY, label="optimistic interval"),
           Patch(facecolor=GREY, edgecolor=NAVY, label="illustrative 19/20"),
           plt.Line2D([0], [0], color=CORAL, ls="--", label="60%"),
           plt.Line2D([0], [0], color=AMBER, ls="--", label="80%"),
           plt.Line2D([0], [0], marker="D", color=PURPLE, ls="none", label="one-sided 95% lower")]
a1.legend(handles=handles, frameon=False, fontsize=7.8, loc="upper left")
clean(a1)

ns = [6, 20, 60]
labels = ["convenience\n(6)", "gold-set plan\n(20)", "rule that tells\n80% from 60%\n(60)"]
colors = [CORAL, CORAL, TEAL]
a2.bar(range(3), ns, color=colors, edgecolor=NAVY, width=0.62)
a2.axhline(60, color=PURPLE, ls="--", lw=1.5, label="60-item plan")
for i, n in enumerate(ns):
    a2.text(i, n + 1.8, str(n), ha="center", va="bottom", color=NAVY, fontweight="bold")
a2.set_xticks(range(3)); a2.set_xticklabels(labels, fontsize=8.5)
a2.set_ylabel("documents in the mailed-first-notice stratum")
a2.set_ylim(0, 80)
a2.set_title("Twenty files are not a 60-item pass rule", color=NAVY, fontsize=11.5, loc="left")
a2.legend(frameon=False, fontsize=8.5)
clean(a2)
fig.savefig(OUT / "fig09-de-sample.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig09-de-sample.png")

# ----- fig09-de-release.png -----
fig, (b1, b2) = plt.subplots(1, 2, figsize=(12.8, 5.2), dpi=200, gridspec_kw={"width_ratios": [1.2, 1], "wspace": 0.34})
source = R.rows()
short = [
    "month\n(date, town, type)",
    "quarter\n(date, town, type)",
    "quarter\n(date, type)",
    "no date ✓\n(town, type)",
]
suppressed, kept = [], []
for grain, keys in R.OPTIONS:
    _, s = R._eval(grain, keys, source)
    suppressed.append(s.suppressed)
    kept.append(s.kept)
x = np.arange(len(short)); w = 0.38
b1.bar(x - w/2, suppressed, w, color=CORAL, edgecolor=NAVY, label="suppressed")
b1.bar(x + w/2, kept, w, color=TEAL, edgecolor=NAVY, label="kept")
for i, (s, k) in enumerate(zip(suppressed, kept)):
    b1.text(i - w/2, s + 1.8, str(s), ha="center", fontsize=9, color=NAVY, fontweight="bold")
    b1.text(i + w/2, k + 1.8, str(k), ha="center", fontsize=9, color=NAVY, fontweight="bold")
b1.set_xticks(x); b1.set_xticklabels(short, fontsize=8.2)
b1.set_ylabel("rows of 105")
b1.set_ylim(0, 115)
b1.set_title("Keeping a month slice suppresses 89 of 105 rows", color=NAVY, fontsize=11.5, loc="left")
b1.legend(frameon=False, fontsize=8.5, loc="upper right")
clean(b1)

_, chosen = R._eval("no date", ["town", "loss_type"], source)
# top: kept / suppressed
b2.barh([1], [chosen.kept], color=TEAL, edgecolor=NAVY, height=0.45, label=f"kept {chosen.kept}")
b2.barh([1], [chosen.suppressed], left=chosen.kept, color=CORAL, edgecolor=NAVY, height=0.45, label=f"suppressed {chosen.suppressed}")
b2.text(chosen.kept/2, 1, f"{chosen.kept} rows, {chosen.groups_kept} groups", ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
b2.text(chosen.kept + chosen.suppressed/2, 1, str(chosen.suppressed), ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
# bottom: two full-width bands as a legend of measurability, using 0-1 scale? Better: equal-width category bars
# Use two compact rows of text-backed bars of length 105 to stay on the same axis.
b2.barh([0.15], [105], color=TEAL, edgecolor=NAVY, height=0.35)
b2.text(52.5, 0.15, "Still measurable: town + loss type (county-generalized)", ha="center", va="center", color="white", fontsize=8.4, fontweight="bold")
b2.barh([-0.35], [105], color=CORAL, edgecolor=NAVY, height=0.35)
b2.text(52.5, -0.35, "Not measurable: month or quarter of loss (date dropped)", ha="center", va="center", color="white", fontsize=8.4, fontweight="bold")
b2.set_xlim(0, 105)
b2.set_ylim(-0.75, 1.55)
b2.set_yticks([1]); b2.set_yticklabels(["Chosen table\n(105 rows)"])
b2.set_xlabel("rows")
b2.set_title("The chosen release keeps 84 rows in 7 groups", color=NAVY, fontsize=11.5, loc="left")
b2.legend(frameon=False, fontsize=8.5, loc="upper right")
clean(b2)
fig.savefig(OUT / "fig09-de-release.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig09-de-release.png")
