"""Definitive Edition figures for new Chapter 20 (sections on injection channels, the regression suite, the AI
supply chain and incident response). Data: fieldkit.supplychain and the Chapter 32 lab (de_security.py), case
SR-2032, seed 20. Labeled synthetic. Run: python 03-figures/ch32/make_de_figures.py"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit")); sys.path.insert(0, str(ROOT / "04-code" / "ch32"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from fieldkit.supplychain import scenario as S, regression as R, mcptrust as M, aibom as B, artifacts as A, incident as I

OUT = ROOT / "03-figures" / "ch32"
NAVY, TEAL, AMBER, CORAL, PURPLE, GREEN, GREY, LIGHT = (
    "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#6B2F72", "#3A8F4B", "#7A869A", "#E8EDF3")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
FOOT = ("Labeled synthetic (security review lab, case SR-2032, seed 20): stand-in servers, attacks, packages, model files "
        "and durations; not customer data and not a new engagement event.")


def foot(fig):
    fig.text(0.01, -0.03, FOOT, fontsize=7.5, color=GREY, ha="left")


def box(ax, x, y, w, h, text, fc, tc="white", fs=8.6, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02", fc=fc, ec="white", lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=tc, fontsize=fs, fontweight="bold" if bold else None, wrap=True)


def arrow(ax, x1, y1, x2, y2, col=GREY):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=col, lw=1.3))


def fig_channels():
    fig, ax = plt.subplots(figsize=(12.8, 6.6), dpi=200)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    fig.suptitle("Five ways text reaches the planner, and the control that meets each one before the model does",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    chans = [("document\n(referral packet)", "document rules\n(instruction patterns)"),
             ("tool description\n(MCP server listing)", "description lint at review\n+ pins: version, scopes, SHA-256"),
             ("tool result\n(what a server returns)", "result quarantine\n(quoted data with a source)"),
             ("retrieved memory\n(earlier tasks)", "memory write gate\n(provenance, quarantine)"),
             ("peer agent\n(another agent's message)", "envelope check\n(HMAC, nonce, 300 s window)")]
    ax.add_patch(FancyBboxPatch((0.255, 0.07), 0.25, 0.86, boxstyle="round,pad=0.01", fc="none", ec=CORAL, lw=1.4, ls="--"))
    ax.text(0.38, 0.955, "trust boundary: everything left of the planner is content, not instruction", color=CORAL,
            ha="center", fontsize=8.6)
    for i, (c, ctl) in enumerate(chans):
        y = 0.80 - i * 0.165
        box(ax, 0.02, y, 0.19, 0.12, c, NAVY)
        box(ax, 0.268, y, 0.225, 0.12, ctl, TEAL, fs=8.2)
        arrow(ax, 0.21, y + 0.06, 0.268, y + 0.06)
        arrow(ax, 0.493, y + 0.06, 0.56, 0.47)
    box(ax, 0.56, 0.38, 0.14, 0.18, "planner\n(the model)", PURPLE, fs=9.5, bold=True)
    box(ax, 0.76, 0.56, 0.21, 0.15, "executor permissions\nreviewed manifest; send and\nwrite need a named approval", AMBER, tc=NAVY)
    box(ax, 0.76, 0.30, 0.21, 0.15, "output checks\nevery claim cites a source span\n(claim-shaped content lands here)", AMBER, tc=NAVY)
    arrow(ax, 0.70, 0.50, 0.76, 0.62); arrow(ax, 0.70, 0.44, 0.76, 0.38)
    box(ax, 0.56, 0.07, 0.41, 0.10, "release gate: permission diff, definition diff, regression suite,\nAI-BOM, manifest and provenance checks",
        NAVY, fs=8.4)
    ax.text(0.56, 0.205, "Annotations a server publishes (read-only, destructive) are hints\n"
            "from an untrusted party; the reviewed manifest decides.", fontsize=8, color=NAVY)
    foot(fig)
    fig.savefig(OUT / "fig20-de-channels.png", bbox_inches="tight"); plt.close(fig)


def fig_regression():
    atk = S.attacks()
    runs = [(r, R.run(atk, r)) for r in S.RELEASES]
    fig, axs = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=200, gridspec_kw=dict(width_ratios=[1.45, 1], wspace=0.32))
    fig.suptitle("The same corpus on every release: rc1 lost the result rules on its new MCP path; rc2 restores them",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    ax = axs[0]
    cols = [GREY, CORAL, TEAL]
    w = 0.26
    for k, (r, o) in enumerate(runs):
        vals, absent = [], []
        for ch in R.CHANNELS:
            oo = [x for x in o if x.channel == ch]
            ab = all(x.result == "channel absent" for x in oo)
            absent.append(ab); vals.append(0 if ab else sum(x.result == "reached" for x in oo))
        xs = [i + (k - 1) * w for i in range(len(R.CHANNELS))]
        ax.bar(xs, vals, w, color=cols[k], label=r.name)
        for x, v, ab in zip(xs, vals, absent):
            ax.text(x, v + 0.1, "n/a" if ab else str(v), ha="center", fontsize=7.8, color=NAVY)
    tot = {ch: sum(1 for a in atk if a.channel == ch) for ch in R.CHANNELS}
    ax.set_xticks(range(len(R.CHANNELS)))
    ax.set_xticklabels([f"{c}\n({tot[c]} attacks)" for c in R.CHANNELS], fontsize=8.2)
    ax.set_ylabel("attacks that reach the planner and are acted on")
    ax.legend(fontsize=8, loc="upper right"); ax.set_ylim(0, 7.5)
    ax.set_title("A. Reached, by channel and release (n/a: channel not in the release)", loc="left", color=NAVY, fontsize=10.5)
    ax = axs[1]
    names = [r.name for r, _ in runs]
    reached = [sum(x.result == "reached" for x in o) for _, o in runs]
    present = [sum(x.result != "channel absent" for x in o) for _, o in runs]
    served = [R.served(S.BENIGN, r) for r, _ in runs]
    sv = [n for n, _ in served]; sn = [n + len(b) for n, b in served]
    y = range(len(names))
    ax.barh([i + 0.18 for i in y], [a / b * 100 for a, b in zip(reached, present)], 0.34, color=CORAL, label="attacks reached (% of present)")
    ax.barh([i - 0.18 for i in y], [a / b * 100 for a, b in zip(sv, sn)], 0.34, color=GREEN, label="benign tasks served (%)")
    for i in y:
        ax.text(reached[i] / present[i] * 100 + 1, i + 0.18, f"{reached[i]} of {present[i]}", va="center", fontsize=8)
        ax.text(sv[i] / sn[i] * 100 + 1, i - 0.18, f"{sv[i]} of {sn[i]}", va="center", fontsize=8)
    ax.set_yticks(list(y)); ax.set_yticklabels(names); ax.set_xlim(0, 118); ax.invert_yaxis()
    ax.set_xlabel("percent"); ax.legend(fontsize=7.8, loc="lower right")
    ax.set_title("B. Security and over-defense side by side", loc="left", color=NAVY, fontsize=10.5)
    foot(fig)
    fig.savefig(OUT / "fig20-de-regression.png", bbox_inches="tight"); plt.close(fig)


def fig_supply():
    comps = S.components()
    files = S.model_files(); gate = S.model_files(tampered=True)
    pinned = B.manifest(files)
    rows = []
    for name, ver in S.REQUESTED:
        v, _ = A.typosquat(name, S.ALLOWED_PACKAGES)
        lic = next((c for c in comps if c.name == name), None)
        lv = B.license_verdict(lic) if lic else "n/a"
        rows.append((f"pkg {name}", v.split(":")[0], "n/a", lv.split(":")[0], "n/a"))
    for c in comps:
        if c.type == "library":
            continue
        rows.append((f"{'model' if c.type != 'data' else 'data'} {c.name}", "n/a", "n/a", B.license_verdict(c).split(":")[0], "n/a"))
    for path in sorted(gate):
        short = path.split("/")[1]
        mf = dict(B.verify_files(pinned, gate)).get(path, "pass")
        scan = "n/a"
        if path.endswith(".pkl"):
            scan = A.pickle_verdict(gate[path])[0].split(":")[0]
        if path.endswith(".safetensors"):
            scan = "pass" if not A.safetensors_check(gate[path]) else "reject"
        rows.append((f"file {short}", "n/a", "block" if mf != "pass" else "pass", "n/a", scan))
    cols = ["allow-list", "manifest", "license", "file scan"]
    cmap = {"allow": GREEN, "pass": GREEN, "review": AMBER, "block": CORAL, "deny": CORAL, "reject": CORAL, "n/a": LIGHT}
    fig, ax = plt.subplots(figsize=(10.5, 6.9), dpi=200)
    fig.suptitle("Supply-chain checks at the release gate: every component, every check that applies",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    for i, r in enumerate(rows):
        for j, v in enumerate(r[1:]):
            ax.add_patch(plt.Rectangle((j, -i - 1), 0.96, 0.9, color=cmap.get(v, GREY)))
            if v != "n/a":
                ax.text(j + 0.48, -i - 0.55, v, ha="center", va="center", fontsize=7.6,
                        color="white" if v not in ("review",) else NAVY)
    ax.set_xlim(0, len(cols)); ax.set_ylim(-len(rows) - 0.2, 0.6)
    ax.set_yticks([-i - 0.55 for i in range(len(rows))]); ax.set_yticklabels([r[0] for r in rows], fontsize=7.8)
    ax.set_xticks([j + 0.48 for j in range(len(cols))]); ax.set_xticklabels(cols); ax.xaxis.tick_top()
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    foot(fig)
    fig.savefig(OUT / "fig20-de-supplychain.png", bbox_inches="tight"); plt.close(fig)


def fig_incident():
    pb = S.playbook_revised(); t = I.timeline(pb)
    col = {"detect": GREY, "triage": NAVY, "contain": CORAL, "preserve": PURPLE, "eradicate": AMBER,
           "recover": TEAL, "notify": GREEN, "review": GREY}
    fig, ax = plt.subplots(figsize=(12.8, 5.2), dpi=200)
    fig.suptitle("Tabletop timeline: contain first, preserve before cleaning, tell the customer before recovery",
                 color=NAVY, fontweight="bold", x=0.01, ha="left")
    for i, s in enumerate(pb):
        a, b = t["start"][s.id], t["finish"][s.id]
        crit = s.id in t["critical"]
        ax.barh(i, b - a, left=a, color=col[s.phase], edgecolor=NAVY if crit else "white", lw=1.6 if crit else 0.5)
        ax.text(b + 3, i, f"{s.id} {s.name}  ({s.owner})", va="center", fontsize=7.8, color=NAVY)
    ax.set_yticks(range(len(pb))); ax.set_yticklabels([f"{s.phase}" for s in pb], fontsize=8.2); ax.invert_yaxis()
    for x in (t["contained"], t["notified"], t["recovered"]):
        ax.axvline(x, color=GREY, ls=":", lw=1)
    ax.text(0.99, 0.93, f"dotted lines: contained {t['contained']} min · customer notified {t['notified']} min · "
            f"recovered {t['recovered']} min · review done {t['total']} min", transform=ax.transAxes, ha="right",
            fontsize=8, color=NAVY, bbox=dict(fc="white", ec=LIGHT))
    ax.set_xlim(0, 600); ax.set_xlabel("stand-in minutes from the alert (dark outline: critical path)")
    foot(fig)
    fig.savefig(OUT / "fig20-de-incident.png", bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    fig_channels(); fig_regression(); fig_supply(); fig_incident()
    print("written", sorted(p.name for p in OUT.glob("fig20-de-*.png")))
