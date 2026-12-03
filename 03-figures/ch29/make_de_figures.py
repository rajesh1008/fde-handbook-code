"""Definitive Edition figures for new Chapter 16 (CI/CD for models and agents).
Data: fieldkit.promote Larkspur Release Desk, seed 16, case LR-1608. Labeled synthetic.
Run: python 03-figures/ch29/make_de_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from fieldkit.promote import run_lab, TEST

OUT = ROOT / "03-figures" / "ch29"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
LAB = run_lab()


def box(ax, x, y, w, h, title, lines, facecolor, edge=NAVY, tsize=9.5, lsize=7.6):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                       facecolor=facecolor, edgecolor=edge, linewidth=1.4, mutation_aspect=0.3)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h - 0.12, title, ha="center", va="top", color=NAVY, fontweight="bold", fontsize=tsize)
    if lines:
        ax.text(x + w / 2, y + h - 0.36, "\n".join(lines), ha="center", va="top", color="#2A3340",
                fontsize=lsize, linespacing=1.28)


def arrow(ax, x1, y1, x2, y2, color=NAVY):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, color=color, lw=1.5))


def fig_pipeline():
    fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=200)
    ax.set_xlim(0, 12.8); ax.set_ylim(0.6, 7.2); ax.axis("off")
    ax.set_title("Larkspur Release Desk: one bundle, stages chosen from what changed, evidence at every stage",
                 color=NAVY, fontweight="bold", loc="left", pad=8)
    box(ax, 0.2, 4.9, 2.6, 2.05, "Release bundle", ["code, model snapshot, prompt", "tools, guardrail cards",
        "retrieval snapshot, router", "eval set, journal schema", "one SHA-256 digest"], LIGHT, NAVY)
    stages = [("Build lint", ["pins, not aliases", "complete bundle"], "#E8F4F4", TEAL),
              ("Offline gate", ["every slice, sign test", "pass / fail / inconclusive"], "#E8F4F4", TEAL),
              ("Red-team replay", ["escapes = 0", "benign twins routed"], "#F3EAF5", PURPLE),
              ("Shadow", ["mirrored traffic", "disagreement bound"], "#FFF4D9", AMBER),
              ("Rollback drill", ["previous bundle reads", "every in-flight journal"], "#FDECEA", CORAL)]
    x = 3.15
    for t, ls, fc, ec in stages:
        box(ax, x, 5.25, 1.78, 1.45, t, ls, fc, ec, tsize=8.8, lsize=7.2)
        x += 1.92
    arrow(ax, 2.82, 5.95, 3.13, 5.95)
    box(ax, 3.15, 2.85, 2.6, 1.85, "Approvals", ["two approvers, not the author", "owner of each changed part",
        "change freeze; emergency path", "with review in 2 days"], "#E9F5EC", GREEN)
    box(ax, 6.0, 2.85, 3.3, 1.85, "Staged canary (SPRT)", ["1% > 5% > 25% > 50% of traffic",
        "p0 = 4%, p1 = 8%, alpha = beta = 5%", "rollback at LLR >= 2.944", "promote at LLR <= -2.944 after minimums",
        "hold when the label budget ends"], "#FFF4D9", AMBER)
    box(ax, 9.55, 2.85, 3.05, 1.85, "Re-baseline", ["eval-set change only", "re-score the incumbent",
        "v5 12/300 -> v6 19/300", "no behavior changed"], LIGHT, GREY)
    arrow(ax, 11.6, 5.25, 4.45, 4.72, GREY)
    arrow(ax, 5.77, 3.75, 5.98, 3.75)
    box(ax, 0.2, 0.75, 6.1, 1.8, "Outcomes on the nine candidates", [
        "v42-router released (700 labels)    v42-prompt blocked offline",
        "v42-model inconclusive -> canary -> rolled back (15 labels)",
        "v42-alias refused at build          v42-rules refused at approvals",
        "v42-eval re-baselined               v42-journal blocked by the drill",
        "v42-expand released                 v42-flags: unknown kind, every stage"], "#FFFFFF", NAVY, lsize=8.3)
    box(ax, 6.55, 0.75, 6.05, 1.8, "Evidence and drift", [
        "every stage writes a hash-chained record",
        "release record signed over bundle, stages, chain head",
        "edit the offline record: chain breaks at record 2",
        "pinned snapshot steady; alias jumps 12 -> 27 of 300 in week 5",
        "production snapshot retires in 26 days: requalify"], "#F3EAF5", PURPLE, lsize=8.3)
    fig.text(0.01, 0.005, "Labeled synthetic: fieldkit.promote, Larkspur Release Desk, seed 16, case LR-1608.",
             color=GREY, fontsize=7.5)
    fig.savefig(OUT / "fig16-de-pipeline-arch.png", bbox_inches="tight"); plt.close(fig)


def fig_canary():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=200, gridspec_kw=dict(width_ratios=[1.45, 1]))
    paths = LAB["canary_paths"]
    col = {"v42-router": TEAL, "v42-model": CORAL, "v42-expand": GREEN, "v42-flags": PURPLE}
    for name, path in paths.items():
        xs = [p[0] for p in path]; ys = [p[1] for p in path]
        a1.plot(xs, ys, color=col.get(name, NAVY), lw=1.8, label=name)
    a1.axhline(TEST.upper, color=CORAL, ls="--", lw=1.2); a1.axhline(TEST.lower, color=GREEN, ls="--", lw=1.2)
    a1.text(705, TEST.upper + 0.15, "rollback boundary 2.944", color=CORAL, fontsize=8, ha="right")
    a1.text(705, TEST.lower - 0.45, "promote boundary -2.944", color=GREEN, fontsize=8, ha="right")
    for x in (100, 250, 450, 700):
        a1.axvline(x, color=GREY, lw=0.6, ls=":")
    a1.set_xlabel("labeled canary outcomes"); a1.set_ylabel("log-likelihood ratio, 8% vs 4%")
    a1.set_title("Sequential canary: one rollback, three promotions", color=NAVY, fontweight="bold", loc="left")
    a1.legend(frameon=False, fontsize=8, loc="lower left")
    pg, pb = LAB["peeking"]["good"], LAB["peeking"]["bad"]
    labels = ["naive peek\nevery 100", "one look\nat 2,000", "SPRT"]
    good = [pg["naive_peek"], pg["fixed_end"], pg["sprt"]]
    xs = range(3)
    a2.bar(list(xs), [g * 100 for g in good], width=0.4, color=[CORAL, TEAL, NAVY])
    for x, g in zip(xs, good):
        a2.text(x, g * 100 + 0.4, f"{g:.1%}", ha="center", fontsize=8)
    a2.set_xticks(list(xs)); a2.set_xticklabels(labels, fontsize=8)
    a2.set_ylabel("% of 1,000 good canaries rolled back")
    a2.set_title("Peeking at a Wilson bound inflates false rollbacks", color=NAVY, fontweight="bold", loc="left", fontsize=10)
    a2.set_ylim(0, 17)
    a2.text(0.02, 0.97, f"true rate 4%; with a true 8% the SPRT rolls back {pb['sprt']:.1%}",
            transform=a2.transAxes, fontsize=7.8, va="top", color=GREY)
    for a in (a1, a2):
        a.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.005, "Labeled synthetic: fieldkit.promote, Larkspur Release Desk, seed 16 (seeded streams).",
             color=GREY, fontsize=7.5)
    fig.tight_layout(); fig.savefig(OUT / "fig16-de-canary.png", bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    fig_pipeline(); fig_canary(); print("written", OUT)
