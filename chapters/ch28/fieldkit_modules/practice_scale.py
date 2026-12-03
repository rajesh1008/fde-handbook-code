"""Chapter 28 (DE-031): Pricing models, partner/channel ecosystems, Gap K productization
and cross-customer reuse, internal FDE tooling/DX, and field-to-product feedback loops.

All built-in fixtures belong to the labeled synthetic Ironwood Scaling Desk (case IS-2846, seed 28)
and add zero engagement days to Caldwell Mutual, Greystone Health, Pennant Logistics, or Harbourline Bank.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class PricingModelCase:
    model_name: str
    annual_contract_value_usd: float
    implementation_cost_usd: float
    annual_inference_cost_usd: float
    channel_fee_pct: float  # e.g., cloud marketplace 3% or reseller 18%
    outcome_variance_downside_usd: float


def evaluate_pricing_model(c: PricingModelCase) -> dict:
    """Compute Year-1 net revenue, gross margin, and downside-adjusted margin across pricing & channel models."""
    channel_fee = c.annual_contract_value_usd * c.channel_fee_pct
    net_rev = c.annual_contract_value_usd - channel_fee
    cogs = c.implementation_cost_usd + c.annual_inference_cost_usd
    base_margin = (net_rev - cogs) / net_rev if net_rev > 0 else 0.0
    stress_rev = max(1.0, net_rev - c.outcome_variance_downside_usd)
    stress_margin = (stress_rev - cogs) / stress_rev
    return {
        "model": c.model_name,
        "net_revenue_usd": round(net_rev, 2),
        "base_gross_margin_pct": round(base_margin * 100.0, 1),
        "stress_gross_margin_pct": round(stress_margin * 100.0, 1),
        "channel_fee_usd": round(channel_fee, 2),
    }


@dataclass(frozen=True)
class ProductizationCandidate:
    asset_name: str
    distinct_customers_seen: int
    hours_saved_per_deployment: float
    projected_deployments_12m: int
    build_and_maintain_hours_12m: float
    clean_ip_zero_customer_exclusivity: bool
    documented_contract_and_tests: bool


def evaluate_productization_gate(a: ProductizationCandidate) -> dict:
    """Gap K Rule-of-Three productization & cross-customer reuse ROI gate (PR-01..PR-04)."""
    reasons = []
    if a.distinct_customers_seen < 3:
        reasons.append(f"PR-01 seen at only {a.distinct_customers_seen} customers (< 3 rule-of-three threshold)")
    saved_12m = a.hours_saved_per_deployment * a.projected_deployments_12m
    payback_ratio = saved_12m / max(1.0, a.build_and_maintain_hours_12m)
    if payback_ratio < 2.0:
        reasons.append(f"PR-02 12-month reuse ROI {payback_ratio:.2f}x < 2.0x payback hurdle")
    if not a.clean_ip_zero_customer_exclusivity:
        reasons.append("PR-03 contaminated by customer-exclusive IP clause (Sec 22.17)")
    if not a.documented_contract_and_tests:
        reasons.append("PR-04 missing versioned schema contract and automated tests")
    decision = "PRODUCTIZE" if not reasons else ("PLAYBOOK_ONLY" if a.distinct_customers_seen == 2 and a.clean_ip_zero_customer_exclusivity else "KEEP_BESPOKE")
    return {
        "asset": a.asset_name,
        "decision": decision,
        "hours_saved_12m": round(saved_12m, 1),
        "payback_ratio": round(payback_ratio, 2),
        "reasons": reasons,
    }


@dataclass(frozen=True)
class DxTelemetrySnapshot:
    phase: str
    hours_to_first_sandbox: float
    hours_to_eval_harness: float
    connector_scaffold_hours: float
    field_to_product_triage_days: float


def audit_internal_dx(d: DxTelemetrySnapshot) -> dict:
    """Audit internal FDE Developer Experience (DX) and field-to-product feedback loop SLA."""
    total_setup = d.hours_to_first_sandbox + d.hours_to_eval_harness + d.connector_scaffold_hours
    findings = []
    if d.hours_to_first_sandbox > 4.0:
        findings.append(f"DX-01 sandbox bootstrap {d.hours_to_first_sandbox}h > 4h target")
    if d.hours_to_eval_harness > 8.0:
        findings.append(f"DX-02 eval scaffold {d.hours_to_eval_harness}h > 8h target")
    if d.field_to_product_triage_days > 10.0:
        findings.append(f"DX-03 field-to-product triage {d.field_to_product_triage_days}d > 10d SLA")
    return {
        "phase": d.phase,
        "total_setup_hours": round(total_setup, 1),
        "triage_days": d.field_to_product_triage_days,
        "healthy": len(findings) == 0,
        "findings": findings,
    }


def synthetic_ch28_fixtures():
    """Labeled synthetic Ironwood Scaling Desk (case IS-2846, seed 28)."""
    pricing = [
        PricingModelCase("Seat + Impl Fee (Direct)", 480_000, 145_000, 38_000, 0.0, 0.0),
        PricingModelCase("Usage + Platform (Cloud Mkt 3%)", 520_000, 145_000, 52_000, 0.03, 45_000),
        PricingModelCase("Hybrid Base + Outcome Cap", 560_000, 145_000, 48_000, 0.03, 75_000),
        PricingModelCase("Pure Outcome + SI Reseller 18%", 620_000, 145_000, 54_000, 0.18, 220_000),
    ]
    assets = [
        ProductizationCandidate("One-Off Mainframe Screen Parser", 1, 90.0, 1, 160.0, True, False),
        ProductizationCandidate("Claims-Specific Custom Ruleset", 3, 120.0, 5, 180.0, False, True),
        ProductizationCandidate("OTel GenAI + Evidence-Pack SDK", 5, 140.0, 8, 320.0, True, True),
    ]
    dx_v1 = DxTelemetrySnapshot("v1 Ad-Hoc Copy-Paste", 18.0, 26.0, 32.0, 29.0)
    dx_v2 = DxTelemetrySnapshot("v2 Golden FDE IDP", 2.5, 5.0, 6.5, 6.0)
    return pricing, assets, dx_v1, dx_v2
