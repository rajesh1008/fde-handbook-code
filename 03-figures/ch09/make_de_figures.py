"""Definitive Edition figure for new Chapter 7 (write the evaluation before the build).
Data: 04-code/ch09/de_eval_first.py on the 400 synthetic documents of accuracy_run.py (model steps are STAND-INS).
Run from anywhere: python 03-figures/ch09/make_de_figures.py"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch09"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fieldkit import evalfirst as E, acceptance as A
import de_eval_first as L
OUT = ROOT / "03-figures" / "ch09"; OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
CC = {"det": TEAL, "rules": GREEN, "small": AMBER, "frontier": CORAL}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=200, gridspec_kw={"width_ratios": [1.2, 1], "wspace": 0.32})
rs = L.results()
for i, r in enumerate(rs):
    lo, hi = E.silent_interval(r); p = r.silent / r.n
    a1.plot([lo * 100, hi * 100], [i, i], color=CC[r.cls], lw=5, solid_capstyle="round", alpha=0.85)
    a1.plot([p * 100], [i], "o", color="white", mec=NAVY, mew=1.6, ms=8)
    t = L.TARGETS.get(r.step)
    if t: a1.plot([t[0] * 100], [i], "|", color=PURPLE, ms=18, mew=2.5)
    a1.text(hi * 100 + 0.2, i, f"{r.silent} of {r.n}", va="center", fontsize=9, color=NAVY)
a1.set_yticks(range(len(rs))); a1.set_yticklabels([r.step for r in rs], fontsize=9.5); a1.invert_yaxis()
a1.set_xlim(0, 8.5); a1.set_xlabel("silent-error rate, % (95% exact interval; dot = observed)")
a1.plot([], [], "|", color=PURPLE, ms=12, mew=2.5, label="contract target")
a1.legend(loc="lower right", frameon=False, fontsize=9)
a1.set_title("400 documents: zero silent is not zero", color=NAVY, fontsize=11.5, loc="left"); clean(a1)
xs = [x / 1000 for x in range(0, 101)]
for c, col in zip(L.contracts(draft=False)[:2], (AMBER, CORAL)):
    a2.plot([x * 100 for x in xs], [A.accept_prob(c.n, c.c, x) * 100 for x in xs], color=col, lw=2.4,
            label=f"n={c.n}, at most {c.c} silent")
    a2.plot([c.target * 100], [c.pass_at_target * 100], "o", color=col, ms=7)
    a2.plot([c.worse * 100], [c.pass_at_worse * 100], "s", color=col, ms=7)
a2.axhline(95, color=LIGHT, lw=5, zorder=0); a2.axhline(5, color=LIGHT, lw=5, zorder=0)
a2.set_xlabel("true silent-error rate of the step, %"); a2.set_ylabel("chance the step passes its contract, %")
a2.set_xlim(0, 10); a2.set_ylim(-2, 102); a2.legend(frameon=False, fontsize=9, loc="upper right")
a2.set_title("A contract passes the target and fails twice it", color=NAVY, fontsize=11.5, loc="left"); clean(a2)
fig.savefig(OUT / "fig07-de-eval.png", bbox_inches="tight", facecolor="white"); print(OUT / "fig07-de-eval.png")
