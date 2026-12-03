"""Statement of Work (SOW) acceptance checker, IP/commercial risk register, and delay-cost model.

Separates engineering-verifiable checks (testable criteria, dependency slip clauses,
data-boundary rules, exit handover artifacts) from legal conclusions that require counsel.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fieldkit.security import is_person


@dataclass(frozen=True)
class Milestone:
    mid: str
    name: str
    fee_usd: float
    acceptance_criterion: str       # must name a testable metric/artifact, not "satisfaction"
    deemed_acceptance_days: int | None
    payment_trigger: str            # "acceptance_signed", "deemed_or_signed", "customer_discretion", "milestone_date"
    dependencies: tuple[str, ...] = ()
    owner: str = ""


@dataclass(frozen=True)
class CustomerDependency:
    did: str
    description: str
    customer_owner: str
    due_day: int
    slip_remedy: str                # e.g. "day_for_day_schedule_and_burn_rate", "none"


@dataclass(frozen=True)
class ChangeRequest:
    cr_id: str
    title: str
    added_hours: float
    hourly_cost_usd: float
    hourly_bill_usd: float
    schedule_slip_days: int
    invalidates_gates: tuple[str, ...]
    signed_by_customer: bool = False
    signed_by_vendor: bool = False


@dataclass(frozen=True)
class SOWSpec:
    sow_id: str
    pricing_model: str              # "fixed_fee", "time_and_materials", "phased_fixed", "outcome_linked"
    total_fee_usd: float
    milestones: tuple[Milestone, ...]
    dependencies: tuple[CustomerDependency, ...]
    change_control_defined: bool
    exit_handover_days: int | None
    exit_artifacts: tuple[str, ...] = ()
    outcome_baseline_defined: bool = False
    outcome_floor_usd: float = 0.0


@dataclass(frozen=True)
class IPAllocation:
    asset_class: str                # "vendor_platform", "customer_configs", "prompts_workflows", "fine_tuned_weights", "model_outputs", "customer_data"
    owner: str                      # "vendor", "customer", "joint_ambiguous", "unspecified"
    training_prohibited: bool
    exportable_at_exit: bool


@dataclass(frozen=True)
class LiabilityProfile:
    contract_value_usd: float
    general_cap_usd: float | None
    super_cap_usd: float | None
    super_cap_scope: tuple[str, ...]
    indemnity_covers_third_party_ip: bool
    warranty_disclaimer_present: bool
    action_tier: str                # "read_draft", "bounded_write", "autonomous_financial"
    counsel_review_required: bool = True


@dataclass(frozen=True)
class RiskEntry:
    rid: str
    clause_ref: str
    category: str                   # "acceptance", "ip", "liability", "dependency", "pricing", "exit", "training_data"
    severity: str                   # "high", "medium", "low"
    engineering_finding: str
    owner: str
    legal_review_needed: bool
    mitigation: str = ""
    closed: bool = False


@dataclass(frozen=True)
class DelayScenario:
    name: str
    monthly_team_burn_usd: float
    contract_acv_usd: float
    delay_days: int
    annual_discount_rate: float     # e.g. 0.10
    redeployment_recovery_pct: float  # fraction of bench cost recovered (0.0 to 1.0)
    renewal_prob_drop_per_30d: float  # e.g. 0.03 per 30 days of delay
    base_renewal_prob: float
    year2_gross_profit_usd: float


@dataclass(frozen=True)
class DelayImpact:
    name: str
    delay_days: int
    unrecovered_carry_cost_usd: float
    deferred_revenue_pv_loss_usd: float
    expected_renewal_loss_usd: float
    total_commercial_impact_usd: float
    effective_renewal_prob: float


SUBJECTIVE_WORDS = ("satisfaction", "sole discretion", "reasonable opinion", "acceptable to buyer")
VALID_PRICING = ("fixed_fee", "time_and_materials", "phased_fixed", "outcome_linked")


def check_sow(spec: SOWSpec) -> dict:
    """Lint an SOW specification for acceptance traps, dependency exposure, and exit gaps."""
    findings: list[tuple[str, str, str]] = []
    if spec.pricing_model not in VALID_PRICING:
        findings.append(("SOW1_PRICING_MODEL", spec.sow_id, f"unknown pricing model '{spec.pricing_model}'"))

    dep_ids = {d.did for d in spec.dependencies}
    sum_fees = sum(m.fee_usd for m in spec.milestones)
    if abs(sum_fees - spec.total_fee_usd) > 1.0:
        findings.append((
            "SOW2_FEE_SUM_MISMATCH",
            spec.sow_id,
            f"milestone fees (${sum_fees:,.0f}) do not match total SOW fee (${spec.total_fee_usd:,.0f})",
        ))

    for m in spec.milestones:
        low = m.acceptance_criterion.lower()
        if not m.acceptance_criterion.strip() or any(w in low for w in SUBJECTIVE_WORDS):
            findings.append((
                "SOW3_SUBJECTIVE_ACCEPTANCE",
                m.mid,
                f"milestone '{m.name}' uses subjective or empty acceptance criterion",
            ))
        if m.payment_trigger == "customer_discretion":
            findings.append((
                "SOW4_DISCRETIONARY_PAYMENT",
                m.mid,
                f"milestone '{m.name}' ties payment (${m.fee_usd:,.0f}) to unilateral customer discretion",
            ))
        if m.deemed_acceptance_days is None or m.deemed_acceptance_days <= 0:
            findings.append((
                "SOW5_NO_DEEMED_ACCEPTANCE",
                m.mid,
                f"milestone '{m.name}' has no deemed-acceptance clock; silence freezes revenue",
            ))
        if not is_person(m.owner):
            findings.append(("SOW6_NO_MILESTONE_OWNER", m.mid, f"milestone '{m.name}' has no named approver"))
        for dep in m.dependencies:
            if dep not in dep_ids:
                findings.append(("SOW7_UNDECLARED_DEPENDENCY", m.mid, f"references undeclared dependency '{dep}'"))

    for d in spec.dependencies:
        if not is_person(d.customer_owner):
            findings.append(("SOW8_UNOWNED_DEPENDENCY", d.did, f"customer dependency '{d.did}' has no named owner"))
        if d.slip_remedy in ("", "none"):
            findings.append((
                "SOW9_NO_SLIP_REMEDY",
                d.did,
                f"dependency '{d.did}' has no excusable-delay or cost-adjustment remedy if customer slips",
            ))

    if not spec.change_control_defined:
        findings.append(("SOW10_NO_CHANGE_CONTROL", spec.sow_id, "no written change-request process in SOW"))

    if spec.pricing_model == "outcome_linked":
        if not spec.outcome_baseline_defined:
            findings.append((
                "SOW11_OUTCOME_NO_BASELINE",
                spec.sow_id,
                "outcome pricing lacks a pre-deployment baseline and causal attribution rule",
            ))
        if spec.outcome_floor_usd <= 0:
            findings.append((
                "SOW12_OUTCOME_NO_FLOOR",
                spec.sow_id,
                "outcome pricing has no fixed engineering cost floor",
            ))

    if spec.exit_handover_days is None or spec.exit_handover_days <= 0 or not spec.exit_artifacts:
        findings.append((
            "SOW13_INCOMPLETE_EXIT",
            spec.sow_id,
            "exit handover duration or exportable artifact list is missing",
        ))

    at_risk_fee = sum(
        m.fee_usd for m in spec.milestones
        if any(code in ("SOW3_SUBJECTIVE_ACCEPTANCE", "SOW4_DISCRETIONARY_PAYMENT", "SOW5_NO_DEEMED_ACCEPTANCE")
               and item == m.mid for code, item, _ in findings)
    )
    return {
        "sow_id": spec.sow_id,
        "pricing_model": spec.pricing_model,
        "total_fee_usd": spec.total_fee_usd,
        "at_risk_fee_usd": at_risk_fee,
        "finding_count": len(findings),
        "findings": findings,
        "pass": len(findings) == 0,
    }


def check_ip_and_risk(
    allocations: list[IPAllocation],
    liability: LiabilityProfile,
    risks: list[RiskEntry],
) -> dict:
    """Audit IP ownership matrix, training-data restrictions, liability boundaries, and risk register."""
    findings: list[tuple[str, str, str]] = []
    seen_classes = {a.asset_class for a in allocations}
    required_classes = {
        "vendor_platform",
        "customer_configs",
        "prompts_workflows",
        "fine_tuned_weights",
        "model_outputs",
        "customer_data",
    }
    for missing in sorted(required_classes - seen_classes):
        findings.append(("IP1_MISSING_CLASS", missing, f"IP schedule omits asset class '{missing}'"))

    for a in allocations:
        if a.owner in ("joint_ambiguous", "unspecified", ""):
            findings.append(("IP2_AMBIGUOUS_OWNERSHIP", a.asset_class, f"owner is '{a.owner}' (joint IP creates licensing deadlocks)"))
        if a.asset_class in ("customer_data", "model_outputs", "fine_tuned_weights") and not a.training_prohibited:
            findings.append((
                "IP3_TRAINING_UNRESTRICTED",
                a.asset_class,
                f"'{a.asset_class}' lacks explicit restriction against vendor cross-customer model training",
            ))
        if a.asset_class in ("customer_configs", "prompts_workflows", "customer_data") and not a.exportable_at_exit:
            findings.append((
                "IP4_EXIT_LOCKIN",
                a.asset_class,
                f"'{a.asset_class}' is not marked exportable at contract exit",
            ))

    if liability.general_cap_usd is None or liability.general_cap_usd <= 0:
        findings.append(("LIAB1_UNCAPPED", "general_cap", "general liability cap is uncapped or unspecified"))
    elif liability.general_cap_usd > 2.0 * liability.contract_value_usd:
        findings.append((
            "LIAB2_HIGH_GENERAL_CAP",
            "general_cap",
            f"general cap (${liability.general_cap_usd:,.0f}) exceeds 2x annual contract value (${liability.contract_value_usd:,.0f}); escalate to counsel",
        ))
    if liability.action_tier == "autonomous_financial" and liability.super_cap_usd is None:
        findings.append((
            "LIAB3_UNBOUNDED_AUTONOMOUS_RISK",
            "super_cap",
            "autonomous financial action tier lacks an explicit super-cap and action-bound indemnity structure",
        ))
    if not liability.warranty_disclaimer_present:
        findings.append((
            "LIAB4_NO_PROBABILISTIC_DISCLAIMER",
            "warranty",
            "contract omits explicit non-determinism / probabilistic-output warranty boundary for legal review",
        ))

    open_high = []
    for r in risks:
        if not is_person(r.owner):
            findings.append(("RISK1_UNOWNED", r.rid, f"risk '{r.rid}' has no named owner"))
        if not r.closed and r.severity == "high":
            open_high.append(r.rid)
            if not r.mitigation.strip():
                findings.append(("RISK2_HIGH_NO_MITIGATION", r.rid, f"open high-severity risk '{r.rid}' has no written mitigation"))

    return {
        "finding_count": len(findings),
        "findings": findings,
        "open_high_risks": open_high,
        "counsel_review_required": liability.counsel_review_required or any(r.legal_review_needed for r in risks),
        "pass": len(findings) == 0 and len(open_high) == 0,
    }


def compute_delay_impact(sc: DelayScenario) -> DelayImpact:
    """Compute exact commercial cost of procurement delay: carry cost + PV deferral + renewal erosion."""
    months = sc.delay_days / 30.0
    carry = sc.monthly_team_burn_usd * months * (1.0 - sc.redeployment_recovery_pct)
    # Present value loss of deferring contract ACV cashflow by delay_days/365 years
    years = sc.delay_days / 365.0
    pv_loss = sc.contract_acv_usd * (1.0 - 1.0 / ((1.0 + sc.annual_discount_rate) ** years))
    # Expected renewal probability erosion due to delayed realized value before year-1 renewal window
    eff_prob = max(0.0, sc.base_renewal_prob - sc.renewal_prob_drop_per_30d * months)
    renewal_loss = (sc.base_renewal_prob - eff_prob) * sc.year2_gross_profit_usd
    total = carry + pv_loss + renewal_loss
    return DelayImpact(
        name=sc.name,
        delay_days=sc.delay_days,
        unrecovered_carry_cost_usd=round(carry, 2),
        deferred_revenue_pv_loss_usd=round(pv_loss, 2),
        expected_renewal_loss_usd=round(renewal_loss, 2),
        total_commercial_impact_usd=round(total, 2),
        effective_renewal_prob=round(eff_prob, 4),
    )
