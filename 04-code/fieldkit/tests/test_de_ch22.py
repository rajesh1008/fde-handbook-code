"""Unit, negative-path, and integration tests for fieldkit.procurement (Chapter 22, DE-023)."""
import pytest

from fieldkit.procurement import (
    AIActArt13Check,
    AssuranceBadge,
    AuthorityRule,
    BuyingCenter,
    ChangeEvent,
    Condition,
    DelayScenario,
    EvidenceItem,
    EvidencePack,
    FiveGateStateMachine,
    GateAttempt,
    IPAllocation,
    LiabilityProfile,
    Milestone,
    PublicSectorPackage,
    QuestionItem,
    ResidualRiskItem,
    RiskEntry,
    SOWSpec,
    VPATClaim,
    check_ip_and_risk,
    check_sow,
    compute_delay_impact,
    evaluate_public_sector,
    evaluate_questionnaire,
)
from fieldkit.procurement import world


def test_questionnaire_v1_blocks_stale_verbal_and_unproduced():
    centers, ev, qs, day = world.questionnaire_fixture("v1")
    rep = evaluate_questionnaire(centers, ev, qs, day)
    codes = {c for c, _, _ in rep.findings}
    assert "PQ1_NO_APPROVER" in codes
    assert "PQ5_VERBAL_ASSURANCE" in codes
    assert "PQ6_UNNAMED_OWNER" in codes
    assert "PQ10_UNPRODUCED_EVIDENCE" in codes
    assert "PQ11_STALE_EVIDENCE" in codes
    assert "PQ13_UPSTREAM_BLOCKED" in codes
    assert not rep.contract_ready
    assert not rep.deployment_ready
    assert rep.critical_path_days == 47  # Q-01(8)+Q-02(12)+Q-05(15)+Q-06(12)


def test_questionnaire_v2_passes_both_gates():
    centers, ev, qs, day = world.questionnaire_fixture("v2")
    rep = evaluate_questionnaire(centers, ev, qs, day)
    assert rep.findings == []
    assert rep.ready_questions == rep.total_questions == 6
    assert rep.contract_ready
    assert rep.deployment_ready


def test_questionnaire_detects_dependency_cycle():
    centers = [BuyingCenter("InfoSec", "Devon Brooks", "sec", 5)]
    ev = [EvidenceItem("E1", "doc", "vendor", 1, 30, True)]
    qs = [
        QuestionItem("Q1", "InfoSec", "a", ("E1",), ("Q2",), "contract_signature", "Maya Lin"),
        QuestionItem("Q2", "InfoSec", "b", ("E1",), ("Q1",), "contract_signature", "Maya Lin"),
    ]
    rep = evaluate_questionnaire(centers, ev, qs, 5)
    assert any(c == "PQ3_DEPENDENCY_CYCLE" for c, _, _ in rep.findings)
    assert not rep.contract_ready


def test_sow_v1_flags_subjective_acceptance_and_missing_remedy():
    rep = check_sow(world.sow_fixture("v1"))
    codes = {c for c, _, _ in rep["findings"]}
    assert not rep["pass"]
    assert "SOW3_SUBJECTIVE_ACCEPTANCE" in codes
    assert "SOW4_DISCRETIONARY_PAYMENT" in codes
    assert "SOW5_NO_DEEMED_ACCEPTANCE" in codes
    assert "SOW7_UNDECLARED_DEPENDENCY" in codes
    assert "SOW9_NO_SLIP_REMEDY" in codes
    assert "SOW10_NO_CHANGE_CONTROL" in codes
    assert "SOW13_INCOMPLETE_EXIT" in codes
    assert rep["at_risk_fee_usd"] == 420_000.0


def test_sow_v2_passes_cleanly():
    rep = check_sow(world.sow_fixture("v2"))
    assert rep["pass"]
    assert rep["at_risk_fee_usd"] == 0.0
    assert rep["finding_count"] == 0


def test_outcome_sow_requires_baseline_and_floor():
    spec = SOWSpec(
        sow_id="OUT-1",
        pricing_model="outcome_linked",
        total_fee_usd=200_000.0,
        milestones=(Milestone("M1", "Outcome", 200_000.0, "Exhibit A metric >=85%", 10, "deemed_or_signed", (), "Hannah Park"),),
        dependencies=(),
        change_control_defined=True,
        exit_handover_days=30,
        exit_artifacts=("runbooks",),
        outcome_baseline_defined=False,
        outcome_floor_usd=0.0,
    )
    rep = check_sow(spec)
    codes = {c for c, _, _ in rep["findings"]}
    assert "SOW11_OUTCOME_NO_BASELINE" in codes
    assert "SOW12_OUTCOME_NO_FLOOR" in codes


