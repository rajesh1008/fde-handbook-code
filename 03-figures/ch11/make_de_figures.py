"""Definitive Edition figures for new Chapter 5 (change on the desk; adoption you can measure).
Data: 04-code/ch11 stand-in data (greystone_change.py) and fieldkit.adoption.
Run from anywhere: python 03-figures/ch11/make_de_figures.py [outdir]"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch11"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import greystone_change as g
from fieldkit.adoption import lint, ladder, share_of_work
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "03-figures" / "ch11"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)

# A: change on the desk
roles = g.V1.roles
short = ["coordinators,\nsuburban (5)", "coordinators,\ndowntown (6)", "PA clinical\nreviewers (3)", "clinic\nmanagers (2)", "IT service\ndesk (4)"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 5.4), dpi=200, gridspec_kw={"width_ratios": [1.45, 1], "wspace": 0.32})
y = range(len(roles))
a1.barh(y, [-r.hours_removed for r in roles], color=TEAL, label="hours removed a week, per person")
a1.barh(y, [r.hours_added for r in roles], color=AMBER, label="hours added a week, per person")
for i, r in enumerate(roles):
    col = CORAL if r.net_hours > 0 else GREEN
    a1.text(max(r.hours_added, 0) + 0.25, i, f"net {r.net_hours:+.1f} h", va="center", color=col, fontsize=10, fontweight="bold")
a1.axvline(0, color=NAVY, lw=1)
a1.set_yticks(list(y)); a1.set_yticklabels(short); a1.invert_yaxis(); a1.set_xlim(-7, 6.5)
a1.set_xlabel("hours a week per person (stand-in estimates)", labelpad=2)
a1.set_title("The pilot saves coordinators time and adds work for two other roles", color=NAVY, fontsize=11.5, loc="left")
a1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False, fontsize=9); clean(a1)
codes = ["consulted", "messenger", "notice date", "fallback", "training", "line / timing / load"]
def bucket(f):
    lvl, _, m = f
    if "shaped the design" in m: return 0
    if "nobody is named to tell" in m: return 1
    if "no date" in m: return 2
    if "no fallback" in m: return 3
    if "no training" in m: return 4
    return 5
c0 = [0] * 6; c1 = [0] * 6
for f in lint(g.V0): c0[bucket(f)] += 1
for f in lint(g.V1): c1[bucket(f)] += 1
x = range(6)
a2.bar([i - 0.2 for i in x], c0, width=0.4, color=[CORAL] * 5 + [AMBER], label="v0, as drafted (17 BLOCK, 5 WARN)")
a2.bar([i + 0.2 for i in x], c1, width=0.4, color=GREEN, label="v1, revised (none)")
for i, v in enumerate(c0): a2.text(i - 0.2, v + 0.08, str(v), ha="center", fontsize=9.5, color=NAVY)
a2.set_xticks(list(x)); a2.set_xticklabels(codes, rotation=25, ha="right")
a2.set_ylabel("findings from lint()"); a2.set_ylim(0, 6)
a2.set_title("What the draft register was missing", color=CORAL, fontsize=11, loc="left")
a2.legend(loc="upper right", frameon=False, fontsize=9); clean(a2)
fig.text(0.01, -0.09, "Greystone two-clinic pilot, go-live day 140. Stand-in data: 04-code/ch11/greystone_change.py.", fontsize=8.5, color=GREY)
fig.savefig(OUT / "fig05-de-change.png", bbox_inches="tight", facecolor="white"); plt.close(fig)

# B: adoption you can measure
fig, (b1, b2) = plt.subplots(1, 2, figsize=(12.5, 5.4), dpi=200, gridspec_kw={"width_ratios": [1, 1.2], "wspace": 0.28})
weeks = list(range(1, 9)); S = {"logged in": [], "active this week": [], "work through the system": [], "accepted without rewrite": []}
for w in weeks:
    L = {k: s for k, c, d, s in ladder(g.rollout(w))}
    for k in S: S[k].append(100 * L[k])
for k, col, ls, lw in (("logged in", GREY, "--", 2.2), ("active this week", PURPLE, "-", 2.2), ("work through the system", TEAL, "-", 3.2), ("accepted without rewrite", AMBER, ":", 2.2)):
    b1.plot(weeks, S[k], ls, color=col, lw=lw, marker="o", ms=4, label=k)
b1.set_ylim(0, 105); b1.set_xlabel("week of the rollout"); b1.set_ylabel("percent")
b1.set_title("Logins reach 100%; the work does not", color=NAVY, fontsize=11.5, loc="left")
b1.text(8.1, S["work through the system"][-1], f"{S['work through the system'][-1]:.0f}%", color=TEAL, va="center", fontsize=10, fontweight="bold")
b1.legend(loc="lower right", frameon=False, fontsize=9); clean(b1)
rows = sorted(g.rollout(8), key=lambda r: r.through_system / r.referrals)
sh = [100 * r.through_system / r.referrals for r in rows]
b2.bar([r.clinic for r in rows], sh, color=[CORAL if s < 30 else TEAL for s in sh], edgecolor="white")
res = share_of_work(g.rollout(8))
p = 100 * res["share"]
b2.axhspan(100 * res["cluster"][0], 100 * res["cluster"][1], color=TEAL, alpha=0.10)
b2.axhspan(100 * res["wilson"][0], 100 * res["wilson"][1], color=NAVY, alpha=0.35)
b2.axhline(p, color=NAVY, lw=1.2)
b2.text(-0.4, 96, f"pale band: clinic-clustered 95% interval, {100*res['cluster'][0]:.0f}–{100*res['cluster'][1]:.0f}%", color=TEAL, fontsize=9.5)
b2.text(-0.4, 91, f"dark band: naive 95% interval, {100*res['wilson'][0]:.0f}–{100*res['wilson'][1]:.0f}% (pooled {p:.0f}%)", color=NAVY, fontsize=9.5)
b2.set_ylim(0, 100); b2.set_yticks([0, 20, 40, 60, 80]); b2.set_ylabel("share of the week's referrals drafted through the system (%)")
b2.set_title("Three clinics logged in and kept the old way (coral)", color=CORAL, fontsize=11, loc="left"); clean(b2)
fig.text(0.01, 0.005, "Illustrative twelve-clinic rollout, week 8; stand-in data, not a Greystone result (04-code/ch11/greystone_change.py).", fontsize=8.5, color=GREY)
fig.savefig(OUT / "fig05-de-adoption.png", bbox_inches="tight", facecolor="white"); plt.close(fig)
print("figures written to", OUT)
