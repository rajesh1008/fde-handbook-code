import math
from fieldkit.discovery_stats import (chao2, incidence_counts, freq_of_freqs, good_turing_coverage, chao1, saturation, mean_sd,
                                      stratified_total, neyman, projected_se)


def test_freq_of_freqs():
    assert freq_of_freqs({"a": 1, "b": 1, "c": 2, "d": 0}) == {1: 2, 2: 1}


def test_coverage_all_singletons_is_zero():
    assert good_turing_coverage({"a": 1, "b": 1}) == 0.0


def test_coverage_no_singletons_is_one():
    assert good_turing_coverage({"a": 5, "b": 2}) == 1.0


def test_chao1_bias_corrected():
    # S_obs=3, f1=2, f2=1 -> 3 + 2*1/(2*2) = 3.5
    assert chao1({"a": 1, "b": 1, "c": 2}) == 3.5


def test_chao1_no_singletons_equals_observed():
    assert chao1({"a": 4, "b": 2}) == 2


def test_saturation_fields():
    s = saturation({"a": 3, "b": 1})
    assert (s.n, s.observed, s.f1, s.f2) == (4, 2, 1, 0) and math.isclose(s.coverage, 0.75)


def test_mean_sd():
    m, s = mean_sd([1.0, 3.0])
    assert m == 2.0 and math.isclose(s, math.sqrt(2))


def test_stratified_total_and_se():
    h, se, d = stratified_total({"a": 60, "b": 120}, {"a": [1.0, 3.0], "b": [2.0, 2.0]})
    assert math.isclose(h, (60 * 2 + 120 * 2) / 60) and math.isclose(se, math.sqrt((60 * math.sqrt(2)) ** 2 / 2) / 60)
    assert d["b"] == (2, 2.0, 0.0)


def test_stratified_total_skips_unobserved():
    h, se, d = stratified_total({"a": 60, "z": 999}, {"a": [1.0, 1.0]})
    assert h == 1.0 and d["z"] == (0, None, None)


def test_neyman_sums_and_minimum():
    a = neyman({"a": 3.0, "b": 1.0, "c": 0.0}, 10, minimum=1)
    assert sum(a.values()) == 10 and min(a.values()) >= 1 and a["a"] > a["b"]


def test_neyman_rejects_impossible_minimum():
    try:
        neyman({"a": 1, "b": 1}, 1, minimum=1)
    except ValueError:
        return
    assert False


def test_projected_se_falls_with_more_observation():
    v, s, n = {"a": 100}, {"a": 5.0}, {"a": 4}
    assert projected_se(v, s, n, {"a": 12}) < projected_se(v, s, n, {})


def test_chao2_clustered_sessions():
    # three sessions; a and b once each, c twice -> Q1=2, Q2=1, m=3: 3 + (2/3)*2*1/(2*2) = 3.333...
    inc = [{"a", "c"}, {"b", "c"}, set()]
    assert incidence_counts(inc) == (2, 1) and math.isclose(chao2(inc), 3 + (2 / 3) * 0.5)


def test_chao2_empty():
    assert chao2([]) == 0.0
