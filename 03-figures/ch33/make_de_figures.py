"""Definitive Edition figures for new Chapter 21 (fairness as a governance decision, retention and erasure, and
the assurance crosswalk). Data: fieldkit.governance and the Chapter 33 lab (de_governance.py), case GV-2122,
seed 22. Labeled synthetic. Run: python 03-figures/ch33/make_de_figures.py"""
import sys, pathlib, textwrap
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from fieldkit.governance import world as W, fairness as F, retention as R, crosswalk as X, sources as S

OUT = ROOT / "03-figures" / "ch33"
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
FOOT = ("Labeled synthetic (case GV-2122, seed 22): designed counts and stand-in records; not customer data and not an "
        "engagement event. Whether a law applies is counsel's decision.")


def foot(fig, y=-0.03):
    fig.text(0.01, y, FOOT, fontsize=7.5, color=GREY, ha="left")


def fig_fairness():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.2, 6.0), dpi=200, gridspec_kw=dict(width_ratios=[1, 1.35]))
    fig.suptitle("Read the four-fifths line against the interval, not the point, and look at the intersections",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    out, pick = F.lda_search(W.LENDING, "M0 base (with device signal)", W.TOLERANCE_POINTS, "under 62", "62 and over")
    for i, o in enumerate(out):
        c = TEAL if o["model"] == pick else (GREY if o["within"] else CORAL)
        a1.errorbar(o["ir"], i, xerr=[[o["ir"] - o["ir_lo"]], [o["ir_hi"] - o["ir"]]], fmt="o", color=c, capsize=4, lw=2)
        a1.text(o["ir_hi"] + 0.01, i, f"bad rate +{o['d_bad']:.2f} pts\n{'chosen (within tolerance)' if o['model'] == pick else ('within tolerance' if o['within'] else 'outside tolerance')}",
                va="center", fontsize=8, color=c)
    a1.set_yticks(range(len(out))); a1.set_yticklabels([o["model"].replace(" (", "\n(").replace(" plus", "\nplus") for o in out], fontsize=8.5)
    a1.axvline(0.8, color=AMBER, ls="--"); a1.text(0.8, -0.6, "4/5", color=AMBER, ha="center", fontsize=8)
    a1.set_xlim(0.6, 1.25); a1.set_ylim(-0.8, len(out) - 0.4); a1.invert_yaxis()
    a1.set_title("Lending: approval ratio, 62 and over / under 62\n(owner's tolerance +0.25 pts of bad rate)", fontsize=9.5, color=NAVY, loc="left")
    a1.set_xlabel("impact ratio with Katz 95% interval")
    rows = []
    for axis in ("sex", "race"):
        _, r = F.impact_table(W.employ_by(axis), 0.02); rows += [(axis, x) for x in r if not x["excluded"] and x["ir"] < 1]
    _, r = F.impact_table(W.employ_cells(), 0.02); rows += [("sex x race", x) for x in r if not x["excluded"] and x["ir"] < 1]
    for i, (axis, x) in enumerate(rows):
        c = CORAL if x["ir"] < 0.8 else (AMBER if x["ir_lo"] < 0.8 else TEAL)
        a2.errorbar(x["ir"], i, xerr=[[x["ir"] - x["ir_lo"]], [x["ir_hi"] - x["ir"]]], fmt="o", color=c, capsize=3, lw=1.8)
    a2.set_yticks(range(len(rows))); a2.set_yticklabels([f"{x['cat']} (n={x['n']})" for _, x in rows], fontsize=7.6)
    a2.axvline(0.8, color=AMBER, ls="--"); a2.invert_yaxis(); a2.set_xlim(0.4, 1.3)
    a2.set_title("Employment screen (LL144-style audit): sex, race/ethnicity, intersections\n"
                 "NHPI categories under 2% excluded from ratios but reported; 40 unknown reported", fontsize=9.5, color=NAVY, loc="left")
    a2.set_xlabel("impact ratio with Katz 95% interval (coral: point below 4/5; amber: interval crosses 4/5)")
    fig.tight_layout(); foot(fig)
    fig.savefig(OUT / "fig21-de-fairness.png", bbox_inches="tight"); plt.close(fig)


def fig_retention():
    st = W.stores("v2")
    fig, ax = plt.subplots(figsize=(12.8, 6.8), dpi=200)
    fig.suptitle("Retention windows: a legal or contractual floor, a ceiling, and the set period between them",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    for i, s in enumerate(st):
        (lo, _), (hi, _) = R.window(s)
        top = hi or s["set_days"]
        ax.barh(i, top, color=LIGHT, edgecolor=GREY, lw=0.6)
        if lo:
            ax.barh(i, lo, color=AMBER, alpha=0.45)
        ax.plot([s["set_days"]], [i], marker="D", color=NAVY if s.get("personal") else GREY, ms=7)
        tag = "derived from " + ", ".join(s["derived_from"]) if s.get("derived_from") else ""
        if s.get("hold"):
            tag += ("; " if tag else "") + "legal hold"
        if s.get("erasable") is False:
            tag += ("; " if tag else "") + "no record-level erase: plan"
        ax.text(max(top, s["set_days"]) * 1.08, i, tag, va="center", fontsize=7.4, color=PURPLE)
    ax.set_xscale("log"); ax.set_xlim(20, 40000)
    ax.set_yticks(range(len(st))); ax.set_yticklabels([f"{s['id']} {s['name']}" for s in st], fontsize=7.8); ax.invert_yaxis()
    for d, lab, ha in ((183, "6 months", "center"), (761, "25 months", "right"), (1095, "3 years", "left"), (2555, "7 years", "center")):
        ax.axvline(d, color=GREY, lw=0.6, ls=":"); ax.text(d, -0.9, " " + lab + " ", fontsize=7.5, color=GREY, ha=ha)
    ax.set_xlabel("days (log scale). Amber: floor; grey bar: up to the ceiling; diamond: set period (navy holds personal data)")
    fig.tight_layout(); foot(fig)
    fig.savefig(OUT / "fig21-de-retention.png", bbox_inches="tight"); plt.close(fig)


def fig_erasure():
    st = {s["id"]: s for s in W.stores("v2")}
    reached, actions = R.erase(W.stores("v2"), ["S01", "S04", "S13"])
    pos = {"S01": (0.08, 0.60), "S04": (0.08, 0.28), "S11": (0.38, 0.86), "S05": (0.38, 0.46), "S06": (0.38, 0.14),
           "S07": (0.66, 0.30), "S08": (0.88, 0.30), "S13": (0.08, 0.90)}
    fig, ax = plt.subplots(figsize=(12.8, 5.6), dpi=200); ax.axis("off"); ax.set_xlim(0, 1.05); ax.set_ylim(0, 1)
    fig.suptitle("One erasure request follows every derived store: delete, hold, expire or retrain",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    act = dict(actions)
    for sid, (x, y) in pos.items():
        a = act[sid]
        c = TEAL if a.startswith("delete") else (AMBER if a.startswith("hold") else PURPLE)
        ax.add_patch(FancyBboxPatch((x - 0.075, y - 0.07), 0.15, 0.14, boxstyle="round,pad=0.01", fc=c, ec="white"))
        ax.text(x, y + 0.025, f"{sid}", ha="center", color="white", fontweight="bold", fontsize=9)
        ax.text(x, y - 0.03, textwrap.fill(st[sid]["name"], 24), ha="center", va="center", color="white", fontsize=6.4)
        for p in st[sid].get("derived_from", []):
            if p in pos:
                px, py = pos[p]
                ax.annotate("", xy=(x - 0.075, y), xytext=(px + 0.075, py), arrowprops=dict(arrowstyle="-|>", color=GREY))
    ax.text(0.01, 0.02, "teal: delete the subject's records   amber: legal hold, record the request, delete at release (counsel)   "
            "purple: cannot erase a record, so expire, retrain or suppress", fontsize=8, color=NAVY)
    foot(fig, 0.0)
    fig.savefig(OUT / "fig21-de-erasure.png", bbox_inches="tight"); plt.close(fig)


def fig_crosswalk():
    cs = W.controls("v2")
    srcs = [k for k in S.SOURCES if any(m["src"] == k for c in cs for m in c["maps"])]
    fig, ax = plt.subplots(figsize=(12.8, 8.0), dpi=200)
    fig.suptitle("The crosswalk: one control and one piece of evidence answer many sources",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    col = {"final": NAVY, "voluntary": TEAL, "not-read": GREY}
    for i, c in enumerate(cs):
        for m in c["maps"]:
            j = srcs.index(m["src"]); st = S.SOURCES[m["src"]]["status"]
            ax.scatter(j, i, s=120, color=col.get(st, CORAL), marker="s" if st != "not-read" else "o")
    ax.set_xticks(range(len(srcs))); ax.set_xticklabels([f"{k}\n({S.SOURCES[k]['status']})" for k in srcs], rotation=60, ha="right", fontsize=7.4)
    ax.set_yticks(range(len(cs))); ax.set_yticklabels([f"{c['id']} {c['text'][:64]}" for c in cs], fontsize=7.6); ax.invert_yaxis()
    ax.grid(color=LIGHT); ax.set_axisbelow(True)
    fw, n_ev, reuse = X.coverage(cs)
    ax.set_title(f"{len(cs)} controls, {n_ev} evidence artifacts, {sum(fw.values())} mappings\nnavy: final text read; teal: voluntary; "
                 "grey circle: text not read, map through the customer's own statement of applicability", fontsize=8.4, color=NAVY, loc="left")
    fig.tight_layout(); foot(fig)
    fig.savefig(OUT / "fig21-de-crosswalk.png", bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    for f in (fig_fairness, fig_retention, fig_erasure, fig_crosswalk):
        f()
    print("wrote", sorted(p.name for p in OUT.glob("fig21-de-*.png")))
