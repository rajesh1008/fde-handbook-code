"""Generate full-color Definitive Edition figure for Chapter 26 (DE-028)."""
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
from fieldkit import causal_value as cv

NAVY, TEAL, CRIMSON, AMBER = "#1B365D", "#0E7C7B", "#B91C1C", "#D97706"


def main():
    (tp, tpo, cp, cpo, pt_t, pt_c), v1, v2, models = cv.synthetic_ch26_fixtures()
    did = cv.difference_in_differences(tp, tpo, cp, cpo, pt_t, pt_c, cluster_deff=2.1)
    evals = [cv.evaluate_two_year_model(m) for m in models]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    fig.patch.set_facecolor("white")

    # Panel A: Naive Pre/Post vs DiD Causal Lift vs Conservative CFO Bound
    cats = ["Naive\nPre/Post", "Control\nSecular Drift", "DiD Causal\nPoint Est.", "Conservative\nCFO Bound"]
    vals = [did.naive_pre_post, round(did.naive_pre_post - did.did_estimate, 2), did.did_estimate, did.conservative_cfo_bound]
    cols = [CRIMSON, AMBER, TEAL, NAVY]
    bars = ax1.bar(cats, vals, width=0.52, color=cols, alpha=0.9)
    # 95% CI whisker on DiD point estimate
    ax1.errorbar([2], [did.did_estimate], yerr=[[did.did_estimate - did.ci95_low], [did.ci95_high - did.did_estimate]],
                 fmt="none", ecolor=NAVY, elinewidth=1.8, capsize=6)
    for i, v in enumerate(vals):
        yoff = (did.ci95_high + 0.5) if i == 2 else (v + 0.45)
        ax1.text(i, yoff, f"+{v:.2f}m", ha="center", fontsize=8.6, fontweight="bold", color=cols[i])
    ax1.set_ylim(0, 15.2)
    ax1.set_ylabel("Cycle-Time Reduction (minutes / case)", fontsize=9.5, color=NAVY)
    ax1.set_title(f"A. Naive Pre/Post Inflates Lift by +{did.overstatement_pct:.1f}%", fontsize=10.3, fontweight="bold", color=NAVY)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: 2-Year Operating Model Loaded Cost vs Net Realized Causal Value ($M)
    names = [e["model"].replace(" ", "\n") for e in evals]
    x = np.arange(len(names))
    w = 0.34
    costs = [e["total_cost_2y_usd"] / 1e6 for e in evals]
    nets = [e["net_realized_value_2y_usd"] / 1e6 for e in evals]
    ax2.bar(x - w / 2, costs, w, label="2-Yr Loaded Cost ($M)", color=CRIMSON, alpha=0.85)
    ax2.bar(x + w / 2, nets, w, label="2-Yr Net Causal Value ($M)", color=TEAL, alpha=0.90)
    for i, e in enumerate(evals):
        ax2.text(i - w / 2, costs[i] + 0.08, f"${costs[i]:.2f}M", ha="center", fontsize=8.3, fontweight="bold", color=CRIMSON)
        ax2.text(i + w / 2, nets[i] + 0.08, f"${nets[i]:.2f}M\n(Cap {e['capability_retention_index']:.2f})",
                 ha="center", fontsize=8.0, fontweight="bold", color=TEAL)
    ax2.set_xticks(x)
    ax2.set_xticklabels(names, fontsize=8.8)
    ax2.set_ylim(0, 3.0)
    ax2.set_ylabel("24-Month USD ($ Millions)", fontsize=9.5, color=NAVY)
    ax2.set_title("B. 2-Year Loaded Cost vs Net Realized Value & Capability", fontsize=10.3, fontweight="bold", color=NAVY)
    ax2.legend(loc="upper right", fontsize=8.2)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Gap G Causal Value & Gap K Operating Models (Meridian Value & Exit Desk MV-2641, Labeled Synthetic Seed 26)",
                 fontsize=11.0, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(HERE / "fig26-de-causal-exit.png", dpi=180)
    plt.close(fig)
    print("Generated fig26-de-causal-exit.png")


if __name__ == "__main__":
    main()
