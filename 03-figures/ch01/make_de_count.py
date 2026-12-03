"""Definitive Edition replacement for Figure 1.2 (DE-005): three answers to how many FDE jobs there are.
Every number is one the source states (Plank census pages, read December 1, 2026; saved in the
manuscript repository under run5/refs). The C053 figure's 426-736 and 18,000-25,000 ranges could not be
traced to a primary source and are not used."""
import sys, pathlib
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent
NAVY, TEAL, AMBER, CORAL, GREY = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#7A869A"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
fig, ax = plt.subplots(figsize=(10, 4.6), dpi=200)
rows = [("Strict title: live postings,\ntitle-matched (census)", NAVY),
        ("Broad reading: every customer-\nembedded engineering role", TEAL),
        ("Keyword search on a\nprofessional network", CORAL)]
ax.plot([1276], [2], "D", ms=12, color=NAVY)
ax.plot([1143], [2], "o", ms=8, mfc="white", mec=NAVY, mew=2)
ax.text(1276 * 1.35, 2, "1,276 (October 2026)\n1,143 open circle: November refresh, closed postings removed", va="center", fontsize=9.5, color=NAVY)
ax.annotate("", xy=(38000, 1), xytext=(20000, 1), arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=3))
ax.plot([20000], [1], "s", ms=11, color=TEAL)
ax.text(20000, 1.28, "more than 20,000 (June 2026 sweep)", ha="center", fontsize=9.5, color=TEAL)
ax.plot([56000], [0], "o", ms=12, color=CORAL)
ax.text(56000, 0.28, "56,000+ (matches words, not roles;\nthe census does not accept it)", ha="center", fontsize=9.5, color=CORAL)
ax.set_xscale("log"); ax.set_xlim(500, 200000); ax.set_ylim(-0.6, 2.6)
ax.set_yticks([2, 1, 0]); ax.set_yticklabels([r[0] for r in rows])
for t, (_, c) in zip(ax.get_yticklabels(), rows): t.set_color(c)
ax.set_xticks([1000, 10000, 100000]); ax.set_xticklabels(["1,000", "10,000", "100,000"])
ax.grid(axis="x", color="#E8EDF3"); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_xlabel("open roles worldwide (log scale)")
ax.set_title("Three answers to 'how many FDE jobs are there?'", loc="left", color=NAVY, fontsize=12)
fig.text(0.01, -0.02, "Source: Plank, \u201cThe FDE job market, mapped\u201d and \u201cThe FDE Brief: October 2026\u201d (read December 1, 2026). Counts move daily; a snapshot.", fontsize=8.5, color=GREY)
fig.savefig(OUT / "fig01-de-count.png", bbox_inches="tight", facecolor="white")
print("written", OUT / "fig01-de-count.png")
