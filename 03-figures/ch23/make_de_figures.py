"""Definitive Edition figures for new Chapter 12 (GraphRAG and long-horizon memory).
Data: fieldkit.graphrag and fieldkit.longmem stand-in labs, seed 12. Labeled synthetic.
Run: python 03-figures/ch23/make_de_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from fieldkit.graphrag import evaluate as ev_graph
from fieldkit.longmem import evaluate as ev_mem

OUT = ROOT / "03-figures" / "ch23"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})

def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

g = ev_graph(k=5)
m = ev_mem()

# -------- Figure 1: GraphRAG recall and the leak --------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.6), dpi=200,
                               gridspec_kw={"width_ratios": [1.25, 1], "wspace": 0.34})

methods = [("vector", "Vector\n(hybrid)"), ("graph-hop1", "Graph\n1-hop"),
           ("graph-hop2", "Graph\n2-hop"), ("graph-ppr", "Graph\nPPR")]
x = np.arange(len(methods))
w = 0.36
single = [g["recall"]["single"][k] for k, _ in methods]
multi = [g["recall"]["multi"][k] for k, _ in methods]
b1 = ax1.bar(x - w/2, single, w, color=TEAL, edgecolor=NAVY, label="Single-hop questions (n=4)")
b2 = ax1.bar(x + w/2, multi, w, color=AMBER, edgecolor=NAVY, label="Multi-hop questions (n=4)")
for bars, col in ((b1, "white"), (b2, NAVY)):
    for rect in bars:
        h = rect.get_height()
        ax1.text(rect.get_x() + rect.get_width()/2, h - 0.06 if h >= 0.3 else h + 0.04,
                 f"{h:.2f}", ha="center",
                 va="top" if h >= 0.3 else "bottom",
                 color=col if h >= 0.3 else NAVY, fontsize=9, fontweight="bold")
ax1.set_xticks(x)
ax1.set_xticklabels([lab for _, lab in methods])
ax1.set_ylabel("recall@5")
ax1.set_ylim(0, 1.18)
ax1.set_title("Stand-in library: graph recovery on multi-hop questions", color=NAVY, fontsize=11.5, loc="left")
ax1.legend(frameon=False, loc="upper left", fontsize=8.5)
ax1.axhline(1.0, color=GREY, lw=0.8, ls="--")
ax1.text(0.5, -0.28, "28 passages, 19 entities, 15 typed edges, seed 12. Labeled synthetic; not a published benchmark.",
         transform=ax1.transAxes, ha="center", va="top", fontsize=8, color=GREY)
clean(ax1)

# right: leak / filter story
labels = ["Unauthorized\nneighbor in\n2-hop set", "Leaked into\ntop-5\n(Q5 wording)", "Leaked into\ntop-5\n(Q5 + Rotterdam)"]
vals = [
    len(g["leak"]["unauthorized_neighbors"]),
    len(g["leak"]["leaked_if_ranked_then_filtered"]),
    len(g["leak"]["leaked_if_rotterdam_wording"]),
]
cols = [AMBER, GREEN, CORAL]
ax2.bar(range(3), vals, color=cols, edgecolor=NAVY, width=0.62)
for i, v in enumerate(vals):
    ax2.text(i, v + 0.05, str(v), ha="center", va="bottom", color=NAVY, fontsize=12, fontweight="bold")
ax2.set_xticks(range(3)); ax2.set_xticklabels(labels, fontsize=8.6)
ax2.set_ylabel("passages (EU adjuster, k=5)")
ax2.set_ylim(0, 2.2)
ax2.set_title("Filter after expansion can leak an SIU memo", color=NAVY, fontsize=11.5, loc="left")
ax2.text(0.5, -0.28, "P09 is SIU-only and sits on a REEFER neighbor. Pre-filter never returns it.",
         transform=ax2.transAxes, ha="center", va="top", fontsize=8, color=PURPLE)
clean(ax2)

fig.savefig(OUT / "fig12-de-graphrag.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig12-de-graphrag.png")
plt.close()

# -------- Figure 2: memory expiry, drift, packing --------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.6), dpi=200,
                               gridspec_kw={"width_ratios": [1.2, 1], "wspace": 0.34})

stages = ["Raw live\nmemories", "After\ncompact 1", "After\ncompact 2", "Budgeted\npack", "FIFO\npack"]
# presence of four facts: constraint, courtesy (should be 0 after expiry), temp log, 14-day
# For raw/c1/c2 we have constraint; courtesy is expired so 0; others we infer from evaluate
# raw tokens stage fact flags:
# We'll compute from returned flags + packs
reserve = [
    1 if m["constraint_in_raw"] else 0,
    1 if m["constraint_after_compact_1"] else 0,
    1 if m["constraint_after_compact_2"] else 0,
    1 if m["packs"]["budgeted"]["reserve_figure"] else 0,
    1 if m["packs"]["budgeted-fifo"]["reserve_figure"] else 0,
]
temp = [
    1,  # raw includes M08
    1 if any("temperature" in i.lower() or True for i in m["compact1_ids"]) else 0,
    0,  # unknown for compact2 — don't invent. We'll measure properly below.
    1 if m["packs"]["budgeted"]["temperature_log"] else 0,
    1 if m["packs"]["budgeted-fifo"]["temperature_log"] else 0,
]
# Re-measure compact fact presence for temp log and 14-day in the evaluate dict? Not stored.
# Safer: only plot the four measured flags we have cleanly, plus expiry/entitlement on the right.
# Left: grouped bars for reserve figure only across stages, plus a second group for packing facts.

# Redesign left as a presence matrix (4 facts × 5 stages) using only known values.
# For compact 1/2, only reserve is directly measured. I'll re-query from module in this script.
from fieldkit.longmem import load_log, ELENA, compact, fact_present, assemble, INSTRUCTION, QUERY, FILLER

store = load_log(10); store.expire(10)
live = [r for r in store.records.values() if r.live_on(10) and ELENA.can_read(r)]
c1 = compact(live, budget=max(40, sum(x.tokens for x in live)//3))
c2 = compact(c1, budget=max(24, sum(x.tokens for x in c1)//2))
know = FILLER + ["POL-EU-DELAY v2 section 2: a delay claim on refrigerated cargo requires the voyage temperature log."]
packs = {n: assemble(INSTRUCTION, live, know, QUERY, budget=m["budget"], pack=n)
         for n in ("budgeted", "budgeted-fifo")}

def flags(recs_or_text):
    if isinstance(recs_or_text, str):
        blob = recs_or_text.lower()
        return {
            "constraint": "reserve figure" in blob,
            "courtesy": "courtesy extension" in blob,
            "temp": "temperature log" in blob,
            "window": "14 days" in blob or "fourteen" in blob,
        }
    return {
        "constraint": fact_present(recs_or_text, "reserve figure"),
        "courtesy": fact_present(recs_or_text, "courtesy extension"),
        "temp": fact_present(recs_or_text, "temperature log"),
        "window": fact_present(recs_or_text, "14 days"),
    }

cols_data = [
    flags(live),
    flags(c1),
    flags(c2),
    flags(packs["budgeted"].text),
    flags(packs["budgeted-fifo"].text),
]
fact_names = [("constraint", "Reserve-figure\nconstraint"), ("courtesy", "Expired\ncourtesy note"),
              ("temp", "Temperature\nlog rule"), ("window", "14-day\nfiling window")]
data = np.array([[int(c[k]) for c in cols_data] for k, _ in fact_names])
im = ax1.imshow(data, cmap="Blues", vmin=0, vmax=1, aspect="auto")
# overlay colors: present GREEN, absent CORAL/LIGHT
for i in range(data.shape[0]):
    for j in range(data.shape[1]):
        present = data[i, j] == 1
        ax1.add_patch(plt.Rectangle((j-0.5, i-0.5), 1, 1,
                                    facecolor=GREEN if present else LIGHT,
                                    edgecolor="white", lw=1.5, zorder=2))
        ax1.text(j, i, "kept" if present else "dropped",
                 ha="center", va="center", color="white" if present else NAVY,
                 fontsize=8.5, fontweight="bold", zorder=3)
ax1.set_xticks(range(5))
ax1.set_xticklabels(["Raw live\nmemories", "Compact\npass 1", "Compact\npass 2",
                     "Budgeted\n(constraints first)", "FIFO\npack"], fontsize=8)
ax1.set_yticks(range(4))
ax1.set_yticklabels([lab for _, lab in fact_names], fontsize=8.5)
ax1.set_title("A tight budget always drops something that mattered", color=NAVY, fontsize=11.5, loc="left")
ax1.tick_params(length=0)
for s in ax1.spines.values():
    s.set_visible(False)
ax1.text(0.5, -0.28, "120-token pack of a 10-day stand-in log (seed 12). Courtesy note M03 expired on day 7 and is absent throughout.",
         transform=ax1.transAxes, ha="center", va="top", fontsize=8, color=GREY)

# right: expiry + entitlement counts
cats = ["Writes\naccepted", "Expired\nby day 10", "Adjuster\nmemories\nretrieved", "Intern\nmemories\nretrieved",
        "Adjuster-only\n(refused to\nintern)"]
vals = [m["n_writes"], len(m["expired_on_day_10"]), len(m["adjuster_ids"]),
        len(m["intern_ids"]), len(m["intern_cannot_see"])]
cols = [TEAL, AMBER, NAVY, PURPLE, CORAL]
ax2.bar(range(5), vals, color=cols, edgecolor=NAVY, width=0.66)
for i, v in enumerate(vals):
    ax2.text(i, v + 0.25, str(v), ha="center", va="bottom", color=NAVY, fontsize=11, fontweight="bold")
ax2.set_xticks(range(5)); ax2.set_xticklabels(cats, fontsize=8)
ax2.set_ylabel("count on the stand-in 10-day log")
ax2.set_ylim(0, 14.5)
ax2.set_title("Expiry and entitlement are retrieve-time filters", color=NAVY, fontsize=11.5, loc="left")
clean(ax2)

fig.savefig(OUT / "fig12-de-memory.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig12-de-memory.png")
plt.close()
