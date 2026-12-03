"""Definitive Edition, Chapter 2: unit economics of a deployment once it runs.

Two ledgers for one workload. The vendor ledger sees subscription revenue against inference, platform and
sustaining-engineer cost. The customer ledger sees the human work the system removes against the human work it
still needs (review and exceptions) plus the subscription. The two can move in opposite directions: review load
is paid by the customer, so a deployment can look healthy on the vendor's books while it destroys value on the
customer's, which is where renewals are decided. Standard library only. All Northlight numbers are fictional.
"""
from dataclasses import dataclass, replace
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Workload:
    name: str
    docs_per_month: float
    manual_minutes_per_doc: float      # hands-on minutes per document before the deployment
    wage_per_hour: float               # customer's loaded cost per staff hour
    other_value_per_doc: float = 0.0   # value beyond labor (cycle time, leakage), per document handled


@dataclass(frozen=True)
class RunProfile:
    label: str
    inference_cost_per_doc: float      # vendor-paid model cost per document, first attempt
    retry_rate: float                  # extra inference calls per document (retries, re-asks), as a fraction
    review_share: float                # share of documents routed to a human reviewer
    review_minutes: float              # minutes per reviewed document
    exception_share: float             # share of documents the system cannot handle at all
    exception_minutes: float           # minutes per exception, usually close to the manual minutes or above
    platform_per_month: float          # vendor hosting and platform cost per month in production
    sustain_fde_hours: float           # vendor engineer hours per month after go-live
    loaded_rate: float = 150.0         # vendor loaded cost per engineer hour
    value_capture: float = 1.0         # share of other_value_per_doc realized on automated documents

    def __post_init__(self):
        for f in ("retry_rate", "review_share", "exception_share", "value_capture"):
            v = getattr(self, f)
            if not 0.0 <= v <= (5.0 if f == "retry_rate" else 1.0):
                raise ValueError(f"{f}={v} out of range")
        if self.review_share + self.exception_share > 1.0 + 1e-9:
            raise ValueError("review_share + exception_share cannot exceed 1")


@dataclass
class Ledgers:
    workload: str
    profile: str
    # customer side, per month
    labor_before: float
    residual_labor: float
    labor_avoided: float
    other_value: float
    subscription: float
    customer_net: float
    # vendor side, per month
    inference: float
    platform: float
    sustain: float
    vendor_cost: float
    vendor_margin: float
    # per document
    vendor_cost_per_doc: float
    customer_cost_per_doc: float      # residual human cost + subscription share
    straight_through: float           # share of documents with no human touch

    def row(self) -> Dict[str, float]:
        return {k: v for k, v in self.__dict__.items()}


def ledgers(w: Workload, p: RunProfile, acv: float) -> Ledgers:
    """Monthly vendor and customer ledgers in production steady state."""
    n = w.docs_per_month
    labor_before = n * w.manual_minutes_per_doc / 60.0 * w.wage_per_hour
    residual_min = n * (p.review_share * p.review_minutes + p.exception_share * p.exception_minutes)
    residual = residual_min / 60.0 * w.wage_per_hour
    stp = max(0.0, 1.0 - p.review_share - p.exception_share)
    # other value: realized on documents the system handled (straight-through and reviewed), not on exceptions
    other = n * (1.0 - p.exception_share) * w.other_value_per_doc * p.value_capture
    sub = acv / 12.0
    customer_net = (labor_before - residual) + other - sub
    inference = n * (1.0 - p.exception_share) * p.inference_cost_per_doc * (1.0 + p.retry_rate)
    sustain = p.sustain_fde_hours * p.loaded_rate
    vcost = inference + p.platform_per_month + sustain
    return Ledgers(w.name, p.label, labor_before, residual, labor_before - residual, other, sub, customer_net,
                   inference, p.platform_per_month, sustain, vcost, (sub - vcost) / sub if sub else float("-inf"),
                   vcost / n, (residual + sub) / n, stp)


def breakeven_review_share(w: Workload, p: RunProfile, acv: float, tol: float = 1e-7) -> Optional[float]:
    """Review share at which the customer's monthly net is zero, holding everything else fixed.

    The customer net is linear in review_share (review adds minutes and, because reviewed documents still
    deliver value, leaves other_value unchanged), so the root is closed-form. Returns None if the customer is
    under water even at zero review, and 1 - exception_share if review never sinks it within the feasible range.
    """
    base = ledgers(w, replace(p, review_share=0.0), acv).customer_net
    if base <= 0:
        return None
    slope = w.docs_per_month * p.review_minutes / 60.0 * w.wage_per_hour   # net lost per unit of review share
    cap = 1.0 - p.exception_share
    if slope <= tol:
        return cap
    return min(base / slope, cap)


def sweep(w: Workload, p: RunProfile, acv: float, shares: List[float]) -> List[Ledgers]:
    out = []
    for s in shares:
        s = min(s, 1.0 - p.exception_share)
        out.append(ledgers(w, replace(p, review_share=s, label=f"review {s:.0%}"), acv))
    return out


def renewal_signal(l: Ledgers) -> str:
    """A blunt reading for an account review; thresholds are proposed guidance, not industry data."""
    if l.customer_net < 0 and l.vendor_margin > 0.5:
        return "AT RISK: vendor margin healthy, customer under water"
    if l.customer_net < 0:
        return "AT RISK: both ledgers weak"
    if l.customer_net < 0.25 * l.subscription:
        return "WATCH: customer value thin against the subscription"
    return "HEALTHY: both ledgers positive"
