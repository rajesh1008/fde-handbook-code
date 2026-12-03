"""Tests for fieldkit.reviewstats and fieldkit.weekscan (Definitive Edition, Chapter 8)."""
import math
import pytest
from fieldkit import reviewstats as R, weekscan as W, acceptance as A


def test_accept_interval_matches_clopper_pearson():
    iv = R.accept_interval(18, 23)
    lo, hi = A.clopper_pearson(5, 23)
    assert iv.accepted == 18 and iv.committed == 23
    assert abs(iv.rate - 18 / 23) < 1e-15
    assert (iv.lo, iv.hi) == (lo, hi)
    assert iv.lower_one_sided == A.accuracy_lower_bound(5, 23)
    assert iv.lo < iv.rate < iv.hi
    assert 0.56 < iv.lo < 0.57 and 0.92 < iv.hi < 0.93
    assert 0.595 < iv.lower_one_sided < 0.597


def test_interval_includes_sixty_and_eighty():
    iv = R.accept_interval(18, 23)
    assert iv.lo < 0.60 < iv.hi and iv.lo < 0.80 < iv.hi


def test_accept_interval_rejects_bad_counts():
    with pytest.raises(ValueError):
        R.accept_interval(24, 23)
    with pytest.raises(ValueError):
        R.accept_interval(0, 0)


def test_sprints_to_tell_eighty_from_sixty():
    t = R.sprints_to_tell(0.80, 0.60, 23)
    assert t.items == 60 and t.c == 17 and t.sprints == 3
    assert t.vendor_risk <= 0.05 and t.customer_risk <= 0.05
    # A single 23-point sprint is not enough; three of that size cover the 60-item plan.
    assert t.sprints == math.ceil(t.items / 23)


def test_overdue_share_and_age():
    assert R.overdue_share(3, 3) == 1.0
    assert R.overdue_share(0, 0) == 0.0
    a = R.ages_in_sprints(51, 14)
    assert a.complete_sprints == 3 and a.leftover_days == 9
    with pytest.raises(ValueError):
        R.overdue_share(2, 3)
    with pytest.raises(ValueError):
        R.ages_in_sprints(10, 0)


class Q:
    def __init__(self, key, text, day, answer=""):
        self.key, self.text, self.day_answered, self.answer = key, text, day, answer
        self.why = self.expected = self.edge = ""


BANK = [
    Q("M01", "Who decides urgency?", 15),
    Q("M04", "May the system submit to a payer through the EHR?", 17),
    Q("M10", "What does a coordinator do when an attachment is missing?", 16),
    Q("M11", "How many referrals arrive per week, and by what route?", 19,
      "electronic 412, fax 253"),
    Q("S15", "Are fax servers in scope of your controls?", 19),
    Q("M16", "How long should a draft take to review?", None),
]


def test_coverage_fax_is_zero_through_day_18():
    hits, n = W.coverage(BANK, ["fax"], through_day=18)
    assert hits == 0 and n == 3
    hits19, n19 = W.coverage(BANK, ["fax"], through_day=19)
    assert hits19 == 2 and n19 == 5   # unanswered M16 excluded


def test_lint_flags_unasked_unwalked_then_clears():
    paths = {"fax": ["fax"], "electronic": ["electronic", "ehr"]}
    d18 = W.lint_week(BANK, paths, {"fax": 0, "electronic": 25}, 18)
    assert not d18
    kinds = [" ".join(f.split()[:2]).rstrip(":") for f in d18.findings]
    assert "PATH-UNASKED fax" in kinds and "PATH-UNWALKED fax" in kinds
    assert not any(x.endswith("electronic") for x in kinds)
    d19 = W.lint_week(BANK, paths, {"fax": 25, "electronic": 25}, 19)
    assert d19 and d19.findings == []


def test_volume_share_and_mentions():
    sh = W.volume_share({"electronic": 412, "fax": 253})
    assert abs(sh["fax"] - 253 / 665) < 1e-15
    assert abs(sh["electronic"] - 412 / 665) < 1e-15
    assert W.mentions("clinic fax inboxes", ["fax"])
    assert not W.mentions("electronic referrals only", ["fax"])
    with pytest.raises(ValueError):
        W.volume_share({"a": 0, "b": 0})
