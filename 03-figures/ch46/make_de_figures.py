"""Generate full-color Definitive Edition figure for Chapter 28 (DE-031)."""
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
from fieldkit import practice_scale as psc

NAVY, TEAL, CRIMSON, AMBER = "#1B365D", "#0E7C7B", "#B91C1C", "#D97706"


def main():
    pricing, assets, dx1, dx2 = psc.synthetic_ch28_fixtures()
    pevals = [psc.evaluate_pricing_model(p) for p in pricing]
    d1, d2 = psc.audit_internal_dx(dx1), psc.audit_internal_dx(dx2)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))
    fig.patch.set_facecolor("white")

    # Panel A: Pricing & Channel Gross Margin (Base vs Outcome-Variance Stress)
    labels = ["Seat+Impl\n(Direct)", "Usage+Plat\n(Mkt 3%)", "Hybrid+Cap\n(Mkt 3%)", "Pure Outcome\n(SI 18%)"]
    x = np.arange(len(labels))
    w = 0.34
    base_m = [e["base_gross_margin_pct"] for e in pevals]
    stress_m = [e["stress_gross_margin_pct"] for e in pevals]
    ax1.bar(x - w / 2, base_m, w, label="Base Gross Margin (%)", color=NAVY, alpha=0.90)
    ax1.bar(x + w / 2, stress_m, w, label="Downside Stress Margin (%)", color=AMBER, alpha=0.90)
    ax1.axhline(50.0, color=CRIMSON, linestyle="--", linewidth=1.2, label="Healthy Practice Floor (50%)")
    for i in range(len(labels)):
        ax1.text(i - w / 2, base_m[i] + 1.5, f"{base_m[i]:.1f}%", ha="center", fontsize=8.0, fontweight="bold", color=NAVY)
        ax1.text(i + w / 2, stress_m[i] + 1.5, f"{stress_m[i]:.1f}%", ha="center", fontsize=8.0, fontweight="bold", color=AMBER)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.5)
    ax1.set_ylim(0, 82)
    ax1.set_ylabel("Year-1 Gross Margin (%)", fontsize=9.5, color=NAVY)
    ax1.set_title("A. Pricing & Channel Splits Under Downside Variance", fontsize=10.2, fontweight="bold", color=NAVY)
    ax1.legend(loc="upper right", fontsize=8.0)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Internal FDE Developer Experience (DX) Bootstrap & Feedback Triage
    cats = ["Sandbox\nBootstrap (h)", "Eval Harness\nSetup (h)", "Connector\nScaffold (h)", "Product Triage\nSLA (days)"]
    x2 = np.arange(len(cats))
    v1_vals = [dx1.hours_to_first_sandbox, dx1.hours_to_eval_harness, dx1.connector_scaffold_hours, dx1.field_to_product_triage_days]
    v2_vals = [dx2.hours_to_first_sandbox, dx2.hours_to_eval_harness, dx2.connector_scaffold_hours, dx2.field_to_product_triage_days]
    ax2.bar(x2 - w / 2, v1_vals, w, label=f"v1 Ad-Hoc ({d1['total_setup_hours']:.0f}h setup)", color=CRIMSON, alpha=0.86)
    ax2.bar(x2 + w / 2, v2_vals, w, label=f"v2 Golden IDP ({d2['total_setup_hours']:.0f}h setup)", color=TEAL, alpha=0.90)
    for i in range(len(cats)):
        ax2.text(i - w / 2, v1_vals[i] + 0.9, f"{v1_vals[i]:.1f}", ha="center", fontsize=8.1, fontweight="bold", color=CRIMSON)
        ax2.text(i + w / 2, v2_vals[i] + 0.9, f"{v2_vals[i]:.1f}", ha="center", fontsize=8.1, fontweight="bold", color=TEAL)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cats, fontsize=8.5)
    ax2.set_ylim(0, 40)
    ax2.set_ylabel("Hours (Setup) / Days (Product Triage)", fontsize=9.5, color=NAVY)
    ax2.set_title("B. Golden FDE Tooling Cuts Setup 5.4x & Triage 4.8x", fontsize=10.2, fontweight="bold", color=NAVY)
    ax2.legend(loc="upper left", fontsize=8.0)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Gap K Commercial Pricing, Channels & Internal FDE DX (Ironwood Scaling Desk IS-2846, Synthetic Seed 28)",
                 fontsize=10.8, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(HERE / "fig28-de-pricing-platform.png", dpi=180)
    plt.close(fig)
    print("Generated fig28-de-pricing-platform.png")


if __name__ == "__main__":
    main()
