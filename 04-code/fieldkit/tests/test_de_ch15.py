"""DE-015: fieldkit.subeval — subgroup analysis and evaluation-driven development (Solstice, seed 15)."""
from fieldkit.subeval import (
    CASE, SEED, DESK,
    insurance_language, insurance_region, lending_income,
    healthcare_clinic, healthcare_language, employment_family,
    named_groups, report, claim_supported, n_to_show,
    lending_impossibility, insurance_week8, lint, lint_employment,
    employment_stats, solstice_contracts, release_gate, contract_for_group,
    run_lab, format_report,
)
from fieldkit.subeval.world import CONTEST


def test_desk_is_labeled_synthetic():
    assert SEED == 15 and CASE == "SD-1507" and "Solstice" in DESK
    lab = run_lab()
    assert "labeled synthetic" in lab["note"].lower()
    for name in ("Caldwell", "Pennant", "Greystone", "Northline", "Meridian"):
        # the note may mention those names only to say the desk is not one of them
        assert f"Not a Caldwell" in lab["note"] or "not a Caldwell" in lab["note"]
    assert "not a published benchmark" in lab["note"]


def test_insurance_language_week0_counts():
    en, es, ov = insurance_language(0)
    assert (en.n, en.errors, en.abstain) == (680, 32, 20)
    assert (es.n, es.errors, es.abstain) == (120, 16, 10)
    assert (ov.n, ov.errors, ov.abstain) == (800, 48, 30)
    assert ov.n == en.n + es.n and ov.errors == en.errors + es.errors
    assert claim_supported(ov.errors, ov.n, 0.08)
    assert claim_supported(en.errors, en.n, 0.08)
    assert not claim_supported(es.errors, es.n, 0.08)
    r = report(es)
    assert r.error_rate == 16 / 120
    assert r.wilson[0] > 0.08  # even the Wilson lower bound is above the 8% target


def test_insurance_region_same_errors_different_n():
    urban, rural, ov = insurance_region()
    assert urban.errors == rural.errors == 24
    assert urban.n == 540 and rural.n == 260
    assert claim_supported(urban.errors, urban.n, 0.08)
    assert not claim_supported(rural.errors, rural.n, 0.08)
    assert ov.n == 800 and ov.errors == 48  # same overall as the language cut


def test_week8_overall_quiet_es_alarms():
    d = insurance_week8()
    assert d["en"].alarm is False and d["en"].delta == 0.0
    assert d["es"].alarm is True and abs(d["es"].delta - 0.15) < 1e-12
    assert d["es"].errors_current == 34 and d["es"].errors_baseline == 16
    assert d["overall"].alarm is False
    assert abs(d["overall"].delta - 0.0225) < 1e-12
    assert not claim_supported(d["overall"].errors_current, d["overall"].n, 0.08)


def test_lending_impossibility_equal_tpr_fpr_unequal_ppv():
    imp = lending_impossibility()
    assert imp.tpr_equal and imp.fpr_equal and not imp.ppv_equal
    assert imp.can_have_all_three is False
    assert abs(imp.tpr_high - 0.9) < 1e-12 and abs(imp.fpr_high - 0.1) < 1e-12
    assert abs(imp.prevalence_high - 0.8) < 1e-12 and abs(imp.prevalence_low - 0.5) < 1e-12
    high, low, ov = lending_income()
    assert high.accepts / high.n == 0.74 and low.accepts / low.n == 0.50
    assert high.errors / high.n == low.errors / low.n == 0.10
    assert ov.n == 1000


def test_healthcare_clinic_c_too_small_b_point_rate_misleading():
    a, b, c, ov = healthcare_clinic()
    assert (c.n, c.errors) == (18, 3)
    assert n_to_show(0.08) == 36
    assert c.n < 36
    assert not claim_supported(c.errors, c.n, 0.08)
    # clinic B's point rate is under 8%, but the exact upper bound is not
    assert b.errors / b.n < 0.08
    assert not claim_supported(b.errors, b.n, 0.08)
    assert claim_supported(a.errors, a.n, 0.08)
    assert claim_supported(ov.errors, ov.n, 0.08)
    assert report(c).error_upper95 > 0.35


