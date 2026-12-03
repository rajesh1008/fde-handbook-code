"""Unit tests for fieldkit.delivery_ops (Backfill B2, DE-025)."""
from fieldkit import delivery_ops as dops


def test_change_request_bad_vs_good():
    cr_bad, cr_good, _, _ = dops.synthetic_b2_fixtures()
    r1 = dops.evaluate_change_request(cr_bad)
    codes = {c for c, _ in r1["findings"]}
    assert not r1["pass"]
    assert "CR3_UNNAMED_REQUESTER" in codes
    assert "CR4_MISSING_DUAL_SIGNOFF" in codes
    assert "CR5_UNPRICED_SCOPE_CREEP" in codes
    assert "CR6_UNFUNDED_FIXED_FEE_BURN" in codes
    assert r1["net_margin_delta_usd"] == -24_500.0
    assert len(r1["invalidated_gates"]) == 5

    r2 = dops.evaluate_change_request(cr_good)
    assert r2["pass"]
    assert r2["billed_revenue_usd"] == 36_400.0
    assert r2["net_margin_delta_usd"] == 11_900.0


def test_multiparty_raci_bad_vs_good():
    _, _, raci_bad, raci_good = dops.synthetic_b2_fixtures()
    m1 = dops.audit_multiparty_raci(raci_bad)
    codes = {c for c, _, _ in m1["findings"]}
    assert not m1["pass"]
    assert {"MP1_AMBIGUOUS_FIRM", "MP2_NO_ACCOUNTABLE_PERSON", "MP3_BAD_TRIAGE_SLA", "MP4_NO_CONTRACT_STUB", "MP5_NO_ESCALATION"} <= codes

    m2 = dops.audit_multiparty_raci(raci_good)
    assert m2["pass"]
    assert m2["finding_count"] == 0
