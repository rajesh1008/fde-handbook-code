"""Labeled synthetic fixtures for Chapter 22 (DE-023): Alderbrook Commercial Desk, case AC-2234, seed 22.

All entities, dollar figures, timelines, and drafts are labeled synthetic stand-ins.
They do not represent real customer contracts or add engagement days to Caldwell, Greystone,
Pennant, or Harbourline.
"""
from __future__ import annotations

from .questionnaire import BuyingCenter, EvidenceItem, QuestionItem
from .sow import (
    ChangeRequest,
    CustomerDependency,
    DelayScenario,
    IPAllocation,
    LiabilityProfile,
    Milestone,
    RiskEntry,
    SOWSpec,
)
from .gate_fsm import (
    AuthorityRule,
    ChangeEvent,
    Condition,
    EvidencePack,
    FiveGateStateMachine,
    GateAttempt,
    ResidualRiskItem,
)
from .public_sector import (
    ART13_REQUIRED,
    AIActArt13Check,
    AssuranceBadge,
    PublicSectorPackage,
    VPATClaim,
)

CASE_ID = "AC-2234"
DESK_NAME = "Alderbrook Commercial Desk (labeled synthetic, seed 22)"


def questionnaire_fixture(version: str = "v1"):
    """Lab 1: Procurement questionnaire with evidence dependencies (v1 broken vs v2 fixed)."""
    centers_v1 = [
        BuyingCenter("Procurement", "Hannah Park", "commercial terms and vendor onboarding", 5),
        BuyingCenter("InfoSec", "Devon Brooks", "network, identity, and SOC 2 review", 12),
        BuyingCenter("Model Risk", "Model Risk Committee", "validation package review", 15),  # unnamed person!
        BuyingCenter("Enterprise Architecture", "Samira Patel", "integration and residency approval", 8),
        BuyingCenter("Legal", "Claire Moreau", "MSA, DPA, IP, and liability cap", 10),
    ]
    centers_v2 = [
        BuyingCenter("Procurement", "Hannah Park", "commercial terms and vendor onboarding", 5),
        BuyingCenter("InfoSec", "Devon Brooks", "network, identity, and SOC 2 review", 12),
        BuyingCenter("Model Risk", "Owen Cho", "validation package review", 15),
        BuyingCenter("Enterprise Architecture", "Samira Patel", "integration and residency approval", 8),
        BuyingCenter("Legal", "Claire Moreau", "MSA, DPA, IP, and liability cap", 10),
    ]
    ev_v1 = [
        EvidenceItem("EV-NET-01", "VPC peering & zero-egress diagram", "vendor", produced_day=18, max_age_days=30, verified=True, digest="a1b2c3"),
        EvidenceItem("EV-SOC2-01", "SOC 2 Type II bridge letter", "vendor", produced_day=1, max_age_days=30, verified=True, digest="d4e5f6"),  # stale at day 45!
        EvidenceItem("EV-DPA-01", "Hop-by-hop data map v1", "vendor", produced_day=35, max_age_days=30, verified=True, digest="778899"),
        EvidenceItem("EV-EVAL-01", "Held-out evaluation report", "customer", produced_day=None, max_age_days=21, verified=False),  # unproduced!
    ]
    ev_v2 = [
        EvidenceItem("EV-NET-01", "VPC peering & zero-egress diagram", "vendor", produced_day=32, max_age_days=30, verified=True, digest="a1b2c3"),
        EvidenceItem("EV-SOC2-02", "SOC 2 Type II current report + AI scope", "vendor", produced_day=40, max_age_days=90, verified=True, digest="f1e2d3"),
        EvidenceItem("EV-DPA-01", "Hop-by-hop data map v2", "vendor", produced_day=38, max_age_days=30, verified=True, digest="7788aa"),
        EvidenceItem("EV-EVAL-02", "Customer-scored held-out evaluation report", "customer", produced_day=42, max_age_days=21, verified=True, digest="99aabb"),
        EvidenceItem("EV-MRM-01", "Component classification & system card", "vendor", produced_day=43, max_age_days=30, verified=True, digest="ccdd11"),
    ]
    qs_v1 = [
        QuestionItem("Q-01", "Enterprise Architecture", "Confirm zero external model-training egress", ("EV-NET-01",), (), "contract_signature", "Maya Lin"),
        QuestionItem("Q-02", "InfoSec", "Provide current SOC 2 Type II report covering AI pipeline", ("EV-SOC2-01",), ("Q-01",), "contract_signature", "Maya Lin"),
        QuestionItem("Q-03", "Legal", "Map sub-processors and retention windows", ("EV-DPA-01",), ("Q-01",), "contract_signature", "Maya Lin"),
        QuestionItem("Q-04", "Procurement", "Confirm pricing schedule and commercial compliance", ("EV-DPA-01",), ("Q-02", "Q-03"), "contract_signature", "Jonas Reed"),
        QuestionItem("Q-05", "Model Risk", "Provide customer-scored held-out accuracy per class", ("EV-EVAL-01",), ("Q-02",), "deployment_authorization", "Model Risk Team"),
        QuestionItem("Q-06", "InfoSec", "Confirm prompt-injection guardrail effectiveness", ("EV-NET-01",), ("Q-05",), "deployment_authorization", "Maya Lin", verbal_only=True),
    ]
    qs_v2 = [
        QuestionItem("Q-01", "Enterprise Architecture", "Confirm zero external model-training egress", ("EV-NET-01",), (), "contract_signature", "Maya Lin"),
        QuestionItem("Q-02", "InfoSec", "Provide current SOC 2 Type II report covering AI pipeline", ("EV-SOC2-02",), ("Q-01",), "contract_signature", "Maya Lin"),
        QuestionItem("Q-03", "Legal", "Map sub-processors and retention windows", ("EV-DPA-01",), ("Q-01",), "contract_signature", "Maya Lin"),
        QuestionItem("Q-04", "Procurement", "Confirm pricing schedule and commercial compliance", ("EV-DPA-01",), ("Q-02", "Q-03"), "contract_signature", "Jonas Reed"),
        QuestionItem("Q-05", "Model Risk", "Provide customer-scored held-out accuracy per class", ("EV-EVAL-02", "EV-MRM-01"), ("Q-02",), "deployment_authorization", "Maya Lin"),
        QuestionItem("Q-06", "InfoSec", "Confirm prompt-injection regression evidence", ("EV-NET-01", "EV-MRM-01"), ("Q-05",), "deployment_authorization", "Maya Lin", verbal_only=False),
    ]
    if version == "v1":
        return centers_v1, ev_v1, qs_v1, 45
    return centers_v2, ev_v2, qs_v2, 45


