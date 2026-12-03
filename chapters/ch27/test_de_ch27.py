"""Tests for Chapter 27 (DE-030): staffing utilization, bench buffer, sustainability & mentoring."""
from fieldkit import practice_staffing as ps


def test_utilization_plans_catch_overbooked_and_underbooked():
    plans, _, _ = ps.synthetic_ch27_fixtures()
    res = [ps.evaluate_utilization_plan(p) for p in plans]
    over, bal, under = res
    assert over["healthy"] is False and len(over["findings"]) == 5
    assert bal["healthy"] is True and bal["findings"] == []
    assert under["healthy"] is False and any("ST-02" in f for f in under["findings"])


def test_sustainability_auditor_flags_burnout_and_passes_rotated_pods():
    _, v1, v2 = ps.synthetic_ch27_fixtures()
    r1 = ps.audit_sustainability(v1)
    r2 = ps.audit_sustainability(v2)
    assert r1["at_risk_count"] == 3 and r1["healthy_ratio"] == 0.4
    assert r2["at_risk_count"] == 0 and r2["healthy_ratio"] == 1.0
