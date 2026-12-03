"""Definitive Edition figures for new Chapter 14 (durable execution, gap C).
Data: fieldkit.durable Meridian Disbursement stand-in, seed 14. Labeled synthetic.
Run: python 03-figures/ch25/make_de_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from fieldkit.durable import run_lab

OUT = ROOT / "03-figures" / "ch25"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})


def box(ax, x, y, w, h, title, lines, facecolor, edge=NAVY, tsize=10, lsize=8.2):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                       facecolor=facecolor, edgecolor=edge, linewidth=1.4, mutation_aspect=0.3)
    ax.add_patch(p)
    ax.text(x + w/2, y + h - 0.14, title, ha="center", va="top", color=NAVY, fontweight="bold", fontsize=tsize)
    if lines:
        ax.text(x + w/2, y + h - 0.38, "\n".join(lines), ha="center", va="top", color="#2A3340",
                fontsize=lsize, linespacing=1.32)


def arrow(ax, x1, y1, x2, y2, text="", color=TEAL):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6, connectionstyle="arc3,rad=0"))
    if text:
        ax.text((x1+x2)/2, (y1+y2)/2 + 0.07, text, ha="center", va="bottom",
                fontsize=7.5, color=color, fontweight="bold")


def fig_architecture():
    fig, ax = plt.subplots(figsize=(12.8, 7.0), dpi=200)
    ax.set_xlim(0, 12.8); ax.set_ylim(0, 7.0); ax.axis("off")
    ax.set_title("A durable payout workflow: journal first, side effect second",
                 color=NAVY, fontweight="bold", loc="left", pad=8)

    # workflow steps
    steps = ["start", "lookup", "quote", "approve", "post", "notify", "close"]
    colors = ["#E8EDF3", "#E8F4F4", "#E8F4F4", "#FFF4D9", "#F3EAF5", "#E9F5EC", "#E8EDF3"]
    edges = [GREY, TEAL, TEAL, AMBER, PURPLE, GREEN, NAVY]
    x0, w, gap = 0.25, 1.55, 0.18
    for i, (s, c, e) in enumerate(zip(steps, colors, edges)):
        x = x0 + i * (w + gap)
        box(ax, x, 5.35, w, 1.25, s, [], c, e, tsize=11)
        if i < len(steps) - 1:
            arrow(ax, x + w, 5.95, x + w + gap, 5.95, color=TEAL)
    ax.text(6.4, 6.75, "Meridian case MD-1407  ·  payout 1,800 (seed 14, labeled synthetic)",
            ha="center", fontsize=8.4, color=GREY)

    box(ax, 0.25, 3.15, 4.0, 1.9, "SQLite journal (WAL, FULL sync)",
        ["events · checkpoints · outbox · locks", "outbox row committed before apply",
         "same intent key on every retry"], "#E8F4F4", TEAL)
    box(ax, 4.5, 3.15, 3.9, 1.9, "Governed tools",
        ["pin manifest checked at runtime", "HMAC approval bound to payload hash",
         "human token required to post"], "#FFF4D9", AMBER)
    box(ax, 8.65, 3.15, 3.9, 1.9, "Orchestration",
        ["deadlines and cancellation", "supervisor / child budgets",
         "deadlock and livelock watches"], "#F3EAF5", PURPLE)

    box(ax, 0.25, 0.45, 4.0, 2.3, "Compensation",
        ["void_payout if already posted", "fired on deadline or cancel",
         "recorded as its own outbox row"], "#FDECEA", CORAL)
    box(ax, 4.5, 0.45, 3.9, 2.3, "Fault injection",
        ["crash after every seq", "kill -9 in a child process",
         "partition, interrupt, duplicates"], LIGHT, GREY)
    box(ax, 8.65, 0.45, 3.9, 2.3, "Deterministic replay",
        ["rebuild applied effects", "from the journal + outbox",
         "replay_diff empty on the happy path"], "#E9F5EC", GREEN)

    fig.tight_layout()
    path = OUT / "fig14-de-durable-arch.png"
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close()
    print("wrote", path, path.stat().st_size)


def fig_faults():
    rep = run_lab()
    rows = [
        ("Happy path", rep["happy"]["status"] == "completed" and rep["happy"]["posts"] == 1, "completed, one post", GREEN),
        ("Crash after\nevery seq 1–10", rep["crash_every_step"]["all_resumed_once"], "all resumed, one post", TEAL),
        ("kill -9\nthen resume", rep["kill9"]["status"] == "completed" and rep["kill9"]["posts"] == 1, "child rc −9; completed", TEAL),
        ("Partition\nthen heal", rep["partition"]["after"] == "completed" and rep["partition"]["posts"] == 1, "notify retried once", TEAL),
        ("Duplicate\nstart", rep["duplicate"]["posts"] == 1 and rep["duplicate"]["second"] == "completed", "already finished", TEAL),
        ("Interrupted\npost_payout", rep["interrupt"]["after"] == "completed" and rep["interrupt"]["posts"] == 1, "pending outbox; one post", TEAL),
        ("Deadline at\nnotify", rep["deadline"]["voided"] == "voided", "compensated / voided", AMBER),
        ("Cancel at\nnotify", rep["cancel"]["voided"] == "voided", "compensated / voided", AMBER),
        ("Supervisor\nbudget", rep["budget"]["status"] == "failed", "budget exhausted", CORAL),
        ("Two-lock\ndeadlock", "deadlocked" in (rep["deadlock"]["w1"] + rep["deadlock"]["w2"]), "cycle w1 → w2 → w1", CORAL),
        ("Oscillating\nlivelock", rep["livelock"]["status"] == "livelocked", "6 idle steps", CORAL),
        ("Wrong pin /\nno approval", rep["pin"]["status"] == "failed" and rep["no_approval"]["status"] == "failed", "no payout posted", PURPLE),
    ]
    fig, ax = plt.subplots(figsize=(12.8, 5.6), dpi=200)
    x = range(len(rows))
    colors = [c if ok else GREY for _, ok, _, c in rows]
    bars = ax.bar(x, [1]*len(rows), color=colors, edgecolor=NAVY, width=0.78)
    ax.set_xticks(list(x))
    ax.set_xticklabels([lab for lab, *_ in rows], fontsize=8.0)
    ax.set_ylim(0, 1.7)
    ax.set_yticks([])
    ax.set_title("What the durable engine did, by designed fault (seed 14, labeled synthetic)",
                 color=NAVY, fontweight="bold", loc="left")
    for b, (_, ok, caption, _) in zip(bars, rows):
        ax.text(b.get_x()+b.get_width()/2, 0.52, caption.replace(" ", "\n"),
                ha="center", va="center", color="white", fontsize=7.0, fontweight="bold")
        if not ok:
            ax.text(b.get_x()+b.get_width()/2, 1.12, "UNEXPECTED", ha="center", color=CORAL, fontsize=7.5, fontweight="bold")
    ax.legend(handles=[
        Patch(facecolor=GREEN, edgecolor=NAVY, label="Happy path (completed, one post)"),
        Patch(facecolor=TEAL, edgecolor=NAVY, label="Resumed or refused a duplicate (one post)"),
        Patch(facecolor=AMBER, edgecolor=NAVY, label="Cancelled and compensated (voided)"),
        Patch(facecolor=CORAL, edgecolor=NAVY, label="Stopped by budget, deadlock, or livelock"),
        Patch(facecolor=PURPLE, edgecolor=NAVY, label="Pin or approval refused (no payout)"),
    ], loc="upper right", frameon=False, fontsize=8.0, ncol=2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GREY)
    fig.text(0.01, 0.02,
             "Meridian Disbursement is a labeled synthetic stand-in (seed 14), not a published benchmark and not a Caldwell event. "
             "Numbers from fieldkit.durable on the DE-014 reference run.",
             fontsize=7.8, color=GREY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    path = OUT / "fig14-de-durable-faults.png"
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close()
    print("wrote", path, path.stat().st_size)


if __name__ == "__main__":
    fig_architecture()
    fig_faults()