def sow_fixture(version: str = "v1") -> SOWSpec:
    """Lab 2: Statement-of-work acceptance and dependency checker (v1 draft vs v2 remediated)."""
    if version == "v1":
        return SOWSpec(
            sow_id="AC-2234-SOW-v1",
            pricing_model="fixed_fee",
            total_fee_usd=420_000.0,
            milestones=(
                Milestone("M1", "Discovery & architecture blueprint", 90_000.0, "Deliver architecture blueprint to customer's satisfaction", None, "customer_discretion", ("DEP-IAM",), "Customer Sponsor"),
                Milestone("M2", "Connector build & shadow harness", 150_000.0, "All connectors pass integration tests in Staging", None, "acceptance_signed", ("DEP-VPN", "DEP-DATA"), "Samira Patel"),
                Milestone("M3", "Production pilot & handover", 180_000.0, "System acceptable to buyer after 30 days", None, "customer_discretion", ("DEP-DATA",), "Hannah Park"),
            ),
            dependencies=(
                CustomerDependency("DEP-IAM", "SSO / OIDC test tenant credentials", "IT Operations", 10, "none"),
                CustomerDependency("DEP-VPN", "PrivateLink endpoint approval", "Devon Brooks", 20, "none"),
            ),  # DEP-DATA undeclared!
            change_control_defined=False,
            exit_handover_days=None,
            exit_artifacts=(),
        )
    return SOWSpec(
        sow_id="AC-2234-SOW-v2",
        pricing_model="phased_fixed",
        total_fee_usd=420_000.0,
        milestones=(
            Milestone("M1", "Discovery & architecture blueprint", 90_000.0, "Architecture Review gate packet passes all 12 checklist items in Exhibit B", 10, "deemed_or_signed", ("DEP-IAM",), "Samira Patel"),
            Milestone("M2", "Connector build & shadow harness", 150_000.0, "Build Complete packet: deterministic replay >=99.0% schema validity on 300-case fixture", 10, "deemed_or_signed", ("DEP-VPN", "DEP-DATA"), "Samira Patel"),
            Milestone("M3", "Production pilot & handover", 180_000.0, "Shadow Exit + Live Stable criteria met per class (95% Wilson lower bound >=80%) per Exhibit C", 15, "deemed_or_signed", ("DEP-DATA",), "Hannah Park"),
        ),
        dependencies=(
            CustomerDependency("DEP-IAM", "SSO / OIDC test tenant credentials", "Devon Brooks", 10, "day_for_day_schedule_and_burn_rate"),
            CustomerDependency("DEP-VPN", "PrivateLink endpoint approval", "Devon Brooks", 20, "day_for_day_schedule_and_burn_rate"),
            CustomerDependency("DEP-DATA", "250 labeled historical triage cases", "Owen Cho", 25, "day_for_day_schedule_and_burn_rate"),
        ),
        change_control_defined=True,
        exit_handover_days=60,
        exit_artifacts=("prompts_and_schemas", "eval_fixtures", "runbooks", "customer_configs", "audit_logs"),
    )


