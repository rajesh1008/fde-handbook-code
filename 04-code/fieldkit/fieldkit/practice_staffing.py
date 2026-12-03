"""Chapter 27 (DE-030): FDE practice staffing, utilization capacity planning (Gap K),
role sustainability / burnout guardrails, and Principal mentoring rubrics.

All built-in fixtures belong to the labeled synthetic Northbridge Practice Desk (case NP-2744, seed 27)
and add zero engagement days to Caldwell Mutual, Greystone Health, Pennant Logistics, or Harbourline Bank.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class FdeCapacityPlan:
    plan_name: str
    headcount: int
    available_hours_per_quarter: float
    billable_customer_hours: float
    reuse_platform_hours: float
    mentoring_hiring_hours: float
    bench_transition_hours: float
    procurement_slip_demand_hours: float


def evaluate_utilization_plan(p: FdeCapacityPlan) -> dict:
    """Evaluate practice capacity, billable utilization band, and burnout / bench-starvation risk."""
    total_cap = p.headcount * p.available_hours_per_quarter
    billable_util = p.billable_customer_hours / total_cap
    reuse_share = p.reuse_platform_hours / total_cap
    mentor_share = p.mentoring_hiring_hours / total_cap
    bench_share = p.bench_transition_hours / total_cap
    total_allocated = p.billable_customer_hours + p.reuse_platform_hours + p.mentoring_hiring_hours
    overload_ratio = total_allocated / total_cap

    findings = []
    if billable_util > 0.78:
        findings.append(f"ST-01 billable utilization {billable_util:.1%} > 78% burnout ceiling")
    if billable_util < 0.62:
        findings.append(f"ST-02 billable utilization {billable_util:.1%} < 62% margin floor")
    if reuse_share < 0.08:
        findings.append(f"ST-03 reuse/platform share {reuse_share:.1%} < 8% (practice cannot compound)")
    if mentor_share < 0.06:
        findings.append(f"ST-04 mentoring/hiring share {mentor_share:.1%} < 6% (career ladder stalls)")
    if p.bench_transition_hours < p.procurement_slip_demand_hours:
        findings.append(
            f"ST-05 bench buffer {p.bench_transition_hours:.0f}h < procurement slip demand {p.procurement_slip_demand_hours:.0f}h"
        )
    if overload_ratio > 0.92:
        findings.append(f"ST-06 total load {overload_ratio:.1%} > 92% sustainable capacity")

    return {
        "plan": p.plan_name,
        "billable_util": round(billable_util, 3),
        "reuse_share": round(reuse_share, 3),
        "mentor_share": round(mentor_share, 3),
        "bench_share": round(bench_share, 3),
        "overload_ratio": round(overload_ratio, 3),
        "healthy": len(findings) == 0,
        "findings": findings,
    }


@dataclass(frozen=True)
class EngineerSustainabilityRow:
    engineer_id: str
    level: str
    travel_nights_per_month: int
    after_hours_pages_per_month: int
    consecutive_high_friction_quarters: int
    solo_without_pod: bool
    has_mentor_or_mentee_pair: bool


def audit_sustainability(rows: Sequence[EngineerSustainabilityRow]) -> dict:
    """Audit FDE burnout risk across travel, after-hours load, solo isolation, and rotation cadence."""
    flagged = []
    for r in rows:
        risks = []
        if r.travel_nights_per_month > 8:
            risks.append(f"travel={r.travel_nights_per_month}/mo>8")
        if r.after_hours_pages_per_month > 6:
            risks.append(f"pages={r.after_hours_pages_per_month}/mo>6")
        if r.consecutive_high_friction_quarters > 2:
            risks.append(f"quarters={r.consecutive_high_friction_quarters}>2")
        if r.solo_without_pod:
            risks.append("solo_no_pod")
        if not r.has_mentor_or_mentee_pair:
            risks.append("unpaired_mentoring")
        if risks:
            flagged.append({"engineer_id": r.engineer_id, "level": r.level, "risks": risks})
    return {
        "total_engineers": len(rows),
        "at_risk_count": len(flagged),
        "healthy_ratio": round((len(rows) - len(flagged)) / len(rows), 2) if rows else 1.0,
        "flagged": flagged,
    }


def synthetic_ch27_fixtures():
    """Labeled synthetic Northbridge Practice Desk (case NP-2744, seed 27)."""
    # 10 FDEs × 450 available hours/quarter = 4,500 capacity hours
    overbooked = FdeCapacityPlan("Overbooked 88% Mandate", 10, 450.0, 3960.0, 180.0, 135.0, 225.0, 480.0)
    balanced = FdeCapacityPlan("Balanced 72% Pod Model", 10, 450.0, 3240.0, 450.0, 315.0, 495.0, 480.0)
    underbooked = FdeCapacityPlan("Underutilized 54% Bench", 10, 450.0, 2430.0, 450.0, 315.0, 1305.0, 480.0)

    roster_v1 = [
        EngineerSustainabilityRow("FDE-01", "Principal", 12, 9, 3, False, True),
        EngineerSustainabilityRow("FDE-02", "Senior", 10, 8, 3, True, False),
        EngineerSustainabilityRow("FDE-03", "Senior", 6, 4, 1, False, True),
        EngineerSustainabilityRow("FDE-04", "Mid", 9, 2, 2, True, False),
        EngineerSustainabilityRow("FDE-05", "Mid", 5, 3, 1, False, True),
    ]
    roster_v2 = [
        EngineerSustainabilityRow("FDE-01", "Principal", 6, 3, 1, False, True),
        EngineerSustainabilityRow("FDE-02", "Senior", 6, 4, 1, False, True),
        EngineerSustainabilityRow("FDE-03", "Senior", 5, 3, 1, False, True),
        EngineerSustainabilityRow("FDE-04", "Mid", 4, 2, 1, False, True),
        EngineerSustainabilityRow("FDE-05", "Mid", 4, 2, 1, False, True),
    ]
    return [overbooked, balanced, underbooked], roster_v1, roster_v2
