"""Unit tests for fieldkit.pilot_exp (Chapter 24, DE-026)."""
from fieldkit import pilot_exp as pe


def test_cluster_ab_exposes_naive_false_positive():
    ctrl, trt, _, _, _ = pe.synthetic_pilot_fixtures()
    res = pe.ab_cluster_analysis(ctrl, trt)
    assert res["lift"] == 0.045
    assert res["deff_control"] == 3.94
    assert res["naive_significant"] is True
    assert res["cluster_significant"] is False
    assert res["p_naive"] < 0.05 < res["p_cluster"]


def test_interleaving_preference_detects_paired_gain():
    _, _, (wn, wb, ties), _, _ = pe.synthetic_pilot_fixtures()
    res = pe.interleaving_preference(wn, wb, ties)
    assert res["decided"] == 120
    assert res["delta"] == 0.2333
    assert res["significant"] is True
    assert res["p_value"] < 0.02


def test_reproducible_pack_v1_rejected_v2_passes():
    _, _, _, bad, good = pe.synthetic_pilot_fixtures()
    r1 = pe.verify_reproducible_pack(bad)
    codes = {c for c, _ in r1["findings"]}
    assert not r1["pass"]
    assert {"REP1_NO_GIT_PIN", "REP2_UNPINNED_MODEL", "REP3_MISSING_HASH", "REP4_NO_SEED",
            "REP5_UNNAMED_ASSEMBLER", "REP6_NO_REVIEW_PLAN", "REP7_LOW_CATCH_TRIALS",
            "REP8_NO_OVERRIDE_AUDIT", "REP9_DIGEST_MISMATCH"} <= codes

    r2 = pe.verify_reproducible_pack(good)
    assert r2["pass"]
    assert r2["finding_count"] == 0