def ip_risk_fixture(version: str = "v1"):
    """Lab 3: Contractual IP ownership, liability profile, and risk register."""
    if version == "v1":
        allocs = [
            IPAllocation("vendor_platform", "vendor", True, False),
            IPAllocation("customer_configs", "joint_ambiguous", True, False),
            IPAllocation("prompts_workflows", "joint_ambiguous", False, False),
            IPAllocation("fine_tuned_weights", "unspecified", False, False),
            IPAllocation("model_outputs", "customer", False, True),
            # customer_data missing!
        ]
        liab = LiabilityProfile(
            contract_value_usd=600_000.0,
            general_cap_usd=None,
            super_cap_usd=None,
            super_cap_scope=("confidentiality", "data_breach"),
            indemnity_covers_third_party_ip=True,
            warranty_disclaimer_present=False,
            action_tier="autonomous_financial",
        )
        risks = [
            RiskEntry("R-01", "MSA 11.2", "liability", "high", "Uncapped general liability on autonomous financial writes", "Legal Team", True, "", False),
            RiskEntry("R-02", "SOW 4.3", "ip", "high", "Joint IP on prompts and workflows creates reuse deadlock", "Claire Moreau", True, "", False),
            RiskEntry("R-03", "DPA 6.1", "training_data", "medium", "Fine-tuned weights not excluded from vendor cross-customer training", "Maya Lin", True, "Add non-training covenant", False),
        ]
        return allocs, liab, risks

    allocs = [
        IPAllocation("vendor_platform", "vendor", True, False),
        IPAllocation("customer_configs", "customer", True, True),
        IPAllocation("prompts_workflows", "customer", True, True),
        IPAllocation("fine_tuned_weights", "customer", True, True),
        IPAllocation("model_outputs", "customer", True, True),
        IPAllocation("customer_data", "customer", True, True),
    ]
    liab = LiabilityProfile(
        contract_value_usd=600_000.0,
        general_cap_usd=600_000.0,       # 1x ACV
        super_cap_usd=1_800_000.0,       # 3x ACV for breach/confidentiality/IP indemnity
        super_cap_scope=("confidentiality", "data_breach", "third_party_ip_indemnity"),
        indemnity_covers_third_party_ip=True,
        warranty_disclaimer_present=True,
        action_tier="bounded_write",
    )
    risks = [
        RiskEntry("R-01", "MSA 11.2", "liability", "high", "General cap set to 1x ACV; super-cap 3x ACV; action tier bounded to human-approved draft writes", "Claire Moreau", True, "Redlined MSA 11.2 signed by counsel", True),
        RiskEntry("R-02", "SOW 4.3", "ip", "high", "Clean split: vendor retains pre-existing platform; customer owns configs, prompts, weights, and outputs", "Claire Moreau", True, "IP Schedule Exhibit D executed", True),
        RiskEntry("R-03", "DPA 6.1", "training_data", "medium", "Explicit zero-training covenant on customer data, outputs, and tenant adapter weights", "Maya Lin", True, "DPA 6.1 amended", True),
    ]
    return allocs, liab, risks


