"""DE-022 tests for fieldkit.governance (labeled synthetic governance labs, case GV-2122, seed 22)."""
import pytest
from fieldkit.governance import (world as W, fairness as F, contest as C, purposes as P, retention as R,
                                 cards as K, crosswalk as X, sources as S)

BASE = "M0 base (with device signal)"


# ------------------------------------------------------------------ sources register
def test_every_clause_belongs_to_a_registered_source():
    assert set(S.CLAUSES) <= set(S.SOURCES)


def test_statuses_are_from_the_closed_set():
    assert {s["status"] for s in S.SOURCES.values()} <= {"final", "voluntary", "draft", "withdrawn", "superseded", "not-read"}


def test_not_read_sources_have_no_clauses():
    for k, s in S.SOURCES.items():
        if s["status"] == "not-read":
            assert not S.CLAUSES.get(k)


# ------------------------------------------------------------------ fairness
def test_wilson_interval_contains_rate():
    p, lo, hi = F.wilson(245, 500)
    assert p == 0.49 and lo < p < hi and 0 <= lo and hi <= 1


def test_impact_ratio_designed_values():
    out, pick = F.lda_search(W.LENDING, BASE, W.TOLERANCE_POINTS, "under 62", "62 and over")
    ir = {o["model"]: round(o["ir"], 3) for o in out}
    assert ir == {BASE: 0.754, "M1 device signal removed": 0.875, "M2 M1 plus cash-flow features": 0.952}


def test_lda_search_picks_best_ratio_within_owner_tolerance():
    out, pick = F.lda_search(W.LENDING, BASE, W.TOLERANCE_POINTS, "under 62", "62 and over")
    assert pick == "M1 device signal removed"
    assert not [o for o in out if o["model"].startswith("M2")][0]["within"]


def test_wider_tolerance_changes_the_choice():
    _, pick = F.lda_search(W.LENDING, BASE, 1.0, "under 62", "62 and over")
    assert pick.startswith("M2")


def test_small_category_excluded_under_two_percent_but_still_listed():
    top, rows = F.impact_table(W.employ_by("race"), 0.02)
    nh = [r for r in rows if r["cat"].startswith("Native Hawaiian")][0]
    assert nh["excluded"] and nh["n"] == 18


def test_sex_ratio_interval_straddles_four_fifths():
    top, rows = F.impact_table(W.employ_by("sex"), 0.02)
    f = [r for r in rows if r["cat"] == "Female"][0]
    assert round(f["ir"], 3) == 0.807 and f["ir_lo"] < 0.8 < f["ir_hi"]


def test_intersection_shows_what_single_axes_hide():
    _, rows = F.impact_table(W.employ_cells(), 0.02)
    fb = [r for r in rows if r["cat"] == "Female x Black or African American"][0]
    assert round(fb["ir"], 2) == 0.62 and fb["ir_hi"] < 0.9
    _, race = F.impact_table(W.employ_by("race"), 0.02)
    assert all(r.get("ir", 1) >= 0.8 for r in race if not r["excluded"])


def test_fairness_record_v1_findings_and_v2_clean():
    rules = {r for r, _ in F.lint_record(W.records("v1"), S.SOURCES)}
    assert {"F1", "F3", "F4", "F5", "F6", "F7", "F8", "F9"} <= rules
    assert F.lint_record(W.records("v2"), S.SOURCES) == []


# ------------------------------------------------------------------ contestability
def test_generic_reason_is_flagged():
    d = W.declines("v1")[0]
    assert d["reasons"] == ["did not meet internal standards"]
    assert C.lint([d])["reason"]


def test_v2_reasons_are_the_actual_top_factors():
    for d in W.declines("v2"):
        assert d["reasons"] == C.actual_reasons(d["contrib"], 2)
    assert C.lint(W.declines("v2")) == {"reason": [], "path": [], "provenance": []}


def test_v1_missing_paths_and_pins_counted():
    l = C.lint(W.declines("v1"))
    assert len(l["path"]) == 8 and len(l["provenance"]) == 6


def test_appeals_summary():
    a = C.appeals(W.declines("v2"))
    assert (a["appealed"], a["overturned"], a["late"], a["replayed"]) == (10, 4, 1, 10)


def test_declines_are_deterministic():
    assert W.declines("v2") == W.declines("v2")


# ------------------------------------------------------------------ purposes and DPIA
def test_purpose_register_v1_findings():
    f = P.lint(W.purposes("v1"))
    assert sorted((r, p) for r, p, _ in f) == sorted([("DP3", "P1"), ("DP5", "P3"), ("DP2", "P5"), ("DP1", "P7"),
                                                      ("DP7", "P7"), ("DP6", "P8"), ("DP4", "P9")])
    assert P.lint(W.purposes("v2")) == []


def test_art35_screen_hits_automated_significant_decision():
    assert "a" in P.screen(W.purposes("v2")[0])


# ------------------------------------------------------------------ retention
def test_retention_v1_findings_and_v2_clean():
    f = R.lint(W.stores("v1"))
    assert {(r, s) for r, s, _ in f} >= {("RS3", "S01"), ("RS5", "S01"), ("RS8", "S05"), ("RS6", "S06"), ("RS2", "S08"),
                                          ("RS7", "S08"), ("RS1", "S14"), ("RS4", "S15")}
    assert R.lint(W.stores("v2")) == []


def test_erasure_reaches_every_derived_store():
    reached, actions = R.erase(W.stores("v2"), ["S01", "S04", "S13"])
    assert set(reached) == {"S01", "S04", "S05", "S06", "S07", "S08", "S11", "S13"}
    acts = dict(actions)
    assert acts["S04"].startswith("hold") and "retrain" in acts["S08"]


def test_erasure_does_not_touch_unrelated_stores():
    reached, _ = R.erase(W.stores("v2"), ["S01", "S04", "S13"])
    assert not {"S09", "S10", "S12", "S14", "S15"} & set(reached)


# ------------------------------------------------------------------ cards
def test_cards_v1_findings_and_v2_clean():
    rules = {r for c in W.cards("v1") for r, *_ in K.lint(c)}
    assert rules == {"CD1", "CD2", "CD3", "CD4", "CD5", "CD6"}
    assert [x for c in W.cards("v2") for x in K.lint(c)] == []


def test_model_card_has_mitchell_sections_and_datasheet_has_gebru_sections():
    assert len(K.MODEL_CARD) == 9 and len(K.DATASHEET) == 7


# ------------------------------------------------------------------ crosswalk
def test_crosswalk_v1_findings():
    f = X.lint(W.controls("v1"), sources=W.sources_v1())
    assert {r for r, *_ in f} == {"X1", "X2", "X4", "X5", "X6", "X7", "X8", "X9"}


def test_crosswalk_v2_clean():
    assert X.lint(W.controls("v2")) == []


def test_not_read_rows_carry_no_clause_text():
    for c in W.controls("v2"):
        for m in c["maps"]:
            if S.SOURCES[m["src"]]["status"] == "not-read":
                assert m["clause"] == ""


def test_evidence_reuse():
    fw, n_evidence, reuse = X.coverage(W.controls("v2"))
    assert n_evidence == 21 and reuse > 2 and fw["NIST-AI-100-1"] == 13


@pytest.mark.parametrize("profile", sorted(W.PROFILES))
def test_public_sector_overlay_closes_gaps(profile):
    p = W.PROFILES[profile]
    before = X.overlay(W.controls("v2"), p)
    assert bool(before) == (profile != "eu-public")   # Art 27(1) also names credit deployers, so the lender already maps it
    assert X.overlay(W.controls("v2") + W.public_controls(), p) == []
