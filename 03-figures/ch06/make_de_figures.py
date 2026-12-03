"""Definitive Edition figures for new Chapter 4 (discovery saturation; observation plan).
Data: 04-code/ch06 stand-in Caldwell discovery data (caldwell_discovery.py), fieldkit.discovery_stats.
Run from anywhere: python 03-figures/ch06/make_de_figures.py [outdir]"""
import sys, pathlib
from collections import Counter, defaultdict
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch06"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import caldwell_discovery as cd
from fieldkit.discovery_stats import saturation, chao2, stratified_total, neyman, projected_se
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "03-figures" / "ch06"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
def clean(ax):
    for s in ("top", "right"): ax.spines[s].set_visible(False)
TOTAL = sum(p.volume for p in cd.PATHS)
days = sorted({s[0] for s in cd.SESSIONS})
obs, c1, c2, unseen, gt = [], [], [], [], []
for d in days:
    docs = cd.watched_documents(upto=d); cnt = Counter(x.path for x in docs); s = saturation(cnt)
    inc = [set(c) for d0, w, wh, c in cd.SESSIONS if d0 <= d]
    obs.append(s.observed); c1.append(s.chao1); c2.append(chao2(inc)); gt.append(s.coverage)
    unseen.append(100 * sum(p.volume for p in cd.PATHS if cnt.get(p.pid, 0) == 0) / TOTAL)
# A: saturation
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5.2), dpi=200, gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.3})
a1.axhline(11, color=GREY, ls="--", lw=1.4); a1.text(days[0] - 0.2, 11.25, "paths that exist: 11 (P11 arrives where no one sat)", color=GREY, fontsize=9.5)
a1.plot(days, obs, "-o", color=NAVY, lw=5, alpha=0.35, label="paths seen in shadowing")
a1.plot(days, c1, "--s", color=CORAL, lw=2, label="Chao1 from document counts (equals paths seen: no singletons)")
a1.plot(days, c2, "-^", color=TEAL, lw=2.4, label="Chao2 from session incidence")
a1.set_xlabel("Caldwell engagement day (shadowing sessions)"); a1.set_ylabel("number of intake paths")
a1.set_ylim(0, 14); a1.set_xticks(days); a1.legend(loc="lower right", frameon=False, fontsize=9.5)
a1.set_title("Counting documents says you are done; counting sessions does not", color=NAVY, fontsize=11.5, loc="left")
clean(a1)
b = a2.bar([str(d) for d in days], unseen, color=[AMBER if u > 1 else GREEN for u in unseen], edgecolor="white")
for r, u, g in zip(b, unseen, gt):
    a2.text(r.get_x() + r.get_width() / 2, u + 0.8, f"{u:.1f}%", ha="center", fontsize=9.5, color=NAVY)
a2.set_ylabel("share of monthly volume on paths not yet seen (%)"); a2.set_xlabel("day")
a2.set_title("Good-Turing coverage read 100% on every day", color=CORAL, fontsize=11, loc="left")
a2.set_ylim(0, 42); clean(a2)
fig.savefig(OUT / "fig04-de-saturation.png", bbox_inches="tight", facecolor="white"); plt.close(fig)
# B: observation plan
docs = cd.watched_documents(); samples = defaultdict(list)
for x in docs: samples[x.path].append(x.work_min)
vol = {p.pid: p.volume for p in cd.PATHS}
hours, se, det = stratified_total(vol, samples)
sds = {p: det[p][2] for p in vol if det[p][2] is not None}; cur = {p: det[p][0] for p in vol}; ob = list(sds)
mix = Counter(x.path for x in docs)
plans = {"same session mix": {p: round(60 * mix[p] / len(docs)) for p in ob},
         "by volume": neyman({p: vol[p] for p in ob}, 60),
         "Neyman": neyman({p: vol[p] * sds[p] for p in ob}, 60, minimum=1)}
fig, (b1, b2) = plt.subplots(1, 2, figsize=(12, 5), dpi=200, gridspec_kw={"width_ratios": [1.5, 1], "wspace": 0.3})
w = 0.27; xs = range(len(ob))
for i, (name, col) in enumerate((("same session mix", GREY), ("by volume", AMBER), ("Neyman", TEAL))):
    b1.bar([x + (i - 1) * w for x in xs], [plans[name][p] for p in ob], w, color=col, label=name, edgecolor="white")
b1.set_xticks(list(xs)); b1.set_xticklabels(ob); b1.set_ylabel("next documents to watch (of 60)")
b1.set_title("Where the next 60 observed documents go", color=NAVY, fontsize=11.5, loc="left"); b1.legend(frameon=False); clean(b1)
names = ["now", "same\nmix", "by\nvolume", "Neyman"]; vals = [se] + [projected_se(vol, sds, cur, plans[n]) for n in plans]
bb = b2.bar(names, vals, color=[CORAL, GREY, AMBER, TEAL], edgecolor="white")
for r, v in zip(bb, vals): b2.text(r.get_x() + r.get_width() / 2, v + 2, f"{v:.0f} h\n({v / hours:.1%})", ha="center", fontsize=9.5, color=NAVY)
b2.set_ylabel("standard error of monthly intake hours"); b2.set_ylim(0, 130)
b2.set_title(f"Estimate {hours:,.0f} h/month: precision is already cheap", color=NAVY, fontsize=11, loc="left")
clean(b2)
fig.savefig(OUT / "fig04-de-observation.png", bbox_inches="tight", facecolor="white"); plt.close(fig)
print("written", OUT)
