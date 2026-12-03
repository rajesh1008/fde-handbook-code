"""Public-sector and regulated procurement assurance checker (Chapter 22, DE-023).

Covers:
  - OMB Circular A-130 Authority to Operate (ATO) and FedRAMP Rev5 Program Closeout
    (NTC-0020, 1 Dec 2026) / FedRAMP 20x transition checks
  - EU AI Act Article 13 Instructions for Use contractual deliverables
  - Colorado SB 26-189 (effective 1 Jan 2027) developer-to-deployer documentation duties
  - FAR Subpart 39.2 / Section 508 VPAT & Accessibility Conformance Report (ACR)
  - SOC 2 Trust Services Criteria and ISO/IEC 42001 AIMS scope & CCC boundaries
    (explicitly does not assume paywalled clause text or treat badges as per-system gate proof)

Whether a statute or regime applies to a given customer remains a question for legal counsel.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Mandatory elements of EU AI Act Article 13(3) Instructions for Use
ART13_REQUIRED = (
    "provider_identity_contact",
    "intended_purpose",
    "accuracy_robustness_cybersecurity",
    "foreseeable_misuse_risks",
    "explainability_capabilities",
    "subgroup_performance_specs",
    "input_data_specs",
    "lifecycle_maintenance_updates",
    "art14_human_oversight_measures",
    "compute_hardware_energy_specs",
    "post_market_monitoring_hooks",
)


@dataclass(frozen=True)
class VPATClaim:
    criterion: str          # e.g. "WCAG 2.0 AA / 1.4.3 Contrast"
    level: str              # "Supports", "Partially Supports", "Does Not Support", "Not Applicable"
    remediation_owner: str = ""
    remediation_date: str = ""


@dataclass(frozen=True)
class AssuranceBadge:
    framework: str          # "SOC 2 Type II" or "ISO/IEC 42001"
    scope_includes_ai_product: bool
    subservice_providers_disclosed: bool
    cccs_mapped_to_contract: bool
    valid_through: str
    note: str = ""


@dataclass(frozen=True)
class AIActArt13Check:
    applicable_per_counsel: bool
    present_elements: tuple[str, ...]
    machine_readable_or_digital: bool = True


@dataclass(frozen=True)
class PublicSectorPackage:
    customer_name: str
    eval_date: str                        # ISO YYYY-MM-DD
    is_us_federal: bool
    fedramp_pathway: str                  # "none", "existing_rev5_ato", "new_legacy_rev5", "ntc0020_cr26_closeout", "fedramp_20x"
    ato_sponsor_named: bool
    agency_authorizing_official: str
    colorado_sb26189_applicable_per_counsel: bool
    co_developer_doc_delivered: bool
    co_record_retention_years: int
    co_ag_rules_recheck_scheduled: bool
    art13: AIActArt13Check
    acr_present: bool
    vpat_claims: tuple[VPATClaim, ...]
    badges: tuple[AssuranceBadge, ...]
    per_system_gate_evidence_present: bool


def evaluate_public_sector(pkg: PublicSectorPackage) -> dict:
    """Audit public-sector and regulated procurement assurance artifacts."""
    findings: list[tuple[str, str, str]] = []

    # 1. US Federal ATO & FedRAMP transition (NTC-0020: Rev5 new applications cease 2027-06-11)
    if pkg.is_us_federal:
        if not pkg.agency_authorizing_official.strip():
            findings.append((
                "PUB1_NO_AUTHORIZING_OFFICIAL",
                "OMB_A130_ATO",
                "federal deployment lacks a named agency Authorizing Official (OMB Circular A-130)",
            ))
        if pkg.fedramp_pathway == "new_legacy_rev5":
            if pkg.eval_date >= "2027-06-11":
                findings.append((
                    "PUB2_REV5_CLOSED",
                    "FedRAMP_NTC0020",
                    "legacy FedRAMP Rev5 new applications ceased on 2027-06-11 under NTC-0020",
                ))
            else:
                findings.append((
                    "PUB3_REV5_TRANSITION_RISK",
                    "FedRAMP_NTC0020",
                    "relying on legacy Rev5 pipeline during NTC-0020 closeout; verify CR26 eligibility or FedRAMP 20x path",
                ))
        elif pkg.fedramp_pathway == "existing_rev5_ato" and not pkg.ato_sponsor_named:
            findings.append((
                "PUB4_MISSING_ATO_SPONSOR",
                "FedRAMP_Rev5",
                "existing Rev5 ATO claim lacks agency sponsor or authorization package reference",
            ))
        elif pkg.fedramp_pathway == "none":
            findings.append((
                "PUB5_NO_CLOUD_AUTH",
                "FedRAMP",
                "federal cloud workload declares no FedRAMP or agency ATO authorization pathway",
            ))

    # 2. FAR Subpart 39.2 / Section 508 VPAT & ACR
    if pkg.is_us_federal:
        if not pkg.acr_present:
            findings.append((
                "PUB6_MISSING_ACR",
                "FAR_39_2",
                "missing completed Accessibility Conformance Report (ACR) built from VPAT under FAR Subpart 39.2",
            ))
        for vc in pkg.vpat_claims:
            if vc.level in ("Does Not Support", "Partially Supports"):
                if not vc.remediation_owner.strip() or not vc.remediation_date.strip():
                    findings.append((
                        "PUB7_UNMITIGATED_A11Y_GAP",
                        vc.criterion,
                        f"VPAT criterion '{vc.criterion}' is '{vc.level}' without remediation owner and target date",
                    ))

    # 3. EU AI Act Article 13 Instructions for Use
    if pkg.art13.applicable_per_counsel:
        missing_a13 = [e for e in ART13_REQUIRED if e not in pkg.art13.present_elements]
        if missing_a13:
            findings.append((
                "PUB8_ART13_INCOMPLETE",
                "EU_AI_Act_Art13",
                "Instructions for Use missing Article 13(3) elements: " + ", ".join(missing_a13),
            ))
        if not pkg.art13.machine_readable_or_digital:
            findings.append((
                "PUB9_ART13_FORMAT",
                "EU_AI_Act_Art13",
                "Instructions for Use not delivered in accessible digital/durable format",
            ))

    # 4. Colorado SB 26-189 (effective 2027-01-01, replacing SB 24-205)
    if pkg.colorado_sb26189_applicable_per_counsel:
        if not pkg.co_developer_doc_delivered:
            findings.append((
                "PUB10_CO_DEV_DOCS",
                "CO_SB26_189",
                "developer documentation (intended uses, training data categories, limitations, human review instructions) not delivered",
            ))
        if pkg.co_record_retention_years < 3:
            findings.append((
                "PUB11_CO_RETENTION",
                "CO_SB26_189",
                f"compliance record retention ({pkg.co_record_retention_years}y) is below the 3-year statutory period",
            ))
        if not pkg.co_ag_rules_recheck_scheduled:
            findings.append((
                "PUB12_CO_AG_RULES_RECHECK",
                "CO_SB26_189",
                "no scheduled recheck against finalized Colorado Attorney General implementing rules",
            ))

    # 5. SOC 2 & ISO/IEC 42001 scope & CCC verification
    for b in pkg.badges:
        if not b.scope_includes_ai_product:
            findings.append((
                "PUB13_BADGE_OUT_OF_SCOPE",
                b.framework,
                f"{b.framework} boundary does not cover the specific AI product or pipeline being procured",
            ))
        if not b.subservice_providers_disclosed:
            findings.append((
                "PUB14_SUBSERVICE_HIDDEN",
                b.framework,
                f"{b.framework} omits third-party model/subservice providers in the system description",
            ))
        if not b.cccs_mapped_to_contract:
            findings.append((
                "PUB15_CCCS_UNMAPPED",
                b.framework,
                f"{b.framework} Complementary Customer Controls (CCCs) are not mapped into SOW responsibilities",
            ))

    if not pkg.per_system_gate_evidence_present:
        findings.append((
            "PUB16_BADGE_NOT_GATE_EVIDENCE",
            "Assurance_Boundary",
            "organization-level certificates (SOC 2 / ISO 42001) offered without per-system deployment gate evidence",
        ))

    return {
        "customer_name": pkg.customer_name,
        "eval_date": pkg.eval_date,
        "finding_count": len(findings),
        "findings": findings,
        "counsel_note": "Legal applicability of every statute and regime remains a decision for qualified legal counsel.",
        "pass": len(findings) == 0,
    }
