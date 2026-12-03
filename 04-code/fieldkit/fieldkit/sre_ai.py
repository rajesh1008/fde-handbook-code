"""fieldkit.sre_ai (DE-027, Chapter 25): OpenTelemetry GenAI semantic-convention span validator (Gap A),
multi-window quality & reviewer-queue SLO error-budget burn alerts, production drift & recalibration monitor,
and AI disaster recovery (RPO/RTO) verification for vector indexes, model weights, and durable journals.

All fixtures belong to the labeled synthetic Northstar Ops Desk (case NS-2542, seed 25).
Zero engagement days added to Caldwell, Greystone, Pennant, or Harbourline.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from fieldkit.security import is_person

CASE_ID = "NS-2542"
DESK_NAME = "Northstar Ops Desk (labeled synthetic, seed 25)"

# Core OpenTelemetry GenAI Semantic Convention attributes (checked Dec 2026)
REQUIRED_GENAI_ATTRS = (
    "gen_ai.system",
    "gen_ai.request.model",
    "gen_ai.response.model",
    "gen_ai.usage.input_tokens",
    "gen_ai.usage.output_tokens",
    "gen_ai.operation.name",
)


@dataclass(frozen=True)
class GenAISpan:
    span_id: str
    trace_id: str
    parent_id: str | None
    attributes: dict
    prompt_pii_redacted: bool
    latency_ms: float


def lint_genai_trace(spans: list[GenAISpan]) -> dict:
    """Validate OpenTelemetry GenAI span completeness, trace continuity, and PII redaction."""
    ids = {s.span_id for s in spans}
    findings: list[tuple[str, str, str]] = []
    for sp in spans:
        if sp.parent_id and sp.parent_id not in ids:
            findings.append(("OTEL1_ORPHAN_SPAN", sp.span_id, f"parent '{sp.parent_id}' missing from trace"))
        missing = [a for a in REQUIRED_GENAI_ATTRS if a not in sp.attributes or sp.attributes[a] in ("", None)]
        if missing:
            findings.append(("OTEL2_MISSING_GENAI_ATTRS", sp.span_id, "missing: " + ", ".join(missing)))
        if not sp.prompt_pii_redacted:
            findings.append(("OTEL3_RAW_PII_IN_TRACE", sp.span_id, "span exports unredacted prompt/response PII"))
        if sp.attributes.get("gen_ai.usage.input_tokens", 0) < 0 or sp.attributes.get("gen_ai.usage.output_tokens", 0) < 0:
            findings.append(("OTEL4_BAD_TOKEN_COUNT", sp.span_id, "negative token count"))
    return {"span_count": len(spans), "finding_count": len(findings), "findings": findings, "pass": len(findings) == 0}


@dataclass(frozen=True)
class QualitySLO:
    name: str
    target: float                  # e.g. 0.96 (4% error budget)
    window_days: int               # e.g. 30
    short_window_error_rate: float # e.g. 1h burn
    long_window_error_rate: float  # e.g. 6h burn


def evaluate_burn_rate(slo: QualitySLO) -> dict:
    """Compute multi-window error-budget burn rate and page/ticket action (Google SRE Workbook pattern)."""
    budget = 1.0 - slo.target
    short_burn = slo.short_window_error_rate / budget if budget > 0 else float("inf")
    long_burn = slo.long_window_error_rate / budget if budget > 0 else float("inf")
    # Standard multi-window alerting: >14.4x burns 2% budget in 1h (page); >6x burns 5% in 6h (page); >3x ticket
    if short_burn >= 14.4 and long_burn >= 14.4:
        action = "PAGE_SEV1_FAST_BURN"
    elif short_burn >= 6.0 and long_burn >= 6.0:
        action = "PAGE_SEV2_SUSTAINED_BURN"
    elif long_burn >= 3.0:
        action = "TICKET_SLOW_BURN"
    else:
        action = "OK"
    hours_to_exhaust = (slo.window_days * 24.0) / long_burn if long_burn > 0 else float("inf")
    return {
        "name": slo.name,
        "error_budget": round(budget, 4),
        "short_burn": round(short_burn, 2),
        "long_burn": round(long_burn, 2),
        "hours_to_exhaust": round(hours_to_exhaust, 1) if math.isfinite(hours_to_exhaust) else None,
        "action": action,
    }


@dataclass(frozen=True)
class DRComponent:
    name: str                      # e.g. "vector_index", "model_weights", "durable_journal", "eval_gold_set"
    rpo_target_min: int
    rpo_measured_min: int
    rto_target_min: int
    rto_measured_min: int
    cross_region_replica: bool
    last_restore_drill_days: int
    max_drill_age_days: int
    owner: str


def audit_ai_disaster_recovery(components: list[DRComponent]) -> dict:
    """Audit AI-specific DR readiness (vector indexes, model artifacts, durable journals, gold sets)."""
    findings: list[tuple[str, str, str]] = []
    for c in components:
        if c.rpo_measured_min > c.rpo_target_min:
            findings.append(("DR1_RPO_BREACH", c.name, f"measured RPO {c.rpo_measured_min}m > target {c.rpo_target_min}m"))
        if c.rto_measured_min > c.rto_target_min:
            findings.append(("DR2_RTO_BREACH", c.name, f"measured RTO {c.rto_measured_min}m > target {c.rto_target_min}m"))
        if not c.cross_region_replica:
            findings.append(("DR3_SINGLE_REGION", c.name, "no cross-region backup/replica inside approved residency zone"))
        if c.last_restore_drill_days > c.max_drill_age_days:
            findings.append(("DR4_UNTESTED_RESTORE", c.name, f"last restore drill {c.last_restore_drill_days}d ago (> {c.max_drill_age_days}d)"))
        if not is_person(c.owner):
            findings.append(("DR5_UNNAMED_OWNER", c.name, "DR component lacks a named individual owner"))
    return {"component_count": len(components), "finding_count": len(findings), "findings": findings, "pass": len(findings) == 0}


def synthetic_sre_fixtures():
    """Labeled synthetic Northstar Ops Desk (case NS-2542, seed 25)."""
    bad_spans = [
        GenAISpan("sp-root", "tr-1", None, {"gen_ai.system": "vllm", "gen_ai.request.model": "clinical-8b"}, False, 420.0),
        GenAISpan("sp-tool", "tr-1", "sp-missing", {"gen_ai.system": "mcp", "gen_ai.operation.name": "tool_call"}, True, 85.0),
    ]
    good_spans = [
        GenAISpan("sp-root", "tr-1", None, {
            "gen_ai.system": "vllm", "gen_ai.request.model": "clinical-8b@sha256:98ab",
            "gen_ai.response.model": "clinical-8b@sha256:98ab", "gen_ai.usage.input_tokens": 1420,
            "gen_ai.usage.output_tokens": 310, "gen_ai.operation.name": "chat",
        }, True, 410.0),
        GenAISpan("sp-tool", "tr-1", "sp-root", {
            "gen_ai.system": "mcp", "gen_ai.request.model": "ehr-mcp@1.2.0",
            "gen_ai.response.model": "ehr-mcp@1.2.0", "gen_ai.usage.input_tokens": 120,
            "gen_ai.usage.output_tokens": 90, "gen_ai.operation.name": "execute_tool",
        }, True, 78.0),
    ]
    slos = [
        QualitySLO("Availability (HTTP 2xx)", 0.995, 30, 0.002, 0.002),
        QualitySLO("Citation Groundedness Quality", 0.96, 30, 0.28, 0.26),         # 6.5x burn -> PAGE_SEV2!
        QualitySLO("Schema Contract Validity", 0.99, 30, 0.16, 0.15),             # 15x burn -> PAGE_SEV1!
        QualitySLO("Ch 18 Reviewer Queue Wait <=4h", 0.95, 30, 0.18, 0.17),       # 3.4x burn -> TICKET_SLOW_BURN
    ]
    dr_bad = [
        DRComponent("vector_index", 60, 1440, 120, 480, False, 210, 90, "Infra Team"),
        DRComponent("model_weights", 60, 30, 60, 180, False, 150, 90, "Maya Lin"),
        DRComponent("durable_journal", 5, 15, 30, 25, True, 20, 90, "Maya Lin"),
        DRComponent("eval_gold_set", 1440, 60, 240, 60, True, 45, 90, "Owen Cho"),
    ]
    dr_good = [
        DRComponent("vector_index", 60, 30, 120, 55, True, 28, 90, "Victor Alvarez"),
        DRComponent("model_weights", 60, 15, 60, 35, True, 28, 90, "Maya Lin"),
        DRComponent("durable_journal", 5, 1, 30, 12, True, 14, 90, "Maya Lin"),
        DRComponent("eval_gold_set", 1440, 60, 240, 40, True, 28, 90, "Owen Cho"),
    ]
    return bad_spans, good_spans, slos, dr_bad, dr_good
