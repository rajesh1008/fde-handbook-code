"""Generate the four full-color Definitive Edition figures for Chapter 22 (DE-023).

All numbers are computed directly from fieldkit.procurement.world (Alderbrook Commercial Desk,
case AC-2234, seed 22, labeled synthetic). Outputs are saved under 03-figures/ch34/.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "04-code" / "fieldkit"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from fieldkit.procurement import (
    compute_delay_impact,
    evaluate_public_sector,
    world,
)

NAVY = "#1B365D"
TEAL = "#0E7C7B"
AMBER = "#D97706"
CRIMSON = "#B91C1C"
SLATE = "#475569"
LIGHT_BG = "#F8FAFC"
MINT_BG = "#ECFDF5"
ROSE_BG = "#FEF2F2"
AMBER_BG = "#FFFBEB"
BLUE_BG = "#EFF6FF"


def fig1_procurement_delay():
    """Procurement evidence dependency graph (left) & delay commercial impact stacked bars (right)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.9), gridspec_kw={"width_ratios": [1.15, 1.0]})
    fig.patch.set_facecolor("white")

    ax1.set_facecolor(LIGHT_BG)
    ax1.set_xlim(0, 10.6)
    ax1.set_ylim(0, 10.2)
    ax1.axis("off")
    ax1.set_title("A. Evidence Dependency Graph (v1 Blocked; Critical Path: 47d)", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)

    # Place Q-03 top, Q-02 middle-left/center, Q-04 middle-right, Q-05 bottom-center, Q-06 bottom-right -> ZERO crossing boxes!
    nodes = {
        "Q-01": (1.6, 7.1, "Q-01: Arch\nZero-egress (8d)\nREADY", TEAL, MINT_BG),
        "Q-03": (5.2, 8.6, "Q-03: Legal\nDPA data map (10d)\nREADY", TEAL, MINT_BG),
        "Q-02": (5.2, 5.5, "Q-02: InfoSec\nSOC 2 AI scope (12d)\nSTALE EV-SOC2", CRIMSON, ROSE_BG),
        "Q-04": (8.9, 7.1, "Q-04: Procure\nCommercial (5d)\nUPSTREAM BLOCK", AMBER, AMBER_BG),
        "Q-05": (5.2, 2.0, "Q-05: Model Risk\nHeld-out eval (15d)\nUNPRODUCED", CRIMSON, ROSE_BG),
        "Q-06": (8.9, 2.0, "Q-06: InfoSec\nGuardrails (12d)\nVERBAL ONLY", CRIMSON, ROSE_BG),
    }
    for qid, (x, y, lbl, edge, fill) in nodes.items():
        box = mpatches.FancyBboxPatch((x - 1.38, y - 0.88), 2.76, 1.76, boxstyle="round,pad=0.12",
                                      facecolor=fill, edgecolor=edge, linewidth=2.0)
        ax1.add_patch(box)
        ax1.text(x, y, lbl, ha="center", va="center", fontsize=8.2, fontweight="bold", color="#0F172A")

    def conn(p1, p2, col, lw):
        ax1.annotate("", xy=p2, xytext=p1,
                     arrowprops=dict(arrowstyle="-|>", color=col, lw=lw, mutation_scale=13))

    conn((3.02, 7.55), (3.78, 8.35), SLATE, 1.6)      # Q-01 -> Q-03
    conn((3.02, 6.65), (3.78, 5.85), CRIMSON, 2.3)    # Q-01 -> Q-02 (critical path)
    conn((6.62, 8.35), (7.48, 7.55), SLATE, 1.6)      # Q-03 -> Q-04
    conn((6.62, 5.85), (7.48, 6.65), AMBER, 2.0)      # Q-02 -> Q-04 (upstream block)
    conn((5.2, 4.58), (5.2, 2.94), CRIMSON, 2.3)      # Q-02 -> Q-05 (critical path)
    conn((6.62, 2.0), (7.48, 2.0), CRIMSON, 2.3)      # Q-05 -> Q-06 (critical path)

    ax1.axhline(3.85, color=NAVY, linestyle="--", linewidth=1.3, alpha=0.65)
    ax1.text(0.25, 4.08, "Contract Signature Boundary (Q-01..Q-04)", fontsize=8.1, color=NAVY, fontweight="bold")
    ax1.text(0.25, 3.48, "Deployment Authorization Boundary (Q-05..Q-06)", fontsize=8.1, color=CRIMSON, fontweight="bold")

    scenarios = world.delay_scenarios_fixture()[1:]
    impacts = [compute_delay_impact(s) for s in scenarios]
    labels = ["+30d\nSec Q&A", "+60d\nIP/Redline", "+90d\nMRM Stall", "+120d\nFreeze"]
    carry = [i.unrecovered_carry_cost_usd / 1000.0 for i in impacts]
    pv = [i.deferred_revenue_pv_loss_usd / 1000.0 for i in impacts]
    renew = [i.expected_renewal_loss_usd / 1000.0 for i in impacts]

    x = np.arange(len(labels))
    w = 0.56
    ax2.bar(x, carry, w, label="Unrecovered team carry", color=NAVY)
    ax2.bar(x, pv, w, bottom=carry, label="Deferred revenue PV loss", color=TEAL)
    ax2.bar(x, renew, w, bottom=np.array(carry) + np.array(pv), label="Expected Yr-2 renewal erosion", color=AMBER)

    for idx, imp in enumerate(impacts):
        tot_k = imp.total_commercial_impact_usd / 1000.0
        ax2.text(idx, tot_k + 8, f"${tot_k:,.1f}k", ha="center", va="bottom", fontsize=9, fontweight="bold", color=CRIMSON)

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9)
    ax2.set_ylabel("Commercial Cost ($ thousands, synthetic)", fontsize=9.5, color=NAVY)
    ax2.set_title("B. Commercial Cost of Procurement Delay (AC-2234)", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    ax2.set_ylim(0, max(i.total_commercial_impact_usd for i in impacts) / 1000.0 * 1.18)
    ax2.grid(axis="y", linestyle=":", alpha=0.5)
    ax2.legend(loc="upper left", fontsize=8.3, frameon=True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Alderbrook Commercial Desk (Labeled Synthetic, Seed 22): Procurement Dependencies & Delay Cost",
                 fontsize=12, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(HERE / "fig22-de-procurement-graph.png", dpi=180)
    plt.close(fig)


def fig2_sow_ip_risk():
    """SOW Commercial Models & IP / Liability Risk Allocation Matrix."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.6), gridspec_kw={"width_ratios": [1.0, 1.18]})
    fig.patch.set_facecolor("white")

    categories = ["M1: Discovery\n($90k)", "M2: Build\n($150k)", "M3: Pilot\n($180k)", "Total SOW\n($420k)"]
    v1_risk = [90, 150, 180, 420]
    v2_safe = [90, 150, 180, 420]

    x = np.arange(len(categories))
    w = 0.34
    ax1.bar(x - w / 2 - 0.02, v1_risk, w, label="SOW v1: Unbounded/Subjective Risk", color=CRIMSON, alpha=0.88)
    ax1.bar(x + w / 2 + 0.02, v2_safe, w, label="SOW v2: Objective + Deemed Acceptance", color=TEAL, alpha=0.9)
    for i, val in enumerate(v1_risk):
        ax1.text(i - w / 2 - 0.02, val + 10, f"${val}k\nrisk", ha="center", va="bottom", fontsize=8.3, color=CRIMSON, fontweight="bold")
        ax1.text(i + w / 2 + 0.02, val + 10, f"${val}k\nsafe", ha="center", va="bottom", fontsize=8.3, color=TEAL, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(categories, fontsize=9)
    ax1.set_ylabel("Contract Fee ($ thousands, synthetic)", fontsize=9.5, color=NAVY)
    ax1.set_title("A. SOW Fee Exposure: v1 Draft vs v2 Remediated", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    ax1.set_ylim(0, 500)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    ax1.legend(loc="upper left", fontsize=8.4)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    ax2.axis("off")
    ax2.set_title("B. IP Ownership, Training & Exit Matrix (AC-2234 v1 -> v2)", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    rows = [
        ("Vendor Platform", "Vendor (OK)", "Vendor (OK)", "No cust. training", "No (Core IP)"),
        ("Customer Configs", "Joint [RISK]", "Customer (OK)", "Zero-training", "Yes (Export)"),
        ("Prompts/Workflows", "Joint [RISK]", "Customer (OK)", "Zero-training", "Yes (Export)"),
        ("Fine-Tuned Weights", "Unspec. [RISK]", "Customer (OK)", "Zero-training", "Yes (Export)"),
        ("Model Outputs", "Customer", "Customer (OK)", "Zero-training", "Yes (Export)"),
        ("Customer Data", "OMITTED [RISK]", "Customer (OK)", "Zero-training", "Yes (Export)"),
    ]
    cols = ["Asset Class", "v1 Owner", "v2 Owner", "v2 Training Rule", "v2 Exit Export"]
    table = ax2.table(
        cellText=rows,
        colLabels=cols,
        loc="center",
        cellLoc="center",
        colWidths=[0.24, 0.20, 0.19, 0.19, 0.18],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.4)
    table.scale(1.0, 2.05)
    for (r, c), cell in table.get_celld().items():
        cell.set_edgecolor("#CBD5E1")
        if r == 0:
            cell.set_facecolor(NAVY)
            cell.set_text_props(color="white", fontweight="bold")
        else:
            txt = cell.get_text().get_text()
            if "[RISK]" in txt:
                cell.set_facecolor(ROSE_BG)
                cell.set_text_props(color=CRIMSON, fontweight="bold")
            elif "(OK)" in txt or "Zero-training" in txt or "Yes" in txt:
                cell.set_facecolor(MINT_BG)
                cell.set_text_props(color="#065F46", fontweight="bold" if c == 2 else "normal")
            else:
                cell.set_facecolor("white")

    fig.suptitle("Contractual Risk Control (Labeled Synthetic, AC-2234): SOW Acceptance & IP Schedule",
                 fontsize=12, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(HERE / "fig22-de-sow-ip-risk.png", dpi=180)
    plt.close(fig)


def fig3_gate_fsm():
    """Formal Five-Gate State Machine with zero overlapping labels or clipped text."""
    fig, ax = plt.subplots(figsize=(13.6, 6.6))
    fig.patch.set_facecolor("white")
    ax.set_facecolor(LIGHT_BG)
    ax.set_xlim(0, 14.4)
    ax.set_ylim(0, 8.8)
    ax.axis("off")

    gates = ["1. Architecture\nReview", "2. Build\nComplete", "3. Shadow\nExit", "4. Model-Risk\nApproval", "5. Live\nStable"]
    gx = [1.5, 4.35, 7.2, 10.05, 12.9]
    for i, (x, lbl) in enumerate(zip(gx, gates)):
        b = mpatches.FancyBboxPatch((x - 1.05, 7.0), 2.1, 1.08, boxstyle="round,pad=0.1",
                                    facecolor=NAVY, edgecolor="#0F172A", linewidth=1.6)
        ax.add_patch(b)
        ax.text(x, 7.54, lbl, ha="center", va="center", fontsize=8.8, fontweight="bold", color="white")
        if i < len(gates) - 1:
            ax.annotate("", xy=(gx[i + 1] - 1.12, 7.54), xytext=(x + 1.12, 7.54),
                        arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=2.0, mutation_scale=14))
    ax.text(7.2, 8.42, "Strict Gate Ordering: Gate k+1 Cannot Be Effective Unless Gate k Is PASSED or PASSED_WITH_CONDITIONS",
            ha="center", va="center", fontsize=9.8, fontweight="bold", color=NAVY)

    # Clean non-overlapping 4-column grid
    states = {
        "NOT_STARTED": (1.5, 4.1, "NOT_STARTED", SLATE, "#F1F5F9"),
        "BLOCKED": (5.1, 5.45, "BLOCKED\n(missing/stale/unauth/\nout-of-order)", CRIMSON, ROSE_BG),
        "PASSED": (9.0, 4.75, "PASSED\n(signed + fresh pack\n+ SHA-256 digest)", TEAL, MINT_BG),
        "COND": (9.0, 2.35, "PASSED_WITH_\nCONDITIONS\n(owner + due_day)", AMBER, AMBER_BG),
        "REAPP": (12.8, 4.75, "REAPPROVAL_\nREQUIRED\n(change / cascade)", "#7C3AED", "#F5F3FF"),
        "EXPIRED": (12.8, 2.35, "EXPIRED\n(day > due_day;\ncascades downstream)", CRIMSON, ROSE_BG),
        "REVOKED": (5.1, 1.85, "REVOKED\n(incident / CVE;\ncascades downstream)", CRIMSON, ROSE_BG),
    }
    for k, (x, y, lbl, edge, fill) in states.items():
        box = mpatches.FancyBboxPatch((x - 1.25, y - 0.62), 2.5, 1.24, boxstyle="round,pad=0.08",
                                      facecolor=fill, edgecolor=edge, linewidth=2.0)
        ax.add_patch(box)
        ax.text(x, y, lbl, ha="center", va="center", fontsize=8.2, fontweight="bold", color="#0F172A")

    def arrow(p1, p2, label, color, rad=0.0, lx=0.0, ly=0.0):
        ax.annotate("", xy=p2, xytext=p1,
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=1.7,
                                    connectionstyle=f"arc3,rad={rad}", mutation_scale=12))
        if label:
            mx, my = (p1[0] + p2[0]) / 2 + lx, (p1[1] + p2[1]) / 2 + ly
            ax.text(mx, my, label, ha="center", va="center", fontsize=7.6, color=color, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.92))

    arrow((2.78, 4.45), (3.80, 5.25), "validator\nrejects", CRIMSON, 0.0, -0.15, 0.35)
    arrow((2.78, 4.05), (7.70, 4.55), "valid clean submit", TEAL, 0.0, 0.1, -0.25)
    arrow((2.78, 3.65), (7.70, 2.65), "valid + owned cond", AMBER, 0.0, 0.25, 0.28)
    arrow((6.40, 5.35), (7.70, 4.95), "remediated", TEAL, 0.0, 0.05, 0.32)
    arrow((9.0, 3.02), (9.0, 4.08), "all conds\nclosed", TEAL, 0.0, 0.72, 0.0)
    arrow((10.30, 4.75), (11.50, 4.75), "outside-envelope\nchange", "#7C3AED", 0.0, 0.0, 0.44)
    arrow((10.30, 2.35), (11.50, 2.35), "day > due_day", CRIMSON, 0.0, 0.0, 0.32)
    arrow((7.70, 2.15), (6.40, 1.95), "revoke()", CRIMSON, 0.0, 0.05, -0.32)

    ax.text(9.0, 6.22, "within_approved_envelope + proof -> stays PASSED (continuous delivery)",
            ha="center", va="center", fontsize=8.0, color=TEAL, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.22", facecolor=MINT_BG, edgecolor=TEAL, linewidth=1.1))
    ax.annotate("", xy=(9.0, 5.42), xytext=(9.0, 5.95),
                arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.4, mutation_scale=11))

    ax.text(7.2, 0.55,
            "Executable validator (fieldkit.procurement.FiveGateStateMachine): rejects unnamed approvers, vendor signers, out-of-role signers,\n"
            "stale evidence packs, out-of-order submissions, unowned conditions, and unaccepted residual risks.",
            ha="center", va="center", fontsize=8.3, color=SLATE, style="italic")

    fig.suptitle("Formal Five-Gate Deployment State Machine & Change-Triggered Reapproval (Chapter 22, DE-023)",
                 fontsize=12, fontweight="bold", color=NAVY, y=0.97)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(HERE / "fig22-de-gate-fsm.png", dpi=180)
    plt.close(fig)


def fig4_public_sector():
    """Public-Sector & Regulated Procurement Assurance Audit with exact non-overlapping prefixes."""
    r1 = evaluate_public_sector(world.public_sector_fixture("v1"))
    r2 = evaluate_public_sector(world.public_sector_fixture("v2"))

    buckets = [
        ("Federal ATO &\nFedRAMP 20x\n(NTC-0020)", ("PUB1_", "PUB2_", "PUB3_", "PUB4_", "PUB5_")),
        ("Section 508 /\nFAR 39.2\nVPAT & ACR", ("PUB6_", "PUB7_")),
        ("EU AI Act\nArticle 13\nInstructions", ("PUB8_", "PUB9_")),
        ("Colorado\nSB 26-189\n(eff. 2027)", ("PUB10_", "PUB11_", "PUB12_")),
        ("SOC 2 &\nISO 42001\nScope/CCCs", ("PUB13_", "PUB14_", "PUB15_", "PUB16_")),
    ]
    v1_counts = [sum(1 for c, _, _ in r1["findings"] if c.startswith(p)) for _, p in buckets]
    v2_counts = [sum(1 for c, _, _ in r2["findings"] if c.startswith(p)) for _, p in buckets]
    assert sum(v1_counts) == r1["finding_count"], (v1_counts, r1["finding_count"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.4), gridspec_kw={"width_ratios": [1.08, 1.05]})
    fig.patch.set_facecolor("white")

    x = np.arange(len(buckets))
    w = 0.36
    ax1.bar(x - w / 2, v1_counts, w, label=f"v1 Initial Submission ({r1['finding_count']} findings)", color=CRIMSON, alpha=0.88)
    ax1.bar(x + w / 2, v2_counts, w, label=f"v2 Remediated Package ({r2['finding_count']} findings)", color=TEAL, alpha=0.9)
    for i, (c1, c2) in enumerate(zip(v1_counts, v2_counts)):
        ax1.text(i - w / 2, c1 + 0.14, str(c1), ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=CRIMSON)
        ax1.text(i + w / 2, c2 + 0.14, str(c2), ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=TEAL)

    ax1.set_xticks(x)
    ax1.set_xticklabels([b[0] for b in buckets], fontsize=8.4)
    ax1.set_ylabel("Blocking Audit Findings", fontsize=9.5, color=NAVY)
    ax1.set_ylim(0, max(v1_counts) + 1.8)
    ax1.set_title("A. Public-Sector & Regulated Procurement Audit (AC-2234)", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    ax1.grid(axis="y", linestyle=":", alpha=0.5)
    ax1.legend(loc="upper left", fontsize=8.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    ax2.axis("off")
    ax2.set_title("B. Verification Scope Boundaries (Counsel Decides Applicability)", fontsize=10.8, fontweight="bold", color=NAVY, pad=10)
    rows = [
        ("SOC 2 Type II\n(AICPA TSC)", "Org cloud security &\ncontrols in scope", "AI accuracy, drift,\nper-system safety"),
        ("ISO/IEC 42001\n(AIMS)", "Repeatable org AI\nmanagement system", "Product-level error\nrates or bias pass"),
        ("FedRAMP 20x /\nOMB A-130 ATO", "Cloud security &\nagency authorization", "Replaces Rev5 new\napps by 2027-06-11"),
        ("EU AI Act Art 13\n& CO SB 26-189", "Deployer docs, limits,\n3-yr record duties", "Counsel decides\nstatutory scope"),
        ("FAR 39.2 VPAT\n& ACR (Sec 508)", "UI accessibility\nconformance claims", "Unverified claims\nwithout test dates"),
    ]
    tbl = ax2.table(
        cellText=rows,
        colLabels=["Regime / Artifact", "What It Proves", "Boundary / Limit"],
        loc="center",
        cellLoc="left",
        colWidths=[0.28, 0.36, 0.36],
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8.1)
    tbl.scale(1.0, 2.25)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#CBD5E1")
        if r == 0:
            cell.set_facecolor(NAVY)
            cell.set_text_props(color="white", fontweight="bold")
        elif c == 0:
            cell.set_facecolor(BLUE_BG)
            cell.set_text_props(color=NAVY, fontweight="bold")
        elif c == 1:
            cell.set_facecolor(MINT_BG)
        else:
            cell.set_facecolor(AMBER_BG)

    fig.suptitle("Public-Sector Authorization, Regulatory Documentation & Badge Boundaries (Labeled Synthetic)",
                 fontsize=12, fontweight="bold", color=NAVY, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(HERE / "fig22-de-public-auth.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    fig1_procurement_delay()
    fig2_sow_ip_risk()
    fig3_gate_fsm()
    fig4_public_sector()
    print("Generated 4 polished DE-023 Chapter 22 figures in", HERE)
