"""Chapter 22 Definitive Edition lab (DE-023): procurement, SOW, IP/risk, five-gate FSM, delay, and public-sector checks.

All fixtures are labeled synthetic (Alderbrook Commercial Desk, case AC-2234, seed 22).
No real customer data or model calls. Deterministic outputs for Chapter 22 listings.

Usage:
  python3 de_procurement.py <questionnaire|sow|risks|gates|expiry|change|delay|approval>
"""
from __future__ import annotations

import sys
import _paths  # noqa: F401

from fieldkit.procurement import (
    ChangeEvent,
    Condition,
    EvidencePack,
    FiveGateStateMachine,
    GateAttempt,
    ResidualRiskItem,
    check_ip_and_risk,
    check_sow,
    compute_delay_impact,
    evaluate_public_sector,
    evaluate_questionnaire,
    world,
)


def cmd_questionnaire():
    print(f"=== Lab 1: Procurement Questionnaire & Evidence Dependencies ({world.CASE_ID}, synthetic) ===")
    for ver in ("v1", "v2"):
        centers, ev, qs, day = world.questionnaire_fixture(ver)
        rep = evaluate_questionnaire(centers, ev, qs, day)
        print(f"\n[{ver}] eval_day={rep.eval_day} | ready={rep.ready_questions}/{rep.total_questions} "
              f"| critical_path={rep.critical_path_days}d | contract_ready={rep.contract_ready} | deploy_ready={rep.deployment_ready}")
        for code, item, detail in rep.findings:
            print(f"  - {code} [{item}]: {detail}")
        if not rep.findings:
            print("  - PASS: all buying centers, evidence items, and dependency links verified.")


def cmd_sow():
    print(f"=== Lab 2: Statement of Work Acceptance & Dependency Checker ({world.CASE_ID}, synthetic) ===")
    for ver in ("v1", "v2"):
        rep = check_sow(world.sow_fixture(ver))
        print(f"\n[{ver}] {rep['sow_id']} | model={rep['pricing_model']} | total=${rep['total_fee_usd']:,.0f} "
              f"| at_risk=${rep['at_risk_fee_usd']:,.0f} | findings={rep['finding_count']} | pass={rep['pass']}")
        for code, item, detail in rep["findings"]:
            print(f"  - {code} [{item}]: {detail}")


def cmd_risks():
    print(f"=== Lab 3: Contractual IP Ownership, Liability & Risk Register ({world.CASE_ID}, synthetic) ===")
    for ver in ("v1", "v2"):
        allocs, liab, risks = world.ip_risk_fixture(ver)
        rep = check_ip_and_risk(allocs, liab, risks)
        cap_str = "UNCAPPED" if liab.general_cap_usd is None else f"${liab.general_cap_usd:,.0f}"
        scap_str = "NONE" if liab.super_cap_usd is None else f"${liab.super_cap_usd:,.0f}"
        print(f"\n[{ver}] action_tier={liab.action_tier} | general_cap={cap_str} | super_cap={scap_str} "
              f"| findings={rep['finding_count']} | open_high={len(rep['open_high_risks'])} | pass={rep['pass']}")
        for code, item, detail in rep["findings"]:
            print(f"  - {code} [{item}]: {detail}")
        print(f"  counsel_review_required={rep['counsel_review_required']}")


def cmd_gates():
    print(f"=== Lab 4: Five-Gate State Machine & Failure Injections ({world.CASE_ID}, synthetic) ===")
    fsm = FiveGateStateMachine(world.DESK_NAME, world.authority_rules_fixture())
    injections = [
        ("1. Missing approver (committee name)",
         GateAttempt("Architecture Review", 15, "Architecture Team", "Enterprise Architect", "customer",
                     EvidencePack("PK-1", "v1", "Architecture Review", 10, (("arch", "h1"),)), True)),
        ("2. Vendor signing customer gate + wrong role",
         GateAttempt("Architecture Review", 15, "Maya Lin", "Vendor FDE", "vendor",
                     EvidencePack("PK-1", "v1", "Architecture Review", 10, (("arch", "h1"),)), True)),
        ("3. Stale evidence (44d > 30d limit)",
         GateAttempt("Architecture Review", 45, "Samira Patel", "Enterprise Architect", "customer",
                     EvidencePack("PK-1S", "v1", "Architecture Review", 1, (("arch", "h1"),)), True)),
        ("4. Out-of-order Build Complete before Architecture Review passes",
         GateAttempt("Build Complete", 16, "Victor Alvarez", "Engineering Lead", "customer",
                     EvidencePack("PK-2", "v1", "Build Complete", 15, (("ci", "h2"),)), True)),
    ]
    for label, att in injections:
        ok, st, rej = fsm.submit(att)
        print(f"\n[INJECT {label}] -> ok={ok} state={st}")
        for r in rej:
            print(f"  REJECT: {r}")

    # Valid Architecture Review + Build Complete, then inject bad Shadow Exit
    fsm.submit(GateAttempt("Architecture Review", 15, "Samira Patel", "Enterprise Architect", "customer",
                           EvidencePack("PK-AR", "v1.0", "Architecture Review", 10, (("vpc", "sha:101"),)), True))
    fsm.submit(GateAttempt("Build Complete", 20, "Victor Alvarez", "Engineering Lead", "customer",
                           EvidencePack("PK-BC", "v1.1", "Build Complete", 18, (("ci", "sha:201"),)), True))
    bad_se = GateAttempt(
        "Shadow Exit", 26, "Hannah Park", "Accountable Executive", "customer",
        EvidencePack("PK-SE-BAD", "v1.2", "Shadow Exit", 25, (("bench", "sha:300"),), customer_measured=False),
        True,
        conditions=(Condition("C-BAD", "Exclude fax", "Ops Team", due_day=20),),
        residual_risks=(ResidualRiskItem("RR-BAD", "Sparse class", "Committee", None, 20, ""),),
    )
    ok, st, rej = fsm.submit(bad_se)
    print(f"\n[INJECT 5. Non-customer proof + unowned condition + unaccepted residual risk] -> ok={ok} state={st}")
    for r in rej:
        print(f"  REJECT: {r}")


