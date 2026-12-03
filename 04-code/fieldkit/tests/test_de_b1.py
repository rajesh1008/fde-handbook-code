"""DE-021 (backfill B1) tests for fieldkit.usability and fieldkit.multimodal (labeled synthetic, seed 21)."""
import math
import pytest
from fieldkit.usability import sus, stats, plan, study, surface
from fieldkit.multimodal import voice, photos, pages


# ------------------------------------------------------------------ SUS
def test_sus_scoring_rule():
    assert sus.score([3] * 10) == 50.0
    assert sus.score([5, 1] * 5) == 100.0
    assert sus.score([1, 5] * 5) == 0.0
    assert sus.score([4, 2, 4, 2, 4, 2, 4, 2, 4, 2]) == 75.0


def test_sus_rejects_incomplete_or_out_of_range():
    with pytest.raises(ValueError):
        sus.score([3] * 9)
    with pytest.raises(ValueError):
        sus.score([3] * 9 + [6])


def test_naive_average_hides_the_reversed_items():
    assert sus.naive_score([5, 1] * 5) == 50.0 and sus.score([5, 1] * 5) == 100.0


# ------------------------------------------------------------------ intervals and discovery
def test_adjusted_wald_matches_add_two_rule_at_95():
    pt, lo, hi = stats.adjusted_wald(6, 6)
    assert abs(pt - (6 + stats.Z95 ** 2 / 2) / (6 + stats.Z95 ** 2)) < 1e-12
    assert abs(pt - 8 / 10) < 0.01
    assert 0.5 < lo < 0.6 and hi == 1.0


def test_plain_wald_collapses_at_the_boundary():
    assert stats.wald(6, 6)[1:] == (1.0, 1.0) and stats.wald(0, 6)[1:] == (0.0, 0.0)
    assert stats.adjusted_wald(0, 6)[2] > 0.3


def test_geometric_mean_interval_is_on_the_log_scale():
    g, lo, hi = stats.geo_mean_ci([10, 20, 40])
    assert abs(g - 20) < 1e-9 and abs(math.log(g) - (math.log(lo) + math.log(hi)) / 2) < 1e-9


def test_discovery_model_and_users_needed():
    assert abs(stats.discovered(0.31, 5) - (1 - 0.69 ** 5)) < 1e-12
    assert round(stats.discovered(0.31, 5), 2) == 0.84
    assert stats.users_needed(0.31, 0.85) == 6
    assert stats.users_needed(0.5, 0.75) == 2


def test_any_two_agreement():
    assert stats.any_two_agreement({"a", "b"}, {"b", "c"}) == pytest.approx(1 / 3)
    assert stats.any_two_agreement(set(), set()) == 1.0


def test_L_from_the_study_is_optimistic_against_the_design():
    r = study.run()
    assert r["r1"]["L_hat"] > r["r1"]["true_L"]
    assert r["r1"]["never_seen"]


# ------------------------------------------------------------------ plan lint and study
def test_plan_lint_draft_and_revised():
    rules = {x[0] for x in plan.lint(plan.draft_plan())}
    assert rules == {f"U{i}" for i in range(1, 11)}
    assert plan.lint(plan.revised_plan()) == []


def test_study_is_deterministic_and_round_two_holds_on_a_late_major_problem():
    a, b = study.run(), study.run()
    assert a["r1"]["sus"] == b["r1"]["sus"] and a["fixed"] == b["fixed"]
    assert "UP-01" in a["fixed"] and "UP-02" in a["fixed"]
    assert a["gate"] == "hold" and a["gate_open"] == ["UP-12"]
    assert "UP-13" in a["v2"]


def test_fix_rule_takes_all_major_and_two_minor():
    found = {"UP-01", "UP-03", "UP-06", "UP-07", "UP-09"}
    assert study.fixes(found) == {"UP-01", "UP-03", "UP-06", "UP-07"}


# ------------------------------------------------------------------ surface accessibility
def test_card_findings_are_assigned_to_an_owner():
    f = surface.check(surface.draft_card())
    owners = {(x[2], x[3]) for x in f}
    assert ("host-close", "host") in owners and ("partial-banner", "ours") in owners
    assert {x[0] for x in f} >= {"1.4.3", "1.4.1", "4.1.3", "2.5.8", "4.1.2", "2.1.1", "2.2.1"}


def test_revised_card_has_no_finding_of_ours():
    f = surface.check(surface.revised_card())
    assert [x for x in f if x[3] == "ours"] == [] and [x[2] for x in f] == ["host-close"]


# ------------------------------------------------------------------ voice
def test_wer_counts_substitutions_deletions_insertions():
    assert voice.edit_ops("a b c d".split(), "a x c".split()) == (1, 1, 0)
    assert voice.wer("a b c d", "a x c") == 0.5
    assert voice.wer("a b", "a b c") == 0.5


def test_low_wer_can_hide_many_wrong_slots():
    r = voice.score_asr(voice.make_calls())
    g = r["general model"]
    assert g["wer"] < 0.05 and g["calls_with_wrong_slot"] / g["n"] > 0.3
    assert r["digit grammar on slots"]["calls_with_wrong_slot"] < g["calls_with_wrong_slot"]


def test_read_back_reduces_wrong_slots():
    calls = voice.make_calls()
    before = voice.score_asr(calls)["general model"]["slot_wrong"]
    after = voice.confirm(calls, "general model")
    assert after["wrong_after"] < sum(before.values())


def test_endpoint_trade_off_and_acknowledgement():
    assert voice.cut_off_rate(400) > voice.cut_off_rate(700)
    a, b = voice.latency(endpoint_ms=400), voice.latency(endpoint_ms=700)
    assert a["answer_p95"] < b["answer_p95"]
    ack = voice.latency(endpoint_ms=700, ack=True)
    assert ack["first_sound_p95"] < b["answer_p95"] and ack["answer_p95"] == b["answer_p95"]
    assert voice.barge_in_stop_ms() == 210


# ------------------------------------------------------------------ photos
def test_ahash_and_hamming():
    px = [[i * 8 + j for j in range(8)] for i in range(8)]
    assert photos.hamming(photos.ahash(px), photos.ahash(px)) == 0
    inv = [[255 - v for v in row] for row in px]
    assert photos.hamming(photos.ahash(px), photos.ahash(inv)) == 64


def test_photo_intake_routes_without_accusing():
    r = photos.intake(photos.make_photos())
    assert r["cross_claim"] and r["same_claim_dupes"]
    for pid in r["no_meta"]:
        assert all("fraud" not in x for x in r["routes"][pid])


# ------------------------------------------------------------------ page images
def test_routing_costs_less_than_image_only_with_similar_errors():
    pg = pages.make_pages()
    img = pages.run(pg, "image only", True)
    rt = pages.run(pg, "routed", True)
    ocr = pages.run(pg, "ocr only", False)
    assert rt["cost_units"] < img["cost_units"] and rt["wrong_accepted"] < ocr["wrong_accepted"]
    assert rt["asked_sender"] == sum(p.legibility < pages.LEGIBILITY_FLOOR for p in pg)


def test_grounding_gate_holds_ungrounded_values():
    pg = pages.make_pages()
    off, on = pages.run(pg, "routed", False), pages.run(pg, "routed", True)
    assert on["held_ungrounded"] > 0 and on["wrong_accepted"] < off["wrong_accepted"]


def test_region_lineage_support():
    ok, bad = pages.example_lineage()
    assert ok.supports() and not bad.supports()