def authority_rules_fixture() -> list[AuthorityRule]:
    """Delegated authority roster for Alderbrook Commercial Desk (synthetic)."""
    return [
        AuthorityRule("Architecture Review", ("Enterprise Architect", "CISO"), ("Samira Patel", "Devon Brooks"), max_evidence_age_days=30),
        AuthorityRule("Build Complete", ("Engineering Lead", "Enterprise Architect"), ("Samira Patel", "Victor Alvarez"), max_evidence_age_days=21),
        AuthorityRule("Shadow Exit", ("Accountable Executive",), ("Hannah Park",), max_evidence_age_days=14),
        AuthorityRule("Model-Risk Approval", ("Head of Model Risk",), ("Owen Cho",), max_evidence_age_days=30),
        AuthorityRule("Live Stable", ("Accountable Executive", "VP Operations"), ("Hannah Park", "Nadia Okafor"), max_evidence_age_days=14),
    ]


def build_valid_fsm_through_live() -> FiveGateStateMachine:
    """Build a valid Alderbrook five-gate FSM through Live Stable (with one conditional approval on Shadow Exit)."""
    fsm = FiveGateStateMachine(DESK_NAME, authority_rules_fixture())
    p1 = EvidencePack("PK-AR", "v1.0", "Architecture Review", 10, (("vpc_diagram", "sha:101"), ("threat_model", "sha:102")))
    fsm.submit(GateAttempt("Architecture Review", 15, "Samira Patel", "Enterprise Architect", "customer", p1, True))

    p2 = EvidencePack("PK-BC", "v1.1", "Build Complete", 35, (("ci_tests", "sha:201"), ("schema_replay", "sha:202")))
    fsm.submit(GateAttempt("Build Complete", 40, "Victor Alvarez", "Engineering Lead", "customer", p2, True))

    p3 = EvidencePack("PK-SE", "v1.2", "Shadow Exit", 62, (("per_class_eval", "sha:301"), ("override_audit", "sha:302")), customer_measured=True)
    cond = Condition("C-FAX", "Exclude handwritten fax queue until OCR retrofit completes", "Samira Patel", due_day=100)
    rr = ResidualRiskItem("RR-01", "Low-volume regional form class n=18", "Hannah Park", accepted_day=65, review_day=105, control="100% human review queue")
    fsm.submit(GateAttempt("Shadow Exit", 65, "Hannah Park", "Accountable Executive", "customer", p3, True, conditions=(cond,), residual_risks=(rr,)))

    p4 = EvidencePack("PK-MR", "v1.3", "Model-Risk Approval", 66, (("model_card", "sha:401"), ("crosswalk", "sha:402")))
    fsm.submit(GateAttempt("Model-Risk Approval", 70, "Owen Cho", "Head of Model Risk", "customer", p4, True))

    p5 = EvidencePack("PK-LS", "v1.4", "Live Stable", 92, (("30d_slo_report", "sha:501"), ("incident_log", "sha:502")), customer_measured=True)
    fsm.submit(GateAttempt("Live Stable", 95, "Nadia Okafor", "VP Operations", "customer", p5, True))
    return fsm


