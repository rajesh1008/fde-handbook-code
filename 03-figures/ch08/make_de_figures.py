"""Definitive Edition figure for new Chapter 6, section 6.4 (how many documents prove a threshold).
Data: the signed criteria in 04-code/ch08/caldwell_scope.py and exact binomial arithmetic (fieldkit.acceptance).
Run from anywhere: python 03-figures/ch08/make_de_figures.py [outdir]"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fieldkit.acceptance import accept_prob, point_rule_c, demonstration_rule_c, accuracy_lower_bound, zero_failure_n
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "03-figures" / "ch08"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=200, gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.28})
n, t = 500, 0.97
cp, cd = point_rule_c(n, t), demonstration_rule_c(n, t)
xs = [0.94 + i * 0.0005 for i in range(121)]
a1.axvspan(0.94, t, color="#FBE3DF", zorder=0); a1.axvspan(t, 1.0, color="#E3F1E6", zorder=0)
a1.plot(xs, [accept_prob(n, cp, 1 - x) for x in xs], color=AMBER, lw=2.6, label=f"point rule: pass if at most {cp} wrong")
a1.plot(xs, [accept_prob(n, cd, 1 - x) for x in xs], color=TEAL, lw=2.6, label=f"95% demonstration: pass if at most {cd} wrong")
a1.axvline(t, color=NAVY, lw=1, ls="--"); a1.text(t + 0.0007, 0.06, "bar 97%", color=NAVY, fontsize=9.5)
a1.annotate(f"a 96% system passes\n{accept_prob(n, cp, 0.04):.0%} of the time", xy=(0.96, accept_prob(n, cp, 0.04)), xytext=(0.941, 0.42),
            color=CORAL, fontsize=9.5, arrowprops=dict(arrowstyle="->", color=CORAL))
a1.annotate(f"a 98% system fails\n{1 - accept_prob(n, cd, 0.02):.0%} of the time", xy=(0.98, accept_prob(n, cd, 0.02)), xytext=(0.982, 0.12),
            color=TEAL, fontsize=9.5, arrowprops=dict(arrowstyle="->", color=TEAL))
a1.text(0.9405, 0.93, "customer's risk:\nbelow the bar, passes", color=CORAL, fontsize=9, va="top")
a1.text(0.9995, 0.55, "vendor's risk:\nabove the bar, fails", color=GREEN, fontsize=9, ha="right")
a1.set_xlim(0.94, 1.0); a1.set_ylim(0, 1.02)
a1.set_xticks([0.94, 0.95, 0.96, 0.97, 0.98, 0.99, 1.0]); a1.set_xticklabels(["94%", "95%", "96%", "97%", "98%", "99%", "100%"])
a1.set_yticks([0, .25, .5, .75, 1]); a1.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
a1.set_xlabel("true accuracy of the system on C-01"); a1.set_ylabel("chance of passing on the 500-document gold set")
a1.set_title("C-01 (97% on 500): the same bar, two pass rules", color=NAVY, fontsize=11.5, loc="left")
a1.legend(loc="upper left", bbox_to_anchor=(0.0, 0.78), frameon=False, fontsize=9); clean(a1)
# right: zero-failure lower bound vs n for C-02
ns = list(range(100, 1501, 10))
a2.plot(ns, [accuracy_lower_bound(0, k) for k in ns], color=PURPLE, lw=2.6, label="95% lower bound with zero false matches")
a2.axhline(0.995, color=NAVY, ls="--", lw=1); a2.text(110, 0.9953, "C-02 bar 99.5%", color=NAVY, fontsize=9.5)
a2.axvline(500, color=CORAL, lw=1.4); a2.text(510, 0.9765, "gold set: 500\n(matched documents\nare fewer)", color=CORAL, fontsize=9)
z = zero_failure_n(0.995)
a2.axvline(z, color=GREEN, lw=1.4); a2.text(z + 12, 0.983, f"{z} matched\ndocuments needed", color=GREEN, fontsize=9)
a2.set_ylim(0.97, 1.0); a2.set_xlim(100, 1500)
a2.set_yticks([0.97, 0.98, 0.99, 0.995, 1.0]); a2.set_yticklabels(["97%", "98%", "99%", "99.5%", "100%"])
a2.set_xlabel("documents matched to a claim and scored"); a2.set_ylabel("accuracy the set can demonstrate")
a2.set_title("C-02: zero errors in 500 still cannot show 99.5%", color=NAVY, fontsize=11.5, loc="left")
a2.legend(loc="lower right", frameon=False, fontsize=9); clean(a2)
fig.savefig(OUT / "fig06-de-pass-rules.png", bbox_inches="tight", facecolor="white"); print(OUT / "fig06-de-pass-rules.png")
