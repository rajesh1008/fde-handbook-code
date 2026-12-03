"""Definitive Edition, backfill B1, Chapter 13 figures: the two-round usability study and voice intake.
Data: fieldkit.usability and fieldkit.multimodal stand-in labs, seed 21. Labeled synthetic.
Run: python 03-figures/ch24/make_de_b1_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fieldkit.usability import study as ST, stats as SS
from fieldkit.multimodal import voice as V

OUT = ROOT / "03-figures" / "ch24"
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
FOOT = "Labeled synthetic (seed 21): stand-in insurer, participants and calls; not customer data, not a published benchmark."


def _clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GREY); ax.spines["bottom"].set_color(GREY)


def fig_usability():
    r = ST.run()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.6, 5.0), dpi=200, gridspec_kw=dict(width_ratios=[1.25, 1]))
    tasks = list(r["r1"]["task"])
    for k, (key, col, lab, dx) in enumerate((("r1", CORAL, "Round 1 (card v1)", -0.16), ("r2", TEAL, "Round 2 (card v2)", 0.16))):
        for i, t in enumerate(tasks):
            v = r[key]["task"][t]; p, lo, hi = v["x"] / v["n"], v["aw"][1], v["aw"][2]
            a1.plot([i + dx, i + dx], [lo, hi], color=col, lw=2.2, label=lab if i == 0 else None)
            a1.plot(i + dx, p, "o", color=col, ms=6)
    a1.set_xticks(range(len(tasks))); a1.set_xticklabels(tasks)
    a1.set_ylim(0, 1.05); a1.set_ylabel("task success (observed, adjusted Wald 95%)")
    a1.axhline(SS.adjusted_wald(6, 6)[1], color=GREY, ls=":", lw=1)
    a1.text(6.45, SS.adjusted_wald(6, 6)[1] - 0.06, "6/6 claims only ≥ 0.56", ha="right", fontsize=8.4, color=GREY)
    a1.set_title("Six participants per round: problems found, rates bounded", color=NAVY, fontweight="bold", loc="left", fontsize=11)
    a1.legend(frameon=False, fontsize=8.6, loc="lower left"); _clean(a1)
    ns = list(range(1, 16))
    for L, col, lab in ((0.31, NAVY, "L = 0.31 (Nielsen's typical value)"),
                        (r["r1"]["L_hat"], CORAL, f"L = {r['r1']['L_hat']:.2f} (estimated from round 1)"),
                        (r["r1"]["true_L"], TEAL, f"L = {r['r1']['true_L']:.2f} (built into the stand-in design)")):
        a2.plot(ns, [SS.discovered(L, n) for n in ns], color=col, lw=2, label=lab)
    a2.axhline(0.85, color=GREY, ls=":", lw=1); a2.axvline(5, color=GREY, ls=":", lw=1)
    a2.set_xlabel("participants"); a2.set_ylabel("share of problems found, 1 - (1 - L)^n")
    a2.set_ylim(0, 1.02); a2.legend(frameon=False, fontsize=8.2, loc="lower right")
    a2.set_title("The study's own L is optimistic", color=NAVY, fontweight="bold", loc="left", fontsize=11); _clean(a2)
    fig.text(0.01, 0.01, FOOT + " Curve: Nielsen and Landauer (1993).", fontsize=7.8, color=GREY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    path = OUT / "fig13-de-usability.png"; fig.savefig(path, bbox_inches="tight", facecolor="white"); plt.close()
    print("wrote", path, path.stat().st_size)


def fig_voice():
    calls = V.make_calls(); asr = V.score_asr(calls)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.6, 5.0), dpi=200)
    names = list(V.CONFIGS); labels = ["general model", "digit grammar\non slots"]
    x = range(len(names)); w = 0.26
    wer = [asr[n]["wer"] * 100 for n in names]
    slot = [asr[n]["calls_with_wrong_slot"] / asr[n]["n"] * 100 for n in names]
    after = [V.confirm(calls, n)["wrong_after"] / V.confirm(calls, n)["slots"] * 100 for n in names]
    for off, vals, col, lab in ((-w, wer, GREY, "word error rate (of words)"), (0, slot, CORAL, "calls with a wrong critical slot (of 400 calls)"),
                                (w, after, TEAL, "critical slots wrong after read-back (of 1,200 slots)")):
        bars = a1.bar([i + off for i in x], vals, w, color=col, label=lab)
        for b, v in zip(bars, vals):
            a1.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center", fontsize=8.2, color=NAVY)
    a1.set_xticks(list(x)); a1.set_xticklabels(labels); a1.set_ylabel("percent")
    a1.set_title("A low WER can hide wrong policy numbers", color=NAVY, fontweight="bold", loc="left", fontsize=11)
    a1.legend(frameon=False, fontsize=8.4, loc="upper right"); _clean(a1)
    rows = []
    for e in (400, 700):
        lt = V.latency(endpoint_ms=e); rows.append((f"wait {e} ms", lt["answer_p50"], lt["answer_p95"], V.cut_off_rate(e)))
    ack = V.latency(endpoint_ms=700, ack=True)
    rows.append(("wait 700 ms +\nacknowledgement", ack["first_sound_p50"], ack["first_sound_p95"], V.cut_off_rate(700)))
    y = range(len(rows))
    a2.barh(list(y), [r[2] for r in rows], color=LIGHT, edgecolor=NAVY, label="p95")
    a2.barh(list(y), [r[1] for r in rows], color=NAVY, label="p50")
    for i, r in enumerate(rows):
        a2.text(r[2] + 60, i, f"p95 {r[2]:.0f} ms; cut off {r[3]:.0%}", va="center", fontsize=8.4, color=NAVY)
    a2.set_yticks(list(y)); a2.set_yticklabels([r[0] for r in rows]); a2.invert_yaxis()
    a2.set_xlim(0, 5200); a2.set_xlabel("ms from the caller's last word to the first sound")
    a2.set_title("Endpoint wait trades cut-offs for latency", color=NAVY, fontweight="bold", loc="left", fontsize=11)
    a2.legend(frameon=False, fontsize=8.4, loc="lower right"); _clean(a2)
    fig.text(0.01, 0.01, FOOT + " No vendor's speech engine was measured.", fontsize=7.8, color=GREY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    path = OUT / "fig13-de-voice.png"; fig.savefig(path, bbox_inches="tight", facecolor="white"); plt.close()
    print("wrote", path, path.stat().st_size)


if __name__ == "__main__":
    fig_usability(); fig_voice()
