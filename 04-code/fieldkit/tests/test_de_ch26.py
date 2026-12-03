"""Tests for Chapter 26 (DE-028): Gap G causal value measurement & Gap K vendor exit."""
from fieldkit import causal_value as cv


def test_did_exposes_naive_pre_post_overstatement():
    (tp, tpo, cp, cpo, pt_t, pt_c), _, _, _ = cv.synthetic_ch26_fixtures()
    res = cv.difference_in_differences(tp, tpo, cp, cpo, pt_t, pt_c, cluster_deff=2.1)
    assert res.parallel_trends_ok is True
    assert res.naive_pre_post > 11.5
    assert 7.0 < res.did_estimate < 7.8
    assert res.overstatement_pct > 55.0  # Naive pre/post inflates lift by >55%!
    assert 0.0 < res.conservative_cfo_bound < res.did_estimate < res.ci95_high


def test_vendor_exit_auditor_blocks_incomplete_handover_and_passes_drilled():
    _, v1, v2, _ = cv.synthetic_ch26_fixtures()
    r1 = cv.audit_vendor_exit(v1)
    r2 = cv.audit_vendor_exit(v2)
    assert r1["status"] == "HOLD_BLOCKERS"
    assert len(r1["blocker_ids"]) == 4
    assert r1["readiness_score"] < 0.5
    assert r2["status"] == "EXIT_READY"
    assert r2["readiness_score"] == 1.0
    assert r2["blocker_ids"] == []


def test_two_year_operating_models_include_energy_review_and_capability():
    _, _, _, models = cv.synthetic_ch26_fixtures()
    evals = [cv.evaluate_two_year_model(m) for m in models]
    handover, hybrid, managed = evals
    assert handover["total_cost_2y_usd"] < hybrid["total_cost_2y_usd"] < managed["total_cost_2y_usd"]
    assert handover["net_realized_value_2y_usd"] > managed["net_realized_value_2y_usd"]
    assert handover["capability_retention_index"] > 0.90
    assert managed["capability_retention_index"] < 0.30
    assert handover["energy_kwh_2y"] == 648.0
