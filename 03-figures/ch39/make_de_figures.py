"""Generate 2 full-color Definitive Edition figures for Chapter 24 (DE-026)."""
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
from fieldkit import pilot_exp as pe

NAVY, TEAL, CRIMSON, AMBER = "#1B365D", "#0E7C7B", "#B91C1C", "#D97706"


def main():
    ctrl, trt, (wn, wb, ties), bad, good = pe.synthetic_pilot_fixtures()
    ab = pe.ab_cluster_analysis(ctrl, trt)
    il = pe.interleaving_preference(wn, wb, ties)
    r1 = pe.verify_reproducible_pack(bad)
    r2 = pe.verify_reproducible_pack(good)

    # Fig 1: Online experiment naive vs cluster CI + interleaving
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.0))
    fig.patch.set_facecolor("white")

    y = [1, 0]
    lifts = [ab["lift"] * 100, ab["lift"] * 100]
    errs = [
        (ab["lift"] - ab["naive_ci95"][0]) * 100,
        (ab["lift"] - ab["cluster_ci95"][0]) * 100,
    ]
    ax1.axvline(0, color=NAVY, linestyle="--", linewidth=1.3)
    ax1.errorbar(lifts[0], 1, xerr=errs[0], fmt="o", color=CRIMSON, ecolor=CRIMSON, elinewidth=2.5, capsize=6, markersize=8)
    ax1.errorbar(lifts[1], 0, xerr=errs[1], fmt="o", color=TEAL, ecolor=TEAL, elinewidth=2.5, capsize=6, markersize=8)
    ax1.text(lifts[0], 1.18, f"Naive 95% CI (p={ab['p_naive']:.4f}) -> FALSE PASS", ha="center", fontsize=8.8, fontweight="bold", color=CRIMSON)
    ax1.text(lifts[1], 0.18, f"Cluster-adjusted (DEFF={ab['deff_control']:.2f}, p={ab['p_cluster']:.3f}) -> NOT SHOWN", ha="center", fontsize=8.8, fontweight="bold", color=TEAL)
    ax1.set_yticks([0, 1])
    ax1.set_yticklabels(["Cluster-Adjusted\n(12 clinics/arm)", "Naive Case-Level\n(ignores ICC=0.06)"], fontsize=9)
    ax1.set_xlabel("Treatment Lift (percentage points, 95% CI)", fontsize=9.5, color=NAVY)
    ax1.set_ylim(-0.6, 1.7)
    ax1.set_xlim(-5.5, 13.5)
    ax1.set_title("A. Clinic-Clustered Holdout vs Naive A/B Test", fontsize=10.5, fontweight="bold", color=NAVY)
    ax1.grid(axis="x", linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    ax2.bar(["New Agent\nWins", "Baseline\nWins", "Ties"], [wn, wb, ties], color=[TEAL, AMBER, "#94A3B8"], width=0.5)
    for idx, val in enumerate([wn, wb, ties]):
        ax2.text(idx, val + 2, str(val), ha="center", fontweight="bold", fontsize=9.5, color=NAVY)
    ax2.set_ylim(0, 90)
    ax2.set_ylabel("Paired Queries (n=150)", fontsize=9.5, color=NAVY)
    ax2.set_title(f"B. Team-Draft Interleaving (delta={il['delta']:+.3f}, p={il['p_value']:.4f})", fontsize=10.5, fontweight="bold", color=NAVY)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Online Pilot Evaluation (Cedarline Pilot Desk CP-2439, Labeled Synthetic Seed 24)", fontsize=11.5, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(HERE / "fig24-de-online-exp.png", dpi=180)
    plt.close(fig)

    # Fig 2: Gap I Reproducible Evidence Pack audit
    fig, ax = plt.subplots(figsize=(11.5, 4.4))
    fig.patch.set_facecolor("white")
    ax.bar(["v1 Unpinned Draft Pack", "v2 Gap I Reproducible Pack\n(+ Ch 18 Review Plan)"], [r1["finding_count"], r2["finding_count"]], width=0.42, color=[CRIMSON, TEAL])
    ax.text(0, r1["finding_count"] + 0.3, f"{r1['finding_count']} blocking findings\n(latest alias, missing hashes, no review plan)", ha="center", fontsize=9, fontweight="bold", color=CRIMSON)
    ax.text(1, 0.4, f"0 findings (PASS)\ndigest={r2['computed_digest']}", ha="center", fontsize=9, fontweight="bold", color=TEAL)
    ax.set_ylim(0, r1["finding_count"] + 3.0)
    ax.set_ylabel("Reproducibility & Pilot-Pack Findings", fontsize=9.5, color=NAVY)
    ax.set_title("Gap I Reproducible Evidence Pack & Ch 18 Review Plan Gate (CP-2439, Synthetic)", fontsize=11, fontweight="bold", color=NAVY)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(HERE / "fig24-de-repro-pack.png", dpi=180)
    plt.close(fig)
    print("Generated 2 DE-026 Chapter 24 figures")


if __name__ == "__main__":
    main()
