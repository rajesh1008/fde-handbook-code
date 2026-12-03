"""fieldkit.need -- does this customer need forward deployed engineering at all?

Definitive Edition, new Chapter 1 (section 1.4). The diagnostic has three layers, applied in order:

1. Preconditions (hard gates). Without a named accountable owner, an observable workflow, a plausible data path
   and known decision authority, no amount of embedded engineering produces a production system. The answer is
   NOT READY, whatever the other numbers say.
2. Shape. A complexity index K in [0, 1] (six weighted dimensions scored 0-3) and an outcome orientation O in
   [0, 1] (what the buyer is paying for), plus self-serve evidence S (comparable customers that reached production
   without embedded engineers).
3. Economics under uncertainty. The expected net value of the FDE effort,
       N = (p_with - p_without) * V * T - h * r,
   is simulated from triangular ranges, and the probability P(N > 0) is reported with P5/P50/P95.
   The break-even uplift is dp* = h * r / (V * T).

Symbols: p_with / p_without are probabilities of reaching production with / without embedded engineering;
V is the customer's annual net benefit once in production (NOT the vendor's contract value); T is the benefit
horizon in years; h is FDE hours; r is the loaded hourly cost. The vendor's view replaces V*T with ACV*L
(annual contract value times expected contract life) and is reported separately, because the two can disagree.

Standard library only. Deterministic: every simulation takes an explicit seed.
"""
from __future__ import annotations

import random
import statistics
from dataclasses import dataclass, field

DIMENSIONS = (
    "integration_surfaces",   # systems without APIs, file drops, screens, EDI
    "data_controls",          # regulated or restricted data, entitlement rules
    "workflow_variance",      # exception share, undocumented practice
    "authority_chain",        # approvers, decision owners, unions, committees
    "governance_gates",       # security review, model risk, privacy, procurement
    "environment_constraints",  # customer tenancy, private network, mandated gateway
)
DEFAULT_WEIGHTS = {d: 1.0 for d in DIMENSIONS}
DEFAULT_WEIGHTS["integration_surfaces"] = 1.5
DEFAULT_WEIGHTS["governance_gates"] = 1.25

OUTCOME_LEVELS = {
    0: "a tool or licence the customer operates alone",
    1: "a configured capability on the customer's platform",
    2: "a workflow outcome running in production",
    3: "an audited outcome under regulatory or contractual scrutiny",
}

K_FDE = 0.50          # complexity at or above which embedded engineering is usually load-bearing
K_SELF_SERVE = 0.35   # complexity below which a product should be installable without it
O_OUTCOME = 0.50      # outcome orientation at or above which the buyer is paying for a result
P_GO = 0.70           # required probability that the effort pays for itself


@dataclass(frozen=True)
class Tri:
    """Triangular range (low, mode, high). Use Tri(x, x, x) for a fixed value."""
    low: float
    mode: float
    high: float

    def __post_init__(self):
        if not (self.low <= self.mode <= self.high):
            raise ValueError(f"need low <= mode <= high, got {self}")

    def draw(self, rng: random.Random) -> float:
        if self.low == self.high:
            return self.low
        return rng.triangular(self.low, self.high, self.mode)

    @property
    def mean(self) -> float:
        return (self.low + self.mode + self.high) / 3


@dataclass(frozen=True)
class Case:
    name: str
    provenance: str                      # "source manuscript fixture", "synthetic counterexample", ...
    preconditions: dict                  # owner, workflow, data_path, authority -> bool
    scores: dict                         # dimension -> 0..3
    outcome_level: int                   # 0..3, see OUTCOME_LEVELS
    self_serve_peers: int                # comparable customers live without embedded engineers
    annual_value: Tri                    # V, customer's annual net benefit in production (dollars)
    horizon_years: float                 # T
    fde_hours: Tri                       # h
    loaded_rate: float                   # r, dollars per FDE hour
    p_with: Tri
    p_without: Tri
    acv: float = 0.0                     # vendor's annual contract value
    contract_years: float = 0.0          # L, expected contract life
    notes: str = ""


@dataclass
class Diagnosis:
    case: str
    verdict: str
    reasons: list = field(default_factory=list)
    K: float = 0.0
    O: float = 0.0
    breakeven_uplift: float = 0.0
    expected_uplift: float = 0.0
    p_positive: float = 0.0
    n_p5: float = 0.0
    n_p50: float = 0.0
    n_p95: float = 0.0
    vendor_p_positive: float = 0.0
    failed_preconditions: list = field(default_factory=list)


PRECONDITIONS = ("owner", "workflow", "data_path", "authority")


def complexity_index(scores: dict, weights: dict | None = None) -> float:
    """K = sum(w_i * c_i) / (3 * sum(w_i)); every dimension must be scored 0..3."""
    w = weights or DEFAULT_WEIGHTS
    missing = [d for d in DIMENSIONS if d not in scores]
    if missing:
        raise ValueError(f"unscored dimensions: {missing}")
    for d in DIMENSIONS:
        if not 0 <= scores[d] <= 3:
            raise ValueError(f"{d} must be scored 0..3, got {scores[d]}")
    return sum(w[d] * scores[d] for d in DIMENSIONS) / (3 * sum(w[d] for d in DIMENSIONS))


