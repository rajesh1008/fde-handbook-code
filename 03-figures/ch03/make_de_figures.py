"""Definitive Edition figures for new Chapter 3 (first-week critical path; action inventory).
Data come from 04-code/ch03 (de_first_week_path.py, de_action_inventory.py, data/de_ch03_inputs.json).
Durations are illustrative. Run from anywhere: python 03-figures/ch03/make_de_figures.py [outdir]"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch03"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from fieldkit.first_week import cpm, simulate, lint_actions, QUESTIONS, six_questions
import de_first_week_path as fp
import de_action_inventory as ai
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "03-figures" / "ch03"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)

# A: critical path, both scenarios, plus distribution of the gate day
fig = plt.figure(figsize=(12, 7.2), dpi=200)
gs = fig.add_gridspec(2, 2, width_ratios=[1.55, 1], height_ratios=[1, 1], hspace=0.42, wspace=0.28)
sims = {}
for row, (name, label, col) in enumerate((("as_run", "As run", CORAL),
                                          ("with_owners", "With owners (replayed week)", TEAL))):
    ts = fp.tasks(name); r = cpm(ts); s = simulate(ts, draws=20000, seed=7); sims[name] = s
    ax = fig.add_subplot(gs[row, 0])
    order = sorted(ts, key=lambda t: (r["es"][t.key], t.key))
    for i, t in enumerate(order):
        crit = t.key in r["critical"]
        ax.barh(i, r["ef"][t.key] - r["es"][t.key], left=r["es"][t.key], color=col if crit else LIGHT,
                edgecolor=col, lw=1.2, height=0.62)
        if r["slack"][t.key] > 0:
            ax.barh(i, r["slack"][t.key], left=r["ef"][t.key], color="none", edgecolor=GREY, ls=":", lw=1, height=0.62)
        ax.text(r["ef"][t.key] + r["slack"][t.key] + 0.6, i, f"{s['criticality'][t.key]:.0%}", va="center", fontsize=8.5,
                color=col if crit else GREY)
    ax.set_yticks(range(len(order))); ax.set_yticklabels([t.name[:50] for t in order], fontsize=8.6)
    ax.invert_yaxis(); ax.set_xlim(0, 52); ax.axvspan(0.5, 5.5, color=AMBER, alpha=0.12)
    ax.text(3, len(order) - 0.35, "days\n1-5", ha="center", va="bottom", fontsize=8, color=AMBER)
    ax.set_title(f"{label}: gate on day {r['finish']:.0f} (modal)", loc="left", color=NAVY, fontweight="bold", fontsize=11)
    ax.set_xlabel("Calendar day from kickoff" if row == 1 else "", color=NAVY); clean(ax)
ax = fig.add_subplot(gs[:, 1])
for name, col, lab in (("as_run", CORAL, "As run"), ("with_owners", TEAL, "With owners")):
    f = sims[name]["finishes"]; n = len(f)
    ax.plot(f, [(i + 1) / n for i in range(n)], color=col, lw=2.4, label=f"{lab}: P50 day {sims[name]['quantiles'][0.5]:.0f}, P80 day {sims[name]['quantiles'][0.8]:.0f}")
ax.axvline(15, color=NAVY, ls="--", lw=1); ax.text(15.6, 0.04, "deal sheet\nday 15", fontsize=8.5, color=NAVY)
ax.axvline(64, color=PURPLE, ls="--", lw=1); ax.text(57.2, 0.04, "field\nestimate\nday 64", fontsize=8.5, color=PURPLE, ha="right")
ax.set_xlim(10, 70); ax.set_ylim(0, 1.02); ax.set_xlabel("Day the Architecture Review passes", color=NAVY)
ax.set_ylabel("Share of 20,000 draws on or before", color=NAVY); ax.legend(fontsize=8.6, loc="upper left", bbox_to_anchor=(-0.02, -0.11), frameon=False)
ax.set_title("When the first gate passes", loc="left", color=NAVY, fontweight="bold", fontsize=11); clean(ax)
fig.legend(handles=[Patch(color=CORAL, label="critical, as run"), Patch(color=TEAL, label="critical, with owners"),
                    Patch(facecolor=LIGHT, edgecolor=GREY, label="not critical (dotted: slack)")],
           loc="lower left", ncol=3, fontsize=8.6, frameon=False, bbox_to_anchor=(0.06, -0.005))
fig.savefig(OUT / "fig03-de-critical-path.png", bbox_inches="tight"); plt.close(fig)

# B: action inventory, six questions, v0 against v1
fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8), dpi=200, gridspec_kw={"width_ratios": [1, 1], "wspace": 0.42})
RULE_Q = {"environment": 0, "identity": 1, "logs": 2, "too early": 3, "approval": 3, "unattended": 3, "undo": 4, "stop": 5}
for ax, (name, title) in zip(axes, (("v0_kickoff_deck", "v0: what the kickoff deck implied"),
                                    ("v1_written_answers", "v1: day-4 written answers, replayed week"))):
    acts = ai.load(name); f = lint_actions(acts)
    bad = {(a, RULE_Q[r]) for a, r, _ in f}
    for i, a in enumerate(acts):
        for j in range(6):
            na = a.cls == "irreversible" and j == 4
            col = GREY if na else (CORAL if (a.name, j) in bad else GREEN)
            mark = "cannot\nbe undone" if na else ("✗" if (a.name, j) in bad else "✓")
            ax.add_patch(plt.Rectangle((j, i), 0.94, 0.9, color=col, alpha=0.88))
            ax.text(j + 0.47, i + 0.45, mark, ha="center", va="center", color="white", fontsize=8 if na else 13, fontweight="bold")
    ax.set_xlim(0, 6); ax.set_ylim(len(acts), 0)
    ax.set_xticks([j + 0.47 for j in range(6)]); ax.set_xticklabels(["Where does\nit run?", "Under whose\nidentity?", "Who sees\nthe logs?", "What can\nit change?", "How is it\nundone?", "Who can\nstop it?"], fontsize=8)
    ax.set_yticks([i + 0.45 for i in range(len(acts))]); ax.set_yticklabels([f"{a.name}\n({a.cls})" for a in acts], fontsize=8.4)
    ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
    ax.set_title(f"{title}: {len(f)} findings", loc="left", color=NAVY, fontweight="bold", fontsize=10.5)
fig.savefig(OUT / "fig03-de-action-inventory.png", bbox_inches="tight"); plt.close(fig)
print("wrote", sorted(p.name for p in OUT.glob("fig03-de-*.png")))