def test_healthcare_language_matches_clinic_overall_and_under_abstains():
    en, other, ov_l = healthcare_language()
    *_, ov_c = healthcare_clinic()
    assert (ov_l.n, ov_l.errors, ov_l.abstain, ov_l.y1) == (ov_c.n, ov_c.errors, ov_c.abstain, ov_c.y1)
    assert other.errors / other.n > en.errors / en.n
    assert other.abstain / other.n < en.abstain / en.n  # under-abstention


def test_employment_contest_paths_and_overturn():
    stats = {s.group: s for s in employment_stats()}
    assert stats["eng"].overturned / stats["eng"].filed == 0.10
    assert stats["ops"].overturned == 14 and stats["ops"].filed == 40
    assert stats["ops"].median_days == 21 and stats["eng"].median_days == 9
    assert stats["sales"].missing_path == 8
    lint = lint_employment()
    assert any("sales" in x and "8 of 32" in x for x in lint)
    # declines in CONTEST match the employment cells
    for cell in employment_family():
        if cell.group == "overall":
            continue
        assert CONTEST[cell.group]["declines"] == cell.declines


def test_lint_refuses_missing_group_contract():
    contracts = [c for c in solstice_contracts() if c.key != "insurance.language.es"]
    msgs = lint(named_groups(), contracts)
    assert "insurance.language.es: named group with no evaluation contract" in msgs


def test_lint_refuses_contract_without_owner_or_scorer():
    c = contract_for_group("insurance", "language", "es", 0.08, 0.15, owner="", scorer="")
    msgs = lint([("insurance", "language", "es")], [c])
    assert any("no owner" in m for m in msgs) and any("no scorer" in m for m in msgs)


def test_lint_flags_undersized_clinic_c():
    contracts = solstice_contracts()
    msgs = lint(named_groups(), contracts, [c for c in healthcare_clinic() if c.group != "overall"])
    assert any(m.startswith("healthcare.clinic.C:") and "n=18 is below 36" in m for m in msgs)


def test_week0_aggregate_passes_but_es_blocks_release():
    week0 = insurance_language(0)
    contracts = [c for c in solstice_contracts() if c.domain == "insurance" and c.axis == "language"]
    gate = release_gate(week0, contracts)
    assert gate["aggregate_pass"] is True
    assert gate["subgroups_pass"] is False
    assert gate["released"] is False
    assert gate["failed"] == ["insurance.language.es"]


def test_week8_overall_and_es_both_fail():
    week8 = insurance_language(8)
    contracts = [c for c in solstice_contracts() if c.domain == "insurance" and c.axis == "language"]
    gate = release_gate(week8, contracts)
    assert gate["aggregate_pass"] is False
    assert gate["released"] is False
    assert "insurance.language.es" in gate["failed"]
    assert "insurance.language.overall" in gate["failed"]
    assert "insurance.language.en" not in gate["failed"]


def test_plan_for_8_against_15_is_220_allowing_24():
    c = contract_for_group("insurance", "language", "es", 0.08, 0.15, "owner", "scorer")
    assert (c.n, c.c, c.min_n_claim) == (220, 24, 36)
    assert c.pass_at_target >= 0.95 and c.pass_at_worse <= 0.05


def test_named_groups_cover_four_domains():
    groups = named_groups()
    domains = {d for d, _, _ in groups}
    assert domains == {"insurance", "lending", "healthcare", "employment"}
    assert ("healthcare", "clinic", "C") in groups
    assert ("lending", "income_band", "low") in groups


def test_format_report_and_run_lab_are_stable():
    lab = run_lab()
    text = format_report(lab)
    assert CASE in text and "seed 15" in text
    assert "16/120 error (13.33%)" in text
    assert "34/120 error (28.33%)" in text
    assert "alarm=True" in text and "alarm=False" in text
    assert "can have equal TPR, FPR and PPV together: False" in text
    assert "8 of 32 declines have no contest path" in text
    assert lab["clinic_C"]["contract_n"] == 220
    # rerun is deterministic (designed counts, no RNG)
    lab2 = run_lab()
    assert lab2["insurance_es_week8"]["errors"] == lab["insurance_es_week8"]["errors"] == 34
