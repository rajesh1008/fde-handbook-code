"""How a buyer's evaluation sheet turns quality points into price (Definitive Edition, Chapter 6).

A weighted tender evaluation adds a quality score and a price score. The price formula decides two things a bid
engineer needs to know before writing a word: what one quality point is worth in money for this bid (the
exchange rate), and whether the ranking of two bids can change when a third bid enters or leaves (rank
reversal). Formulas that score price relative to the lowest bid depend on the other bids; formulas that score
price against a fixed budget do not. Standard library only; deterministic; illustrative numbers only.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Bid:
    name: str
    quality: float            # evaluated quality, 0 to 100 points of the quality sheet
    price: float              # total evaluated price


@dataclass(frozen=True)
class Sheet:
    quality_weight: float     # e.g. 0.6
    price_weight: float       # e.g. 0.4
    rule: str                 # "relative_to_lowest", "linear_to_lowest" or "linear_to_budget"
    budget: float = 0.0       # used by linear_to_budget (price at which the price score is 0)
    floor_ratio: float = 2.0  # used by linear_to_lowest: price at floor_ratio x lowest scores 0

    def price_score(self, price: float, bids: list) -> float:
        low = min(b.price for b in bids)
        if self.rule == "relative_to_lowest":
            s = low / price
        elif self.rule == "linear_to_lowest":
            s = 1 - (price - low) / ((self.floor_ratio - 1) * low)
        elif self.rule == "linear_to_budget":
            assert self.budget > 0
            s = (self.budget - price) / self.budget
        else:
            raise ValueError(self.rule)
        return 100 * max(0.0, min(1.0, s))

    def total(self, bid: Bid, bids: list) -> float:
        return self.quality_weight * bid.quality + self.price_weight * self.price_score(bid.price, bids)


def rank(sheet: Sheet, bids: list) -> list[tuple[str, float]]:
    """Bids by total score, highest first."""
    return sorted(((b.name, sheet.total(b, bids)) for b in bids), key=lambda x: -x[1])


def reversal(sheet: Sheet, bids: list, entrant: Bid) -> dict:
    """Does adding `entrant` change the order of the bids already in the field?"""
    before = [n for n, _ in rank(sheet, bids)]
    after_all = rank(sheet, bids + [entrant])
    after = [n for n, _ in after_all if n != entrant.name]
    return dict(before=before, after=after, reversed=before != after, scores=after_all)


def point_value(sheet: Sheet, bid: Bid, bids: list, step: float = 1.0) -> float:
    """Price change (money) that moves this bid's total by as much as one quality point does.
    Found numerically: the price cut that adds quality_weight * step to the total, other bids fixed."""
    others = [b for b in bids if b.name != bid.name]
    target = sheet.total(bid, bids) + sheet.quality_weight * step
    lo, hi = 0.0, bid.price
    for _ in range(200):
        mid = (lo + hi) / 2
        trial = Bid(bid.name, bid.quality, bid.price - mid)
        if sheet.total(trial, others + [trial]) >= target:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def margin_to_win(sheet: Sheet, bid: Bid, bids: list) -> float:
    """Quality points this bid needs to tie the leader (0 if it leads)."""
    lead = rank(sheet, bids)[0]
    if lead[0] == bid.name:
        return 0.0
    return (lead[1] - sheet.total(bid, bids)) / sheet.quality_weight
