"""Backfill B3 (DE-029): Data contracts (Ch 11), labeling ops & multilingual eval (Ch 15/12),
preference-tuning boundaries, GPU capacity & inference energy accounting (Ch 17).

All built-in fixtures belong to the labeled synthetic Cinderbridge Operations Desk (case B3-1529, seed 29)
and add zero engagement days to Caldwell Mutual, Greystone Health, Pennant Logistics, or Harbourline Bank.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class DataContractCheck:
    producer: str
    schema_version: str
    expected_major: int
    freshness_lag_min: float
    freshness_sla_min: float
    null_rate: float
    null_sla: float
    unknown_enum_count: int


def validate_data_contract(c: DataContractCheck) -> dict:
    """Validate producer-side AI data contract (Ch 11 Sec 11.30, reusing 19.8 SemVer rules)."""
    major = int(c.schema_version.split(".")[0])
    violations = []
    if major != c.expected_major:
        violations.append(f"DC-01 breaking major schema version {c.schema_version} != {c.expected_major}.x")
    if c.freshness_lag_min > c.freshness_sla_min:
        violations.append(f"DC-02 freshness breach {c.freshness_lag_min}m > {c.freshness_sla_min}m")
    if c.null_rate > c.null_sla:
        violations.append(f"DC-03 null rate {c.null_rate:.3f} > {c.null_sla:.3f}")
    if c.unknown_enum_count > 0:
        violations.append(f"DC-04 {c.unknown_enum_count} unmapped enum values")
    return {
        "producer": c.producer,
        "status": "PASS" if not violations else "QUARANTINE",
        "violations": violations,
    }


@dataclass(frozen=True)
class LabelingBatch:
    vendor: str
    guideline_version: str
    items_labeled: int
    gold_catch_accuracy: float
    inter_annotator_kappa: float
    cost_per_item_usd: float
    rework_rate: float


def audit_labeling_batch(b: LabelingBatch, min_catch: float = 0.92, min_kappa: float = 0.78) -> dict:
    """Audit scaled labeling batch quality and compute effective cost per verified label."""
    findings = []
    if b.gold_catch_accuracy < min_catch:
        findings.append(f"LB-01 gold catch {b.gold_catch_accuracy:.2f} < {min_catch:.2f}")
    if b.inter_annotator_kappa < min_kappa:
        findings.append(f"LB-02 kappa {b.inter_annotator_kappa:.2f} < {min_kappa:.2f}")
    effective_cost = b.cost_per_item_usd / max(0.05, 1.0 - b.rework_rate)
    return {
        "vendor": b.vendor,
        "guideline_version": b.guideline_version,
        "accepted": len(findings) == 0,
        "findings": findings,
        "effective_cost_per_verified_usd": round(effective_cost, 2),
    }


@dataclass(frozen=True)
class LocaleEvalRow:
    locale: str
    n_items: int
    accuracy: float
    abstention_rate: float
    p95_latency_ms: int
    token_multiplier: float


def evaluate_multilingual_gate(
    rows: Sequence[LocaleEvalRow],
    min_accuracy: float = 0.86,
    max_gap_vs_en: float = 0.05,
    max_p95_ms: int = 2400,
) -> dict:
    """Enforce per-locale parity release gate (never letting English average hide locale failure)."""
    en = next((r for r in rows if r.locale.startswith("en")), rows[0])
    total_n = sum(r.n_items for r in rows)
    weighted_avg = sum(r.accuracy * r.n_items for r in rows) / total_n
    failures = []
    for r in rows:
        if r.accuracy < min_accuracy:
            failures.append(f"{r.locale}: accuracy {r.accuracy:.3f} < {min_accuracy:.2f}")
        if (en.accuracy - r.accuracy) > max_gap_vs_en:
            failures.append(f"{r.locale}: parity gap {(en.accuracy - r.accuracy):.3f} > {max_gap_vs_en:.2f}")
        if r.p95_latency_ms > max_p95_ms:
            failures.append(f"{r.locale}: p95 {r.p95_latency_ms}ms > {max_p95_ms}ms")
    return {
        "weighted_average_accuracy": round(weighted_avg, 4),
        "gate_pass": len(failures) == 0,
        "failures": failures,
    }


def preference_tuning_gate(
    sft_gap_closed: bool,
    verified_pref_pairs: int,
    eval_reward_hacking_harness: bool,
    owner_governance_signoff: bool,
) -> dict:
    """Decision gate for DPO/RLHF preference tuning (Ch 17 Sec 17.14): default NO unless justified."""
    reasons = []
    if sft_gap_closed:
        reasons.append("PT-01 deterministic guardrails + RAG/SFT already satisfy contract; do not preference-tune")
    if verified_pref_pairs < 5000:
        reasons.append(f"PT-02 insufficient expert preference pairs ({verified_pref_pairs} < 5,000)")
    if not eval_reward_hacking_harness:
        reasons.append("PT-03 missing out-of-distribution reward-hacking & alignment-tax eval suite")
    if not owner_governance_signoff:
        reasons.append("PT-04 missing model-risk & safety sign-off for post-training weight changes")
    return {"allow_preference_tuning": len(reasons) == 0, "reasons": reasons}


@dataclass(frozen=True)
class InferenceEnergyProfile:
    config_name: str
    watts_per_gpu: float
    gpus_active: int
    decisions_per_hour: float
    pue: float
    grid_gco2e_per_kwh: float
    electricity_usd_per_kwh: float


def compute_inference_energy(p: InferenceEnergyProfile, annual_decisions: int = 180_000) -> dict:
    """Compute telemetry-based energy (Wh/decision, kWh/1k decisions) and carbon footprint."""
    kw_it = (p.watts_per_gpu * p.gpus_active) / 1000.0
    kw_facility = kw_it * p.pue
    kwh_per_decision = kw_facility / p.decisions_per_hour
    kwh_per_1k = kwh_per_decision * 1000.0
    annual_kwh = kwh_per_decision * annual_decisions
    annual_kg_co2e = (annual_kwh * p.grid_gco2e_per_kwh) / 1000.0
    annual_elec_usd = annual_kwh * p.electricity_usd_per_kwh
    return {
        "config": p.config_name,
        "kwh_per_1k_decisions": round(kwh_per_1k, 2),
        "annual_kwh": round(annual_kwh, 1),
        "annual_kg_co2e": round(annual_kg_co2e, 1),
        "annual_electricity_usd": round(annual_elec_usd, 2),
    }


def synthetic_b3_fixtures():
    """Labeled synthetic Cinderbridge Operations Desk (case B3-1529, seed 29)."""
    dc_bad = DataContractCheck("erp-invoices-v2", "2.0.0", 1, 74.0, 30.0, 0.082, 0.02, 3)
    dc_good = DataContractCheck("erp-invoices-v1", "1.4.2", 1, 11.0, 30.0, 0.004, 0.02, 0)

    lb_bad = LabelingBatch("Vendor-A-General", "g-1.2", 4000, 0.84, 0.63, 2.40, 0.34)
    lb_good = LabelingBatch("Vendor-B-Domain", "g-2.1", 4000, 0.96, 0.85, 3.80, 0.06)

    locales_v1 = [
        LocaleEvalRow("en-US", 800, 0.94, 0.04, 1420, 1.00),
        LocaleEvalRow("es-MX", 250, 0.90, 0.06, 1610, 1.24),
        LocaleEvalRow("fr-CA", 200, 0.88, 0.07, 1680, 1.28),
        LocaleEvalRow("ja-JP", 150, 0.77, 0.14, 2890, 2.15),
        LocaleEvalRow("ar-AE", 100, 0.74, 0.18, 3120, 2.42),
    ]
    locales_v2 = [
        LocaleEvalRow("en-US", 800, 0.94, 0.04, 1420, 1.00),
        LocaleEvalRow("es-MX", 250, 0.92, 0.05, 1540, 1.18),
        LocaleEvalRow("fr-CA", 200, 0.91, 0.06, 1590, 1.21),
        LocaleEvalRow("ja-JP", 150, 0.90, 0.07, 1980, 1.55),
        LocaleEvalRow("ar-AE", 100, 0.89, 0.08, 2110, 1.68),
    ]

    energy_profiles = [
        InferenceEnergyProfile("FP16 Frontier Unbatched", 650.0, 4, 420.0, 1.35, 380.0, 0.15),
        InferenceEnergyProfile("INT8 Batched Small Model", 420.0, 1, 780.0, 1.22, 380.0, 0.15),
        InferenceEnergyProfile("INT8 Low-Carbon Region", 420.0, 1, 780.0, 1.18, 95.0, 0.14),
    ]
    return dc_bad, dc_good, lb_bad, lb_good, locales_v1, locales_v2, energy_profiles
