"""Definitive Edition figures for new Chapter 10 (identity-network, hybrid pins, policy pack, sovereignty).
Data: fieldkit.estatepolicy on published ch17/ch20 records. No new engagement events.
Run: python 03-figures/ch20/make_de_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch, Rectangle
from fieldkit.estatepolicy import (
    ESTATES, GREYSTONE_DAY89, GREYSTONE_REMEDIATED, IDENTITY, NETWORK, OBO, PARITY_DAYS,
    compare_packs, family_share, failover_ledger, first_deploy_share, shareable_versions,
    sovereignty_ledger,
)
OUT = ROOT / "03-figures" / "ch20"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3"
)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})

def clean(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

# ----- fig10-de-identity.png -----
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=200, gridspec_kw={"width_ratios": [1.05, 1.2], "wspace": 0.36})
# left: OBO stacks
cats = ["Design A\nservice account", "Design B\non-behalf-of recheck"]
a1.bar([0], [OBO["other_unit"]], color=CORAL, edgecolor=NAVY, width=0.55, label="other unit's claim file (83)")
a1.bar([0], [OBO["temporal"]], bottom=[OBO["other_unit"]], color=AMBER, edgecolor=NAVY, width=0.55,
       label="flagged after the 02:00 view (22)")
a1.bar([1], [OBO["design_b_wrong"]], color=TEAL, edgecolor=NAVY, width=0.55, label="wrongly visible after recheck (0)")
a1.text(0, 105 + 6, "105 wrongly\nvisible", ha="center", va="bottom", color=NAVY, fontsize=9, fontweight="bold")
a1.text(1, 8, "0", ha="center", va="bottom", color=TEAL, fontsize=11, fontweight="bold")
a1.set_xticks([0, 1]); a1.set_xticklabels(cats, fontsize=9)
a1.set_ylabel("results the adjuster may not read, of 3,000")
a1.set_ylim(0, 140)
a1.set_title("A rights recheck takes 105 visible results to zero", color=NAVY, fontsize=11.5, loc="left")
a1.legend(frameon=False, fontsize=7.8, loc="upper right")
clean(a1)

# right: first-deploy failing checks, stacked I/N vs other
names = ["Caldwell\nday 100", "Pennant EU\nday 102", "Greystone\nday 113"]
keys = ["Caldwell", "Pennant EU", "Greystone"]
in_fam, other = [], []
for k in keys:
    s = first_deploy_share(k)
    in_fam.append(s["in_family"])
    other.append(s["failing"] - s["in_family"])
x = range(3)
a2.bar(x, in_fam, color=PURPLE, edgecolor=NAVY, width=0.58, label="identity or network (I*, N*)")
a2.bar(x, other, bottom=in_fam, color=GREY, edgecolor=NAVY, width=0.58, label="model, logs, eval, IaC")
for i, (a, b) in enumerate(zip(in_fam, other)):
    total = a + b
    label = "14/14" if total == 0 else f"{a} of {total} I/N"
    a2.text(i, total + 0.18, label, ha="center", va="bottom", color=NAVY, fontsize=9, fontweight="bold")
a2.set_xticks(list(x)); a2.set_xticklabels(names, fontsize=9)
a2.set_ylabel("failing parity checks at first recorded deploy")
a2.set_ylim(0, 9)
a2.set_title("Greystone's first deploy: 4 of 7 failures were I or N", color=NAVY, fontsize=11.5, loc="left")
a2.legend(frameon=False, fontsize=8)
clean(a2)
fig.savefig(OUT / "fig10-de-identity.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig10-de-identity.png")
plt.close()

# ----- fig10-de-hybrid.png -----
fig, (b1, b2) = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=200, gridspec_kw={"width_ratios": [1.15, 1], "wspace": 0.30})
estates = ["Caldwell", "Greystone", "Pennant US", "Pennant EU"]
versions = ["extract-2025-10", "extract-2026-01", "extract-2026-04"]
rows = {r["version"]: r for r in shareable_versions(ESTATES)}
# matrix
for i, ver in enumerate(versions):
    for j, name in enumerate(estates):
        ok = name in rows[ver]["estates_ok"]
        color = TEAL if ok else CORAL
        b1.add_patch(FancyBboxPatch((j - 0.4, 2 - i - 0.35), 0.8, 0.7, boxstyle="round,pad=0.04",
                                    facecolor=color, edgecolor=NAVY, alpha=0.9, linewidth=1.1))
        b1.text(j, 2 - i, "pin holds" if ok else "REFUSED", ha="center", va="center",
                color="white", fontsize=8.2, fontweight="bold")
b1.set_xticks(range(4)); b1.set_xticklabels(estates, fontsize=8.5)
b1.set_yticks(range(3)); b1.set_yticklabels(list(reversed(versions)), fontsize=8.5)
b1.set_xlim(-0.6, 3.6); b1.set_ylim(-0.6, 2.6)
b1.set_title("extract-2026-04 cannot cover Pennant EU", color=NAVY, fontsize=11.5, loc="left")
for s in b1.spines.values():
    s.set_visible(False)
b1.tick_params(length=0)

# right: US vs EU split
both = {k: ESTATES[k] for k in ("Pennant US", "Pennant EU")}
share = {r["version"]: r for r in shareable_versions(both)}
labs = ["2025-10", "2026-01", "2026-04"]
vals = [1 if share[v]["shareable"] else 0 for v in versions]
cols = [TEAL, TEAL, CORAL]
b2.bar(range(3), [1, 1, 1], color=LIGHT, edgecolor=NAVY, width=0.6)
b2.bar(range(3), vals, color=cols, edgecolor=NAVY, width=0.6)
for i, (v, shareable) in enumerate(zip(versions, vals)):
    b2.text(i, 1.06, "one pin\ncovers both" if shareable else "US only;\nEU refused",
            ha="center", va="bottom", color=NAVY, fontsize=8.3, fontweight="bold")
b2.set_xticks(range(3)); b2.set_xticklabels(labs)
b2.set_ylim(0, 1.45); b2.set_yticks([])
b2.set_title("Pennant US and EU: a split residency rule", color=NAVY, fontsize=11.5, loc="left")
clean(b2)
fig.savefig(OUT / "fig10-de-hybrid.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig10-de-hybrid.png")
plt.close()

# ----- fig10-de-policy.png -----
fig, (c1, c2) = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=200, gridspec_kw={"wspace": 0.34})
d89 = compare_packs(GREYSTONE_DAY89)
done = compare_packs(GREYSTONE_REMEDIATED)
# left: coverage of the four written findings
packs = ["Five-rule\nIaC pack", "Four-rule\nreview pack"]
caught = [d89["base_coverage"]["caught"], d89["review_coverage"]["caught"]]
missed = [d89["base_coverage"]["missed"], d89["review_coverage"]["missed"]]
c1.bar(range(2), caught, color=TEAL, edgecolor=NAVY, width=0.5, label="caught")
c1.bar(range(2), missed, bottom=caught, color=CORAL, edgecolor=NAVY, width=0.5, label="missed")
for i, (a, b) in enumerate(zip(caught, missed)):
    c1.text(i, a + b + 0.12, f"{a} of 4", ha="center", va="bottom", color=NAVY, fontsize=10, fontweight="bold")
c1.set_xticks(range(2)); c1.set_xticklabels(packs)
c1.set_ylabel("written day-89 findings")
c1.set_ylim(0, 5)
c1.set_title("The IaC pack misses three of Oakley's four findings", color=NAVY, fontsize=11.4, loc="left")
c1.legend(frameon=False, fontsize=8.5, loc="upper left")
clean(c1)

# right: after the four recorded changes
labels = ["Five-rule pack\nafter changes", "Review pack\nafter changes"]
finds = [len(done["base_findings"]), len(done["review_findings"])]
cols = [GREEN, GREEN]
c2.bar(range(2), [0 if f == 0 else f for f in finds], color=cols, edgecolor=NAVY, width=0.5)
for i, f in enumerate(finds):
    c2.text(i, 0.18 if f == 0 else f + 0.08, "clean" if f == 0 else str(f),
            ha="center", va="bottom", color=GREEN if f == 0 else NAVY, fontsize=11, fontweight="bold")
c2.set_xticks(range(2)); c2.set_xticklabels(labels)
c2.set_ylabel("findings remaining")
c2.set_ylim(0, 4)
c2.set_title("Both packs are clean only after the four recorded changes", color=NAVY, fontsize=11.2, loc="left")
clean(c2)
fig.savefig(OUT / "fig10-de-policy.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig10-de-policy.png")
plt.close()

# ----- fig10-de-sovereignty.png -----
fig, (d1, d2) = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=200, gridspec_kw={"width_ratios": [1.25, 1], "wspace": 0.32})
rows = [
    ("Caldwell\n2026-04", sovereignty_ledger("Caldwell")),
    ("Greystone\nprimary 2026-04", sovereignty_ledger("Greystone")),
    ("Pennant US\n2026-04", sovereignty_ledger("Pennant US")),
    ("Pennant EU\nrecorded 2026-01", sovereignty_ledger("Pennant EU")),
    ("Pennant EU\nnaive 2026-04", sovereignty_ledger("Pennant EU", pin="extract-2026-04")),
    ("Greystone\nfailover centralus", failover_ledger("Greystone", "centralus")),
]
for i, (lab, row) in enumerate(rows):
    y = 5 - i
    color = TEAL if row["resolves"] else CORAL
    d1.barh([y], [1], color=color, edgecolor=NAVY, height=0.7)
    d1.text(0.5, y, "accepted" if row["resolves"] else "REFUSED", ha="center", va="center",
            color="white", fontsize=8.6, fontweight="bold")
    latest = row["latest_in_region"]
    pin = row["pin"]
    note = f"pin {pin[-7:]}  latest {latest[-7:]}" if latest else pin
    d1.text(1.05, y, note, ha="left", va="center", fontsize=8, color=NAVY)
d1.set_yticks(range(6)); d1.set_yticklabels([r[0] for r in reversed(rows)], fontsize=8.3)
d1.set_xlim(0, 2.15); d1.set_xticks([])
d1.set_title("A residency rule still refuses a pin it cannot serve in-region", color=NAVY, fontsize=11.2, loc="left")
for s in ("top", "right", "bottom"):
    d1.spines[s].set_visible(False)

# right: where 2026-04 is offered vs P-02 / failover
# simple two-column list
d2.set_xlim(0, 10); d2.set_ylim(-0.3, 8)
d2.axis("off")
d2.set_title("extract-2026-04 at day 75", color=NAVY, fontsize=11.5, loc="left")
d2.text(0.2, 7.35, "Offered", color=TEAL, fontsize=9.2, fontweight="bold")
offered = ["aws us-east-1", "aws us-west-2", "azure eastus2", "azure westus3", "gcp us-central1"]
for i, r in enumerate(offered):
    d2.add_patch(Rectangle((0.2, 6.3 - i * 0.7), 4.3, 0.55, facecolor=TEAL, edgecolor=NAVY, alpha=0.9))
    d2.text(2.35, 6.55 - i * 0.7, r, ha="center", va="center", color="white", fontsize=8.2)
d2.text(5.2, 7.35, "Not offered", color=CORAL, fontsize=9.2, fontweight="bold")
for i, r in enumerate(["gcp europe-west4\n(P-02, Pennant EU)", "azure centralus\n(Greystone failover)"]):
    d2.add_patch(Rectangle((5.3, 5.8 - i * 1.5), 4.4, 1.2, facecolor=CORAL, edgecolor=NAVY, alpha=0.9))
    d2.text(7.5, 6.4 - i * 1.5, r, ha="center", va="center", color="white", fontsize=8.2)
fig.savefig(OUT / "fig10-de-sovereignty.png", bbox_inches="tight", facecolor="white")
print(OUT / "fig10-de-sovereignty.png")
plt.close()
