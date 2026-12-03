"""Generate 2 full-color Definitive Edition figures for Chapter 25 (DE-027)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "04-code" / "fieldkit"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from fieldkit import sre_ai as sa

NAVY, TEAL, CRIMSON, AMBER = "#1B365D", "#0E7C7B", "#B91C1C", "#D97706"


def main():
    _, _, slos, dr_bad, dr_good = sa.synthetic_sre_fixtures()
    burns = [sa.evaluate_burn_rate(s) for s in slos]
    r1 = sa.audit_ai_disaster_recovery(dr_bad)
    r2 = sa.audit_ai_disaster_recovery(dr_good)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.0))
    fig.patch.set_facecolor("white")

    labels = ["HTTP\nUptime", "Citation\nQuality", "Schema\nContract", "Reviewer\nQueue <=4h"]
    vals = [b["long_burn"] for b in burns]
    cols = [TEAL if b["action"] == "OK" else (AMBER if "TICKET" in b["action"] else CRIMSON) for b in burns]
    ax1.bar(labels, vals, width=0.5, color=cols)
    ax1.axhline(14.4, color=CRIMSON, linestyle="--", linewidth=1.2, label="SEV1 Fast Burn (14.4x)")
    ax1.axhline(6.0, color=AMBER, linestyle=":", linewidth=1.2, label="SEV2 Sustained (6.0x)")
    ax1.axhline(3.0, color=NAVY, linestyle="-.", linewidth=1.0, label="Slow Ticket (3.0x)")
    for i, b in enumerate(burns):
        ax1.text(i, b["long_burn"] + 0.5, f"{b['long_burn']:.1f}x\n{b['action'].split('_')[0]}", ha="center", fontsize=8.3, fontweight="bold", color=cols[i])
    ax1.set_ylim(0, 18.5)
    ax1.set_ylabel("Error-Budget Burn Rate (x)", fontsize=9.5, color=NAVY)
    ax1.set_title("A. Uptime Is Green While AI Quality Burns Budget", fontsize=10.5, fontweight="bold", color=NAVY)
    ax1.legend(loc="upper left", fontsize=8.0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: DR RTO comparison before vs after for 4 AI components
    comps = [c.name.replace("_", "\n") for c in dr_bad]
    x = np.arange(len(comps))
    w = 0.35
    ax2.bar(x - w / 2, [c.rto_measured_min for c in dr_bad], w, label=f"v1 Untested DR ({r1['finding_count']} findings)", color=CRIMSON, alpha=0.88)
    ax2.bar(x + w / 2, [c.rto_measured_min for c in dr_good], w, label=f"v2 Drilled DR ({r2['finding_count']} findings)", color=TEAL, alpha=0.9)
    for i, (b, g) in enumerate(zip(dr_bad, dr_good)):
        lbl = "Target RTO" if i == 0 else None
        ax2.plot([i - 0.38, i + 0.38], [g.rto_target_min, g.rto_target_min], color=NAVY, linestyle="--", linewidth=1.3, label=lbl)
        yb = b.rto_measured_min + (24 if 0 < (g.rto_target_min - b.rto_measured_min) < 28 else 10)
        yg = g.rto_measured_min + (32 if 0 < (g.rto_target_min - g.rto_measured_min) < 35 else 10)
        ax2.text(i - w / 2, yb, f"{b.rto_measured_min}m", ha="center", fontsize=8.2, fontweight="bold", color=CRIMSON)
        ax2.text(i + w / 2, yg, f"{g.rto_measured_min}m", ha="center", fontsize=8.2, fontweight="bold", color=TEAL)
    ax2.set_xticks(x)
    ax2.set_xticklabels(comps, fontsize=8.8)
    ax2.set_ylabel("Measured Recovery Time Objective (minutes)", fontsize=9.5, color=NAVY)
    ax2.set_ylim(0, 560)
    ax2.set_title("B. AI Component Disaster Recovery RTO vs Targets", fontsize=10.5, fontweight="bold", color=NAVY)
    ax2.legend(loc="upper right", fontsize=8.2)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Gap A Quality SLOs & AI Disaster Recovery (Northstar Ops Desk NS-2542, Labeled Synthetic Seed 25)",
                 fontsize=11.4, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(HERE / "fig25-de-sre-dr.png", dpi=180)
    plt.close(fig)
    print("Generated fig25-de-sre-dr.png")


if __name__ == "__main__":
    main()
