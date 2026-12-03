"""Page images as model input (Chapter 11): route each page to the OCR text path, to a vision-language model
that reads the page image, or to a person, and keep region-level lineage for every value.

The stand-in page set (case PI-1121, Tessaline Freight, seed 21) has six page kinds. Per kind, the two paths
have stand-in field accuracies; the image path also returns some values that are not grounded (no region,
or a region whose OCR tokens do not contain the value). Relative costs are stand-in units (OCR path 1, image
path 6). The routed strategy sends legible typed text to OCR, structure-heavy kinds to the image path, and
everything below the legibility floor of Section 11.15 back to the sender; a grounding gate holds any image-path
value whose region does not support it."""
from __future__ import annotations
import random
from dataclasses import dataclass, field

SEED = 21
KINDS = {   # share of pages, OCR-path accuracy, image-path accuracy, image-path ungrounded rate
    "typed text": (0.42, 0.985, 0.980, 0.010),
    "table": (0.20, 0.880, 0.960, 0.025),
    "checkbox form": (0.12, 0.780, 0.950, 0.030),
    "handwriting": (0.10, 0.700, 0.890, 0.060),
    "stamp or signature": (0.06, 0.820, 0.930, 0.040),
    "photo of paper": (0.10, 0.800, 0.910, 0.050),
}
COST = {"ocr": 1.0, "image": 6.0}
LEGIBILITY_FLOOR = 0.60       # the gate of Section 11.15 (stand-in value for this set)
IMAGE_KINDS = {"table", "checkbox form", "handwriting", "stamp or signature", "photo of paper"}


@dataclass
class Page:
    page_id: str
    kind: str
    legibility: float
    fields: int = 4


@dataclass
class Value:
    page_id: str
    path: str
    correct: bool
    grounded: bool
    bbox: tuple | None = None


def make_pages(n: int = 1200, seed: int = SEED) -> list[Page]:
    rng = random.Random(seed)
    kinds, weights = zip(*[(k, v[0]) for k, v in KINDS.items()])
    out = []
    for i in range(1, n + 1):
        k = rng.choices(kinds, weights)[0]
        leg = min(0.99, max(0.2, rng.gauss(0.86 if k != "photo of paper" else 0.72, 0.10)))
        out.append(Page(f"PI-{i:04d}", k, leg))
    return out


def _extract(page: Page, path: str, rng: random.Random) -> list[Value]:
    _, ocr_acc, img_acc, ungr = KINDS[page.kind]
    vals = []
    for f in range(page.fields):
        if path == "ocr":
            ok = rng.random() < ocr_acc * (0.6 + 0.4 * page.legibility)
            vals.append(Value(page.page_id, "ocr", ok, True, (40, 80 + 60 * f, 420, 110 + 60 * f)))
        else:
            g = rng.random() >= ungr
            ok = rng.random() < img_acc * (0.8 + 0.2 * page.legibility) if g else rng.random() < 0.35
            vals.append(Value(page.page_id, "image", ok, g, (40, 80 + 60 * f, 420, 110 + 60 * f) if g else None))
    return vals


def run(pages: list[Page], strategy: str, gate: bool = True, seed: int = SEED) -> dict:
    rng = random.Random(seed + {"ocr only": 1, "image only": 2, "routed": 3}[strategy])
    acc = wrong_accepted = held = asked = 0; cost = 0.0; total = 0
    by_kind = {k: [0, 0] for k in KINDS}
    for p in pages:
        if strategy == "routed" and p.legibility < LEGIBILITY_FLOOR:
            asked += 1; cost += COST["ocr"]; continue
        path = "ocr" if strategy == "ocr only" else "image" if strategy == "image only" else (
            "image" if p.kind in IMAGE_KINDS else "ocr")
        cost += COST[path]
        for v in _extract(p, path, rng):
            total += 1
            if gate and path == "image" and not v.grounded:
                held += 1; continue
            if v.correct:
                acc += 1; by_kind[p.kind][0] += 1
            else:
                wrong_accepted += 1
            by_kind[p.kind][1] += 1
    return dict(strategy=strategy, gate=gate, values=total, accepted_correct=acc, wrong_accepted=wrong_accepted,
                held_ungrounded=held, asked_sender=asked, cost_units=cost,
                by_kind={k: (a / n if n else None) for k, (a, n) in by_kind.items()})


@dataclass
class RegionLineage:
    """One step of the Section 11.17 chain, extended with the region of the page image a value came from."""
    claim_value: str
    source_doc: str
    page: int
    bbox: tuple
    method: str
    model_version: str
    image_sha256: str
    ocr_tokens_in_region: list = field(default_factory=list)

    def supports(self) -> bool:
        return self.claim_value.replace(",", "") in "".join(self.ocr_tokens_in_region).replace(",", "")


def example_lineage() -> list[RegionLineage]:
    ok = RegionLineage("14,250.00", "PI-0417.pdf", 2, (612, 1430, 980, 1488), "vlm-page-read", "stand-in-vlm 2026-10",
                       "9f2c6a7d", ["Total", "due:", "14,250.00", "USD"])
    bad = RegionLineage("14,520.00", "PI-0417.pdf", 2, (612, 1430, 980, 1488), "vlm-page-read", "stand-in-vlm 2026-10",
                        "9f2c6a7d", ["Total", "due:", "14,250.00", "USD"])
    return [ok, bad]
