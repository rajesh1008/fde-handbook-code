"""Definitive Edition, Chapter 11, backfill B1 lab: page images as model input, routed between the OCR text path
and a vision-language model, with a region-grounding gate and region-level lineage.

Labeled synthetic (case PI-1121, stand-in shipper Tessaline Freight, seed 21): page kinds, legibility, path
accuracies, ungrounded rates and relative costs are stand-ins chosen to make the method visible. No vendor's
model was measured, and nothing here is a Pennant or Greystone document or a new engagement event.
Usage: python3 de_b1_pages.py [route|lineage|all]"""
import sys
from collections import Counter
import _paths  # noqa: F401
from fieldkit.multimodal import pages as G

NOTE = "Labeled synthetic (case PI-1121, seed 21): stand-in pages, model behavior and costs; not customer data, not an engagement event."


def route():
    pages = G.make_pages()
    c = Counter(p.kind for p in pages)
    print(f"Page set: {len(pages)} stand-in page images, 4 fields each ({', '.join(f'{k} {v}' for k, v in c.items())})")
    print(f"Below the legibility floor {G.LEGIBILITY_FLOOR:.2f}: {sum(p.legibility < G.LEGIBILITY_FLOOR for p in pages)} pages")
    print(f"Relative cost per page (stand-in units): OCR path {G.COST['ocr']:.0f}, image path {G.COST['image']:.0f}")
    rows = [("ocr only", False), ("image only", False), ("image only", True), ("routed", False), ("routed", True)]
    print(f"  {'strategy':<12}{'gate':>6}{'right':>8}{'wrong':>8}{'held':>7}{'asked':>7}{'cost':>8}")
    res = {}
    for s, g in rows:
        r = G.run(pages, s, g); res[(s, g)] = r
        print(f"  {s:<12}{'on' if g else 'off':>6}{r['accepted_correct']:>8}{r['wrong_accepted']:>8}{r['held_ungrounded']:>7}"
              f"{r['asked_sender']:>7}{r['cost_units']:>8.0f}")
    print("  Share of accepted values that are right, by page kind:")
    print(f"    {'kind':<20}" + "".join(f"{s + (' +gate' if g else ''):>18}" for s, g in rows))
    for k in G.KINDS:
        print(f"    {k:<20}" + "".join(f"{res[r]['by_kind'][k]:>18.3f}" for r in rows))
    a, b = res[("image only", True)], res[("routed", True)]
    print(f"  Routed with the gate against image-only with the gate: cost {b['cost_units'] / a['cost_units']:.0%}, "
          f"wrong values accepted {b['wrong_accepted']} vs {a['wrong_accepted']}, sent back to the sender {b['asked_sender']}")


def lineage():
    print("Region-level lineage: one step of the Section 11.17 chain for a value read from a page image")
    for r in G.example_lineage():
        print(f"  value {r.claim_value} <- {r.source_doc} page {r.page} region {r.bbox} via {r.method} "
              f"({r.model_version}, image sha256 {r.image_sha256}...)")
        print(f"    OCR tokens in the region: {' '.join(r.ocr_tokens_in_region)} -> "
              f"{'supported' if r.supports() else 'NOT supported: hold for a person'}")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("route", route), ("lineage", lineage)):
        if what in (name, "all"):
            fn(); print()
    print(NOTE)
