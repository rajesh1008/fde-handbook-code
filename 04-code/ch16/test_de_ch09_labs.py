"""Labs for Chapter 9: slice power and de-identified release measurability."""
import de_slice_power as S
import de_release_measure as R
from fieldkit import privmeasure as P


def test_published_stratum_sizes_and_plan():
    assert S.CONVENIENCE_MAILED == 6 and S.PLAN_MAILED == 20
    plan = P.n_to_tell(S.GOOD, S.BAD)
    assert plan.n == 60 and plan.c == 17
    assert not P.can_tell(6, S.GOOD, S.BAD) and not P.can_tell(20, S.GOOD, S.BAD)
    assert P.can_tell(60, S.GOOD, S.BAD)


def test_release_options_match_listing_16_8():
    source = R.rows()
    assert len(source) == 105
    expected = {("month", ("loss_date", "town", "loss_type")): 89,
                ("quarter", ("loss_date", "town", "loss_type")): 47,
                ("quarter", ("loss_date", "loss_type")): 31,
                ("no date", ("town", "loss_type")): 21}
    for grain, keys in R.OPTIONS:
        gen, s = R._eval(grain, keys, source)
        assert s.suppressed == expected[(grain, tuple(keys))]
        assert s.kept + s.suppressed == 105
    _, chosen = R._eval("no date", ["town", "loss_type"], source)
    assert chosen.kept == 84 and chosen.groups_kept >= 1
