"""Generate full-color Backfill B3 figures for Ch 15 (multilingual parity) and Ch 17 (inference energy)."""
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
from fieldkit import b3_ops as b3

NAVY, TEAL, CRIMSON, AMBER = "#1B365D", "#0E7C7B", "#B91C1C", "#D97706"


def main():
    _, _, _, _, loc_v1, loc_v2, energy_profiles = b3.synthetic_b3_fixtures()

    # Figure 15.28: Multilingual Evaluation — Weighted Average Masks Non-Latin Failures
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.9))
    fig.patch.set_facecolor("white")
    locs = [r.locale for r in loc_v1]
    x = np.arange(len(locs))
    w = 0.35
    a1 = [r.accuracy * 100 for r in loc_v1]
    a2 = [r.accuracy * 100 for r in loc_v2]
    ax1.bar(x - w / 2, a1, w, label="v1 English-Tuned (FAIL gate)", color=CRIMSON, alpha=0.86)
    ax1.bar(x + w / 2, a2, w, label="v2 Localized + Glossaries (PASS)", color=TEAL, alpha=0.90)
    ax1.axhline(86.0, color=NAVY, linestyle="--", linewidth=1.2, label="Per-Locale Floor (86%)")
    for i in range(len(locs)):
        ax1.text(i - w / 2, a1[i] + 1.1, f"{a1[i]:.0f}%", ha="center", fontsize=8.2, fontweight="bold", color=CRIMSON)
        ax1.text(i + w / 2, a2[i] + 1.1, f"{a2[i]:.0f}%", ha="center", fontsize=8.2, fontweight="bold", color=TEAL)
    ax1.set_xticks(x)
    ax1.set_xticklabels(locs, fontsize=9.0)
    ax1.set_ylim(60, 104)
    ax1.set_ylabel("Expert-Verified Accuracy (%)", fontsize=9.5, color=NAVY)
    ax1.set_title("A. Weighted Avg (89.5%) Hides ja-JP & ar-AE Failure", fontsize=10.2, fontweight="bold", color=NAVY)
    ax1.legend(loc="lower left", fontsize=8.0)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Tokenization Inflation & p95 Latency
    l1 = [r.p95_latency_ms for r in loc_v1]
    l2 = [r.p95_latency_ms for r in loc_v2]
    ax2.bar(x - w / 2, l1, w, label="v1 Unoptimized Tokenizer", color=AMBER, alpha=0.88)
    ax2.bar(x + w / 2, l2, w, label="v2 Localized Routing", color=NAVY, alpha=0.88)
    ax2.axhline(2400, color=CRIMSON, linestyle="--", linewidth=1.2, label="p95 SLO Ceiling (2,400 ms)")
    for i in range(len(locs)):
        ax2.text(i - w / 2, l1[i] + 70, f"{l1[i]}", ha="center", fontsize=7.8, fontweight="bold", color=AMBER)
        ax2.text(i + w / 2, l2[i] + 70, f"{l2[i]}", ha="center", fontsize=7.8, fontweight="bold", color=NAVY)
    ax2.set_xticks(x)
    ax2.set_xticklabels(locs, fontsize=9.0)
    ax2.set_ylim(0, 3600)
    ax2.set_ylabel("p95 End-to-End Latency (ms)", fontsize=9.5, color=NAVY)
    ax2.set_title("B. Script Tokenization Inflation Drives Latency Breach", fontsize=10.2, fontweight="bold", color=NAVY)
    ax2.legend(loc="upper left", fontsize=8.0)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Backfill B3 Multilingual Parity & Latency Gate (Cinderbridge Ops Desk B3-1529, Labeled Synthetic Seed 29)",
                 fontsize=10.8, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out15 = REPO / "03-figures" / "ch26" / "fig15-de-b3-multilingual.png"
    out15.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out15, dpi=180)
    plt.close(fig)

    # Figure 17.14: Inference Energy & Carbon Footprint across Serving Configs
    evals = [b3.compute_inference_energy(p) for p in energy_profiles]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.8))
    fig.patch.set_facecolor("white")
    cfgs = [e["config"].replace(" ", "\n") for e in evals]
    cols = [CRIMSON, AMBER, TEAL]
    kwhs = [e["kwh_per_1k_decisions"] for e in evals]
    co2s = [e["annual_kg_co2e"] for e in evals]
    ax1.bar(cfgs, kwhs, width=0.48, color=cols, alpha=0.9)
    for i, v in enumerate(kwhs):
        ax1.text(i, v + 0.3, f"{v:.2f} kWh", ha="center", fontsize=8.6, fontweight="bold", color=cols[i])
    ax1.set_ylim(0, 10.2)
    ax1.set_ylabel("Facility Energy (kWh / 1,000 decisions)", fontsize=9.5, color=NAVY)
    ax1.set_title("A. Quantization & Batching Cut Energy 12.7x", fontsize=10.3, fontweight="bold", color=NAVY)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    ax2.bar(cfgs, co2s, width=0.48, color=cols, alpha=0.9)
    for i, v in enumerate(co2s):
        ax2.text(i, v + 22, f"{v:.1f} kg", ha="center", fontsize=8.6, fontweight="bold", color=cols[i])
    ax2.set_ylim(0, 680)
    ax2.set_ylabel("Annual Carbon (kg CO2e @ 180k decisions/yr)", fontsize=9.5, color=NAVY)
    ax2.set_title("B. Grid Carbon Intensity Cuts Emissions Further 4.1x", fontsize=10.3, fontweight="bold", color=NAVY)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Backfill B3 Inference Energy & Carbon Telemetry (Cinderbridge Ops Desk B3-1529, Labeled Synthetic Seed 29)",
                 fontsize=10.8, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    out17 = REPO / "03-figures" / "ch30" / "fig17-de-b3-energy.png"
    out17.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out17, dpi=180)
    plt.close(fig)
    print("Generated fig15-de-b3-multilingual.png and fig17-de-b3-energy.png")


if __name__ == "__main__":
    main()