def test_ip_and_risk_v1_flags_joint_ip_and_uncapped_liability():
    allocs, liab, risks = world.ip_risk_fixture("v1")
    rep = check_ip_and_risk(allocs, liab, risks)
    codes = {c for c, _, _ in rep["findings"]}
    assert not rep["pass"]
    assert "IP1_MISSING_CLASS" in codes
    assert "IP2_AMBIGUOUS_OWNERSHIP" in codes
    assert "IP3_TRAINING_UNRESTRICTED" in codes
    assert "IP4_EXIT_LOCKIN" in codes
    assert "LIAB1_UNCAPPED" in codes
    assert "LIAB3_UNBOUNDED_AUTONOMOUS_RISK" in codes
    assert "LIAB4_NO_PROBABILISTIC_DISCLAIMER" in codes
    assert "RISK1_UNOWNED" in codes
    assert "RISK2_HIGH_NO_MITIGATION" in codes
    assert rep["counsel_review_required"]


def test_ip_and_risk_v2_passes():
    allocs, liab, risks = world.ip_risk_fixture("v2")
    rep = check_ip_and_risk(allocs, liab, risks)
    assert rep["pass"]
    assert rep["finding_count"] == 0
    assert rep["open_high_risks"] == []


def test_gate_fsm_rejects_all_seven_failure_injections():
    fsm = FiveGateStateMachine(world.DESK_NAME, world.authority_rules_fixture())
    # 1. Missing approver (team name instead of individual)
    p1 = EvidencePack("P1", "v1", "Architecture Review", 10, (("arch", "h1"),))
    ok, st, rej = fsm.submit(GateAttempt("Architecture Review", 15, "Architecture Team", "Enterprise Architect", "customer", p1, True))
    assert not ok and st == "BLOCKED" and any("MISSING_APPROVER" in r for r in rej)

    # 2. Vendor signing customer gate + outside delegated role
    ok, st, rej = fsm.submit(GateAttempt("Architecture Review", 15, "Maya Lin", "Vendor FDE", "vendor", p1, True))
    assert not ok and any("WRONG_ORG" in r for r in rej) and any("OUTSIDE_DELEGATED_AUTHORITY" in r for r in rej)

    # 3. Stale evidence (>30d)
    p_stale = EvidencePack("P1S", "v1", "Architecture Review", 1, (("arch", "h1"),))
    ok, st, rej = fsm.submit(GateAttempt("Architecture Review", 45, "Samira Patel", "Enterprise Architect", "customer", p_stale, True))
    assert not ok and any("STALE_EVIDENCE" in r for r in rej)

    # 4. Out-of-order Build Complete while Architecture Review is BLOCKED
    p2 = EvidencePack("P2", "v1", "Build Complete", 15, (("ci", "h2"),))
    ok, st, rej = fsm.submit(GateAttempt("Build Complete", 16, "Victor Alvarez", "Engineering Lead", "customer", p2, True))
    assert not ok and any("OUT_OF_ORDER" in r for r in rej)

    # Pass Architecture Review & Build Complete legitimately
    assert fsm.submit(GateAttempt("Architecture Review", 15, "Samira Patel", "Enterprise Architect", "customer", p1, True))[0]
    assert fsm.submit(GateAttempt("Build Complete", 20, "Victor Alvarez", "Engineering Lead", "customer", p2, True))[0]

    # 5. Unowned condition + 6. Unaccepted residual risk + 7. Non-customer evidence at Shadow Exit
    p3 = EvidencePack("P3", "v1", "Shadow Exit", 25, (("bench", "h3"),), customer_measured=False)
    bad_cond = Condition("C1", "Fix fax", "Ops Team", due_day=20)
    bad_rr = ResidualRiskItem("RR1", "Sparse class", "Committee", accepted_day=None, review_day=20, control="")
    ok, st, rej = fsm.submit(
        GateAttempt("Shadow Exit", 26, "Hannah Park", "Accountable Executive", "customer", p3, True, conditions=(bad_cond,), residual_risks=(bad_rr,))
    )
    assert not ok
    assert any("NON_CUSTOMER_EVIDENCE" in r for r in rej)
    assert any("UNOWNED_CONDITION" in r for r in rej)
    assert any("INVALID_CONDITION_EXPIRY" in r for r in rej)
    assert any("UNACCEPTED_RESIDUAL_RISK" in r for r in rej)
    assert any("RESIDUAL_RISK_NO_CONTROL" in r for r in rej)


def test_gate_fsm_conditional_approval_expiry_and_cascade():
    fsm = world.build_valid_fsm_through_live()
    assert fsm.nodes["Shadow Exit"].state == "PASSED_WITH_CONDITIONS"
    assert fsm.nodes["Live Stable"].state == "PASSED"
    assert fsm.production_authorized

    # Day 101: condition C-FAX due day 100 was never closed -> Shadow Exit EXPIRES & cascades downstream
    expired = fsm.evaluate_expirations(101)
    assert len(expired) == 1 and expired[0][0] == "Shadow Exit"
    assert fsm.nodes["Shadow Exit"].state == "EXPIRED"
    assert fsm.nodes["Model-Risk Approval"].state == "REAPPROVAL_REQUIRED"
    assert fsm.nodes["Live Stable"].state == "REAPPROVAL_REQUIRED"
    assert not fsm.production_authorized


