"""Claim photos at intake: checks that route, never checks that accuse.

- Resolution: the long edge must reach a stated floor for the damage to be legible (a design choice).
- Capture metadata (time, device) can be missing, stripped by a messaging app, or edited. Missing metadata is not
  a fraud signal and present metadata is not proof; a capture time well before the reported loss is a question
  for the adjuster, not a finding.
- Near-duplicates: an average hash (8x8 grayscale, bit = pixel above the mean) and a Hamming distance find the
  same photo submitted on two different claims; exact repeats inside one claim are deduplicated quietly.
- A vision model may describe the photo for the adjuster; its description is a draft with the photo beside it,
  and it never sets a reserve or a coverage decision."""
from __future__ import annotations
import random
from dataclasses import dataclass

SEED = 21
MIN_LONG_EDGE = 1280          # stand-in floor, pixels


def ahash(px: list[list[int]]) -> int:
    flat = [v for row in px for v in row]
    m = sum(flat) / len(flat)
    h = 0
    for v in flat:
        h = (h << 1) | (v > m)
    return h


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


@dataclass
class Photo:
    pid: str
    claim: str
    long_edge: int
    capture_day: int | None     # day relative to the reported loss day (0); None when metadata is missing
    px: list


def _pattern(rng):
    return [[rng.randint(0, 255) for _ in range(8)] for _ in range(8)]


def _noisy(px, rng, amp=6):
    return [[max(0, min(255, v + rng.randint(-amp, amp))) for v in row] for row in px]


def make_photos(n_claims: int = 60, seed: int = SEED) -> list[Photo]:
    rng = random.Random(seed)
    photos, bank = [], []
    for c in range(1, n_claims + 1):
        claim = f"WM-{c:03d}"
        for k in range(rng.randint(2, 6)):
            u = rng.random()
            if bank and u < 0.025:                     # stand-in: the same picture sent on another claim
                px = _noisy(rng.choice(bank), rng)
            else:
                px = _pattern(rng); bank.append(px)
            edge = rng.choices([4032, 3024, 1920, 1600, 1280, 960, 800], [5, 5, 3, 2, 2, 1, 1])[0]
            md = rng.random()
            day = None if md < 0.22 else (rng.randint(-400, -30) if md < 0.25 else rng.randint(-1, 3))
            photos.append(Photo(f"{claim}-{k + 1}", claim, edge, day, px))
            if rng.random() < 0.04:                    # same file attached twice to the same claim
                photos.append(Photo(f"{claim}-{k + 1}b", claim, edge, day, [row[:] for row in px]))
    return photos


def intake(photos: list[Photo], max_dist: int = 6) -> dict:
    hashes = {p.pid: ahash(p.px) for p in photos}
    low_res = [p.pid for p in photos if p.long_edge < MIN_LONG_EDGE]
    no_meta = [p.pid for p in photos if p.capture_day is None]
    early = [p.pid for p in photos if p.capture_day is not None and p.capture_day < -14]
    same_claim_dupes, cross_claim = [], []
    ps = list(photos)
    for i, a in enumerate(ps):
        for b in ps[i + 1:]:
            if hamming(hashes[a.pid], hashes[b.pid]) <= max_dist:
                (same_claim_dupes if a.claim == b.claim else cross_claim).append((a.pid, b.pid))
    routes = {}
    for p in photos:
        r = []
        if p.long_edge < MIN_LONG_EDGE: r.append("ask for a sharper photo")
        if p.capture_day is not None and p.capture_day < -14: r.append("adjuster question: taken before the loss?")
        if any(p.pid in pair for pair in cross_claim): r.append("adjuster review: same image on another claim")
        routes[p.pid] = r or ["accept"]
    return dict(n=len(photos), claims=len({p.claim for p in photos}), low_res=low_res, no_meta=no_meta, early=early,
                same_claim_dupes=same_claim_dupes, cross_claim=cross_claim, routes=routes)
