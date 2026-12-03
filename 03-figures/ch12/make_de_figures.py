"""Definitive Edition figure for new Chapter 6 (how the buyer scores the bid).
Data: the ILLUSTRATIVE three-bid tender in 04-code/ch12/de_tender_scoring.py (fieldkit.tender); not Harbourline's.
Run from anywhere: python 03-figures/ch12/make_de_figures.py [outdir]"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch12"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fieldkit.tender import rank, point_value
sys.argv = [sys.argv[0], "none"]
import de_tender_scoring as T
OUT = ROOT / "03-figures" / "ch12"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
COL = {"Bid A": TEAL, "Bid B": AMBER, "Bid C": GREY}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=200, gridspec_kw={"width_ratios": [1.4, 1], "wspace": 0.3})
groups = []
for name, s in T.SHEETS.items():
    groups.append((name + "\nA and B only", dict(rank(s, [T.A, T.B]))))
    groups.append((name + "\nC enters", dict(rank(s, [T.A, T.B, T.C]))))
w = 0.26
for gi, (lab, sc) in enumerate(groups):
    for bi, b in enumerate(("Bid A", "Bid B", "Bid C")):
        if b in sc:
            a1.bar(gi + (bi - 1) * w, sc[b], w, color=COL[b], label=b if gi == 1 else None)
    order = [k for k in sorted(("Bid A", "Bid B"), key=lambda k: -sc[k])]
    a1.text(gi, max(sc.values()) + 2.5, order[0][-1] + " > " + order[1][-1], ha="center", fontsize=9.5,
            color=CORAL if gi == 1 else NAVY, fontweight="bold" if gi == 1 else "normal")
a1.set_xticks(range(len(groups))); a1.set_xticklabels(["A and B\nonly", "C\nenters"] * 3, fontsize=9)
for gi, name in enumerate(["relative to lowest", "linear to lowest\n(0 at 2x)", "linear to budget\n($2.0M)"]):
    a1.text(2 * gi + 0.5, -15, name, ha="center", va="top", fontsize=9, color=NAVY, fontweight="bold")
for x in (1.5, 3.5): a1.axvline(x, color=LIGHT, lw=6, zorder=0)
a1.set_ylim(0, 100); a1.set_ylabel("total score (60% quality, 40% price)")
a1.set_title("A bid that cannot win reverses A and B under one formula", color=NAVY, fontsize=11.5, loc="left")
a1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.0), frameon=False, ncol=3, fontsize=9); clean(a1)
names = list(T.SHEETS)
vals = [point_value(T.SHEETS[k], T.A, [T.A, T.B, T.C]) for k in names]
a2.barh(range(3), vals, color=[PURPLE, CORAL, GREEN])
for i, v in enumerate(vals): a2.text(v + 600, i, f"${v:,.0f}", va="center", fontsize=10, color=NAVY)
a2.set_yticks(range(3)); a2.set_yticklabels([k.replace(" (", "\n(") for k in names]); a2.invert_yaxis()
a2.set_xlim(0, 48000); a2.set_xlabel("price cut worth one quality point to Bid A")
a2.set_title("What one quality point is worth", color=NAVY, fontsize=11.5, loc="left"); clean(a2)
fig.savefig(OUT / "fig06-de-tender.png", bbox_inches="tight", facecolor="white"); print(OUT / "fig06-de-tender.png")