def cmd_expiry():
    print(f"=== Lab 5: Conditional Approval with Expiry & Cascade ({world.CASE_ID}, synthetic) ===")
    fsm = world.build_valid_fsm_through_live()
    print("State at day 95 (Shadow Exit conditional on C-FAX due day 100):")
    for row in fsm.snapshot():
        print(f"  {row['gate']:22s} | {row['state']:22s} | day={str(row['decided_day']):4s} | open_conds={row['open_conditions']} | pack={row['pack_version']}#{row['pack_digest']}")
    print(f"production_authorized(day 95) = {fsm.production_authorized}")

    expired = fsm.evaluate_expirations(101)
    print("\nEvaluated at day 101 (C-FAX unclosed past due day 100):")
    for g, detail in expired:
        print(f"  EXPIRED: {g} ({detail})")
    for row in fsm.snapshot():
        print(f"  {row['gate']:22s} | {row['state']:22s} | day={str(row['decided_day']):4s} | open_conds={row['open_conditions']}")
    print(f"production_authorized(day 101) = {fsm.production_authorized}")


def cmd_change():
    print(f"=== Lab 6: Change-Triggered Reapproval vs Continuous Delivery ({world.CASE_ID}, synthetic) ===")
    fsm = world.build_valid_fsm_through_live()
    fsm.close_condition("Shadow Exit", "C-FAX", 96)
    r1 = fsm.apply_change(ChangeEvent("CH-2201", 97, "within_approved_envelope", "Copy tweak inside verified prompt bounds", "Maya Lin", "envelope-check:sha991"))
    print(f"\n[CH-2201 within_approved_envelope] continuous_delivery_allowed={r1['continuous_delivery_allowed']} invalidated={r1['invalidated_gates']}")
    print(f"  note: {r1['note']}")

    r2 = fsm.apply_change(ChangeEvent("CH-2202", 99, "model_version_swap", "Swap base model from v1.4 to v2.0", "Maya Lin"))
    print(f"\n[CH-2202 model_version_swap] continuous_delivery_allowed={r2['continuous_delivery_allowed']} invalidated={r2['invalidated_gates']}")
    for row in fsm.snapshot():
        print(f"  {row['gate']:22s} | {row['state']:22s}")

    fsm2 = world.build_valid_fsm_through_live()
    r3 = fsm2.apply_change(ChangeEvent("CH-2203", 100, "new_write_tool_or_connector", "Add autonomous claim-payout write tool", "Maya Lin"))
    print(f"\n[CH-2203 new_write_tool_or_connector] continuous_delivery_allowed={r3['continuous_delivery_allowed']} invalidated={r3['invalidated_gates']}")


def cmd_delay():
    print(f"=== Lab 7: Procurement Delay & Commercial Impact ({world.CASE_ID}, synthetic) ===")
    print(f"{'Scenario':42s} | {'Days':>4s} | {'Carry $':>10s} | {'PV Loss $':>10s} | {'Renew $':>10s} | {'Total $':>11s} | {'Eff Renew':>9s}")
    print("-" * 112)
    for sc in world.delay_scenarios_fixture():
        imp = compute_delay_impact(sc)
        print(
            f"{imp.name:42s} | {imp.delay_days:4d} | "
            f"{imp.unrecovered_carry_cost_usd:10,.2f} | {imp.deferred_revenue_pv_loss_usd:10,.2f} | "
            f"{imp.expected_renewal_loss_usd:10,.2f} | {imp.total_commercial_impact_usd:11,.2f} | {imp.effective_renewal_prob:8.1%}"
        )


def cmd_approval():
    print(f"=== Lab 8: Customer-Controlled Final Approval & Public-Sector Assurance ({world.CASE_ID}, synthetic) ===")
    for ver in ("v1", "v2"):
        rep = evaluate_public_sector(world.public_sector_fixture(ver))
        print(f"\n[{ver}] {rep['customer_name']} | eval_date={rep['eval_date']} | findings={rep['finding_count']} | pass={rep['pass']}")
        for code, item, detail in rep["findings"]:
            print(f"  - {code} [{item}]: {detail}")
        print(f"  Note: {rep['counsel_note']}")


COMMANDS = {
    "questionnaire": cmd_questionnaire,
    "sow": cmd_sow,
    "risks": cmd_risks,
    "gates": cmd_gates,
    "expiry": cmd_expiry,
    "change": cmd_change,
    "delay": cmd_delay,
    "approval": cmd_approval,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("Usage: python3 de_procurement.py <" + "|".join(COMMANDS) + ">")
        sys.exit(2)
    COMMANDS[sys.argv[1]]()


if __name__ == "__main__":
    main()
