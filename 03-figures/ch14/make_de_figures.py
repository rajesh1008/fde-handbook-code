"""Definitive Edition figure for new Chapter 8 (what five days can miss).
Data: 04-code/ch14/de_week_miss.py on the published Greystone question bank, pipeline and volume.
Run from anywhere: python 03-figures/ch14/make_de_figures.py"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch14"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from fieldkit import weekscan as W
import question_bank as qb, pipeline as pl, de_week_miss as L
OUT = ROOT / "03-figures" / "ch14"; OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=200, gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.32})
days = [15, 16, 17, 18, 19]
fax_q = [W.coverage(qb.BANK, ["fax"], d)[0] for d in days]
ans = [W.coverage(qb.BANK, ["fax"], d)[1] for d in days]
fax_steps = [L._walked(d)["fax"] for d in days]
el_steps = [L._walked(d)["electronic"] for d in days]
x = np.arange(len(days)); w = 0.36
a1.bar(x - w/2, ans, w, color=LIGHT, edgecolor=NAVY, label="questions answered")
a1.bar(x + w/2, fax_q, w, color=CORAL, label="questions that name fax")
a1.plot(x, fax_steps, "o-", color=PURPLE, lw=2, ms=7, label="fax steps walked")
a1.plot(x, el_steps, "s--", color=TEAL, lw=1.8, ms=6, label="electronic steps walked")
a1.set_xticks(x); a1.set_xticklabels([f"day {d}" for d in days])
a1.set_ylabel("count")
a1.set_ylim(0, 36)
a1.legend(frameon=False, fontsize=8.5, loc="upper left")
a1.set_title("Fax is invisible in the artifacts until day 19", color=NAVY, fontsize=11.5, loc="left"); clean(a1)

sh = W.volume_share(pl.VOLUME)
step_sh = W.volume_share({"electronic": len(pl.ELECTRONIC), "fax": len(pl.FAX)})
labels = ["Referrals counted", "Steps walked"]
elec = [sh["electronic"]*100, step_sh["electronic"]*100]
fax = [sh["fax"]*100, step_sh["fax"]*100]
a2.barh([1, 0], elec, color=TEAL, label="electronic")
a2.barh([1, 0], fax, left=elec, color=CORAL, label="fax")
for i, (e, f, n_e, n_f) in enumerate(zip(elec, fax, (412, 25), (253, 25))):
    y = 1 - i
    a2.text(e/2, y, f"{n_e}  {e:.0f}%", ha="center", va="center", color="white", fontsize=10, fontweight="bold")
    a2.text(e + f/2, y, f"{n_f}  {f:.0f}%", ha="center", va="center", color="white", fontsize=10, fontweight="bold")
a2.set_yticks([1, 0]); a2.set_yticklabels(labels)
a2.set_xlim(0, 100); a2.set_xlabel("share of the two-clinic inventory, %")
a2.legend(frameon=False, fontsize=9, loc="lower right")
a2.set_title("The missed path is 38% of volume and half the steps", color=NAVY, fontsize=11.5, loc="left"); clean(a2)
fig.savefig(OUT / "fig08-de-miss.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig08-de-miss.png")
