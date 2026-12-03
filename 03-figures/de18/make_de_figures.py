"""Definitive Edition figures for new Chapter 18 (human-centered review).
Data: fieldkit.review Kestrel Review Desk, seed 18, case KR-1810. Labeled synthetic; designed and generated stand-ins.
Run: python 03-figures/de18/make_de_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from fieldkit.review import (run_lab, HOURLY, HOURS, HANDLES, WAIT_T_MIN, WAIT_TARGET, MAX_UTIL, p_wait_gt, p_detect,
                             wilson, a11y, audit)

OUT = ROOT / "03-figures" / "de18"
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
LAB = run_lab()
FOOT = "Labeled synthetic (Kestrel Review Desk, case KR-1810, seed 18): stand-in desk, reviewers and counts; not a measurement of real reviewers."


def title(ax, s):
    ax.set_title(s, loc="left", color=NAVY, fontsize=10.5)


def fig_workload():
    fig, axs = plt.subplots(2, 2, figsize=(12.8, 8.6), dpi=200)
    fig.suptitle("Kestrel: reviewers are a queue, and a tired reviewer is a weaker check",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    ax = axs[0, 0]
    x = list(range(len(HOURLY)))
    ax.bar(x, HOURLY, color=LIGHT, edgecolor=GREY, label="disputes arriving")
    ax.set_ylabel("disputes per hour"); ax.set_xticks(x); ax.set_xticklabels([f"{h}" for h in HOURS])
    ax.set_xlabel("hour of the business day")
    ax2 = ax.twinx()
    for arm, col in (("ai-first", TEAL), ("decide-first", AMBER), ("unassisted", CORAL)):
        ax2.step(x, [r["c"] for r in LAB["plans"][arm]], where="mid", color=col, lw=2.2,
                 label=f"{arm} ({HANDLES[arm]:.1f} min): {sum(r['c'] for r in LAB['plans'][arm])} reviewer-hours")
    ax2.set_ylabel("reviewers at the desk"); ax2.set_ylim(0, 24); ax.set_ylim(0, 210)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=7.6, loc="upper left", ncol=2)
    title(ax, "A. Reviewers needed by hour, for three review designs")
    ax = axs[0, 1]
    lam, mu = max(HOURLY) / 60, 1 / HANDLES["ai-first"]
    cs = list(range(9, 16))
    ax.plot(cs, [100 * p_wait_gt(c, lam, mu, WAIT_T_MIN) for c in cs], "o-", color=NAVY, label=f"P(wait > {WAIT_T_MIN:.0f} min), Erlang C")
    ax.plot(cs, [100 * lam / mu / c for c in cs], "s--", color=PURPLE, label="utilization")
    ax.axhline(100 * WAIT_TARGET, color=CORAL, lw=1, ls=":"); ax.axhline(100 * MAX_UTIL, color=PURPLE, lw=1, ls=":")
    ax.text(15, 100 * WAIT_TARGET + 2, "wait objective 10%", ha="right", fontsize=8, color=CORAL)
    ax.text(15, 100 * MAX_UTIL + 2, "utilization ceiling 85%", ha="right", fontsize=8, color=PURPLE)
    ax.set_xlabel("reviewers at the desk in the 11:00 hour (136 disputes)"); ax.set_ylabel("%"); ax.set_ylim(0, 100)
    ax.legend(fontsize=8, loc="center right")
    title(ax, "B. The peak hour: one reviewer fewer breaks both limits")
    ax = axs[1, 0]
    for name, col in (("by hour (Erlang C)", TEAL), ("flat at the daily average", CORAL), ("AI outage on ai-first staffing", PURPLE)):
        s = LAB["sims"][name]
        ax.plot(x, [100 * v for v in s["by_hour"]], "o-", color=col, label=f"{name}: {100 * s['p_gt_t']:.1f}% overall")
    ax.axhline(100 * WAIT_TARGET, color=GREY, lw=1, ls=":")
    ax.set_ylim(0, 105)
    ax.set_xticks(x); ax.set_xticklabels([f"{h}" for h in HOURS]); ax.set_xlabel("hour of the business day")
    ax.set_ylabel(f"% of disputes waiting > {WAIT_T_MIN:.0f} min (simulated)"); ax.legend(fontsize=7.6, loc="upper left")
    title(ax, "C. Simulation, 20 days, lognormal handle times")
    ax = axs[1, 1]
    ms = list(range(0, 241, 5))
    ax.plot(ms, [100 * p_detect(m) for m in ms], color=GREY, lw=1.5, label="stand-in detection model")
    for kind, col, off in (("unbroken", CORAL, 3), ("breaks-50-10", TEAL, -3)):
        for (a, b), (h, n) in LAB["vigilance"][kind]["bins"].items():
            if not n:
                continue
            lo, hi = wilson(h, n); mid = (a + b) / 2 + off
            ax.errorbar([mid], [100 * h / n], yerr=[[100 * (h / n - lo)], [100 * (hi - h / n)]], fmt="o", color=col,
                        capsize=3, label=kind if (a, b) == (0, 30) else None)
    ax.set_xlabel("minutes on task since the last break"); ax.set_ylabel("% of catch trials detected"); ax.set_ylim(40, 100)
    ax.legend(fontsize=8, loc="lower left")
    title(ax, "D. Catch trials by time on task, with 95% Wilson intervals")
    fig.text(0.01, 0.005, FOOT + " The detection curve is a stand-in model, not a measured decrement.", fontsize=7.5, color=GREY)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    fig.savefig(OUT / "fig18-de-workload.png"); plt.close(fig)


def fig_reliance():
    fig, axs = plt.subplots(2, 2, figsize=(12.8, 8.6), dpi=200)
    fig.suptitle("Kestrel: agreement is not oversight", color=NAVY, fontweight="bold", x=0.01, ha="left")
    ax = axs[0, 0]
    arms = ["unassisted", "ai-first", "decide-first"]
    rel = LAB["reliance"]["arms"]
    metrics = (("accuracy", NAVY), ("overreliance", CORAL), ("underreliance", AMBER))
    for j, (m, col) in enumerate(metrics):
        xs = [i + (j - 1) * 0.26 for i in range(3)]
        vals = [100 * rel[a][m] for a in arms]
        err = [[100 * (rel[a][m] - rel[a][m + "_ci"][0]) for a in arms], [100 * (rel[a][m + "_ci"][1] - rel[a][m]) for a in arms]]
        ax.bar(xs, vals, 0.26, color=col, label=m, yerr=err, capsize=3)
    ax.axhline(100 * LAB["reliance"]["ai_alone"], color=GREY, ls=":", lw=1)
    ax.text(2.45, 100 * LAB["reliance"]["ai_alone"] + 1.5, "AI alone 85%", ha="right", fontsize=8, color=GREY)
    ax.set_xticks(range(3)); ax.set_xticklabels(arms); ax.set_ylabel("%"); ax.set_ylim(0, 100); ax.legend(fontsize=8, loc="center left")
    title(ax, "A. Three review designs, 480 disputes (designed counts)")
    ax = axs[0, 1]
    b = LAB["trust"]["bands"]
    xs = range(len(b))
    ax.plot(xs, [100 * v["ai_acc"] for v in b], "o-", color=NAVY, label="AI accuracy")
    ax.plot(xs, [100 * v["agree"] for v in b], "s-", color=CORAL, label="reviewer agreement with the AI")
    ax.plot(xs, [100 * v["overreliance"] for v in b], "^--", color=AMBER, label="overreliance (kept a wrong draft)")
    for i, v in enumerate(b):
        ax.annotate(f"{100 * v['gap']:+.1f}", (i, 100 * v["agree"] + 2), ha="center", fontsize=8, color=CORAL)
    ax.set_xticks(list(xs)); ax.set_xticklabels([v["band"] for v in b]); ax.set_xlabel("AI confidence band")
    ax.set_ylabel("%"); ax.set_ylim(30, 100); ax.legend(fontsize=8, loc="lower right")
    title(ax, "B. Reliance does not follow confidence")
    ax = axs[1, 0]
    per = LAB["audit"]["per"]; fl = dict(LAB["audit"]["flags"])
    for r, m in per.items():
        col = CORAL if r in fl else TEAL
        ax.scatter(m["median_dwell"], 100 * m["override_rate"], s=40 + 300 * m["below_floor"], color=col, alpha=0.8)
        if r in fl:
            ax.annotate(f"{r}  kappa {m['kappa']:.2f}", (m["median_dwell"], 100 * m["override_rate"]), xytext=(8, 4),
                        textcoords="offset points", fontsize=8, color=col)
    ok = [m for r, m in per.items() if r not in fl]
    ax.annotate(f"{len(ok)} other reviewers, kappa {min(m['kappa'] for m in ok):.2f} to {max(m['kappa'] for m in ok):.2f}",
                (80, 7.2), xytext=(40, 3.2), fontsize=8, color=TEAL, arrowprops=dict(arrowstyle="->", color=TEAL))
    ax.axvline(audit.DWELL_FLOOR_S, color=GREY, ls=":", lw=1); ax.text(audit.DWELL_FLOOR_S + 1, 15.5, "20 s floor", fontsize=8, color=GREY)
    ax.set_xlabel("median dwell per decision (s); marker size = share under 20 s"); ax.set_ylabel("override rate (%)")
    ax.set_xlim(0, 110); ax.set_ylim(0, 17)
    title(ax, "C. Override audit: R6's kappa looks fine; its dwell does not")
    ax = axs[1, 1]
    a = LAB["adoption"]; wk = [w["week"] for w in a]
    ax.plot(wk, [100 * w["use"] for w in a], "o-", color=NAVY, label="decided in the tool")
    ax.plot(wk, [100 * w["detection"] for w in a], "s-", color=CORAL, label="catch trials detected")
    ax.plot(wk, [100 * w["override"] for w in a], "^-", color=AMBER, label="override rate")
    ax.axhline(80, color=CORAL, ls=":", lw=1); ax.text(8, 81.5, "detection floor 80%", ha="right", fontsize=8, color=CORAL)
    for w in a:
        if any("catch-trial" in f for f in w["flags"]):
            ax.axvspan(w["week"] - 0.4, w["week"] + 0.4, color=CORAL, alpha=0.08)
    ax.set_xlabel("week after launch"); ax.set_ylabel("%"); ax.set_ylim(0, 100); ax.legend(fontsize=8, loc="center right")
    title(ax, "D. Adoption rises while detection falls (designed weekly figures)")
    fig.text(0.01, 0.005, FOOT, fontsize=7.5, color=GREY)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    fig.savefig(OUT / "fig18-de-reliance.png"); plt.close(fig)


def _screen(ax, surface, findings, label):
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
    ax.add_patch(FancyBboxPatch((1, 1), 98, 96, boxstyle="round,pad=0.4", fc="#FFFFFF", ec=GREY))
    ax.text(4, 92, label, fontsize=10, color=NAVY, fontweight="bold")
    comp = {c["id"]: c for c in surface["components"]}
    bad = {}
    for sc, lvl, cid, msg in findings:
        bad.setdefault(cid, []).append(sc)
    y = 82
    def mark(cid, x, yy):
        if cid in bad:
            ax.text(x, yy, "  ".join(bad[cid]), fontsize=7.5, color=CORAL, fontweight="bold", va="center")
    c = comp["case-text"]
    ax.text(4, y, "Dispute KR-55102: $412.80, merchant says goods delivered", fontsize=8.5 if c["px"] < 16 else 9.5, color=c["fg"])
    mark("case-text", 80, y)
    y -= 14
    c = comp["ai-badge"]
    ax.add_patch(Rectangle((4, y - 3), 26, 7, color=c["bg"])); ax.text(5, y + 0.5, "AI draft: DENY", fontsize=8, color=c["fg"], va="center", fontweight="bold")
    mark("ai-badge", 33, y)
    if "confidence-dot" in comp:
        ax.add_patch(plt.Circle((62, y + 0.5), 2.2, color=comp["confidence-dot"]["edge"])); mark("confidence-dot", 66, y + 0.5)
    else:
        ax.text(48, y + 0.5, "Confidence 0.62 (low band)", fontsize=8.5, color=comp["confidence-label"]["fg"], va="center")
    y -= 16
    for i, cid in enumerate(("approve", "override")):
        c = comp[cid]; w, h = c["target"]
        ax.add_patch(Rectangle((4 + i * (w / 3 + 3), y - h / 6), w / 3, h / 3, color=c["bg"]))
        ax.text(4 + i * (w / 3 + 3) + w / 6, y, (c["name"] or "✕")[:14] if w > 40 else ("✓" if i == 0 else "✕"),
                fontsize=7.5, color=c["fg"], ha="center", va="center")
        if not c.get("focus_visible", True) or c.get("name") is None or w < 24:
            mark(cid, 4 + 2 * (w / 3 + 3) + 4 + i * 0 , y - i * 6)
    y -= 18
    c = comp["reason-menu"]
    ax.add_patch(Rectangle((4, y - 3), 40, 7, fc="#FFFFFF", ec=c.get("focus", GREY), lw=2))
    ax.text(5, y + 0.5, "Override reason ▾", fontsize=8, color=c["fg"], va="center"); mark("reason-menu", 47, y + 0.5)
    y -= 14
    if "case-id-confirm" in comp:
        ax.add_patch(Rectangle((4, y - 3), 40, 7, fc="#FFFFFF", ec=GREY)); ax.text(5, y + 0.5, "Re-type case number", fontsize=8, va="center")
        mark("case-id-confirm", 47, y + 0.5)
    y -= 11
    sid = "saved-toast" if "saved-toast" in comp else "saved-status"
    ax.add_patch(Rectangle((4, y - 3), 40, 7, color=comp[sid]["bg"])); ax.text(5, y + 0.5, "Decision saved", fontsize=8, va="center")
    mark(sid, 47, y + 0.5)
    t = [f for f in findings if f[2] == "session"]
    ax.text(50, y + 0.5, f"Session: {surface['timeout']['minutes']}-minute limit" + ("  " + t[0][0] if t else ", warned at 60 s, extendable"),
            fontsize=8, color=CORAL if t else GREEN)


def fig_screens():
    fig, axs = plt.subplots(1, 2, figsize=(12.8, 5.6), dpi=200)
    fig.suptitle("Kestrel review screen: what an automated WCAG 2.2 check finds, and the revision",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    d, r = a11y.draft_surface(), a11y.revised_surface()
    _screen(axs[0], d, a11y.check(d), f"v1: {len(a11y.check(d))} automated failures")
    _screen(axs[1], r, a11y.check(r), f"v2: {len(a11y.check(r))} automated failures; {len(a11y.MANUAL)} manual checks still open")
    fig.text(0.01, 0.01, FOOT + " Schematic, not to scale; red labels are WCAG 2.2 success criteria the checker reports.", fontsize=7.5, color=GREY)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    fig.savefig(OUT / "fig18-de-screens.png"); plt.close(fig)


if __name__ == "__main__":
    fig_workload(); fig_reliance(); fig_screens()
    print("written", sorted(p.name for p in OUT.glob("*.png")))
