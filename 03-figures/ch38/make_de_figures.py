"""Generate 2 full-color Definitive Edition figures for Chapter 23 (DE-024)."""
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

from fieldkit import secworkshop as sw

NAVY = "#1B365D"
TEAL = "#0E7C7B"
AMBER = "#D97706"
CRIMSON = "#B91C1C"
MINT_BG = "#ECFDF5"
ROSE_BG = "#FEF2F2"


def fig1_q2e_progression():
    r1 = sw.map_and_audit_q2e(*sw.synthetic_q2e_fixture("pass1"))
    r2 = sw.map_and_audit_q2e(*sw.synthetic_q2e_fixture("pass2"))
    r3 = sw.map_and_audit_q2e(*sw.synthetic_q2e_fixture("pass3"))

    domains = list(r1["domain_counts"].keys())
    short = ["Identity\n& Access", "Network\n& Egress", "Data Prot.\n& Retent.", "Model &\nGuardrails", "AI Supply\n& MCP", "Incident &\nFallback"]
    p1 = [r1["domain_counts"][d]["clean"] for d in domains]
    p2 = [r2["domain_counts"][d]["clean"] for d in domains]
    p3 = [r3["domain_counts"][d]["clean"] for d in domains]
    tot = [r1["domain_counts"][d]["total"] for d in domains]

    fig, ax = plt.subplots(figsize=(12.2, 5.2))
    fig.patch.set_facecolor("white")
    x = np.arange(len(domains))
    w = 0.25
    ax.bar(x - w, p1, w, label=f"Pass 1 ({r1['clean_questions']}/41 clean)", color=AMBER)
    ax.bar(x, p2, w, label=f"Pass 2 ({r2['clean_questions']}/41 clean — drift & stale TTL)", color=CRIMSON)
    ax.bar(x + w, p3, w, label=f"Pass 3 ({r3['clean_questions']}/41 clean — signed)", color=TEAL)
    for i, t in enumerate(tot):
        ax.plot([i - 0.38, i + 0.38], [t, t], color=NAVY, linestyle="--", linewidth=1.4)
        ax.text(i + w, p3[i] + 0.18, f"{p3[i]}/{t}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=TEAL)

    ax.set_xticks(x)
    ax.set_xticklabels(short, fontsize=9)
    ax.set_ylabel("Verified Clean Questions (count)", fontsize=9.5, color=NAVY)
    ax.set_ylim(0, 9.8)
    ax.set_title("41-Question Questionnaire-to-Evidence Closure Across Passes (Horizon Clinic Drill WS-2338, Synthetic)",
                 fontsize=11.2, fontweight="bold", color=NAVY, pad=10)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.legend(loc="upper right", fontsize=8.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(HERE / "fig23-de-q2e-matrix.png", dpi=180)
    plt.close(fig)


def fig2_supplychain_workshop():
    r2 = sw.run_supplychain_drill("pass2")
    r3 = sw.run_supplychain_drill("pass3")

    rows = [
        ("Dependency Allowlist", "BLOCK: typosquat 'pypdf-fast'", "PASS: all packages allowlisted"),
        ("Artifact Format Safety", "BLOCK: pickle calls os.system", "PASS: verified safetensors blob"),
        ("MCP Tool-Def Pins", "BLOCK: lookup_referral rug-pull", "PASS: SHA-256 pins verified"),
        ("AI-BOM & Licenses", "BLOCK: CC-BY-NC-4.0 dataset", "PASS: CycloneDX 1.7 + commercial OK"),
        ("Signed Model Manifest", "BLOCK: tampered weights mismatch", "PASS: HMAC & file hashes match"),
    ]
    fig, ax = plt.subplots(figsize=(12.2, 4.4))
    fig.patch.set_facecolor("white")
    ax.axis("off")
    ax.set_title("Gap B AI Supply-Chain Security Workshop Gate: Pass 2 Failures vs Pass 3 Remediation (WS-2338, Synthetic)",
                 fontsize=11.4, fontweight="bold", color=NAVY, pad=12)
    tbl = ax.table(
        cellText=rows,
        colLabels=["Supply-Chain Control (fieldkit.supplychain)", "Pass 2 Candidate (0/5 Pass)", "Pass 3 Remediated (5/5 Pass)"],
        loc="center",
        cellLoc="left",
        colWidths=[0.26, 0.37, 0.37],
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(9.0)
    tbl.scale(1.0, 2.35)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#CBD5E1")
        if r == 0:
            cell.set_facecolor(NAVY)
            cell.set_text_props(color="white", fontweight="bold")
        elif c == 0:
            cell.set_facecolor("#EFF6FF")
            cell.set_text_props(color=NAVY, fontweight="bold")
        elif c == 1:
            cell.set_facecolor(ROSE_BG)
            cell.set_text_props(color=CRIMSON, fontweight="bold")
        else:
            cell.set_facecolor(MINT_BG)
            cell.set_text_props(color="#065F46", fontweight="bold")
    plt.tight_layout()
    fig.savefig(HERE / "fig23-de-supplychain-workshop.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    fig1_q2e_progression()
    fig2_supplychain_workshop()
    print("Generated 2 DE-024 Chapter 23 figures in", HERE)
