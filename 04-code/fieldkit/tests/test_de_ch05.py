"""Tests for fieldkit.adoption (Definitive Edition, Chapter 5)."""
import math
import pytest
from fieldkit.adoption import (RoleChange, ChangeRegister, lint, load_summary, ClinicWeek, ladder, share_of_work,
                               icc_from_deff, clinics_needed, logins_overstate, NOTICE_DAYS)


def good(**kw):
    base = dict(role="r", people=2, removed=("a",), added=("b",), hours_removed=2, hours_added=1, training_hours=1,
                messenger="Ann (manager)", notice_day=100, fallback="manual queue", consulted=True)
    base.update(kw)
    return RoleChange(**base)


def test_clean_register_has_no_findings():
    assert lint(ChangeRegister("X", 140, [good()])) == []


def test_unchanged_role_is_ignored():
    assert lint(ChangeRegister("X", 140, [RoleChange("idle", 3)])) == []


@pytest.mark.parametrize("kw,code", [(dict(consulted=False), "shaped the design"), (dict(messenger=""), "nobody is named to tell"),
                                     (dict(notice_day=None), "no date"), (dict(fallback=""), "no fallback"),
                                     (dict(training_hours=0), "no training")])
def test_blocks(kw, code):
    f = lint(ChangeRegister("X", 140, [good(**kw)]))
    assert any(l == "BLOCK" and code in m for l, _, m in f)


def test_warns_vendor_messenger_late_notice_and_load():
    f = lint(ChangeRegister("X", 140, [good(messenger="Vendor FDE", notice_day=140 - NOTICE_DAYS + 1, hours_added=5)]))
    msgs = " ".join(m for l, _, m in f if l == "WARN")
    assert "not in their line" in msgs and "days before go-live" in msgs and "sponsor has not been told" in msgs
    assert not any(l == "BLOCK" for l, _, _ in f)


def test_load_summary():
    assert load_summary(ChangeRegister("X", 140, [good(people=4, hours_removed=3, hours_added=1)])) == [("r", 4, -2, -8)]


ROWS = [ClinicWeek("A", 4, 4, 4, 4, 4, 100, 90, 80), ClinicWeek("B", 4, 4, 4, 2, 1, 100, 10, 5)]


def test_ladder_denominators():
    L = {k: (c, d) for k, c, d, s in ladder(ROWS)}
    assert L["logged in"] == (8, 8) and L["active this week"] == (5, 8)
    assert L["work through the system"] == (100, 200) and L["accepted without rewrite"] == (85, 100)


def test_logins_overstate():
    assert logins_overstate(ROWS) == pytest.approx(2.0)


def test_share_of_work_cluster_interval_is_wider():
    r = share_of_work(ROWS + [ClinicWeek("C", 4, 4, 4, 4, 4, 100, 80, 70), ClinicWeek("D", 4, 4, 4, 1, 1, 100, 20, 10)], draws=4000)
    assert r["share"] == pytest.approx(0.5)
    assert (r["cluster"][1] - r["cluster"][0]) > (r["wilson"][1] - r["wilson"][0])
    assert r["deff"] > 10


def test_icc_and_clinics_needed():
    assert icc_from_deff(1.0, 50) == 0.0
    assert icc_from_deff(5.9, 50) == pytest.approx(0.1)
    # no clustering: n = 1.96^2 * .25 / .05^2 = 384.1 referrals -> 39 clinics of 10
    assert clinics_needed(0.5, 0.05, 10, 0.0) == 39
    assert clinics_needed(0.5, 0.05, 10, 0.5) > clinics_needed(0.5, 0.05, 10, 0.1)
    with pytest.raises(ValueError):
        clinics_needed(0.0, 0.05, 10, 0.1)