def test_gate_fsm_closing_condition_promotes_and_prevents_expiry():
    fsm = world.build_valid_fsm_through_live()
    assert fsm.close_condition("Shadow Exit", "C-FAX", 98)
    assert fsm.nodes["Shadow Exit"].state == "PASSED"
    assert fsm.evaluate_expirations(101) == []
    assert fsm.production_authorized


def test_gate_fsm_change_invalidates_prior_approvals_vs_continuous_delivery():
    fsm = world.build_valid_fsm_through_live()
    fsm.close_condition("Shadow Exit", "C-FAX", 96)

    # Change strictly inside approved envelope allows continuous delivery
    cd = fsm.apply_change(ChangeEvent("CH-01", 97, "within_approved_envelope", "UI copy fix", "Maya Lin", "ci-envelope-check-pass"))
    assert cd["continuous_delivery_allowed"]
    assert cd["invalidated_gates"] == []
    assert fsm.nodes["Live Stable"].state == "PASSED"

    # Unverified within-envelope claim conservatively forces reapproval
    cd_bad = fsm.apply_change(ChangeEvent("CH-02", 98, "within_approved_envelope", "Unchecked patch", "Maya Lin", ""))
    assert not cd_bad["continuous_delivery_allowed"]
    assert set(cd_bad["invalidated_gates"]) == {"Shadow Exit", "Live Stable"}

    # Fresh FSM: model version swap invalidates Build Complete through Live Stable, keeping Architecture Review
    fsm2 = world.build_valid_fsm_through_live()
    res = fsm2.apply_change(ChangeEvent("CH-03", 99, "model_version_swap", "Upgrade base model to v2", "Maya Lin"))
    assert not res["continuous_delivery_allowed"]
    assert fsm2.nodes["Architecture Review"].state == "PASSED"
    assert res["invalidated_gates"] == ["Build Complete", "Shadow Exit", "Model-Risk Approval", "Live Stable"]


def test_gate_fsm_revocation_cascades():
    fsm = world.build_valid_fsm_through_live()
    affected = fsm.revoke_gate("Build Complete", 99, "Devon Brooks", "Supply-chain CVE in dependency lock")
    assert affected == ["Build Complete", "Shadow Exit", "Model-Risk Approval", "Live Stable"]
    assert fsm.nodes["Build Complete"].state == "REVOKED"
    assert fsm.nodes["Shadow Exit"].state == "REAPPROVAL_REQUIRED"
    assert not fsm.production_authorized


def test_delay_impact_monotonic_and_exact():
    scenarios = world.delay_scenarios_fixture()
    impacts = [compute_delay_impact(s) for s in scenarios]
    assert impacts[0].total_commercial_impact_usd == 0.0
    for a, b in zip(impacts, impacts[1:]):
        assert b.total_commercial_impact_usd > a.total_commercial_impact_usd
    # Verify 60-day carry cost: 75000 * 2 * 0.75 = 112500
    assert impacts[2].unrecovered_carry_cost_usd == 112_500.0
    # Renewal loss at 60d: 0.06 * 540000 = 32400
    assert impacts[2].expected_renewal_loss_usd == 32_400.0


def test_public_sector_v1_catches_all_gaps_and_v2_passes():
    r1 = evaluate_public_sector(world.public_sector_fixture("v1"))
    codes = {c for c, _, _ in r1["findings"]}
    assert not r1["pass"]
    assert "PUB1_NO_AUTHORIZING_OFFICIAL" in codes
    assert "PUB3_REV5_TRANSITION_RISK" in codes
    assert "PUB6_MISSING_ACR" in codes
    assert "PUB7_UNMITIGATED_A11Y_GAP" in codes
    assert "PUB8_ART13_INCOMPLETE" in codes
    assert "PUB10_CO_DEV_DOCS" in codes
    assert "PUB11_CO_RETENTION" in codes
    assert "PUB12_CO_AG_RULES_RECHECK" in codes
    assert "PUB13_BADGE_OUT_OF_SCOPE" in codes
    assert "PUB14_SUBSERVICE_HIDDEN" in codes
    assert "PUB15_CCCS_UNMAPPED" in codes
    assert "PUB16_BADGE_NOT_GATE_EVIDENCE" in codes

    r2 = evaluate_public_sector(world.public_sector_fixture("v2"))
    assert r2["pass"]
    assert r2["finding_count"] == 0


def test_fedramp_rev5_closed_after_june_2027():
    pkg = PublicSectorPackage(
        customer_name="Synthetic Agency",
        eval_date="2027-06-15",
        is_us_federal=True,
        fedramp_pathway="new_legacy_rev5",
        ato_sponsor_named=True,
        agency_authorizing_official="Director Elena Vance",
        colorado_sb26189_applicable_per_counsel=False,
        co_developer_doc_delivered=True,
        co_record_retention_years=3,
        co_ag_rules_recheck_scheduled=True,
        art13=AIActArt13Check(False, ()),
        acr_present=True,
        vpat_claims=(),
        badges=(),
        per_system_gate_evidence_present=True,
    )
    rep = evaluate_public_sector(pkg)
    assert any(c == "PUB2_REV5_CLOSED" for c, _, _ in rep["findings"])
