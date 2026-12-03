"""Definitive Edition, backfill B1, Chapter 11 figure: page images routed between OCR and a vision model.
Data: fieldkit.multimodal.pages stand-in lab, case PI-1121, seed 21. Labeled synthetic.
Run: python 03-figures/ch21/make_de_b1_figures.py
"""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "04-code" / "fieldkit"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fieldkit.multimodal import pages as G

OUT = ROOT / "03-figures" / "ch21"
NAVY, TEAL, AMBER, CORAL, GREY = "#1F3A5F", "#0F7C80", "#D99A1E", "#E05A47", "#7A869A"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})


def fig_pages():
    pages = G.make_pages()
    rows = [("OCR only", "ocr only", False, GREY), ("image only", "image only", False, CORAL),
            ("image only + gate", "image only", True, AMBER), ("routed", "routed", False, NAVY),
            ("routed + gate", "routed", True, TEAL)]
    fig, ax = plt.subplots(figsize=(9.6, 5.4), dpi=200)
    for lab, s, g, col in rows:
        r = G.run(pages, s, g)
        ax.scatter(r["cost_units"], r["wrong_accepted"], s=140, color=col, edgecolor=NAVY, zorder=3)
        ax.annotate(f"{lab}\n{r['wrong_accepted']} wrong accepted, {r['held_ungrounded']} held",
                    (r["cost_units"], r["wrong_accepted"]), textcoords="offset points", xytext=(10, 6), fontsize=8.4, color=NAVY)
    ax.set_xlim(0, 9600); ax.set_ylim(300, 900)
    ax.set_xlabel("relative cost for 1,200 pages (stand-in units: OCR 1, image 6 per page)")
    ax.set_ylabel("wrong values accepted (of 4,800)")
    ax.set_title("Routing plus a grounding gate: image-path errors at 64% of its cost", color=NAVY, fontweight="bold", loc="left", fontsize=11)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.text(0.01, 0.01, "Labeled synthetic (case PI-1121, seed 21): stand-in pages, accuracies and costs; no vendor's model was measured.",
             fontsize=7.8, color=GREY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    path = OUT / "fig11-de-pages.png"; fig.savefig(path, bbox_inches="tight", facecolor="white"); plt.close()
    print("wrote", path, path.stat().st_size)


if __name__ == "__main__":
    fig_pages()
