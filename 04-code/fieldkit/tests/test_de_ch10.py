"""Definitive Edition Chapter 10: identity-network share, shareable pins, policy packs, sovereignty ledger.
All expected numbers are the published records from ch17/ch20 labs, not new story events."""
from fieldkit.estatepolicy import (
    BASE_RULES, ESTATES, GREYSTONE_DAY89, GREYSTONE_REMEDIATED, IDENTITY_NETWORK, LAG, NOW,
    OBO, PARITY_DAYS, REVIEW_RULES, compare_packs, family_share, failover_ledger,
    first_deploy_share, latest_in, offered, pin_resolves, scan, shareable_versions,
    sovereignty_ledger, versions_in,
)


def test_greystone_first_deploy_identity_network_is_four_of_seven():
    s = first_deploy_share("Greystone")
    assert s["day"] == 113
    assert s["failing"] == 7
    assert s["in_family"] == 4
    assert s["codes"] == ("I1", "I2", "I3", "N2")
    assert s["share"] == 4 / 7


def test_pennant_first_deploy_identity_network_is_one_of_six():
    s = first_deploy_share("Pennant EU")
    assert s["day"] == 102
    assert s["failing"] == 6
    assert s["in_family"] == 1
    assert s["codes"] == ("I1",)
    assert s["share"] == 1 / 6


def test_caldwell_day_100_is_clean():
    s = first_deploy_share("Caldwell")
    assert s["day"] == 100
    assert s["failing"] == 0
    assert s["in_family"] == 0
    assert s["share"] == 0.0


def test_obo_published_counts():
    assert OBO["results"] == 3000
    assert OBO["design_a_wrong"] == 105
    assert OBO["other_unit"] + OBO["temporal"] == 105
    assert OBO["design_b_wrong"] == 0
    assert OBO["design_b_withheld"] == 105


def test_empty_failing_share_is_zero_not_error():
    s = family_share((), IDENTITY_NETWORK)
    assert s == {"failing": 0, "in_family": 0, "codes": (), "share": 0.0}


def test_catalog_matches_published_day_75():
    assert NOW == 75
    assert offered("gcp", "europe-west4", "extract-2026-01")
    assert not offered("gcp", "europe-west4", "extract-2026-04")
    assert not offered("azure", "centralus", "extract-2026-04")
    assert offered("azure", "westus3", "extract-2026-04")
    assert latest_in("gcp", "europe-west4") == "extract-2026-01"
    assert latest_in("gcp", "us-central1") == "extract-2026-04"
    assert versions_in("azure", "centralus") == ("extract-2025-10", "extract-2026-01")


def test_extract_2026_04_is_not_shareable_across_the_four_estates():
    rows = {r["version"]: r for r in shareable_versions(ESTATES)}
    assert rows["extract-2026-04"]["shareable"] is False
    assert "Pennant EU" in rows["extract-2026-04"]["estates_refused"]
    # Greystone's primary region offers it; the estate as a whole can pin it in westus3.
    assert "Greystone" in rows["extract-2026-04"]["estates_ok"]
    assert rows["extract-2026-01"]["shareable"] is True
    assert rows["extract-2025-10"]["shareable"] is True


def test_pennant_eu_recorded_pin_resolves_and_naive_2026_04_does_not():
    eu = ESTATES["Pennant EU"]
    assert pin_resolves(eu, "extract-2026-01")
    assert not pin_resolves(eu, "extract-2026-04")
    us = ESTATES["Pennant US"]
    assert pin_resolves(us, "extract-2026-04")
    # A single pin cannot cover both Pennant projects.
    both = {"Pennant US": us, "Pennant EU": eu}
    rows = {r["version"]: r for r in shareable_versions(both)}
    assert rows["extract-2026-04"]["shareable"] is False
    assert rows["extract-2026-01"]["shareable"] is True


def test_review_pack_catches_all_four_day89_findings_and_none_after_remediation():
    day89 = compare_packs(GREYSTONE_DAY89)
    assert len(day89["review_findings"]) == 4
    assert day89["review_coverage"]["caught"] == 4
    assert day89["review_coverage"]["missed"] == 0
    cleaned = compare_packs(GREYSTONE_REMEDIATED)
    assert cleaned["review_findings"] == ()
    assert cleaned["review_coverage"]["caught"] == 0  # no findings to catch; pack is clean
    # On a clean document the pack raises nothing; coverage vs the four written findings is 0 missed? 
    # pack_coverage(review_names, findings): findings empty, so caught 0 missed 4 if we pass review_names.
    # After remediation the written findings are gone; the pack should be clean. That is the test above.


def test_base_pack_catches_only_the_vendor_held_secret_on_day89():
    day89 = compare_packs(GREYSTONE_DAY89)
    assert "no key-based credential" in day89["base_findings"]
    # The other four review concerns are not all visible to the five resource rules.
    assert day89["base_coverage"]["caught"] == 1
    assert day89["base_coverage"]["missed"] == 3
    cleaned = compare_packs(GREYSTONE_REMEDIATED)
    assert cleaned["base_findings"] == ()


def test_scan_unknown_fields_do_not_invent_public_access_findings():
    # The day-89 review did not state public access or tags; those base rules must not fire.
    findings = scan(GREYSTONE_DAY89, BASE_RULES)
    assert "public network access disabled" not in findings
    assert "required tags present" not in findings
    assert findings == ("no key-based credential",)


def test_pennant_eu_sovereignty_refuses_2026_04_and_accepts_recorded_pin():
    refused = sovereignty_ledger("Pennant EU", pin="extract-2026-04")
    assert refused["resolves"] is False
    assert any("extract-2026-04" in r for r in refused["refusals"])
    assert "gcp:us-central1" in refused["pin_offered_outside"]
    assert refused["latest_in_region"] == "extract-2026-01"
    accepted = sovereignty_ledger("Pennant EU")
    assert accepted["pin"] == "extract-2026-01"
    assert accepted["resolves"] is True
    assert accepted["refusals"] == ()
    assert accepted["pin_equals_latest"] is True


def test_greystone_failover_refuses_the_primary_pin():
    primary = sovereignty_ledger("Greystone")
    assert primary["resolves"] is True
    fail = failover_ledger("Greystone", "centralus")
    assert fail["resolves"] is False
    assert fail["latest_in_region"] == "extract-2026-01"
    assert not offered("azure", "centralus", "extract-2026-04")


def test_caldwell_and_pennant_us_ledgers_resolve_on_the_recorded_pin():
    for name in ("Caldwell", "Pennant US"):
        row = sovereignty_ledger(name)
        assert row["resolves"] is True
        assert row["pin"] == "extract-2026-04"
        assert row["log_sink"] == "customer"
        assert row["pin_equals_latest"] is True


def test_review_and_base_rule_counts_are_the_published_surface():
    assert len(REVIEW_RULES) == 4
    assert len(BASE_RULES) == 5
    assert set(PARITY_DAYS)  # 9 recorded days
    assert len(LAG) == 3
