"""Unit tests for fieldkit.sre_ai (Chapter 25, DE-027)."""
from fieldkit import sre_ai as sa


def test_genai_trace_linter_catches_orphan_pii_and_missing_attrs():
    bad, good, _, _, _ = sa.synthetic_sre_fixtures()
    r1 = sa.lint_genai_trace(bad)
    codes = {c for c, _, _ in r1["findings"]}
    assert not r1["pass"]
    assert {"OTEL1_ORPHAN_SPAN", "OTEL2_MISSING_GENAI_ATTRS", "OTEL3_RAW_PII_IN_TRACE"} <= codes
    r2 = sa.lint_genai_trace(good)
    assert r2["pass"]


def test_quality_and_reviewer_slo_burn_rates():
    _, _, slos, _, _ = sa.synthetic_sre_fixtures()
    res = {s.name: sa.evaluate_burn_rate(s) for s in slos}
    assert res["Availability (HTTP 2xx)"]["action"] == "OK"
    assert res["Citation Groundedness Quality"]["action"] == "PAGE_SEV2_SUSTAINED_BURN"
    assert res["Schema Contract Validity"]["action"] == "PAGE_SEV1_FAST_BURN"
    assert res["Ch 18 Reviewer Queue Wait <=4h"]["action"] == "TICKET_SLOW_BURN"


def test_ai_disaster_recovery_bad_vs_good():
    _, _, _, bad, good = sa.synthetic_sre_fixtures()
    r1 = sa.audit_ai_disaster_recovery(bad)
    codes = {c for c, _, _ in r1["findings"]}
    assert not r1["pass"]
    assert {"DR1_RPO_BREACH", "DR2_RTO_BREACH", "DR3_SINGLE_REGION", "DR4_UNTESTED_RESTORE", "DR5_UNNAMED_OWNER"} <= codes
    r2 = sa.audit_ai_disaster_recovery(good)
    assert r2["pass"]
