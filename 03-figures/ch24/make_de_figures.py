"""Definitive Edition figures for new Chapter 13 (MCP, A2A, customer gateway).
Data: fieldkit.interop stand-in lab, seed 13. Labeled synthetic.
Run: python 03-figures/ch24/make_de_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from fieldkit.interop import run_lab

OUT = ROOT / "03-figures" / "ch24"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})


def box(ax, x, y, w, h, title, lines, facecolor, edge=NAVY):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                       facecolor=facecolor, edgecolor=edge, linewidth=1.4, mutation_aspect=0.3)
    ax.add_patch(p)
    ax.text(x + w/2, y + h - 0.16, title, ha="center", va="top", color=NAVY, fontweight="bold", fontsize=10)
    ax.text(x + w/2, y + h - 0.42, "\n".join(lines), ha="center", va="top", color="#2A3340", fontsize=8.4,
            linespacing=1.35)


def arrow(ax, x1, y1, x2, y2, text="", color=TEAL):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6,
                                connectionstyle="arc3,rad=0"))
    if text:
        ax.text((x1+x2)/2, (y1+y2)/2 + 0.08, text, ha="center", va="bottom",
                fontsize=7.6, color=color, fontweight="bold")


def fig_architecture():
    fig, ax = plt.subplots(figsize=(12.6, 6.2), dpi=200)
    ax.set_xlim(0, 12.6); ax.set_ylim(0, 6.2); ax.axis("off")
    ax.set_title("A customer-controlled gateway between two independently written agents",
                 color=NAVY, fontweight="bold", loc="left", pad=8)

    box(ax, 0.3, 3.6, 2.6, 1.9, "Suite agent",
        ["independently written", "discovers the Agent Card", "sends A2A SendMessage"], "#E8F4F4")
    box(ax, 5.0, 3.4, 2.8, 2.3, "Customer gateway",
        ["P(r): protocol compliance", "A(r): security approval", "execute iff P and A",
         "audit + traceparent"], "#FFF4D9", edge=AMBER)
    box(ax, 9.6, 3.6, 2.7, 1.9, "Claims-brain agent",
        ["independently written", "A2A endpoint", "MCP client, not a source"], "#F3EAF5", edge=PURPLE)
    box(ax, 9.6, 0.45, 2.7, 1.7, "MCP server",
        ["claims-core tools", "server/discover, tools/list,", "tools/call  (2026-07-28)"], "#E9F5EC", edge=GREEN)
    box(ax, 0.3, 0.45, 2.6, 1.7, "Frozen contract",
        ["skill id, tool schemas,", "protocol versions", "checked on each side"], LIGHT, edge=GREY)

    arrow(ax, 2.95, 4.5, 5.0, 4.5, "A2A 1.0", TEAL)
    arrow(ax, 7.85, 4.5, 9.55, 4.5, "A2A", TEAL)
    arrow(ax, 10.8, 3.55, 10.8, 2.2, "MCP 2026-07-28", PURPLE)
    # MCP returns through gateway
    ax.annotate("", xy=(7.85, 3.55), xytext=(9.55, 1.4),
                arrowprops=dict(arrowstyle="-|>", color=PURPLE, lw=1.4,
                                connectionstyle="arc3,rad=0.25"))
    ax.text(8.3, 2.15, "MCP via gateway\n(P then A again)", ha="center", color=PURPLE, fontsize=7.6, fontweight="bold")

    ax.text(6.4, 0.35, "One W3C traceparent crosses both protocol hops. A well-formed call can still be refused.",
            ha="center", fontsize=8.6, color=GREY)
    fig.tight_layout()
    path = OUT / "fig13-de-interop-arch.png"
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close()
    print("wrote", path, path.stat().st_size)


def fig_outcomes():
    rep = run_lab()
    # Classify rows for the bar chart
    labels, colors, values = [], [], []
    order = [
        ("adjuster_lookup", "Adjuster\nlookup"),
        ("adjuster_reserve_approved", "Adjuster\nreserve\n(approved)"),
        ("adjuster_reserve_no_approval", "Adjuster\nreserve\n(no approval)"),
        ("intern_lookup", "Intern\nlookup"),
        ("intern_reserve_forged_approval", "Intern\nreserve\n(forged)"),
        ("intern_siu", "Intern\nSIU flag"),
        ("siu_flags", "SIU\nofficer\nflag"),
        ("mcp_unsupported_version", "MCP\n2025-11-25"),
        ("mcp_header_meta_mismatch", "MCP\nheader/\n_meta"),
        ("a2a_unsupported_version", "A2A\n1.1"),
        ("a2a_missing_version", "A2A\nno version\n(=0.3)"),
        ("missing_trace_policy", "Missing\ntrace"),
        ("dump_all_claims_allowlist", "dump_all\nallow-list"),
        ("approval_wrong_resource", "Approval\nwrong\nresource"),
    ]
    by = {r["name"]: r for r in rep["rows"]}
    classes = []
    for key, lab in order:
        r = by[key]
        if r.get("ok") and not r.get("denied") and not r.get("error"):
            cls, col = "Succeeded", GREEN
        elif r.get("error"):
            cls, col = "Protocol error", CORAL
        else:
            cls, col = "Security denial", AMBER
        # mcp_* rows have ok True meaning error detected; they have error
        if key.startswith("mcp_") and r.get("error"):
            cls, col = "Protocol error", CORAL
        labels.append(lab)
        colors.append(col)
        values.append(1)
        classes.append(cls)

    fig, ax = plt.subplots(figsize=(12.8, 5.4), dpi=200)
    x = range(len(labels))
    bars = ax.bar(x, [1]*len(labels), color=colors, edgecolor=NAVY, width=0.78)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=8.2)
    ax.set_ylim(0, 1.55)
    ax.set_yticks([])
    ax.set_ylabel("")
    ax.set_title("What the gateway decided, by designed scenario (seed 13, labeled synthetic)",
                 color=NAVY, fontweight="bold", loc="left")
    for i, (b, cls) in enumerate(zip(bars, classes)):
        ax.text(b.get_x()+b.get_width()/2, 0.5, cls.replace(" ", "\n"),
                ha="center", va="center", color="white", fontsize=7.4, fontweight="bold")
    from matplotlib.patches import Patch
    ax.legend(handles=[
        Patch(facecolor=GREEN, edgecolor=NAVY, label="Succeeded (P and A)"),
        Patch(facecolor=AMBER, edgecolor=NAVY, label="Security denial (P holds, A fails)"),
        Patch(facecolor=CORAL, edgecolor=NAVY, label="Protocol error (P fails; A is not reached)"),
    ], loc="upper right", frameon=False, fontsize=8.4)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GREY)
    fig.text(0.01, 0.02,
             "Official revisions checked 2 December 2026 (IST): MCP 2026-07-28; A2A specification 1.0.1 (protocol 1.0). "
             "Not a published benchmark.",
             fontsize=7.8, color=GREY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    path = OUT / "fig13-de-interop-outcomes.png"
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close()
    print("wrote", path, path.stat().st_size)


if __name__ == "__main__":
    fig_architecture()
    fig_outcomes()
