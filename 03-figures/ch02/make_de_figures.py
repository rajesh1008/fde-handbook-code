"""Definitive Edition figures for new Chapter 2 (two ledgers, demo evidence, reliability, engagement clocks).
Data come from 04-code/ch02 (de_unit_economics.py, de_demo_evidence.py) and the C053 narrative. Run from repo root."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch02"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fieldkit.unit_economics import ledgers, sweep
from fieldkit.evidence import wilson, cluster_bootstrap, task_success
import de_unit_economics as ue
import de_demo_evidence as de
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "03-figures" / "ch02"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)

# A: two ledgers
w, profiles, acv, *_ = ue.caldwell()
L = [ledgers(w, p, acv) for p in profiles]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 5.0), dpi=200, gridspec_kw={"width_ratios": [1.15, 1]})
xs = range(len(L)); bw = 0.38
cust = [l.customer_net / 1000 for l in L]; vend = [(l.subscription - l.vendor_cost) / 1000 for l in L]
a1.bar([x - bw / 2 for x in xs], vend, bw, color=TEAL, label="Vendor contribution (subscription − run cost)")
a1.bar([x + bw / 2 for x in xs], cust, bw, color=[GREEN if c >= 0 else CORAL for c in cust], label="Customer net (labor avoided + other value − residual labor − subscription)")
for x, c in zip(xs, cust):
    a1.text(x + bw / 2, c + (3 if c >= 0 else -3), f"{c:+.1f}k", ha="center", va="bottom" if c >= 0 else "top", fontsize=9, color=NAVY)
a1.axhline(0, color=GREY, lw=1); a1.set_xticks(list(xs)); a1.set_xticklabels([l.profile.replace(", ", ",\n") for l in L], fontsize=9.5)
a1.set_ylabel("Thousand dollars per month", color=NAVY); a1.set_ylim(-95, 135)
a1.legend(fontsize=8, loc="lower left", frameon=False); clean(a1)
a1.set_title("Same deployment, two ledgers", color=NAVY, loc="left", fontweight="bold")
S = [i / 100 for i in range(0, 81, 5)]
sw = sweep(w, profiles[1], acv, S)
a2.plot([s * 100 for s in S], [l.customer_net / 1000 for l in sw], color=CORAL, lw=2.5, label="Customer net, k$/month")
a2.axhline(0, color=GREY, lw=1, ls="--")
a2.axvline(29, color=AMBER, lw=1.2, ls=":"); a2.text(30.5, -6, "break-even\nreview share 29%", color=AMBER, fontsize=9)
a2.set_xlabel("Share of documents routed to human review (%)", color=NAVY); a2.set_ylabel("Customer net, k$/month", color=CORAL)
b2 = a2.twinx(); b2.plot([s * 100 for s in S], [l.vendor_margin * 100 for l in sw], color=TEAL, lw=2.5, ls="-", label="Vendor margin, %")
b2.set_ylim(0, 100); b2.set_ylabel("Vendor margin (%)", color=TEAL)
b2.text(33, 77, "vendor margin does not move (84%)", color=TEAL, fontsize=9)
a2.set_title("Review load is paid by the customer", color=NAVY, loc="left", fontweight="bold"); a2.spines["top"].set_visible(False); b2.spines["top"].set_visible(False)
fig.text(0.01, 0.01, "Caldwell Mutual (fictional), production steady state. Run profiles illustrative; workload from the C053 intake inventory. Data: 04-code/ch02/de_unit_economics.py", fontsize=8, color=GREY)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT / "fig02-de-two-ledgers.png"); plt.close(fig)

# B: demo evidence intervals
D = de.D; per = [(v, D["fields_per_doc"]) for v in D["caldwell_fields_right_per_doc"].values()]
rows = []
lo, hi = wilson(98, 100); rows.append(("Demo set, self-scored (98/100)", 0.98, lo, hi, GREY))
lo, hi = wilson(58, 100); rows.append(("Caldwell, fields independent (58/100)", 0.58, lo, hi, NAVY))
p, lo, hi = cluster_bootstrap(per); rows.append(("Caldwell, documents resampled", p, lo, hi, PURPLE))
for ch, (a, b) in D["by_channel"].items():
    lo, hi = wilson(a, b); rows.append((f"  {ch} ({a}/{b})", a / b, lo, hi, TEAL))
lo, hi = wilson(0, 10); rows.append(("Documents with all 10 fields right (0/10)", 0.0, lo, hi, CORAL))
fig, ax = plt.subplots(figsize=(9.6, 4.8), dpi=200)
for i, (lab, p, lo, hi, c) in enumerate(rows[::-1]):
    ax.plot([lo * 100, hi * 100], [i, i], color=c, lw=5, solid_capstyle="round", alpha=0.85)
    ax.plot(p * 100, i, "o", color="white", mec=c, mew=2, ms=8)
    ax.text(hi * 100 + 1.5, i, f"{p:.0%}  [{lo:.0%}, {hi:.0%}]", va="center", fontsize=9, color=NAVY)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows[::-1]], fontsize=9.5)
ax.set_xlim(0, 112); ax.set_xlabel("Share correct, with 95% interval (%)", color=NAVY); clean(ax)
ax.set_title("What ten documents can and cannot tell you", color=NAVY, loc="left", fontweight="bold")
fig.text(0.01, 0.01, "Day-2 scores from the C053 fixture (Anne Kessler's scoring). Wilson intervals; document-level bootstrap, 20,000 draws, seed 7.", fontsize=8, color=GREY)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT / "fig02-de-demo-intervals.png"); plt.close(fig)

# C: reliability
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=200)
steps = list(range(1, 41)); cols = {0.999: GREEN, 0.99: TEAL, 0.98: NAVY, 0.95: AMBER, 0.90: CORAL}
for s, c in cols.items():
    a1.plot(steps, [task_success([s] * m) * 100 for m in steps], color=c, lw=2.3, label=f"step {s}")
a1.set_xlabel("Steps in the task (each must succeed)", color=NAVY); a1.set_ylabel("Task success (%)", color=NAVY); a1.set_ylim(0, 102)
a1.legend(fontsize=8.5, frameon=False, loc="lower left"); clean(a1); a1.set_title("Compounding across steps", color=NAVY, loc="left", fontweight="bold")
ks = list(range(1, 17))
for p, c in ((0.99, GREEN), (0.95, TEAL), (0.90, NAVY), (0.80, AMBER), (0.60, CORAL)):
    a2.plot(ks, [p ** k * 100 for k in ks], color=c, lw=2.3, marker="o", ms=3, label=f"per-trial success {p}")
a2.set_xlabel("k, repeated trials of the same task", color=NAVY); a2.set_ylabel("pass^k: all k trials succeed (%)", color=NAVY); a2.set_ylim(0, 102)
a2.legend(fontsize=8.5, frameon=False, loc="upper right"); clean(a2); a2.set_title("Consistency across repeats", color=NAVY, loc="left", fontweight="bold")
fig.text(0.01, 0.01, "Arithmetic under independence, not measurements of any system. pass^k as defined by Yao et al. (2024), arXiv:2406.12045. Data: 04-code/ch02/de_demo_evidence.py", fontsize=8, color=GREY)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT / "fig02-de-reliability.png"); plt.close(fig)

# D: engagement clocks (events from the C053 narrative; each lane counts days from its own start)
fig, ax = plt.subplots(figsize=(11.5, 4.6), dpi=200)
lanes = {"Caldwell Mutual\n(engagement day)": 2, "Greystone and Pennant\n(hires' first month, after\nthe board meeting, Ch 2)": 1}
ev = [  # lane, start, end, label, color, where
    (2, 1, 5, "first week\n(Ch 3)", CORAL, 1.25), (2, 8, 12, "claim register,\nrebaseline (2.10–2.16)", PURPLE, -1.25),
    (2, 26, 26, "intake inventory\n(Ch 4)", TEAL, 1.25), (2, 33, 33, "gateway key\ngranted", GREY, -1.25),
    (2, 47, 47, "hours reconstructed\nto here (2.2)", AMBER, 1.25), (2, 81, 85, "the week Ch 1 opens;\nday 82: Laura's question", NAVY, -1.25),
    (1, 1, 30, "Callum and Sofia's first 30 days (1.9–1.16)", GREEN, 0.0), ]
for lane, a, b, lab, c, off in ev:
    y = lanes_y = lane
    if a == b: ax.plot(a, y, "o", color=c, ms=9, zorder=3)
    else: ax.plot([a, b], [y, y], color=c, lw=8, solid_capstyle="butt", alpha=0.9, zorder=3)
    if off == 0.0: ax.text((a + b) / 2, y + 0.22, lab, ha="center", va="bottom", fontsize=9, color=NAVY)
    else: ax.text((a + b) / 2, y + 0.22 * off, lab, ha="center", va="bottom" if off > 0 else "top", fontsize=8.5, color=NAVY)
for name, y in lanes.items():
    ax.plot([0, 100], [y, y], color="#D5DCE6", lw=2, zorder=1); ax.text(-1.5, y, name, ha="right", va="center", fontsize=9.5, color=NAVY, fontweight="bold")
ax.set_xlim(-0.5, 100); ax.set_ylim(0.5, 2.75); ax.set_yticks([]); ax.set_xlabel("Days, counted on each engagement's own clock", color=NAVY)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.set_title("Two clocks behind Part I", color=NAVY, loc="left", fontweight="bold")
fig.text(0.01, 0.01, "Events as narrated in C053 Chapters 1–6 (fictional). The two lanes are not aligned to one calendar; the manuscript does not date them against each other.", fontsize=8, color=GREY)
fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(OUT / "fig02-de-clocks.png"); plt.close(fig)
print("ok")
