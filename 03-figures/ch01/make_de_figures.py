"""Definitive Edition figures for new Chapter 1 (need diagnostic, sensitivity, agentic deployment stack).
Data come from 04-code/ch01/need_diagnostic.py (illustrative and synthetic cases). Run from repo root."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch01"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from fieldkit.need import diagnose, sensitivity, K_FDE, K_SELF_SERVE, O_OUTCOME
import need_diagnostic as nd
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "03-figures" / "ch01"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A"
VC = {"FDE ENGAGEMENT": TEAL, "TIME-BOXED PROBE": AMBER, "INTEGRATION PROJECT": PURPLE, "SELF-SERVE": GREEN, "NOT READY": CORAL, "LIGHT TOUCH": GREY}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})

# Figure A: K vs O, bubble = P(N>0)
cases = nd.load_cases(); fig, ax = plt.subplots(figsize=(8.2, 6.4), dpi=200)
ax.fill_between([K_FDE, 1.0], O_OUTCOME, 1.12, color="#EAF4F4", zorder=0)
ax.axvline(K_FDE, color=GREY, ls="--", lw=1); ax.axvline(K_SELF_SERVE, color=GREY, ls=":", lw=1); ax.axhline(O_OUTCOME, color=GREY, ls="--", lw=1)
POS = {"Harbourline Bank": (0.66, 1.075), "Greystone Health": (0.55, 0.90), "Caldwell Mutual": (0.80, 0.76), "Pennant Logistics": (0.40, 0.80),
       "Meridian Retail": (0.72, 0.38), "Tidewater Couriers": (0.22, 0.62), "Kestrel Manufacturing": (0.52, 0.22), "Ashby Dental Group": (0.08, 0.42)}
NICE = {"FDE ENGAGEMENT": "FDE engagement", "TIME-BOXED PROBE": "time-boxed probe", "INTEGRATION PROJECT": "integration project", "SELF-SERVE": "self-serve", "NOT READY": "not ready", "LIGHT TOUCH": "light touch"}
for c in cases:
    d = diagnose(c); size = 120 + 900 * d.p_positive
    ax.scatter(d.K, d.O, s=size, color=VC[d.verdict], alpha=0.85, edgecolor="white", lw=1.5, zorder=3)
    ax.annotate(f"{c.name}: {NICE[d.verdict]}\nP(N>0) = {d.p_positive:.2f}", (d.K, d.O), POS[c.name], fontsize=8.5, color=NAVY,
                arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
ax.text(0.99, 0.455, "FDE territory: complex deployment,\nbuyer pays for an outcome", ha="right", va="bottom", fontsize=9, color=TEAL, transform=ax.transAxes)
ax.set_xlim(0, 1.0); ax.set_ylim(0, 1.12); ax.set_xlabel("Complexity index K (six weighted dimensions)", color=NAVY)
ax.set_ylabel("Outcome orientation O (what the buyer pays for)", color=NAVY)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_title("Eight cases through the need diagnostic", color=NAVY, fontsize=13, loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(OUT / "fig01-de-need-map.png"); plt.close(fig)

# Figure B: Tidewater sensitivity
c = next(x for x in cases if x.name.startswith("Tidewater"))
fs = (0.5, 0.625, 0.75, 0.875, 1.0, 1.125, 1.25, 1.375, 1.5)
v = sensitivity(c, "annual_value", fs, draws=8000); h = sensitivity(c, "fde_hours", fs, draws=8000)
fig, ax = plt.subplots(figsize=(8.2, 5.2), dpi=200)
ax.plot([f for f, _ in v], [p for _, p in v], "-o", color=TEAL, lw=2.5, label="scale the customer's annual benefit V")
ax.plot([f for f, _ in h], [p for _, p in h], "-s", color=CORAL, lw=2.5, label="scale the FDE hours h")
ax.axhline(0.70, color=AMBER, ls="--", lw=1.5); ax.text(1.5, 0.72, "go threshold 0.70", ha="right", color=AMBER, fontsize=9)
ax.axvline(1.0, color=GREY, ls=":", lw=1)
ax.set_xlabel("Multiplier applied to the input's low, likely and high values", color=NAVY); ax.set_ylabel("P(N > 0)", color=NAVY)
ax.set_ylim(0, 1.02); ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.set_title("Tidewater Couriers: one input moves the verdict", color=NAVY, fontsize=13, loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(OUT / "fig01-de-tidewater-sensitivity.png"); plt.close(fig)

# Figure C: agentic deployment stack
layers = [("Customer workflow, decision authority and adoption", "Ch 4, 5, 18", "#FCECE9", CORAL),
          ("Scope, claims, contracts and gates", "Ch 6, 8, 22", "#FCF5E3", AMBER),
          ("Surfaces and protocols: productivity suite, MCP, A2A", "Ch 13", "#EAEFF6", NAVY),
          ("Agent orchestration and durable execution", "Ch 14, 19", "#EAEFF6", NAVY),
          ("Retrieval, memory and context", "Ch 12", "#EAF4EC", GREEN),
          ("Models: gateway, small models, private inference", "Ch 10, 17", "#EAF4EC", GREEN),
          ("Data readiness, lineage and legacy integration", "Ch 9, 11", "#EAF4F4", TEAL),
          ("Identity, network, multi-cloud and customer tenancy", "Ch 10", "#EAF4F4", TEAL)]
fig, ax = plt.subplots(figsize=(9.5, 6.6), dpi=200); ax.set_xlim(0, 10); ax.set_ylim(0.2, 10.2); ax.axis("off")
y = 9.2
for name, chs, fill, edge in layers:
    ax.add_patch(FancyBboxPatch((1.3, y - 0.42), 6.2, 0.84, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fill, ec=edge, lw=1.8))
    ax.text(1.5, y, name, va="center", fontsize=10, color=NAVY); ax.text(7.35, y, chs, va="center", ha="right", fontsize=9, color=edge, fontweight="bold")
    y -= 1.05
for x, label, col in ((0.35, "Evaluation, quality and human review  (Ch 7, 15, 16, 18)", PURPLE),
                      (8.05, "Security, supply chain and assurance  (Ch 20, 21, 23)", CORAL),
                      (9.15, "Observability, SRE, evidence and hand-over  (Ch 24, 25, 26)", TEAL)):
    ax.add_patch(FancyBboxPatch((x, 0.85), 0.75, 8.75, boxstyle="round,pad=0.02,rounding_size=0.12", fc="white", ec=col, lw=2))
    ax.text(x + 0.375, 5.22, label, rotation=90, ha="center", va="center", fontsize=9, color=col, fontweight="bold")
ax.text(1.3, 9.95, "The agentic deployment stack, and the chapters that own each layer", fontsize=12.5, color=NAVY, fontweight="bold")
fig.tight_layout(); fig.savefig(OUT / "fig01-de-stack.png"); plt.close(fig)
print("figures written to", OUT)
