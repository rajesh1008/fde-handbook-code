"""Tests for Chapter 28 (DE-031): pricing, channels, productization ROI, and internal FDE DX."""
from fieldkit import practice_scale as psc


def test_pricing_models_quantify_channel_and_outcome_variance():
    pricing, _, _, _ = psc.synthetic_ch28_fixtures()
    res = [psc.evaluate_pricing_model(p) for p in pricing]
    seat, usage, hybrid, pure_out = res
    assert seat["base_gross_margin_pct"] > 60.0
    assert hybrid["stress_gross_margin_pct"] > 50.0
    # Pure outcome + 18% reseller fee collapses sharply under downside outcome variance!
    assert pure_out["stress_gross_margin_pct"] < 35.0


def test_productization_rule_of_three_and_dx_telemetry():
    _, assets, dx1, dx2 = psc.synthetic_ch28_fixtures()
    r = [psc.evaluate_productization_gate(a) for a in assets]
    assert r[0]["decision"] == "KEEP_BESPOKE"
    assert r[1]["decision"] == "KEEP_BESPOKE" and any("PR-03" in x for x in r[1]["reasons"])
    assert r[2]["decision"] == "PRODUCTIZE" and r[2]["payback_ratio"] == 3.5

    d1, d2 = psc.audit_internal_dx(dx1), psc.audit_internal_dx(dx2)
    assert d1["healthy"] is False and d1["total_setup_hours"] == 76.0
    assert d2["healthy"] is True and d2["total_setup_hours"] == 14.0
