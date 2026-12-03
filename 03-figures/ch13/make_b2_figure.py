"""Generate Backfill B2 full-color figure for Chapter 8 (DE-025)."""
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
from fieldkit import delivery_ops as dops

NAVY, TEAL, CRIMSON, AMBER = "#1B365D", "#0E7C7B", "#B91C1C", "#D97706"


def main():
    cr_bad, cr_good, raci_bad, raci_good = dops.synthetic_b2_fixtures()
    r1 = dops.evaluate_change_request(cr_bad)
    r2 = dops.evaluate_change_request(cr_good)
    m1 = dops.audit_multiparty_raci(raci_bad)
    m2 = dops.audit_multiparty_raci(raci_good)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.9))
    fig.patch.set_facecolor("white")

    # Panel A: Margin impact of unpriced scope creep vs funded CR
    labels = ["Unpriced Scope Creep\n(CR-01-v1)", "Funded Change Request\n(CR-01-v2)"]
    vals = [r1["net_margin_delta_usd"] / 1000.0, r2["net_margin_delta_usd"] / 1000.0]
    cols = [CRIMSON, TEAL]
    ax1.bar(labels, vals, width=0.45, color=cols)
    ax1.axhline(0, color=NAVY, linewidth=1.2)
    for i, v in enumerate(vals):
        ax1.text(i, v + (1.2 if v >= 0 else -2.2), f"${v:+.1f}k", ha="center", va="center", fontsize=10, fontweight="bold", color=cols[i])
    ax1.set_ylim(-30, 18)
    ax1.set_ylabel("Net Margin Impact ($ thousands, synthetic)", fontsize=9.5, color=NAVY)
    ax1.set_title("A. Mid-Engagement Scope Change Economics (140h ERP Write)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Multi-party SI RACI lint findings before vs after
    ax2.bar(["v1 Informal SI Handoff", "v2 Cross-Firm RACI + Stubs"], [m1["finding_count"], m2["finding_count"]], width=0.45, color=[CRIMSON, TEAL])
    ax2.text(0, m1["finding_count"] + 0.2, f"{m1['finding_count']} findings", ha="center", fontweight="bold", color=CRIMSON)
    ax2.text(1, 0.2, "0 findings (PASS)", ha="center", fontweight="bold", color=TEAL)
    ax2.set_ylim(0, m1["finding_count"] + 1.5)
    ax2.set_ylabel("Blocking Governance Findings", fontsize=9.5, color=NAVY)
    ax2.set_title("B. Multi-Party SI & Vendor Interface Audit (B2-0825)", fontsize=10.5, fontweight="bold", color=NAVY)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Backfill B2 (Redbridge Delivery Desk, Labeled Synthetic Seed 25): Change Control & Multi-Party Delivery",
                 fontsize=11.5, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(HERE / "fig08-de-b2-delivery.png", dpi=180)
    plt.close(fig)
    print("Generated fig08-de-b2-delivery.png")


if __name__ == "__main__":
    main()
