"""fieldkit.delivery_ops (DE-025, Backfill B2): mid-engagement change control and multi-party SI delivery checks.

All fixtures in this module belong to the labeled synthetic Redbridge Delivery Desk (case B2-0825, seed 25).
They add zero engagement days to Caldwell, Greystone, Pennant, or Harbourline.
"""
from __future__ import annotations

from dataclasses import dataclass
from fieldkit.security import is_person
from fieldkit.procurement.gate_fsm import CHANGE_IMPACTS


@dataclass(frozen=True)
class ScopeChangeRequest:
    cr_id: str
    title: str
    added_hours: float
    hourly_cost_usd: float
    hourly_bill_usd: float
    schedule_slip_days: int
    change_class: str              # must exist in CHANGE_IMPACTS
    requested_by: str
    approved_by_customer: str
    approved_by_vendor: str
    written_tradeoff: str          # "expand_budget_and_date", "swap_equal_scope", "defer_to_phase2", "none"
    pricing_model: str = "fixed_fee"


def evaluate_change_request(cr: ScopeChangeRequest) -> dict:
    """Validate a mid-engagement scope change request and compute margin & gate impact."""
    findings: list[tuple[str, str]] = []
    if cr.change_class not in CHANGE_IMPACTS:
        findings.append(("CR1_UNKNOWN_CLASS", f"unknown change class '{cr.change_class}'"))
    if cr.added_hours <= 0:
        findings.append(("CR2_INVALID_HOURS", "added_hours must be positive"))
    if not is_person(cr.requested_by):
        findings.append(("CR3_UNNAMED_REQUESTER", "requester must be a named individual"))
    if not is_person(cr.approved_by_customer) or not is_person(cr.approved_by_vendor):
        findings.append(("CR4_MISSING_DUAL_SIGNOFF", "CR requires named customer and vendor approvers"))
    if cr.written_tradeoff in ("", "none"):
        findings.append(("CR5_UNPRICED_SCOPE_CREEP", "no explicit budget, schedule, or scope-swap tradeoff recorded"))

    cost = round(cr.added_hours * cr.hourly_cost_usd, 2)
    bill = round(cr.added_hours * cr.hourly_bill_usd, 2) if cr.written_tradeoff == "expand_budget_and_date" else 0.0
    net_delta = round(bill - cost, 2) if cr.written_tradeoff != "defer_to_phase2" else 0.0
    if cr.pricing_model == "fixed_fee" and cr.written_tradeoff == "none":
        findings.append(("CR6_UNFUNDED_FIXED_FEE_BURN", f"absorbing {cr.added_hours:.0f}h burns ${cost:,.2f} straight from gross margin"))

    gates = list(CHANGE_IMPACTS.get(cr.change_class, ()))
    return {
        "cr_id": cr.cr_id,
        "added_cost_usd": cost,
        "billed_revenue_usd": bill,
        "net_margin_delta_usd": net_delta,
        "schedule_slip_days": cr.schedule_slip_days,
        "invalidated_gates": gates,
        "findings": findings,
        "pass": len(findings) == 0,
    }


@dataclass(frozen=True)
class InterfaceOwnership:
    interface_id: str
    name: str
    responsible_firm: str          # "vendor", "customer_si", "customer_it", "shared_ambiguous"
    accountable_person: str
    triage_sla_hours: int
    contract_stub_available: bool
    escalation_path: str


def audit_multiparty_raci(interfaces: list[InterfaceOwnership]) -> dict:
    """Lint cross-firm RACI ownership across vendor, customer SI, and customer IT."""
    findings: list[tuple[str, str, str]] = []
    for itf in interfaces:
        if itf.responsible_firm in ("shared_ambiguous", "", "tbd"):
            findings.append(("MP1_AMBIGUOUS_FIRM", itf.interface_id, "single responsible firm not assigned"))
        if not is_person(itf.accountable_person):
            findings.append(("MP2_NO_ACCOUNTABLE_PERSON", itf.interface_id, f"accountable '{itf.accountable_person}' is not a named individual"))
        if itf.triage_sla_hours <= 0 or itf.triage_sla_hours > 24:
            findings.append(("MP3_BAD_TRIAGE_SLA", itf.interface_id, f"triage SLA {itf.triage_sla_hours}h outside 1..24h bound"))
        if itf.responsible_firm != "vendor" and not itf.contract_stub_available:
            findings.append(("MP4_NO_CONTRACT_STUB", itf.interface_id, "upstream external interface lacks recorded test stub to decouple vendor milestones"))
        if not itf.escalation_path.strip():
            findings.append(("MP5_NO_ESCALATION", itf.interface_id, "no cross-firm executive escalation path named"))
    return {
        "interface_count": len(interfaces),
        "finding_count": len(findings),
        "findings": findings,
        "pass": len(findings) == 0,
    }


def synthetic_b2_fixtures():
    """Labeled synthetic Redbridge Delivery Desk (case B2-0825, seed 25)."""
    cr_bad = ScopeChangeRequest(
        "CR-01-v1", "Add legacy ERP write-back mid-sprint", 140.0, 175.0, 260.0, 21,
        "new_write_tool_or_connector", "Ops Team", "", "Maya Lin", "none", "fixed_fee"
    )
    cr_good = ScopeChangeRequest(
        "CR-01-v2", "Add legacy ERP write-back via funded CR", 140.0, 175.0, 260.0, 21,
        "new_write_tool_or_connector", "Rachel Gomez", "Hannah Park", "Maya Lin", "expand_budget_and_date", "fixed_fee"
    )
    raci_bad = [
        InterfaceOwnership("IF-01", "ERP Claims Adapter", "shared_ambiguous", "SI Integration Team", 48, False, ""),
        InterfaceOwnership("IF-02", "SSO Token Broker", "customer_it", "Devon Brooks", 8, False, "CIO Desk"),
        InterfaceOwnership("IF-03", "AI Extraction API", "vendor", "Maya Lin", 4, True, "VP Eng"),
    ]
    raci_good = [
        InterfaceOwnership("IF-01", "ERP Claims Adapter", "customer_si", "Rajiv Mehta", 8, True, "Joint Steering Committee"),
        InterfaceOwnership("IF-02", "SSO Token Broker", "customer_it", "Devon Brooks", 8, True, "CIO Desk"),
        InterfaceOwnership("IF-03", "AI Extraction API", "vendor", "Maya Lin", 4, True, "VP Eng"),
    ]
    return cr_bad, cr_good, raci_bad, raci_good
