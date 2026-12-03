"""Definitive Edition figures for new Chapter 19 (the integration workshop's added sections).
Data: fieldkit.workshop and the Chapter 31 lab (de_workshop.py), case WS-1931, seed 19. Labeled synthetic.
Run: python 03-figures/ch31/make_de_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch31"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import de_workshop as L
from fieldkit.workshop import contract as C, replay as RP, desk as D, world as W
from fieldkit.review.oversight import lint

OUT = ROOT / "03-figures" / "ch31"
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
FOOT = ("Labeled synthetic (workshop replay sets, case WS-1931, seed 19): stand-in outputs, defects, trajectories "
        "and volumes; not Caldwell data and not a new engagement event.")


def title(ax, s):
    ax.set_title(s, loc="left", color=NAVY, fontsize=10.5)


def fig_contract():
    r = RP.run()
    fig, axs = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=200, gridspec_kw=dict(width_ratios=[1, 1.25]))
    fig.suptitle("The output contract: refuse, repair once, route, and version what consumers depend on",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    ax = axs[0]
    s = r["strict"]; wrong_s = len(r["strict_wrong"])
    strict = [("repaired, right (to review band)", s["valid after one repair (to review band)"] - wrong_s, TEAL),
              ("repaired, wrong (to review band)", wrong_s, AMBER),
              ("routed to a person", s["routed after one repair"] + s["routed: contract says a person"], NAVY)]
    l = r["lenient"]
    len_right = r["defective"] - l["accepted with a wrong value"] - l["accepted, value without a page citation"] - l["routed: could not parse"]
    lenient = [("accepted, right", len_right, GREEN), ("accepted, wrong value (silent)", l["accepted with a wrong value"], CORAL),
               ("accepted, no page citation", l["accepted, value without a page citation"], PURPLE),
               ("routed (could not parse)", l["routed: could not parse"], NAVY)]
    for y, parts in ((1, strict), (0, lenient)):
        left = 0
        for name, n, col in parts:
            ax.barh(y, n, left=left, color=col, edgecolor="white", label=name)
            if n >= 8:
                ax.text(left + n / 2, y, str(n), ha="center", va="center", color="white", fontsize=9, fontweight="bold")
            left += n
    ax.set_yticks([0, 1]); ax.set_yticklabels(["lenient parser", "strict contract"])
    ax.set_xlabel(f"the {r['defective']} defective outputs of {r['n']:,} (designed counts)")
    ax.legend(fontsize=7.6, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)
    title(ax, "A. Same 184 defects: strict lets none through unseen")
    ax = axs[1]
    v1 = C.c11_v1()
    rows = []
    for prop in (C.c11_v1_1(), C.c11_v1_2_proposed()):
        for f, ch, cl in C.diff(v1, prop):
            rows.append((f"{prop['version']}: {f} {ch}", cl, C.consumer_impact([(f, ch, cl)], v1)))
    cons = list(v1["consumers"])
    for i, (lab, cl, hit) in enumerate(rows):
        for j, c in enumerate(cons):
            broke = bool(hit[c])
            ax.add_patch(plt.Rectangle((j, i), 0.96, 0.9, color=CORAL if broke else LIGHT))
            ax.text(j + 0.48, i + 0.45, "breaks" if broke else "ok", ha="center", va="center", fontsize=8.5,
                    color="white" if broke else GREY)
        ax.text(-0.08, i + 0.45, f"{lab}  [{cl}]", ha="right", va="center", fontsize=7.8)
    ax.set_xlim(0, len(cons)); ax.set_ylim(len(rows), 0); ax.set_xticks([j + 0.48 for j in range(len(cons))])
    ax.set_xticklabels(cons, fontsize=8); ax.set_yticks([]); ax.xaxis.tick_top()
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.text(len(cons) / 2, len(rows) + 0.6, "1.1.0: a minor bump, yet it breaks the strict consumer.\n1.2.0: needs a major bump; it was declared minor.",
            ha="center", fontsize=8, color=NAVY)
    title(ax, "B. Changes from 1.0.0, judged from each consumer's side")
    fig.text(0.01, 0.005, FOOT, fontsize=7.5, color=GREY)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    fig.savefig(OUT / "fig19-de-contract.png"); plt.close(fig)


def fig_trajectory():
    t = L.trajectory()
    fig, axs = plt.subplots(1, 2, figsize=(12.8, 5.2), dpi=200)
    fig.suptitle("Trajectory evaluation: an end-state check passes paths the spec forbids",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    ax = axs[0]
    cells = ["outcome right, path right", "outcome right, path wrong", "outcome wrong, path right", "outcome wrong, path wrong"]
    cols = [GREEN, AMBER, PURPLE, CORAL]
    names = list(t["releases"])
    for i, name in enumerate(names):
        left = 0
        for c, col in zip(cells, cols):
            n = t["releases"][name]["cells"][c]
            ax.barh(i, n, left=left, color=col, edgecolor="white", label=c if i == 0 else None)
            if n >= 8:
                ax.text(left + n / 2, i, str(n), ha="center", va="center", color="white", fontsize=9, fontweight="bold")
            left += n
    ax.set_yticks(range(len(names))); ax.set_yticklabels(["rc-1", "pre-fix\n(no orientation, no gate)", "rc-1 + re-ask\non review"])
    ax.invert_yaxis(); ax.set_xlabel(f"{t['docs']} replay documents")
    ax.legend(fontsize=7.6, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2)
    title(ax, "A. Outcome and path, scored separately")
    ax = axs[1]
    ks = sorted(t["planner"])
    ax.plot(ks, [t["planner"][k]["outcome_pass_hat"] for k in ks], "o-", color=GREEN, label="outcome pass^k (end state)")
    ax.plot(ks, [t["planner"][k]["path_pass_at"] for k in ks], "s--", color=GREY, label="path pass@k (any trial right)")
    ax.plot(ks, [t["planner"][k]["path_pass_hat"] for k in ks], "o-", color=CORAL, lw=2.2, label="path pass^k (every trial right)")
    for k in ks:
        ax.text(k, t["planner"][k]["path_pass_hat"] - 0.045, f"{t['planner'][k]['path_pass_hat']:.2f}", ha="center", fontsize=8, color=CORAL)
    ax.set_xscale("log", base=2); ax.set_xticks(ks); ax.set_xticklabels([str(k) for k in ks]); ax.set_ylim(0.5, 1.04)
    ax.set_xlabel("k trials of the same document"); ax.set_ylabel("task-averaged estimate")
    ax.legend(fontsize=8, loc="lower left")
    title(ax, "B. A stand-in planner: 8 trials per document")
    fig.text(0.01, 0.005, FOOT + " Planner rates are stand-ins.", fontsize=7.5, color=GREY)
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    fig.savefig(OUT / "fig19-de-trajectory.png"); plt.close(fig)


def fig_review():
    r = D.run(0.07)
    fig, axs = plt.subplots(1, 3, figsize=(13.6, 5.0), dpi=200, gridspec_kw=dict(width_ratios=[1.2, 1.2, 0.8]))
    fig.suptitle("The intake desk's review plan: Chapter 18 applied to the workshop's agent",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    ax = axs[0]
    rules = ["R3", "R4", "R5", "R6", "R7", "R8"]
    pts = r["draft_register"]
    for i, p in enumerate(pts):
        got = {x[1] for x in r["draft_findings"] if x[0] == p.id}
        for j, rule in enumerate(rules):
            ax.add_patch(plt.Rectangle((j, i), 0.95, 0.9, color=CORAL if rule in got else LIGHT))
        ax.text(-0.1, i + 0.45, f"{p.id} {p.mode}", ha="right", va="center", fontsize=8)
    ax.set_xlim(0, len(rules)); ax.set_ylim(len(pts), 0); ax.set_xticks([j + 0.47 for j in range(len(rules))])
    ax.set_xticklabels(rules); ax.xaxis.tick_top(); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.text(len(rules) / 2, len(pts) + 0.7, f"draft: {len(r['draft_findings'])} findings; revised: {len(r['revised_findings'])}",
            ha="center", fontsize=8.5, color=NAVY)
    title(ax, "A. Register lint, draft (coral = finding)")
    ax = axs[1]
    x = list(range(len(W.HOURS)))
    ax.bar(x, [row["arrivals"] for row in r["staffing_plan"]], color=LIGHT, edgecolor=GREY, label="review-band documents")
    ax.set_xticks(x); ax.set_xticklabels([str(h) for h in W.HOURS]); ax.set_xlabel("hour of the business day")
    ax.set_ylabel("documents per hour (with contract repairs)")
    ax2 = ax.twinx()
    ax2.step(x, r["needed"], where="mid", color=TEAL, lw=2.2, label="clerks needed (Erlang C)")
    ax2.step(x, r["scheduled"], where="mid", color=NAVY, lw=2.2, ls="--", label="clerks scheduled (30% shrinkage)")
    ax2.plot(x, [row["util"] for row in r["staffing_plan"]], "o", color=CORAL, label="utilization of the one clerk needed")
    ax2.set_ylim(0, 3); ax2.set_ylabel("clerks (and utilization, 0 to 1)")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=7.4, loc="upper right")
    ax.set_ylim(0, 22)
    title(ax, "B. A one-clerk load, a two-clerk plan")
    ax = axs[2]
    cats = ["register\n(R1-R9)", "screen\n(WCAG 2.2)", "plan\n(P1-P11)"]
    dr = [len(r["draft_findings"]), len(r["a11y_draft"]), len(r["plan_draft"])]
    rv = [len(r["revised_findings"]), len(r["a11y_revised"]), len(r["plan_revised"])]
    xs = range(3)
    ax.bar([i - 0.2 for i in xs], dr, 0.38, color=CORAL, label="draft")
    ax.bar([i + 0.2 for i in xs], rv, 0.38, color=TEAL, label="revised")
    for i in xs:
        ax.text(i - 0.2, dr[i] + 0.15, str(dr[i]), ha="center", fontsize=9); ax.text(i + 0.2, rv[i] + 0.15, str(rv[i]), ha="center", fontsize=9)
    ax.set_xticks(list(xs)); ax.set_xticklabels(cats, fontsize=8.5); ax.set_ylabel("lint findings"); ax.set_ylim(0, 10)
    ax.legend(fontsize=8)
    title(ax, "C. Lint findings")
    fig.text(0.01, 0.005, FOOT + "\nVolumes are the workshop's published shadow bands and review time is the chapter's 60 s; the hourly profile and the decide-first time are stand-ins.",
             fontsize=7.2, color=GREY)
    fig.tight_layout(rect=(0, 0.06, 1, 0.93))
    fig.savefig(OUT / "fig19-de-review.png"); plt.close(fig)


if __name__ == "__main__":
    fig_contract(); fig_trajectory(); fig_review()
    print("wrote", ", ".join(p.name for p in sorted(OUT.glob("fig19-de-*.png"))))
