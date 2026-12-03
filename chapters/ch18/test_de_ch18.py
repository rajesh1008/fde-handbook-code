"""DE-018 tests for fieldkit.review (Kestrel Review Desk, labeled synthetic, seed 18)."""
import math
import pytest
from fieldkit.review import (
    SEED, CASE, NOTE, HOURLY, MEAN_HANDLE_MIN, erlang_c, p_wait_gt, mean_wait, staff, sqrt_staffing, scheduled,
    tlx_raw, tlx_weighted, tally_from_pairs, wilson, p_detect, catch_trials_needed, fisher_two_sided, kappa,
    luminance, contrast, oversight, a11y, adoption, plan, run_lab, format_report, PAIRS_EXAMPLE, TLX_EXAMPLE,
)

LAB = run_lab()


def test_desk_is_labeled_synthetic():
    assert SEED == 18 and CASE == "KR-1810"
    assert "Labeled synthetic" in NOTE and "not a published study" in NOTE and "not a measurement of any real reviewer" in NOTE
    assert "Labeled synthetic" in format_report(LAB)


def test_register_lint_finds_each_draft_gap_and_clears_the_revision():
    rules = {(pid, rule) for pid, rule, _ in LAB["register"]["draft"]}
    assert rules == {("D1", "R3"), ("D1", "R5"), ("D2", "R6"), ("D3", "R2"), ("D4", "R3"), ("D4", "R7"), ("D5", "R8"), ("D8", "R1")}
    assert LAB["register"]["revised"] == []


def test_high_stakes_on_the_loop_needs_a_reason():
    p = oversight.Point("X", "freeze", "high", "on-the-loop", reviewer="lead", can_override=True, stop="lead",
                        sample_rate=0.1, alert=True, competence="T")
    assert ("X", "R4") in {(a, b) for a, b, _ in oversight.lint([p])}
    p.reason = "volume makes per-case review impossible; 100% sampled within 1 hour"
    assert oversight.lint([p]) == []


def test_erlang_c_known_values():
    assert erlang_c(1, 0.5) == pytest.approx(0.5)            # M/M/1: P(wait) = utilization
    assert erlang_c(2, 1.0) == pytest.approx(1 / 3)
    assert erlang_c(3, 3.0) == 1.0 and math.isinf(mean_wait(3, 1.0, 1 / 3))
    assert mean_wait(1, 0.5, 1.0) == pytest.approx(1.0)       # M/M/1: Wq = rho / (mu - lambda)
    assert p_wait_gt(1, 0.5, 1.0, 2.0) == pytest.approx(0.5 * math.exp(-1.0))


def test_staffing_meets_the_objective_with_one_fewer_failing():
    lam, mu = 136 / 60, 1 / MEAN_HANDLE_MIN
    c = staff(lam, mu, 5, 0.10, 0.85)
    assert c == 10 and p_wait_gt(c, lam, mu, 5) <= 0.10 and lam / mu / c <= 0.85
    assert lam / mu / (c - 1) > 0.85 or p_wait_gt(c - 1, lam, mu, 5) > 0.10
    assert scheduled(10, 0.25) == 14 and scheduled(9, 0.25) == 12
    assert sqrt_staffing(9.0, 1.0) == 12


def test_hourly_plan_and_simulation_agree_and_flat_staffing_fails():
    s = LAB["sims"]
    assert sum(p["c"] for p in LAB["plans"]["ai-first"]) == 82
    assert s["by hour (Erlang C)"]["p_gt_t"] <= 0.10
    assert s["flat at the daily average"]["p_gt_t"] > 0.10
    assert s["AI outage on ai-first staffing"]["p_gt_t"] > 0.5
    assert sum(p["c"] for p in LAB["plans"]["unassisted"]) > sum(p["c"] for p in LAB["plans"]["decide-first"]) > 82


def test_tlx_scoring():
    assert tlx_raw(TLX_EXAMPLE) == pytest.approx(47.5)
    t = tally_from_pairs(PAIRS_EXAMPLE)
    assert sum(t.values()) == 15 and t["mental"] == 5 and t["physical"] == 0
    assert tlx_weighted(TLX_EXAMPLE, t) == pytest.approx((70 * 5 + 65 * 4 + 35 * 2 + 60 * 3 + 45) / 15)
    with pytest.raises(AssertionError):
        tlx_weighted(TLX_EXAMPLE, {**t, "mental": 4})


def test_wilson_and_catch_trial_counts():
    lo, hi = wilson(36, 40)
    assert 0.76 < lo < 0.78 and 0.95 < hi < 0.97
    assert catch_trials_needed(0.85, 0.05) == 196


def test_breaks_hold_detection_and_unbroken_sessions_decay():
    v = LAB["vigilance"]
    hb, nb = v["breaks-50-10"]["total"]; hu, nu = v["unbroken"]["total"]
    assert hb / nb > hu / nu + 0.1
    assert p_detect(0) > p_detect(60) > p_detect(240) >= 0.55


