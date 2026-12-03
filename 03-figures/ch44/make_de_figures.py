"""Generate full-color Definitive Edition figure for Chapter 27 (DE-030)."""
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
from fieldkit import practice_staffing as ps

NAVY, TEAL, CRIMSON, AMBER, SLATE = "#1B365D", "#0E7C7B", "#B91C1C", "#D97706", "#64748B"


def main():
    plans, v1, v2 = ps.synthetic_ch27_fixtures()
    evals = [ps.evaluate_utilization_plan(p) for p in plans]
    s1, s2 = ps.audit_sustainability(v1), ps.audit_sustainability(v2)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    fig.patch.set_facecolor("white")

    # Panel A: Stacked quarterly capacity allocation across 3 staffing models
    names = ["Overbooked\n88% (FAIL)", "Balanced Pod\n72% (PASS)", "Underutilized\n54% (FAIL)"]
    x = np.arange(len(names))
    bill = [e["billable_util"] * 100 for e in evals]
    reuse = [e["reuse_share"] * 100 for e in evals]
    mentor = [e["mentor_share"] * 100 for e in evals]
    bench = [e["bench_share"] * 100 for e in evals]

    ax1.bar(x, bill, width=0.5, label="Customer Billable", color=NAVY)
    ax1.bar(x, reuse, width=0.5, bottom=bill, label="Reuse / Platform", color=TEAL)
    b2 = [a + b for a, b in zip(bill, reuse)]
    ax1.bar(x, mentor, width=0.5, bottom=b2, label="Mentoring / Hiring", color=AMBER)
    b3 = [a + b for a, b in zip(b2, mentor)]
    ax1.bar(x, bench, width=0.5, bottom=b3, label="Bench / Slip Buffer", color=SLATE, alpha=0.65)
    ax1.axhline(78.0, color=CRIMSON, linestyle="--", linewidth=1.2, label="Burnout Ceiling (78%)")
    ax1.axhline(62.0, color=TEAL, linestyle=":", linewidth=1.2, label="Margin Floor (62%)")
    for i, e in enumerate(evals):
        ax1.text(i, bill[i] / 2, f"{bill[i]:.0f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=9.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(names, fontsize=8.8)
    ax1.set_ylim(0, 128)
    ax1.set_ylabel("Quarterly Capacity Share (%)", fontsize=9.5, color=NAVY)
    ax1.set_title("A. Target 68–75% Billable Band Funds Reuse & Bench", fontsize=10.2, fontweight="bold", color=NAVY)
    ax1.legend(loc="upper right", fontsize=7.6, ncol=2)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Sustainability & Mentoring Guardrails (v1 Ad-Hoc vs v2 Pod Rotation)
    metrics = ["Avg Travel\nNights/Mo\n(Max 8)", "Avg Off-Hrs\nPages/Mo\n(Max 6)", "At-Risk\nFDEs (%)\n(Target 0%)"]
    m_v1 = [np.mean([r.travel_nights_per_month for r in v1]), np.mean([r.after_hours_pages_per_month for r in v1]), s1["at_risk_count"] / s1["total_engineers"] * 100]
    m_v2 = [np.mean([r.travel_nights_per_month for r in v2]), np.mean([r.after_hours_pages_per_month for r in v2]), s2["at_risk_count"] / s2["total_engineers"] * 100]
    # Normalize Panel B into two clear bars: travel & pages on left, healthy ratio vs at-risk on right
    x2 = np.arange(3)
    w = 0.34
    # Show exact numbers directly on clean comparable scale: Travel nights, Pages, Healthy Roster % (divided by 10 -> score /10)
    cats2 = ["Travel Nights/Mo\n(Ceiling 8)", "After-Hrs Pages/Mo\n(Ceiling 6)", "Healthy Roster\n(Out of 10 FDEs)"]
    y1 = [np.mean([r.travel_nights_per_month for r in v1]), np.mean([r.after_hours_pages_per_month for r in v1]), s1["healthy_ratio"] * 10]
    y2 = [np.mean([r.travel_nights_per_month for r in v2]), np.mean([r.after_hours_pages_per_month for r in v2]), s2["healthy_ratio"] * 10]
    ax2.bar(x2 - w / 2, y1, w, label="v1 Ad-Hoc Solo Staffing", color=CRIMSON, alpha=0.86)
    ax2.bar(x2 + w / 2, y2, w, label="v2 Rotated Pods + Mentoring", color=TEAL, alpha=0.90)
    for i in range(3):
        ax2.text(i - w / 2, y1[i] + 0.3, f"{y1[i]:.1f}", ha="center", fontsize=8.4, fontweight="bold", color=CRIMSON)
        ax2.text(i + w / 2, y2[i] + 0.3, f"{y2[i]:.1f}", ha="center", fontsize=8.4, fontweight="bold", color=TEAL)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cats2, fontsize=8.6)
    ax2.set_ylim(0, 12.0)
    ax2.set_ylabel("Count / Score (0–10 Scale)", fontsize=9.5, color=NAVY)
    ax2.set_title("B. Pod Rotation & Mentoring Lift Healthy Roster 40% → 100%", fontsize=10.2, fontweight="bold", color=NAVY)
    ax2.legend(loc="upper left", fontsize=8.2)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Gap K Staffing Capacity, Burnout Ceilings & Pod Sustainability (Northbridge Practice Desk NP-2744, Synthetic Seed 27)",
                 fontsize=10.8, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out = HERE / "fig27-de-staffing-sustainability.png"
    fig.savefig(out, dpi=180)
    plt.close(fig)
    print("Generated fig27-de-staffing-sustainability.png")


if __name__ == "__main__":
    main()
