"""DE-016 tests for fieldkit.promote (Larkspur Release Desk, labeled synthetic, seed 16)."""
from fieldkit.promote import (
    Bundle, PROD, plans, lint_bundle, diff, required_stages, run_pipeline, SPRT, Ramp, stream, run_canary,
    CheckRuns, single_run_block_rate, rate_plan, stage_cost, EVAL_STAGES, drill, InFlight, lint_approvals,
    retirement, weekly_drift, WEEKLY_ALIAS, WEEKLY_PINNED, sign, verify_signature, run_lab, format_report,
    SEED, CASE, NOTE, TEST,
)

LAB = run_lab()
REL = {r["name"]: r for r in LAB["releases"]}


def test_desk_is_labeled_synthetic():
    assert SEED == 16 and CASE == "LR-1608"
    assert "Labeled synthetic" in NOTE and "not a published benchmark" in NOTE
    assert "Caldwell" in NOTE


def test_bundle_digest_changes_with_any_component():
    b = Bundle("x", dict(PROD.components, prompt="extract-p15"))
    assert b.digest() != PROD.digest() and diff(PROD, b) == ["prompt"]
    assert Bundle("y", dict(PROD.components)).digest() == PROD.digest()


def test_alias_is_refused_and_pin_is_accepted():
    assert lint_bundle(PROD) == []
    bad = Bundle("a", dict(PROD.components, model="provider-x/extract-m-latest"))
    assert any("alias" in p for p in lint_bundle(bad))
    undated = Bundle("u", dict(PROD.components, model="provider-x/extract-m"))
    assert any("dated snapshot" in p for p in lint_bundle(undated))
    assert REL["v42-alias"]["decision"] == "refused" and REL["v42-alias"]["stopped_at"] == "build"


def test_stages_follow_what_changed_and_unknown_runs_everything():
    assert required_stages(["router"]) == ["build", "offline", "shadow", "canary"]
    assert required_stages(["eval_set"]) == ["build", "rebaseline"]
    assert "rollback_drill" in required_stages(["journal_schema"])
    assert required_stages(["feature_flags"]) == ["build", "offline", "redteam", "shadow", "rollback_drill", "canary"]


def test_router_release_promotes_after_ramp_minimums():
    c = REL["v42-router"]["detail"]["canary"]
    assert REL["v42-router"]["decision"] == "released"
    assert c["decision"] == "promote" and c["labels"] == 700 and c["errors"] == 32 and c["stage_reached"] == 0.5


def test_prompt_release_blocked_offline_on_mailed_slice():
    r = REL["v42-prompt"]
    assert r["decision"] == "blocked" and r["stopped_at"] == "offline"
    row = [x for x in r["detail"]["offline"] if x["slice"] == "first notice, mail"][0]
    assert row["verdict"] == "fail" and abs(row["p"] - 0.000488) < 1e-6


def test_model_inconclusive_offline_goes_to_canary_and_rolls_back():
    r = REL["v42-model"]
    fax = [x for x in r["detail"]["offline"] if x["slice"] == "first notice, fax"][0]
    assert fax["verdict"] == "inconclusive" and r["detail"]["inconclusive_routed_to_canary"]
    assert r["detail"]["shadow"]["verdict"] == "pass" and r["detail"]["shadow"]["channels"] == "email+portal"
    c = r["detail"]["canary"]
    assert r["decision"] == "rolled_back" and c["labels"] == 15 and c["errors"] == 5 and c["stage_reached"] == 0.01
    assert r["detail"]["live_after"] == PROD.short()


def test_rules_release_refused_on_separation_of_duties():
    p = REL["v42-rules"]["detail"]["approvals"]
    assert REL["v42-rules"]["decision"] == "refused"
    assert any("cannot approve their own" in x for x in p)
    assert any("rule-owner" in x for x in p) and any("two approvers" in x for x in p)


def test_eval_refresh_rebaselines_without_canary():
    r = REL["v42-eval"]
    assert r["decision"] == "rebaselined" and "canary" not in r["stages"]
    assert r["detail"]["rebaseline"]["old"] == (12, 300) and r["detail"]["rebaseline"]["new"] == (19, 300)


def test_journal_one_step_unsafe_expand_safe_contract_safe():
    assert REL["v42-journal"]["decision"] == "blocked" and REL["v42-journal"]["stopped_at"] == "rollback_drill"
    assert len(REL["v42-journal"]["detail"]["rollback_drill"]["unreadable_by_previous"]) == 7
    assert REL["v42-expand"]["decision"] == "released"
    assert REL["v42-expand"]["detail"]["rollback_drill"]["resumed_by_previous"] == 7
    assert LAB["contract_step"]["safe"] and LAB["contract_step"]["resumed_by_previous"] == 7


def test_sprt_boundaries_and_rates():
    assert round(TEST.upper, 4) == 2.9444 and round(TEST.lower, 4) == -2.9444
    s = LAB["outcome_study"]
    assert s["0.04"]["promote"] == 0.96 and s["0.08"]["rollback"] == 0.998 and s["0.06"]["rollback"] == 0.71
    assert LAB["small_budget_6pct"]["hold"] == 0.321


def test_peeking_inflates_false_rollbacks():
    g = LAB["peeking"]["good"]
    assert g["naive_peek"] == 0.141 and g["fixed_end"] == 0.028 and g["sprt"] == 0.035
    assert LAB["peeking"]["bad"]["sprt"] == 0.953


def test_flaky_single_run_gate_and_rate_plan():
    assert LAB["single_run_block_rate"] == 0.608125 and LAB["retry3_green"] == 0.775106
    assert LAB["s5_green_within_3"] == 0.908875 and LAB["s6_masked_by_3_retries"] == 0.0
    assert rate_plan(0.05, 0.20) == dict(n=50, c=5, zero_failure_n=59)
    assert LAB["flaky"]["S4 multi-tool reschedule"]["status"] == "flaky"


def test_cache_skips_what_did_not_change():
    assert LAB["cost"]["v42-router"]["cached"]["cost"] == 30.12
    assert LAB["cost"]["v42-router"]["full"]["cost"] == 76.14
    assert LAB["cost"]["v42-model"]["cached"]["cost"] == 76.14
    assert LAB["cost"]["v42-flags"]["cached"]["cost"] == 76.14   # unknown kind fails toward re-running


def test_signature_and_chain_detect_tampering():
    t = LAB["tamper"]
    assert t["signature_ok"] and not t["tampered_signature_ok"]
    assert t["chain_ok"] and t["edit_middle_breaks_at"] == 2
    assert t["edit_last_links_ok"] and not t["edit_last_head_matches"]


def test_alias_drift_alarms_pinned_does_not():
    assert not any(w["alarm"] for w in LAB["weekly_pinned"])
    assert [w["week"] for w in LAB["weekly_alias"] if w["alarm"]] == [5, 6, 7, 8]


def test_retirement_and_freeze():
    r = LAB["retirement_prod"]
    assert r["days_left"] == 26 and r["requalify"]
    f = LAB["freeze_checks"]
    assert f["normal"] and f["emergency_ok"] == [] and f["emergency_late"]


def test_format_report_is_stable():
    a, b = format_report(), format_report()
    assert a == b and "v42-model     rolled_back" in a and "LR-1608" in a
