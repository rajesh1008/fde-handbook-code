"""Unit and integration tests for fieldkit.secworkshop (Chapter 23, DE-024)."""
from fieldkit import secworkshop as sw


def test_q2e_pass2_flags_stale_drift_unnamed_and_ai_draft():
    qs, evs, day = sw.synthetic_q2e_fixture("pass2")
    rep = sw.map_and_audit_q2e(qs, evs, day)
    codes = {c for c, _, _ in rep["findings"]}
    assert not rep["pass"]
    assert rep["total_questions"] == 41
    assert "Q2E1_OPEN_FINDING" in codes
    assert "Q2E2_UNCHECKED_AI_DRAFT" in codes
    assert "Q2E4_STALE_EVIDENCE" in codes
    assert "Q2E5_CONFIG_DRIFT" in codes
    assert "Q2E6_UNNAMED_VERIFIER" in codes


def test_q2e_pass3_clears_all_41_questions():
    qs, evs, day = sw.synthetic_q2e_fixture("pass3")
    rep = sw.map_and_audit_q2e(qs, evs, day)
    assert rep["pass"]
    assert rep["clean_questions"] == 41
    assert rep["blocked_questions"] == 0
    assert rep["finding_count"] == 0


def test_supplychain_drill_pass2_fails_all_5_controls():
    r2 = sw.run_supplychain_drill("pass2")
    assert not r2["pass"]
    assert len(r2["failed_controls"]) == 5
    assert r2["pickle_verdict"] != "allow"
    assert r2["mcp_gate"] == "blocked"
    assert len(r2["typosquat_blocks"]) == 1
    assert len(r2["license_issues"]) == 1
    assert len(r2["file_mismatches"]) == 1


def test_supplychain_drill_pass3_passes_all_5_controls():
    r3 = sw.run_supplychain_drill("pass3")
    assert r3["pass"]
    assert r3["failed_controls"] == []
    assert r3["mcp_gate"] == "pass"
    assert r3["sig_ok"]


def test_defeaters_and_fallback_pass2_vs_pass3():
    d2, dr2 = sw.synthetic_defeaters_fixture("pass2")
    r2 = sw.audit_defeaters_and_fallback(d2, dr2)
    codes = {c for c, _, _ in r2["findings"]}
    assert not r2["pass"]
    assert "DEF1_UNAGREED_DEFEATER" in codes
    assert "DEF2_SELF_REVIEW_ONLY" in codes
    assert "DEF3_NO_FALSIFIER" in codes
    assert "DEF4_PROVENANCE_UNDISCLOSED" in codes
    assert "DEF5_UNVERIFIED_OWNER" in codes
    assert "DEB1_NO_MANUAL_FALLBACK" in codes
    assert "DEB2_STALE_FALLBACK_DRILL" in codes
    assert "DEB3_NO_FALLBACK_OWNER" in codes

    d3, dr3 = sw.synthetic_defeaters_fixture("pass3")
    r3 = sw.audit_defeaters_and_fallback(d3, dr3)
    assert r3["pass"]
    assert r3["finding_count"] == 0
