"""Definitive Edition figure for new Chapter 11 (CDC / event log vs nightly snapshot).
Data: fieldkit.cdcstream on published ch19 records. No new engagement events.
Run: python 03-figures/ch19/make_de_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
sys.path.insert(0, str(ROOT / "04-code" / "ch19"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fieldkit.cdcstream import EDI_EXPORT, analyze_events
from fieldkit.connectors import EDIError, edi_status, parse_x12
import _paths  # noqa: F401
from sim import edi_day

OUT = ROOT / "03-figures" / "ch19"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})

def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

text, _ = edi_day()
sets, _ = parse_x12(text)
events = []
for i, s in enumerate(sets):
    try:
        ship, leg, st, stamp = edi_status(s)
        events.append({"i": i, "ship": ship, "leg": leg, "status": st, "stamp": stamp})
    except EDIError:
        pass
a = analyze_events(events)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.5), dpi=200,
                               gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.32})

cats = ["Parsed\nevents", "Unique\nlegs", "Earlier than\nprevious stamp"]
vals = [a["events"], a["unique_legs"], a["out_of_order"]]
colors = [TEAL, NAVY, AMBER]
ax1.bar(range(3), vals, color=colors, edgecolor=NAVY, width=0.62)
for i, v in enumerate(vals):
    ax1.text(i, v + 6, str(v), ha="center", va="bottom", color=NAVY, fontsize=11, fontweight="bold")
ax1.set_xticks(range(3)); ax1.set_xticklabels(cats, fontsize=9)
ax1.set_ylabel("count on the published EDI day")
ax1.set_ylim(0, 360)
ax1.set_title("The published stream is not in timestamp order", color=NAVY, fontsize=11.5, loc="left")
ax1.text(0.5, -0.22,
         "1 of 304 legs has two intra-day statuses: PL30033325/3 picked up at 09:35, arrived at 16:50",
         transform=ax1.transAxes, ha="center", va="top", fontsize=8.2, color=PURPLE)
clean(ax1)

labels = ["Matched", "Mismatched\n(clerk-keyed)", "Missing\nfrom TMS"]
counts = [EDI_EXPORT["matched"], EDI_EXPORT["mismatched"], EDI_EXPORT["missing"]]
cols = [GREEN, CORAL, AMBER]
ax2.bar(range(3), counts, color=cols, edgecolor=NAVY, width=0.62)
for i, v in enumerate(counts):
    ax2.text(i, v + (8 if v > 20 else 0.4), str(v), ha="center", va="bottom",
             color=NAVY, fontsize=11, fontweight="bold")
ax2.set_xticks(range(3)); ax2.set_xticklabels(labels, fontsize=9)
ax2.set_ylabel("shipment legs at the 02:00 export")
ax2.set_ylim(0, 340)
ax2.set_title("Stream-equals-export is refused: 11 exceptions", color=NAVY, fontsize=11.5, loc="left")
ax2.text(0.5, 0.86, "293 matched of 304 legs with an intra-day status",
         transform=ax2.transAxes, ha="center", va="top", fontsize=8.5, color=NAVY)
clean(ax2)

fig.savefig(OUT / "fig11-de-cdc.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig11-de-cdc.png")
plt.close()