def delay_scenarios_fixture() -> list[DelayScenario]:
    """Lab 7: Procurement delay and commercial impact scenarios (labeled synthetic)."""
    return [
        DelayScenario("Baseline (0d delay)", 75_000.0, 900_000.0, 0, 0.10, 0.25, 0.03, 0.85, 540_000.0),
        DelayScenario("Security questionnaire loop (+30d)", 75_000.0, 900_000.0, 30, 0.10, 0.25, 0.03, 0.85, 540_000.0),
        DelayScenario("Redline & IP impasse (+60d)", 75_000.0, 900_000.0, 60, 0.10, 0.25, 0.03, 0.85, 540_000.0),
        DelayScenario("Missing sponsor / MRM stall (+90d)", 75_000.0, 900_000.0, 90, 0.10, 0.25, 0.03, 0.85, 540_000.0),
        DelayScenario("Multi-quarter procurement freeze (+120d)", 75_000.0, 900_000.0, 120, 0.10, 0.25, 0.03, 0.85, 540_000.0),
    ]


def public_sector_fixture(version: str = "v1") -> PublicSectorPackage:
    """Lab 8: Public-sector & regulated procurement package (v1 incomplete vs v2 ready)."""
    if version == "v1":
        return PublicSectorPackage(
            customer_name="Alderbrook Federal Benefits Pilot (labeled synthetic)",
            eval_date="2026-12-03",
            is_us_federal=True,
            fedramp_pathway="new_legacy_rev5",
            ato_sponsor_named=False,
            agency_authorizing_official="",
            colorado_sb26189_applicable_per_counsel=True,
            co_developer_doc_delivered=False,
            co_record_retention_years=1,
            co_ag_rules_recheck_scheduled=False,
            art13=AIActArt13Check(
                applicable_per_counsel=True,
                present_elements=("provider_identity_contact", "intended_purpose", "accuracy_robustness_cybersecurity"),
                machine_readable_or_digital=True,
            ),
            acr_present=False,
            vpat_claims=(
                VPATClaim("WCAG 2.0 AA / 1.4.3 Contrast", "Partially Supports"),
                VPATClaim("WCAG 2.0 AA / 2.1.1 Keyboard", "Does Not Support"),
            ),
            badges=(
                AssuranceBadge("SOC 2 Type II", scope_includes_ai_product=False, subservice_providers_disclosed=False, cccs_mapped_to_contract=False, valid_through="2027-06-30"),
                AssuranceBadge("ISO/IEC 42001", scope_includes_ai_product=True, subservice_providers_disclosed=True, cccs_mapped_to_contract=False, valid_through="2027-09-30"),
            ),
            per_system_gate_evidence_present=False,
        )
    return PublicSectorPackage(
        customer_name="Alderbrook Federal Benefits Pilot (labeled synthetic)",
        eval_date="2026-12-03",
        is_us_federal=True,
        fedramp_pathway="fedramp_20x",
        ato_sponsor_named=True,
        agency_authorizing_official="Director Elena Vance (AO)",
        colorado_sb26189_applicable_per_counsel=True,
        co_developer_doc_delivered=True,
        co_record_retention_years=3,
        co_ag_rules_recheck_scheduled=True,
        art13=AIActArt13Check(
            applicable_per_counsel=True,
            present_elements=ART13_REQUIRED,
            machine_readable_or_digital=True,
        ),
        acr_present=True,
        vpat_claims=(
            VPATClaim("WCAG 2.0 AA / 1.4.3 Contrast", "Supports"),
            VPATClaim("WCAG 2.0 AA / 2.1.1 Keyboard", "Partially Supports", "Samira Patel", "2027-02-15"),
        ),
        badges=(
            AssuranceBadge("SOC 2 Type II", scope_includes_ai_product=True, subservice_providers_disclosed=True, cccs_mapped_to_contract=True, valid_through="2027-06-30"),
            AssuranceBadge("ISO/IEC 42001", scope_includes_ai_product=True, subservice_providers_disclosed=True, cccs_mapped_to_contract=True, valid_through="2027-09-30"),
        ),
        per_system_gate_evidence_present=True,
    )