def breakeven_uplift(hours: float, rate: float, value: float, years: float) -> float:
    """dp* = h r / (V T): the production-probability uplift the effort must buy to pay for itself."""
    if value <= 0 or years <= 0:
        return float("inf")
    return hours * rate / (value * years)


def simulate(case: Case, draws: int = 20000, seed: int = 7):
    """Monte Carlo of the customer's N and the vendor's N_v. Returns two sorted lists."""
    rng = random.Random(seed)
    cust, vend = [], []
    for _ in range(draws):
        pw = case.p_with.draw(rng)
        po = min(case.p_without.draw(rng), pw)      # embedded engineering never lowers the odds here
        h = case.fde_hours.draw(rng)
        v = case.annual_value.draw(rng)
        cost = h * case.loaded_rate
        cust.append((pw - po) * v * case.horizon_years - cost)
        vend.append((pw - po) * case.acv * case.contract_years - cost)
    cust.sort(); vend.sort()
    return cust, vend


def _pct(sorted_vals, q):
    i = min(len(sorted_vals) - 1, max(0, round(q * (len(sorted_vals) - 1))))
    return sorted_vals[i]


def diagnose(case: Case, draws: int = 20000, seed: int = 7) -> Diagnosis:
    d = Diagnosis(case=case.name, verdict="")
    d.failed_preconditions = [p for p in PRECONDITIONS if not case.preconditions.get(p, False)]
    d.K = complexity_index(case.scores)
    if case.outcome_level not in OUTCOME_LEVELS:
        raise ValueError("outcome_level must be 0..3")
    d.O = case.outcome_level / 3
    d.breakeven_uplift = breakeven_uplift(case.fde_hours.mean, case.loaded_rate,
                                          case.annual_value.mean, case.horizon_years)
    d.expected_uplift = case.p_with.mean - case.p_without.mean
    cust, vend = simulate(case, draws, seed)
    d.p_positive = sum(1 for x in cust if x > 0) / len(cust)
    d.vendor_p_positive = sum(1 for x in vend if x > 0) / len(vend) if case.acv else 0.0
    d.n_p5, d.n_p50, d.n_p95 = _pct(cust, 0.05), _pct(cust, 0.50), _pct(cust, 0.95)

    if d.failed_preconditions:
        d.verdict = "NOT READY"
        d.reasons.append("missing precondition(s): " + ", ".join(d.failed_preconditions)
                         + "; fix these before staffing anyone")
        return d
    if d.K < K_SELF_SERVE and case.self_serve_peers >= 2:
        d.verdict = "SELF-SERVE"
        d.reasons.append(f"K={d.K:.2f} below {K_SELF_SERVE} and {case.self_serve_peers} peers live without "
                         "embedded engineers: customer success, not FDE")
        return d
    if d.O < O_OUTCOME:
        d.verdict = "INTEGRATION PROJECT"
        d.reasons.append(f"O={d.O:.2f}: the buyer is paying for a capability or labour, not an outcome; "
                         "staff an integrator or professional services unless the product itself must bend")
        return d
    if d.K < K_FDE:
        d.verdict = "LIGHT TOUCH"
        d.reasons.append(f"K={d.K:.2f} is moderate: a solutions engineer with an FDE on call, "
                         "re-diagnose after discovery")
        return d
    if d.p_positive >= P_GO:
        d.verdict = "FDE ENGAGEMENT"
        d.reasons.append(f"K={d.K:.2f}, O={d.O:.2f}, P(N>0)={d.p_positive:.2f} >= {P_GO}")
    else:
        d.verdict = "TIME-BOXED PROBE"
        d.reasons.append(f"shape says FDE (K={d.K:.2f}, O={d.O:.2f}) but P(N>0)={d.p_positive:.2f} < {P_GO}: "
                         "fund a probe with a written exit gate, or decline")
    if case.acv and (d.vendor_p_positive >= P_GO) != (d.p_positive >= P_GO):
        d.reasons.append(f"vendor and customer disagree: vendor P(N_v>0)={d.vendor_p_positive:.2f}, "
                         f"customer P(N>0)={d.p_positive:.2f}")
    return d


def sensitivity(case: Case, field_name: str, factors=(0.5, 0.75, 1.0, 1.25, 1.5), draws=5000, seed=7):
    """Scale one Tri input (annual_value, fde_hours, p_with, p_without) and report P(N>0) at each factor."""
    out = []
    base = getattr(case, field_name)
    for f in factors:
        scaled = Tri(base.low * f, base.mode * f, base.high * f)
        if field_name.startswith("p_"):
            scaled = Tri(min(scaled.low, 1.0), min(scaled.mode, 1.0), min(scaled.high, 1.0))
        c = Case(**{**case.__dict__, field_name: scaled})
        out.append((f, diagnose(c, draws, seed).p_positive))
    return out