def test_fisher_exact_matches_a_known_table():
    # tea-tasting table [[3, 1], [1, 3]]: two-sided p = 0.4857
    assert fisher_two_sided(3, 1, 1, 3) == pytest.approx(0.4857, abs=1e-4)


def test_decide_first_cuts_overreliance_but_accuracy_needs_more_cases():
    r = LAB["reliance"]
    assert r["arms"]["ai-first"]["overreliance"] > r["arms"]["decide-first"]["overreliance"]
    assert r["p_overreliance_ai_vs_decide"] < 0.01 and r["p_accuracy_ai_vs_decide"] > 0.05
    assert r["prefer"]["ai-first"] > r["prefer"]["decide-first"]
    assert r["arms"]["ai-first"]["accuracy"] > r["ai_alone"] > r["arms"]["unassisted"]["accuracy"]


def test_kappa_known_values():
    assert kappa([("a", "a"), ("b", "b")] * 5) == pytest.approx(1.0)
    pairs = [("y", "y")] * 20 + [("y", "n")] * 5 + [("n", "y")] * 10 + [("n", "n")] * 15
    assert kappa(pairs) == pytest.approx(0.4)


def test_rubber_stamp_hides_from_kappa_and_shows_in_dwell():
    per = LAB["audit"]["per"]
    assert per["R6"]["kappa"] > 0.8                  # agreement with the second review looks fine
    assert per["R6"]["below_floor"] > 0.8 and per["R6"]["caught_disagree"] == 0
    flagged = dict(LAB["audit"]["flags"])
    assert set(flagged) == {"R3", "R6"}


def test_reliance_is_not_calibrated_to_confidence():
    b = LAB["trust"]["bands"]
    assert LAB["trust"]["ece"] < 0.02
    assert b[0]["gap"] > 0.10 and abs(b[-1]["gap"]) < 0.02
    assert max(x["overreliance"] for x in b) - min(x["overreliance"] for x in b) < 0.06


def test_wcag_luminance_and_contrast():
    assert luminance("#FFFFFF") == pytest.approx(1.0) and luminance("#000000") == 0.0
    assert contrast("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert contrast("#767676", "#FFFFFF") == pytest.approx(4.54, abs=0.01)
    assert a11y.large_text(24, False) and a11y.large_text(18.67, True) and not a11y.large_text(18, True)


def test_wcag_checker_on_the_two_screens():
    crit = {sc for sc, *_ in LAB["a11y"]["draft"]}
    assert crit == {"1.4.3", "1.4.11", "1.4.1", "2.5.8", "2.4.7", "4.1.2", "2.1.1", "2.4.11", "3.3.7", "4.1.3", "2.2.1"}
    assert LAB["a11y"]["revised"] == [] and len(LAB["a11y"]["manual"]) == 7


def test_timing_adjustable_rule():
    base = {"components": []}
    assert a11y.check({**base, "timeout": {"minutes": 5, "warn_s": 19, "extend_simple": True, "extend_times": 10}})
    assert not a11y.check({**base, "timeout": {"minutes": 5, "warn_s": 20, "extend_simple": True, "extend_times": 10}})
    assert not a11y.check({**base, "timeout": {"minutes": 5, "adjust_factor": 10}})


def test_proficiency_checks_separate_rotation_from_drafts_only():
    c = LAB["competence"]
    assert all(m["status"] == "pass" for m in c["Q0"].values())
    assert c["Q2"]["R6"]["status"] == "fail" and c["groups"]["p"] < 0.01 and c["groups"]["p_q0"] > 0.5
    assert sum(m["status"] == "retest" for m in c["Q2"].values()) == 3


def test_adoption_flags_rising_use_with_falling_detection():
    a = LAB["adoption"]
    assert [w["week"] for w in a if any("catch-trial" in f for f in w["flags"])] == [6, 7, 8]
    assert a[-1]["use"] > a[0]["use"]


def test_plan_lint():
    assert len(LAB["plan"]["draft"]) == 8 and LAB["plan"]["revised"] == []
    assert all(s >= n for s, n in zip(LAB["plan"]["revised_scheduled"], LAB["plan"]["needed"]))
    assert ("P4", "longest continuous block 90 minutes") in plan.lint({"breaks": {"max_block_min": 90}})


def test_specialist_pools_cost_a_reviewer_at_the_peak():
    sp = LAB["split_peak"]
    assert sp["pooled"] == 10 and sp["split"] == {"standard": 6, "complex": 5} and sp["total"] == 11


def test_study_size_for_overreliance_and_accuracy():
    from fieldkit.review.reliance import n_two_proportions
    assert n_two_proportions(0.5, 0.4) == 388          # textbook check: about 385 to 390 per arm
    ss = LAB["study_size"]
    assert ss["overreliance_wrong_cases"] == 55 and ss["overreliance_disputes"] == 367
    assert ss["accuracy_disputes"] > 2500
