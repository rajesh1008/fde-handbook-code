"""Definitive Edition figures for new Chapter 17 (private inference and inference economics).
Data: fieldkit.inference Tamarack Inference Desk, seed 17, case TI-1709. Labeled synthetic; stand-in cards and prices.
Run: python 03-figures/ch30/make_de_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fieldkit.inference import run_lab, econ, SHAPES, CARDS, Engine

OUT = ROOT / "03-figures" / "ch30"
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
LAB = run_lab()
FOOT = "Labeled synthetic (Tamarack Inference Desk, seed 17): illustrative model shapes, stand-in cards and prices; not vendor specifications."


def fig_capacity():
    fig, axs = plt.subplots(2, 2, figsize=(12.8, 8.6), dpi=200)
    fig.suptitle("Tamarack: what fits, what batching buys, and what one replica can serve inside the SLO",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    # A. memory budget
    ax = axs[0, 0]
    rows = [r for r in LAB["fits"]]
    labels = [f"{r['model']} {r['fmt']}\n{r['n_cards']} x {r['card']}" for r in rows]
    w = [r["weights_gb"] for r in rows]
    usable = [r["n_cards"] * (CARDS[r["card"]].mem_gb * 0.9 - 1.5) for r in rows]
    free = [max(0, u - x) for u, x in zip(usable, w)]
    y = range(len(rows))
    ax.barh(y, w, color=[CORAL if not r["fits"] else NAVY for r in rows], label="weights")
    ax.barh(y, free, left=w, color=TEAL, alpha=0.75, label="left for KV cache")
    for i, r in enumerate(rows):
        ax.text(max(w[i], usable[i]) + 3, i, f"{r['seqs']} seq" if r["fits"] else "does not fit", va="center",
                fontsize=8, color=CORAL if not r["fits"] else NAVY)
    ax.set_yticks(list(y)); ax.set_yticklabels(labels, fontsize=7.4); ax.invert_yaxis()
    ax.set_xlabel("GB (decimal); sequences at 8,192 reserved tokens"); ax.legend(fontsize=8, loc="lower right")
    ax.set_title("A. Weights and KV cache against usable memory", loc="left", color=NAVY, fontsize=10.5)
    # B. batching
    ax = axs[0, 1]
    st = LAB["steps"]
    b = [s["batch"] for s in st]
    ax.plot(b, [s["tok_s"] for s in st], "-o", color=TEAL, label="output tokens/s")
    ax.set_xscale("log", base=2); ax.set_xlabel("batch (running sequences)"); ax.set_ylabel("output tokens/s", color=TEAL)
    ax2 = ax.twinx(); ax2.plot(b, [s["step_ms"] for s in st], "-s", color=AMBER, label="ms per step")
    ax2.set_ylabel("decode step, ms (= time per output token)", color=AMBER)
    ax.set_title("B. T-8B fp16 on one G80: batching buys throughput, costs time per token", loc="left", color=NAVY, fontsize=10.5)
    # C. SLO rate by batch cap
    ax = axs[1, 0]
    bc = LAB["batch_caps"]
    ax.bar([str(k) for k in bc], list(bc.values()), color=NAVY)
    for i, v in enumerate(bc.values()):
        ax.text(i, v + 0.05, f"{v:.2f}", ha="center", fontsize=9, color=NAVY)
    ax.set_xlabel("batch cap"); ax.set_ylabel("highest rate meeting the SLO on 3 streams, req/s")
    ax.set_title("C. Rate one replica serves inside p95 TTFT 2 s and p95 TPOT 80 ms", loc="left", color=NAVY, fontsize=10.5)
    # D. Little's law and failover
    ax = axs[1, 1]
    li = LAB["little"]
    ax.scatter([x["lambdaW"] for x in li], [x["L_obs"] for x in li], color=[TEAL if x["ok"] else CORAL for x in li], s=60, zorder=3)
    for x in li:
        ax.annotate(f"{x['rate']:.2f} req/s", (x["lambdaW"], x["L_obs"]), textcoords="offset points", xytext=(6, -12), fontsize=8)
    m = max(x["lambdaW"] for x in li) * 1.05
    ax.plot([0, m], [0, m], "--", color=GREY, lw=1); ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("lambda x W (arrival rate x mean time in system)"); ax.set_ylabel("observed requests in system (sampled)")
    ax.set_title("D. Little's law holds while stable; overload breaks the steady state", loc="left", color=NAVY, fontsize=10.5)
    fig.text(0.01, 0.005, FOOT + " Source: 03-figures/ch30/make_de_figures.py.", fontsize=7.5, color=GREY)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    fig.savefig(OUT / "fig17-de-capacity.png"); plt.close(fig)


def fig_economics():
    fig = plt.figure(figsize=(12.8, 9.0), dpi=200)
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.05])
    axs = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[1, :]), fig.add_subplot(gs[0, 1])]
    fig.suptitle("Tamarack: utilization decides the unit cost; plans, commitments and residency decide the bill",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    ax = axs[0]
    us = [u / 100 for u in range(5, 101)]
    api = LAB["api_per_request"] * 1000
    for r, col in zip([x for x in LAB["configs"] if x["rate"] and x["model"] == "T-8B"], [NAVY, TEAL, CORAL, AMBER, PURPLE]):
        ax.plot([u * 100 for u in us], [econ.cost_per_1k(r["price_hour"], r["rate"], u) for u in us], color=col, label=r["cfg"])
    ax.axhline(api, color=GREY, ls="--"); ax.text(36, api * 1.06, f"per-token endpoint ${api:.2f}/1k", color=GREY, fontsize=8)
    ax.axvline(LAB["utilization"] * 100, color=GREEN, ls=":"); ax.text(LAB["utilization"] * 100 + 1, 0.15, f"zone-safe plan runs at {LAB['utilization']:.0%}", color=GREEN, fontsize=8)
    ax.set_ylim(0, 4); ax.set_xlabel("utilization, %"); ax.set_ylabel("$ per 1,000 requests (compute only)")
    ax.legend(fontsize=7.5, loc="upper right"); ax.set_title("A. Cost per 1,000 requests by utilization", loc="left", color=NAVY, fontsize=10.5)
    ax = axs[1]
    items = list(LAB["monthly"].items())
    names = [k.replace(" (refused: restricted)", "\n(refused: restricted)") for k, _ in items]
    comp = [v["compute"] for _, v in items]; own = [v["ownership"] for _, v in items]
    y = range(len(items))
    ax.barh(y, comp, color=[GREY if k.startswith("per-token") else (TEAL if v["zone_safe"] else NAVY) for k, v in items], label="compute or tokens")
    ax.barh(y, own, left=comp, color=AMBER, label="ownership")
    for i, (_, v) in enumerate(items):
        ax.text(v["total"] + 300, i, f"${v['total']:,.0f}", va="center", fontsize=8)
    ax.set_yticks(list(y)); ax.set_yticklabels(names, fontsize=8.5); ax.invert_yaxis()
    ax.set_xlim(0, max(v["total"] for _, v in items) * 1.12)
    ax.set_xlabel("$ per month (navy: not zone-safe; teal: survives a zone; grey: refused by the residency rule)"); ax.legend(fontsize=8, loc="lower right")
    ax.set_title(f"C. Monthly plans at {LAB['volume'] / 1e6:.2f}M requests", loc="left", color=NAVY, fontsize=10.5)
    ax = axs[2]
    need = LAB["need_zone_safe"]
    ax.step(range(24), need, where="post", color=NAVY, label="zone-safe replicas needed")
    k = LAB["commit_zone_safe"]["best_k"]
    ax.axhline(k, color=TEAL, ls="--"); ax.text(0.5, k + 0.2, f"commit {k}", color=TEAL, fontsize=8)
    ax2 = ax.twinx(); ax2.bar(range(24), [h / 3600 for h in econ.HOURLY], color=LIGHT, alpha=0.9, zorder=0)
    ax2.set_ylabel("arrivals, req/s", color=GREY); ax.set_zorder(ax2.get_zorder() + 1); ax.patch.set_visible(False)
    ax.set_ylim(0, 9); ax.set_xlabel("hour of a business day"); ax.set_ylabel("replicas (line)")
    ax.set_title("B. Zone-safe schedule and the commitment", loc="left", color=NAVY, fontsize=10.5)
    fig.text(0.01, 0.005, FOOT + " Source: 03-figures/ch30/make_de_figures.py.", fontsize=7.5, color=GREY)
    fig.tight_layout(rect=(0, 0.02, 1, 0.95))
    fig.savefig(OUT / "fig17-de-economics.png"); plt.close(fig)


if __name__ == "__main__":
    fig_capacity(); fig_economics(); print("written", sorted(p.name for p in OUT.glob("fig17-*.png")))
