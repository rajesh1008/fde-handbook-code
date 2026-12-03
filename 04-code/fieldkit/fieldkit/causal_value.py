"""Chapter 26 (DE-028): Causal business-value measurement (Gap G) & vendor exit / tech transfer (Gap K).

All built-in fixtures belong to the labeled synthetic Meridian Value & Exit Desk (case MV-2641, seed 26)
and add zero engagement days to Caldwell Mutual, Greystone Health, Pennant Logistics, or Harbourline Bank.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence


@dataclass(frozen=True)
class DidResult:
    naive_pre_post: float
    did_estimate: float
    se_cluster: float
    ci95_low: float
    ci95_high: float
    conservative_cfo_bound: float
    pre_trend_slope_diff: float
    parallel_trends_ok: bool
    overstatement_pct: float


def difference_in_differences(
    treated_pre: Sequence[float],
    treated_post: Sequence[float],
    control_pre: Sequence[float],
    control_post: Sequence[float],
    pre_trend_treated: Sequence[float],
    pre_trend_control: Sequence[float],
    cluster_deff: float = 2.1,
) -> DidResult:
    """Estimate causal lift via Difference-in-Differences with parallel-trends check and cluster DEFF."""
    if not (treated_pre and treated_post and control_pre and control_post):
        raise ValueError("All four DiD cell series must be non-empty")

    def mean(xs: Sequence[float]) -> float:
        return sum(xs) / len(xs)

    def var(xs: Sequence[float]) -> float:
        m = mean(xs)
        return sum((x - m) ** 2 for x in xs) / max(1, len(xs) - 1)

    t_pre, t_post = mean(treated_pre), mean(treated_post)
    c_pre, c_post = mean(control_pre), mean(control_post)

    naive = t_post - t_pre
    did = (t_post - t_pre) - (c_post - c_pre)

    # Cluster-inflated standard error of the four-cell DiD estimator
    se_ind = math.sqrt(
        var(treated_pre) / len(treated_pre)
        + var(treated_post) / len(treated_post)
        + var(control_pre) / len(control_pre)
        + var(control_post) / len(control_post)
    )
    se_cl = se_ind * math.sqrt(max(1.0, cluster_deff))
    ci_lo = did - 1.96 * se_cl
    ci_hi = did + 1.96 * se_cl

    # Pre-period parallel trends slope test (linear slope difference across pre windows)
    def slope(ys: Sequence[float]) -> float:
        n = len(ys)
        if n < 2:
            return 0.0
        xs = list(range(n))
        mx, my = mean(xs), mean(ys)
        denom = sum((x - mx) ** 2 for x in xs)
        return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom if denom else 0.0

    slope_diff = slope(pre_trend_treated) - slope(pre_trend_control)
    parallel_ok = abs(slope_diff) <= 0.65
    overstatement = ((naive - did) / abs(did) * 100.0) if abs(did) > 1e-9 else 0.0

    return DidResult(
        naive_pre_post=round(naive, 3),
        did_estimate=round(did, 3),
        se_cluster=round(se_cl, 3),
        ci95_low=round(ci_lo, 3),
        ci95_high=round(ci_hi, 3),
        conservative_cfo_bound=round(max(0.0, ci_lo), 3),
        pre_trend_slope_diff=round(slope_diff, 3),
        parallel_trends_ok=parallel_ok,
        overstatement_pct=round(overstatement, 1),
    )


@dataclass(frozen=True)
class ExitGateCheck:
    gate_id: str
    control: str
    passed: bool
    evidence: str
    severity: str  # "blocker" or "major"


def audit_vendor_exit(checks: Sequence[ExitGateCheck]) -> dict:
    """Audit operational and contractual readiness for clean vendor exit / tech transfer."""
    total = len(checks)
    passed = sum(1 for c in checks if c.passed)
    blockers = [c.gate_id for c in checks if not c.passed and c.severity == "blocker"]
    majors = [c.gate_id for c in checks if not c.passed and c.severity == "major"]
    score = round(passed / total, 2) if total else 0.0
    status = "EXIT_READY" if not blockers and not majors else ("HOLD_BLOCKERS" if blockers else "CONDITIONAL")
    return {
        "total_gates": total,
        "passed_gates": passed,
        "readiness_score": score,
        "blocker_ids": blockers,
        "major_ids": majors,
        "status": status,
    }


@dataclass(frozen=True)
class OperatingModel2Y:
    model_name: str
    annual_decisions: int
    causal_value_per_decision_usd: float
    compute_usd_per_decision: float
    energy_kwh_per_1k_decisions: float
    energy_usd_per_kwh: float
    human_review_usd_per_decision: float
    annual_vendor_fee_usd: float
    annual_customer_ops_usd: float
    capability_retention_index: float  # 0.0 to 1.0


def evaluate_two_year_model(m: OperatingModel2Y) -> dict:
    """Compute 24-month fully loaded cost (including review & energy tie-in) and net causal value."""
    decisions_2y = m.annual_decisions * 2
    gross_causal_value = decisions_2y * m.causal_value_per_decision_usd
    compute_cost = decisions_2y * m.compute_usd_per_decision
    energy_kwh_2y = (decisions_2y / 1000.0) * m.energy_kwh_per_1k_decisions
    energy_cost = energy_kwh_2y * m.energy_usd_per_kwh
    review_cost = decisions_2y * m.human_review_usd_per_decision
    fixed_ops = 2.0 * (m.annual_vendor_fee_usd + m.annual_customer_ops_usd)
    total_cost_2y = compute_cost + energy_cost + review_cost + fixed_ops
    net_value_2y = gross_causal_value - total_cost_2y
    unit_loaded_cost = total_cost_2y / decisions_2y
    roi_multiple = gross_causal_value / total_cost_2y if total_cost_2y > 0 else 0.0
    return {
        "model": m.model_name,
        "decisions_2y": decisions_2y,
        "gross_causal_value_usd": round(gross_causal_value, 2),
        "total_cost_2y_usd": round(total_cost_2y, 2),
        "net_realized_value_2y_usd": round(net_value_2y, 2),
        "unit_loaded_cost_usd": round(unit_loaded_cost, 3),
        "energy_kwh_2y": round(energy_kwh_2y, 1),
        "roi_multiple": round(roi_multiple, 2),
        "capability_retention_index": m.capability_retention_index,
    }


def synthetic_ch26_fixtures():
    """Labeled synthetic Meridian Value & Exit Desk (case MV-2641, seed 26)."""
    # Minutes saved per case (lower cycle time -> higher positive minutes saved vs baseline)
    # Seasonal policy simplification improved control offices by +4.8 min even without AI!
    treated_pre = [11.8, 12.1, 11.9, 12.3, 12.0, 12.2, 11.7, 12.1, 12.0, 11.9, 12.2, 12.0]
    treated_post = [24.2, 23.8, 24.5, 24.1, 23.9, 24.4, 24.0, 24.3, 23.7, 24.1, 24.6, 24.0]
    control_pre = [11.9, 12.0, 12.1, 11.8, 12.2, 12.0, 11.9, 12.1, 12.0, 12.2, 11.8, 12.0]
    control_post = [16.6, 16.9, 16.7, 16.8, 17.0, 16.5, 16.9, 16.7, 16.8, 17.1, 16.6, 16.8]
    pre_trend_t = [11.7, 11.9, 12.0, 12.1, 12.0, 12.1]
    pre_trend_c = [11.8, 11.9, 12.0, 12.0, 12.1, 12.1]

    exit_v1_fail = [
        ExitGateCheck("EX-01", "Zero vendor-only production credentials", False, "2 vendor IAM keys still active", "blocker"),
        ExitGateCheck("EX-02", "Customer bus factor >= 2 certified engineers", False, "Only 1 engineer shadowed", "blocker"),
        ExitGateCheck("EX-03", "Verified AI DR restore drill (Sec 25.11)", False, "No customer-led restore yet", "blocker"),
        ExitGateCheck("EX-04", "Runbooks verified <= 90 days old", True, "Runbooks signed 22 days ago", "major"),
        ExitGateCheck("EX-05", "IP, prompts, AI-BOM & escrow export (Sec 22.17)", True, "SHA-256 bundle archived", "blocker"),
        ExitGateCheck("EX-06", "Customer-first primary paging active", False, "Vendor still L1 primary", "blocker"),
        ExitGateCheck("EX-07", "Solo customer incident & rollback drill", False, "Vendor drove last rollback", "major"),
        ExitGateCheck("EX-08", "Vendor data-sanitization certificate", True, "Draft certificate signed", "major"),
    ]
    exit_v2_pass = [
        ExitGateCheck("EX-01", "Zero vendor-only production credentials", True, "All vendor keys revoked & logged", "blocker"),
        ExitGateCheck("EX-02", "Customer bus factor >= 2 certified engineers", True, "3 customer engineers passed drill", "blocker"),
        ExitGateCheck("EX-03", "Verified AI DR restore drill (Sec 25.11)", True, "Vector + weights restored in 55m", "blocker"),
        ExitGateCheck("EX-04", "Runbooks verified <= 90 days old", True, "Verified during cold-start drill", "major"),
        ExitGateCheck("EX-05", "IP, prompts, AI-BOM & escrow export (Sec 22.17)", True, "CycloneDX + SHA-256 verified", "blocker"),
        ExitGateCheck("EX-06", "Customer-first primary paging active", True, "Customer L1/L2 live 21 days", "blocker"),
        ExitGateCheck("EX-07", "Solo customer incident & rollback drill", True, "Completed solo in 19 minutes", "major"),
        ExitGateCheck("EX-08", "Vendor data-sanitization certificate", True, "Countersigned & verified", "major"),
    ]

    # Using conservative CFO DiD value ($9.80/decision) over 180,000 decisions/year
    models = [
        OperatingModel2Y("Full Hand-Over", 180_000, 9.80, 0.14, 1.8, 0.15, 1.45, 0.0, 410_000.0, 0.92),
        OperatingModel2Y("Hybrid Retainer", 180_000, 9.80, 0.14, 1.8, 0.15, 1.45, 180_000.0, 290_000.0, 0.78),
        OperatingModel2Y("Managed Service", 180_000, 9.80, 0.14, 1.8, 0.15, 1.45, 620_000.0, 95_000.0, 0.24),
    ]
    return (treated_pre, treated_post, control_pre, control_post, pre_trend_t, pre_trend_c), exit_v1_fail, exit_v2_pass, models
