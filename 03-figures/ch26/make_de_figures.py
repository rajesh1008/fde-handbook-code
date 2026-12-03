"""Definitive Edition figures for new Chapter 15 (subgroup analysis and eval-driven development).
Data: fieldkit.subeval Solstice Decision Desk, seed 15, case SD-1507. Labeled synthetic.
Run: python 03-figures/ch26/make_de_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from fieldkit.subeval import run_lab, report, insurance_language, healthcare_clinic

OUT = ROOT / "03-figures" / "ch26"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})


def box(ax, x, y, w, h, title, lines, facecolor, edge=NAVY, tsize=9.5, lsize=7.6):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                       facecolor=facecolor, edgecolor=edge, linewidth=1.4, mutation_aspect=0.3)
    ax.add_patch(p)
    ax.text(x + w/2, y + h - 0.12, title, ha="center", va="top", color=NAVY, fontweight="bold", fontsize=tsize)
    if lines:
        ax.text(x + w/2, y + h - 0.34, "\n".join(lines), ha="center", va="top", color="#2A3340",
                fontsize=lsize, linespacing=1.28)


def fig_architecture():
    fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=200)
    ax.set_xlim(0, 12.8); ax.set_ylim(0, 7.2); ax.axis("off")
    ax.set_title("Solstice Decision Desk: groups, rates, contracts and contest paths",
                 color=NAVY, fontweight="bold", loc="left", pad=8)

    domains = [
        ("Insurance", "language, region", "800 claims", "#E8F4F4", TEAL),
        ("Lending", "income band", "1,000 applications", "#FFF4D9", AMBER),
        ("Healthcare", "clinic, language", "600 visits", "#F3EAF5", PURPLE),
        ("Employment", "job family", "500 screens", "#E9F5EC", GREEN),
    ]
    x0, w, gap = 0.25, 2.9, 0.2
    for i, (title, axis, n, fc, edge) in enumerate(domains):
        box(ax, x0 + i * (w + gap), 5.35, w, 1.55, title, [axis, n], fc, edge)

    box(ax, 0.25, 3.35, 4.0, 1.7, "Rates and intervals",
        ["Error, abstention, selection", "TPR, FPR, PPV", "Wilson and exact (Clopper–Pearson)",
         "A point rate under the target is not a claim"],
        LIGHT, NAVY)
    box(ax, 4.45, 3.35, 4.0, 1.7, "Fairness and its limits",
        ["Equal TPR and FPR on the loan slice", "PPV 97.3% vs 90.0% because prevalence differs",
         "All three cannot hold together here", "Equal error can still hide unequal PPV"],
        "#FFF4D9", AMBER)
    box(ax, 8.65, 3.35, 3.9, 1.7, "Small groups and drift",
        ["Clinic C: 3/18, exact upper 37.7%", "Need 36 at zero errors to show 8%",
         "Week-8 Spanish form: es +15 pp", "Overall +2.25 pp, no overall alarm"],
        "#FDECEA", CORAL)

    box(ax, 0.25, 1.15, 6.1, 1.85, "Subgroup contracts (written first)",
        ["Target 8% against a 15% rate the plan must reject: n=220, c=24",
         "Lint refuses a named group with no contract, owner or scorer",
         "Lint flags clinic C: n=18 is below 36",
         "Release fails if any subgroup fails, even when the aggregate passes"],
        "#E8F4F4", TEAL)
    box(ax, 6.55, 1.15, 6.0, 1.85, "Contestability",
        ["A decline needs a path, evidence, owner and deadline",
         "Sales: 8 of 32 declines have no path — lint fails",
         "Ops overturn 14/40 (35%) in 21 days; eng 4/40 (10%) in 9",
         "Overturn concentration is a subgroup finding, not a footnote"],
        "#F3EAF5", PURPLE)

    ax.text(6.4, 0.35, "Labeled synthetic, case SD-1507, seed 15. Not a published benchmark.",
            ha="center", va="center", fontsize=8.2, color=GREY, style="italic")
    fig.tight_layout()
    fig.savefig(OUT / "fig15-de-subgroup-arch.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", OUT / "fig15-de-subgroup-arch.png")


def fig_gaps():
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.8), dpi=200)
    # left: insurance language week 0 vs week 8 with Wilson
    ax = axes[0]
    rows = []
    for week, cells in (("week 0", insurance_language(0)), ("week 8", insurance_language(8))):
        for c in cells:
            r = report(c)
            rows.append((f"{c.group}\n{week}", r.error_rate, r.wilson[0], r.wilson[1], c.group, week))
    # order: en0, es0, ov0, en8, es8, ov8 — actually group them
    order = [0, 1, 2, 3, 4, 5]
    labels = [rows[i][0] for i in order]
    rates = [rows[i][1] for i in order]
    lo = [rows[i][2] for i in order]
    hi = [rows[i][3] for i in order]
    colors = [TEAL, CORAL, NAVY, TEAL, CORAL, NAVY]
    x = range(len(rows))
    ax.axhline(0.08, color=AMBER, ls="--", lw=1.3, label="8% claim line")
    for i, (l, r, lo_, hi_, col) in enumerate(zip(labels, rates, lo, hi, colors)):
        ax.bar(i, r, color=col, edgecolor=NAVY, width=0.72, alpha=0.9)
        ax.plot([i, i], [lo_, hi_], color=NAVY, lw=1.6)
        ax.plot([i - 0.15, i + 0.15], [lo_, lo_], color=NAVY, lw=1.6)
        ax.plot([i - 0.15, i + 0.15], [hi_, hi_], color=NAVY, lw=1.6)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=8.2)
    ax.set_ylabel("Error rate (Wilson 95% bars)")
    ax.set_ylim(0, 0.42)
    ax.set_title("Insurance language: overall stays quiet, es does not",
                 color=NAVY, fontweight="bold", loc="left")
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)

    # right: clinic exact upper vs 8%
    ax = axes[1]
    clinics = healthcare_clinic()
    names, point, upper, ns = [], [], [], []
    for c in clinics:
        r = report(c)
        names.append(f"clinic {c.group}\nn={c.n}")
        point.append(r.error_rate)
        upper.append(r.error_upper95)
        ns.append(c.n)
    x = range(len(names))
    ax.axhline(0.08, color=AMBER, ls="--", lw=1.3, label="8% claim line")
    ax.bar([i - 0.18 for i in x], point, width=0.36, color=TEAL, edgecolor=NAVY, label="Point rate")
    ax.bar([i + 0.18 for i in x], upper, width=0.36, color=CORAL, edgecolor=NAVY, label="Exact upper bound")
    ax.set_xticks(list(x))
    ax.set_xticklabels(names, fontsize=8.2)
    ax.set_ylabel("Error rate")
    ax.set_ylim(0, 0.45)
    ax.set_title("Healthcare clinics: a point rate under 8% is not a claim",
                 color=NAVY, fontweight="bold", loc="left")
    ax.legend(loc="upper left", frameon=False, fontsize=8)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)

    fig.suptitle("Solstice Decision Desk, case SD-1507, seed 15 (labeled synthetic, not a published benchmark)",
                 color=GREY, fontsize=8.5, y=0.02)
    fig.tight_layout(rect=[0, 0.04, 1, 1])
    fig.savefig(OUT / "fig15-de-subgroup-gaps.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", OUT / "fig15-de-subgroup-gaps.png")


if __name__ == "__main__":
    fig_architecture()
    fig_gaps()
